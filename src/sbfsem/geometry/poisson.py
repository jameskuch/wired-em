"""Screened Poisson surface reconstruction from the annotations themselves.

Kazhdan and Hoppe, *Screened Poisson Surface Reconstruction*, ACM Transactions
on Graphics 32(3), article 29 (2013).  The surface is the zero level set of an
indicator function whose gradient best matches a field of oriented points, plus
a "screening" term that pulls the function to zero *at* the points: with the
paper's weight (alpha = 4) the surface interpolates the points instead of
averaging them, where plain Poisson reconstruction (alpha = 0) oversmooths.  The
octree it is solved on is refined only around the points, so its resolution
follows the data: a thin process gets fine cells and an empty box costs nothing.

What this module adds is the input.  The paper's points are range-scanner
samples; here they are the annotations, read the way every other method here
reads them (traced outlines, and each disc as its circle with the links
between discs drawn through the sections they cross,
:func:`~sbfsem.geometry.closed_curve.annotations_from_discs`):

* **Lateral points**: the boundary of each section's region (the union of
  its outlines: a disc's circle inside its link's run, or two processes
  that touch, leave no points inside the cell) resampled at the detail
  spacing on its own section plane, with the outward normal.  An outline is a slice of the
  surface, so its normal lies in the section plane only where the process runs
  straight through the sections; where it widens or narrows, the normal tilts.
  The tilt is measured, not assumed: how far the same surface sits inward or
  outward one section up and one down (the nearest outline point there,
  across skipped sections up to ``reach_um``), as a slope ``dr/dz``.
* **Cap points**: where a section's region has nothing above it (or below it)
  the surface is a lid, facing +Z (or -Z), half a section beyond the
  annotation -- the disc rule: an annotation is a slab one section thick.
  They are read from the closed-curve raster
  (:class:`~sbfsem.geometry.closed_curve.CurveVolume`), whose bridging of
  skipped sections and Viking's links decides what continues, so a skipped
  section is not mistaken for an end.

No annotation is moved and nothing is smoothed before the solve; MeshLab's
*Voxel remesh + MeshLab Poisson* by contrast reconstructs from a finished,
already-smoothed surface and inherits its averaging (RPC1 c262: 0.260 um
from the annotations before and after it).

The solver is Kazhdan's own code as MeshLab carries it (pymeshlab, GPL-3),
run in a child process like every MeshLab step here
(:mod:`sbfsem.geometry.meshlab`): never imported by this module.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import Polygon

from .mesh import Mesh

__all__ = [
    "DEFAULT_POINT_WEIGHT",
    "FACES_PER_CELL",
    "OrientedPoints",
    "PoissonPlan",
    "canonical_order",
    "cap_points",
    "drop_crumbs",
    "lateral_points",
    "octree_box",
    "plan_detail",
    "poisson_raw_budget",
    "reconstruct",
    "ring_samples",
    "section_rings",
]

#: The paper's screening weight (alpha), "works well for many types of
#: datasets" (section 6.3).  0 is the unscreened Poisson reconstruction of
#: 2006, which averages; larger values follow the points more closely.
DEFAULT_POINT_WEIGHT = 4.0

#: Points per octree node the solver's adaptive refinement aims for (MeshLab's
#: default).  The paper used 1 on clean data; 1.5 measured the same here.
SAMPLES_PER_NODE = 1.5

#: The octree's box as a multiple of the points' box (the paper's 1.1).
BOX_SCALE = 1.1

#: How far up or down a section's outline looks for the same surface, in
#: microns: the closed-curve bridge across skipped sections (closed_curve.BRIDGE_UM).
REACH_UM = 1.0

#: An outline point this far or farther from every outline of the next
#: section is not that surface's continuation: no slope is read from it.
GAP_UM = 0.6

#: Detail limits, microns.  The finest is a few pixels of the finest volume;
#: the coarsest still draws a 1 um process.
MIN_DETAIL_UM = 0.02
MAX_DETAIL_UM = 1.0
#: The automatic detail: this share of the thinnest processes' radius (the
#: 2nd percentile), so the thin arbor has a couple of cells across it.
DETAIL_PER_THIN_RADIUS = 0.5
THIN_RADIUS_PERCENTILE = 2.0
#: Auto detail is never coarser than this (a cell of 1 um processes still
#: gets a tenth of a micron).
MAX_AUTO_DETAIL_UM = 0.1

#: Triangles the solver draws per square micron of surface per (detail um)^-2:
#: RPC1 c262 drew 1.86 million at 0.044 um over 1,529 um2 (2.34) and
#: 0.56 million at 0.088 um over 1,506 um2 (2.89).
FACES_PER_CELL = 2.9

#: Lateral samples never closer than this, microns, whatever the detail.
MIN_SPACING_UM = 0.01

#: The raw triangles a build may draw before the Face cap decimates them:
#: three times the cap, at least 600,000 and at most 3 million (the solver's
#: child peaks at about 200 MB plus 750 bytes a triangle: 2.5 GB at the most).
RAW_PER_CAPPED_FACE = 3
MIN_RAW_FACES = 600_000
MAX_RAW_FACES = 3_000_000

#: A piece of the solved surface smaller than this many octree cells of area,
#: within ``CRUMB_REACH_CELLS`` cells of a larger piece, is a crumb of the
#: solver's level set beside the surface, not an annotation: Inferior c1178
#: drew 332 of them (2 to 64 triangles, 0.03 um2 or less, on the section
#: planes, within 0.1 um of the cell).  A small piece far from the rest is an
#: annotation of its own and stays.
CRUMB_CELLS = 16.0
CRUMB_REACH_CELLS = 3.0


def poisson_raw_budget(face_cap: int) -> int:
    """The triangles a build's plan may draw for a Face cap (0: no cap, the
    ceiling)."""
    cap = int(face_cap)
    if cap <= 0:
        return MAX_RAW_FACES
    return min(max(RAW_PER_CAPPED_FACE * cap, MIN_RAW_FACES), MAX_RAW_FACES)


@dataclass
class OrientedPoints:
    """Points on the surface and their outward unit normals, ``(n, 3)`` each,
    in microns, and what each is: 0 an outline point, 1 a cap point."""

    points: np.ndarray
    normals: np.ndarray
    kind: np.ndarray

    def __len__(self) -> int:
        return int(len(self.points))

    @classmethod
    def empty(cls) -> OrientedPoints:
        return cls(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, dtype=np.int8))

    @classmethod
    def join(cls, parts: Sequence[OrientedPoints]) -> OrientedPoints:
        parts = [p for p in parts if len(p)]
        if not parts:
            return cls.empty()
        return cls(np.vstack([p.points for p in parts]), np.vstack([p.normals for p in parts]),
                   np.concatenate([p.kind for p in parts]))


def ring_samples(ring: np.ndarray, spacing_um: float) -> tuple[np.ndarray, np.ndarray]:
    """``ring`` (an ``(n, 2)`` closed polygon, the last point repeating the
    first or not) resampled every ``spacing_um`` along its length, and the
    outward unit normal at each sample (outward of the polygon, whichever way
    it winds).  Empty arrays for a degenerate ring."""
    ring = np.asarray(ring, dtype=float).reshape(-1, 2)
    ring = ring[np.isfinite(ring).all(axis=1)]
    if len(ring) > 1 and np.allclose(ring[0], ring[-1]):
        ring = ring[:-1]
    if len(ring) < 3:
        return np.zeros((0, 2)), np.zeros((0, 2))
    closed = np.vstack([ring, ring[:1]])
    cumulative = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(closed, axis=0).T))])
    length = float(cumulative[-1])
    twice_area = float(np.dot(ring[:, 0], np.roll(ring[:, 1], -1))
                       - np.dot(ring[:, 1], np.roll(ring[:, 0], -1)))
    if length <= 0 or twice_area == 0:
        return np.zeros((0, 2)), np.zeros((0, 2))
    count = max(8, int(math.ceil(length / max(float(spacing_um), MIN_SPACING_UM))))
    t = np.linspace(0.0, length, count, endpoint=False)
    p = np.column_stack([np.interp(t, cumulative, closed[:, 0]),
                         np.interp(t, cumulative, closed[:, 1])])
    tangent = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
    norm = np.hypot(*tangent.T)
    norm[norm == 0] = 1.0
    tangent /= norm[:, None]
    # Counter-clockwise (positive area): the outside is on the right of the
    # direction of travel, (ty, -tx).
    sign = 1.0 if twice_area > 0 else -1.0
    return p, sign * np.column_stack([tangent[:, 1], -tangent[:, 0]])


def _section_of(z_um: float, dz: float) -> int:
    return int(round(float(z_um) / dz))


def section_rings(rings_by_annotation: Sequence[Sequence[np.ndarray]]) -> list[tuple[np.ndarray, bool]]:
    """The boundary of one section's region: the union of its annotations'
    outlines, each given as its rings (the outline, then its cut-outs), as
    ``(ring, is_hole)`` pairs.  Overlapping outlines (a disc's circle inside the
    run of its link, two touching processes, a soma traced twice) would
    otherwise put points inside the cell facing out, and the solver closes a
    shell around each such sheet: Inferior c1178 came out in 397 pieces
    without the union."""
    polygons = []
    for rings in rings_by_annotation:
        rings = [np.asarray(r, dtype=float).reshape(-1, 2) for r in rings]
        rings = [r[np.isfinite(r).all(axis=1)] for r in rings]
        if not rings or len(rings[0]) < 3:
            continue
        shape = shapely.make_valid(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 3]))
        polygons.append(shape)
    if not polygons:
        return []
    union = shapely.union_all(polygons) if len(polygons) > 1 else polygons[0]
    out: list[tuple[np.ndarray, bool]] = []
    for part in shapely.get_parts(union):
        if not isinstance(part, Polygon) or part.is_empty:
            # A line or point left by make_valid (a ring with no area).
            continue
        out.append((np.asarray(part.exterior.coords), False))
        out.extend((np.asarray(hole.coords), True) for hole in part.interiors)
    return out


def lateral_points(annotations, dz_um: float, spacing_um: float, *, tilt: bool = True,
                   reach_um: float = REACH_UM, gap_um: float = GAP_UM,
                   spline_points: int = 20) -> OrientedPoints:
    """The boundary points of each section's region of ``annotations``
    (:class:`~sbfsem.geometry.closed_curve.ClosedCurveAnnotation`;
    :func:`section_rings`), on the section's plane, every ``spacing_um``; a
    hole's normals face into it.  With ``tilt``, each normal leans out of the plane by the
    surface's slope between the sections either side (see the module)."""
    dz = float(dz_um)
    outlines: dict[int, list] = {}
    for a in annotations:
        outlines.setdefault(_section_of(a.z_um, dz), []).append(a.rings(spline_points))
    by_section: dict[int, tuple[list, list]] = {}
    for k, rings in outlines.items():
        for ring, hole in section_rings(rings):
            p, n = ring_samples(ring, spacing_um)
            if not len(p):
                continue
            if hole:
                n = -n
            points, normals = by_section.setdefault(k, ([], []))
            points.append(p)
            normals.append(n)
    if not by_section:
        return OrientedPoints.empty()
    sections = {k: (np.vstack(p), np.vstack(n)) for k, (p, n) in by_section.items()}
    trees = {k: cKDTree(v[0]) for k, v in sections.items()} if tilt else {}
    steps = max(1, int(round(float(reach_um) / dz)))

    def outward_offset(k: int, direction: int) -> tuple[np.ndarray, np.ndarray]:
        """For each point of section ``k``: how far outward (along its own
        normal) the same surface sits on the nearest section that has it,
        looking ``direction`` (+1 up, -1 down), and that section's distance
        in microns; NaN where none within reach has it."""
        p = sections[k][0]
        offset = np.full(len(p), np.nan)
        distance = np.full(len(p), np.nan)
        todo = np.ones(len(p), dtype=bool)
        for j in range(1, steps + 1):
            other = k + direction * j
            if other not in sections:
                continue
            ask = np.flatnonzero(todo)
            if not len(ask):
                break
            d, index = trees[other].query(p[ask], distance_upper_bound=gap_um)
            found = np.isfinite(d)
            if not found.any():
                continue
            at = ask[found]
            q, qn = sections[other][0][index[found]], sections[other][1][index[found]]
            # Positive when the point lies outside that section's surface:
            # the surface there sits inward of this one.
            offset[at] = -np.einsum("ij,ij->i", p[at] - q, qn)
            distance[at] = j * dz
            todo[at] = False
        return offset, distance

    points, normals = [], []
    for k, (p, n) in sections.items():
        lean = np.zeros(len(p))
        if tilt:
            up, d_up = outward_offset(k, +1)
            down, d_down = outward_offset(k, -1)
            grow_up = up / d_up
            grow_down = down / d_down
            slope = np.zeros(len(p))
            both = np.isfinite(grow_up) & np.isfinite(grow_down)
            slope[both] = 0.5 * (grow_up[both] - grow_down[both])
            only_up = np.isfinite(grow_up) & ~both
            only_down = np.isfinite(grow_down) & ~both
            slope[only_up] = grow_up[only_up]
            slope[only_down] = -grow_down[only_down]
            # A surface widening going up (dr/dz > 0) faces down.
            lean = -slope
        v = np.column_stack([n, lean])
        v /= np.linalg.norm(v, axis=1)[:, None]
        points.append(np.column_stack([p, np.full(len(p), k * dz)]))
        normals.append(v)
    pts = np.vstack(points)
    return OrientedPoints(pts, np.vstack(normals), np.zeros(len(pts), dtype=np.int8))


def cap_points(volume) -> OrientedPoints:
    """Lids from a :class:`~sbfsem.geometry.closed_curve.CurveVolume`: a point
    at every occupied pixel whose section has nothing above it (or below it),
    half a section up (down), facing +Z (-Z).  A section continues only into
    the next section of its run (``volume.sections`` consecutive), so a gap
    left open is capped on both sides and a bridged skip is not."""
    if not len(volume.keys):
        return OrientedPoints.empty()
    t = volume.tile
    n_tr, n_tc = volume.tile_grid
    per_slice = n_tr * n_tc
    slice_of, cell = np.divmod(volume.keys, per_slice)
    tile_row, tile_col = np.divmod(cell, n_tc)
    sx, sy, sz = (float(v) for v in volume.spacing_um)
    sections = np.asarray(volume.sections, dtype=np.int64)
    up_ok = np.append(np.diff(sections) == 1, False)
    down_ok = np.insert(np.diff(sections) == 1, 0, False)
    points, normals = [], []
    for direction, ok in ((+1, up_ok), (-1, down_ok)):
        neighbor = np.where(ok[slice_of], volume._find(volume.keys + direction * per_slice), -1)
        for chunk in range(0, len(volume.keys), 4096):
            idx = np.arange(chunk, min(chunk + 4096, len(volume.keys)))
            mine = volume.tiles[idx]
            other = np.zeros_like(mine)
            has = neighbor[idx] >= 0
            other[has] = volume.tiles[neighbor[idx][has]]
            exposed = mine & ~other
            which, r, c = np.nonzero(exposed)
            if not len(which):
                continue
            tile = idx[which]
            row = tile_row[tile] * t + r
            col = tile_col[tile] * t + c
            x = volume.origin_um[0] + col * sx
            y = volume.origin_um[1] + row * sy
            z = sections[slice_of[tile]] * sz + direction * 0.5 * sz
            points.append(np.column_stack([x, y, z]))
            normal = np.zeros((len(x), 3))
            normal[:, 2] = direction
            normals.append(normal)
    if not points:
        return OrientedPoints.empty()
    pts = np.vstack(points)
    return OrientedPoints(pts, np.vstack(normals), np.ones(len(pts), dtype=np.int8))


@dataclass(frozen=True)
class PoissonPlan:
    """The detail a build solves at and why: ``asked`` (0: automatic),
    ``detail_um`` the finest octree cell, ``reason`` ``"asked"``, ``"auto"``,
    ``"faces"`` (coarsened to the raw triangle budget) or ``"limit"``
    (clamped to the detail limits), and the surface's area the budget was
    priced with."""

    detail_um: float
    asked_um: float
    reason: str
    area_um2: float
    raw_faces: int


def plan_detail(annotations, dz_um: float, asked_um: float = 0.0, *,
                raw_budget: int = MAX_RAW_FACES, spline_points: int = 20) -> PoissonPlan:
    """The octree detail for ``annotations``: ``asked_um`` when it is set and
    the triangles it would draw fit ``raw_budget``, else the automatic detail
    (half the radius of the thinnest 2 % of processes, at most
    ``MAX_AUTO_DETAIL_UM``) coarsened until they do.  The surface's area is
    estimated from the outlines' perimeters times the section thickness.

    Tube depth's slices (``depth_slice``) are left out of both.  They lie over
    the outlines of the sections a link reaches, so adding their perimeters
    counted that surface several times: on Inferior c1178, Tube depth 0.66 µm
    took the outlines from 6,983 to 34,640 and the area priced from 4,664 to
    18,332 µm² while the solver drew 4,276 (4,295 without it), and the Face cap's
    budget coarsened the detail from 0.078 to 0.133 µm (c4555 0.062 to 0.126,
    c8232 0.057 to 0.117).  They also moved the thinnest radii the automatic
    detail is read from (c943: 0.066 to 0.076 µm).  Without them the plan is
    the one the same cell gets with Tube depth off; the area drawn with it on
    was 5 % less to 14 % more on c262, c1178, c4555, c8232 and c943."""
    dz = float(dz_um)
    perimeter = 0.0
    radii = []
    for a in annotations:
        if getattr(a, "depth_slice", False):
            continue
        ring = np.asarray(a.rings(spline_points)[0], dtype=float)
        if len(ring) >= 3:
            closed = np.vstack([ring, ring[:1]])
            perimeter += float(np.hypot(*np.diff(closed, axis=0).T).sum())
        r = a.equivalent_radius()
        if r > 0:
            radii.append(r)
    # The sides, plus about as much again for the lids and the slopes between
    # sections a cell's outlines leave out (c262: 1,529 um2 drawn, 1,251 um2
    # of sides).
    area = 1.25 * perimeter * dz
    if float(asked_um) > 0:
        detail, reason = float(asked_um), "asked"
    else:
        thin = float(np.percentile(radii, THIN_RADIUS_PERCENTILE)) if radii else MAX_AUTO_DETAIL_UM
        detail, reason = min(DETAIL_PER_THIN_RADIUS * thin, MAX_AUTO_DETAIL_UM), "auto"
    if detail < MIN_DETAIL_UM or detail > MAX_DETAIL_UM:
        detail, reason = min(max(detail, MIN_DETAIL_UM), MAX_DETAIL_UM), "limit"
    floor = math.sqrt(FACES_PER_CELL * area / max(int(raw_budget), 1)) if area > 0 else 0.0
    if floor > detail:
        detail, reason = min(floor, MAX_DETAIL_UM), "faces"
    raw = int(FACES_PER_CELL * area / (detail * detail)) if detail > 0 else 0
    return PoissonPlan(float(detail), float(asked_um), reason, float(area), raw)


def octree_box(points: np.ndarray, detail_um: float,
               scale: float = BOX_SCALE) -> tuple[int, float, float]:
    """The octree whose finest cell is ``detail_um``: its depth, that cell in
    microns, and the box it is solved in as a multiple of the points' box (at
    least ``scale``).  The depth is a whole number, so the box is grown until
    its side halves to the asked cell exactly; with the box fixed at 1.1 the
    cell came only in steps of two (Inferior c1178: Detail 0.15 and 0.1 um
    built one octree, 883,060 and 871,166 triangles).  Past depth 16 the cell
    is the finest that depth gives."""
    points = np.asarray(points, dtype=float)
    extent = float((points.max(axis=0) - points.min(axis=0)).max()) if len(points) else 0.0
    detail = float(detail_um)
    if extent <= 0 or detail <= 0:
        return 6, detail, float(scale)
    depth = max(6, int(math.ceil(math.log2(scale * extent / detail) - 1e-9)))
    if depth > 16:
        return 16, scale * extent / 2 ** 16, float(scale)
    return depth, detail, max(float(scale), detail * 2 ** depth / extent)


def reconstruct(points: OrientedPoints, detail_um: float, *,
                point_weight: float = DEFAULT_POINT_WEIGHT,
                samples_per_node: float = SAMPLES_PER_NODE, scale: float = BOX_SCALE,
                timeout_s: float | None = None) -> Mesh:
    """The screened Poisson surface of ``points`` at ``detail_um``
    (:func:`~sbfsem.geometry.meshlab.poisson_points`), in microns.  The mesh's
    ``meta`` records the depth, the cell size and how many points of each
    kind went in.

    The octree is isotropic, so its cells are finer than the sections are
    thick.  Squeezing Z so that a cell spans one section (as the closed-curve
    raster's one slice per section) was measured and left out: on RPC1 c262 it
    drew 24 % fewer triangles and fitted the annotations worse (0.028 against
    0.023 um), and the ridges on the soma it was meant to remove stayed --
    they are in the outlines, which step from section to section."""
    from . import meshlab

    if not len(points):
        return Mesh(np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64))
    depth, cell, box = octree_box(points.points, detail_um, scale)
    kwargs = {} if timeout_s is None else {"timeout_s": timeout_s}
    mesh = meshlab.poisson_points(points.points, points.normals, depth=depth,
                                  point_weight=float(point_weight),
                                  samples_per_node=float(samples_per_node), scale=box,
                                  **kwargs)
    mesh, crumbs = drop_crumbs(canonical_order(mesh), cell)
    mesh.meta.update({
        "poisson_depth": int(depth), "poisson_cell_um": float(cell), "poisson_box": float(box),
        "poisson_crumbs": int(crumbs),
        "poisson_points": int(np.count_nonzero(points.kind == 0)),
        "poisson_caps": int(np.count_nonzero(points.kind == 1)),
        "poisson_weight": float(point_weight),
    })
    return mesh


def drop_crumbs(mesh: Mesh, cell_um: float, *, cells: float = CRUMB_CELLS,
                reach_cells: float = CRUMB_REACH_CELLS) -> tuple[Mesh, int]:
    """``mesh`` without its crumbs (see ``CRUMB_CELLS``), and how many there
    were.  ``cell_um`` is the octree's finest cell."""
    from .unify import _vertex_labels

    if mesh.is_empty:
        return mesh, 0
    faces = mesh.faces
    n_comp, labels = _vertex_labels(mesh)
    if n_comp < 2:
        return mesh, 0
    v = mesh.vertices
    face_label = labels[faces[:, 0]]
    area = np.zeros(n_comp)
    for start in range(0, len(faces), 1 << 20):
        # A million triangles at a time: the corners of 2.3 million in float64
        # at once added 400 MB to the build's peak (RPC1 c262).
        f = faces[start:start + (1 << 20)]
        a = v[f[:, 0]]
        twice = np.linalg.norm(np.cross(v[f[:, 1]] - a, v[f[:, 2]] - a), axis=1)
        area += np.bincount(face_label[start:start + len(f)], weights=0.5 * twice,
                            minlength=n_comp)
    small = area < float(cells) * float(cell_um) ** 2
    # Vertices no face uses carry a label of their own with no area: neither
    # side.
    used = np.zeros(n_comp, dtype=bool)
    used[face_label] = True
    small &= used
    if not small.any() or small[used].all():
        return mesh, 0
    big_vertices = np.flatnonzero(~small[labels] & used[labels])
    tree = cKDTree(v[big_vertices])
    small_vertices = np.flatnonzero(small[labels])
    d, _ = tree.query(v[small_vertices], distance_upper_bound=float(reach_cells) * float(cell_um))
    near = np.zeros(n_comp, dtype=bool)
    near[labels[small_vertices[np.isfinite(d)]]] = True
    crumb = small & near
    if not crumb.any():
        return mesh, 0
    keep_faces = ~crumb[face_label]
    kept = faces[keep_faces]
    keep_v = np.zeros(len(v), dtype=bool)
    keep_v[kept.ravel()] = True
    remap = np.full(len(v), -1, dtype=np.int64)
    remap[keep_v] = np.arange(int(keep_v.sum()))
    out = Mesh(v[keep_v], remap[kept])
    out.meta.update(mesh.meta)
    return out, int(crumb.sum())


def canonical_order(mesh: Mesh) -> Mesh:
    """``mesh`` with its vertices sorted by position and its triangles by their
    corners (each rotated to start at its lowest, so they keep their winding).
    The solver's threads finish in any order, and with them the order of its
    vertices: the same points gave the same surface in another order from one
    run to the next, so two builds of a cell differed byte for byte."""
    if mesh.is_empty:
        return mesh
    v = np.asarray(mesh.vertices)
    order = np.lexsort((v[:, 2], v[:, 1], v[:, 0]))
    rank = np.empty(len(v), dtype=np.int64)
    rank[order] = np.arange(len(v))
    f = rank[np.asarray(mesh.faces, dtype=np.int64)]
    first = np.argmin(f, axis=1)
    rows = np.arange(len(f))[:, None]
    f = f[rows, (first[:, None] + np.arange(3)) % 3]
    f = f[np.lexsort((f[:, 2], f[:, 1], f[:, 0]))]
    out = Mesh(v[order], f)
    out.meta.update(mesh.meta)
    return out
