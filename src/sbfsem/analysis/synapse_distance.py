"""How far each synapse sits from a point on its cell: the soma, the first
branch point of the arbor, or any annotation a person names.

Asked for in the lab on 2026-12-10 (Inferior Monkey c21768 and c19235): the
distance of every synapse from the central axon after it branches, grouped by
the partner's type, as Patterson et al. (2022, Curr Biol 32:2529, Fig. 2C and
3B-C) measured it from the soma.

Four distances are measured to every synapse, in microns, and every row of
the table carries all four:

``path``
    Along the traced skeleton (the 3-D links between annotation centers, the
    skeleton the SWC export writes), from the reference annotation to the
    synapse's place on it.  The measure of MATLAB's
    ``getSynapseSomaPathLength`` (Sara Patterson, 2020).  Section-to-section
    jitter in X and Y adds length: see :func:`smoothed_graph`.
``path_smoothed``
    The same path with each link measured between positions averaged along
    their unbranched run (:func:`smoothed_graph`), which takes most of that
    jitter out.  New; no MATLAB counterpart.
``radial``
    A straight line in the section (XY) plane, from the reference annotation's
    center to the synapse annotation: what Patterson et al. 2022 plotted as
    "radial distance" (2-D, they write, because their cells were
    monostratified).  From a branch point at the bottom of a vertical axon it
    is the lateral distance from that axon.
``straight``
    A straight line in 3-D: MATLAB's ``getSynapseSomaDistance``.

A synapse is one annotation per synapse structure, the ``Unique`` one (the
section nearest the structure's median, as everywhere else in the library).
It is put on the skeleton in one of two ways:

``annotation``
    At the nearest cell annotation center: MATLAB's ``getNearestAnnotation``,
    the library default (ground rule 1), so the soma path of a tree is
    ``synapse_soma_path_length``'s to the micron.
``segment``
    On the nearest link: the link whose profile the synapse lies in (or
    nearest outside of all), the point on it closest to the synapse, the path
    then running along that link.  The web app's choice; it differs from
    ``annotation`` by at most half a link.

The soma is the largest cell annotation (MATLAB's ``getSomaID``, and the
paper's "center of the largest annotation").  The *first branch point* is
found by walking from the soma into the subtree that holds the most synapses
(the axon of a bipolar cell; the busiest dendrite of a ganglion cell) until an
annotation outside the soma has two or more children that each lead to at
least ``min_branch_um`` of cable: shorter spurs are passed over.

Nothing here is a port: MATLAB had the soma measures only
(``synapse_soma_distance`` and ``synapse_soma_path_length`` in
:mod:`sbfsem.analysis.synapse` stay as they were).
"""

from __future__ import annotations

import io
import math
import re
from dataclasses import dataclass, field

import networkx as nx
import numpy as np
import pandas as pd

from ..core.types import StructureTypes

__all__ = [
    "METRICS",
    "GROUPINGS",
    "PLACEMENTS",
    "Reference",
    "synapse_distances",
    "first_branch_point",
    "resolve_references",
    "smoothed_graph",
    "partner_class",
    "synapse_name",
    "distance_summary",
    "distance_plot",
    "topdown_plot",
    "figure_bytes",
    "distances_to_csv",
    "distances_to_xlsx",
    "positions_note",
    "TABLE_COLUMNS",
]

#: Measure -> (the table's column, a label for an axis).
METRICS: dict[str, tuple[str, str]] = {
    "path": ("PathDistance_um", "Distance along the skeleton (µm)"),
    "path_smoothed": ("SmoothedPathDistance_um", "Distance along the smoothed skeleton (µm)"),
    "radial": ("RadialDistance_um", "Radial distance in the section plane (µm)"),
    "straight": ("StraightDistance_um", "Straight-line distance in 3-D (µm)"),
}

#: Grouping -> what a group is.  ``type`` counts each synapse once; the others
#: count each synapse once per partner it is linked to (a ribbon dyad onto a
#: ganglion cell and an amacrine cell is in both of their groups).
GROUPINGS: dict[str, str] = {
    "type": "Synapse type",
    "partner_class": "Partner class (GC, AC, BC, from the label's words)",
    "partner": "Partner label",
    "type_partner_class": "Synapse type and partner class",
    "type_partner": "Synapse type and partner label",
}

PLACEMENTS = ("annotation", "segment")

#: The table's columns, in order: one row per synapse, partner and reference.
TABLE_COLUMNS = [
    "Volume", "CellID", "CellLabel", "Reference", "ReferenceLocationID",
    "SynapseID", "LocationID", "SynapseType", "SynapseName", "Direction", "TagStatus",
    "PartnerID", "PartnerLabel", "PartnerClass", "PartnersOfSynapse",
    "PathDistance_um", "SmoothedPathDistance_um", "RadialDistance_um", "StraightDistance_um",
    "Downstream",
    "SkeletonLocationID", "OffsetFromSkeleton_um",
    "Section", "SynapseX_um", "SynapseY_um", "SynapseZ_um", "Positions",
]

#: A synapse type's name in plain words, said from the measured cell's side.
_SYNAPSE_NAMES = {
    StructureTypes.RibbonPre: "Ribbon output",
    StructureTypes.RibbonPost: "Ribbon input",
    StructureTypes.ConvPre: "Conventional output",
    StructureTypes.ConvPost: "Conventional input",
    StructureTypes.BipConvPre: "Bipolar conventional output",
    StructureTypes.BipConvPost: "Bipolar conventional input",
    StructureTypes.GABAPre: "GABA output",
    StructureTypes.GABAPost: "GABA input",
    StructureTypes.GapJunction: "Gap junction",
    StructureTypes.UntaggedPost: "Untagged input",
}

#: The order synapse types are listed in: outputs, inputs, then the rest.
_TYPE_ORDER = [
    StructureTypes.RibbonPre, StructureTypes.ConvPre, StructureTypes.BipConvPre,
    StructureTypes.GABAPre, StructureTypes.RibbonPost, StructureTypes.ConvPost,
    StructureTypes.BipConvPost, StructureTypes.GABAPost, StructureTypes.UntaggedPost,
    StructureTypes.GapJunction,
]

#: Colors of the partner classes (the viewer's synapse palette has none).
_CLASS_COLORS = {
    "GC": (0.85, 0.37, 0.01), "AC": (0.12, 0.47, 0.71), "BC": (0.17, 0.63, 0.17),
    "HC": (0.58, 0.40, 0.74), "PR": (0.55, 0.34, 0.29), "": (0.5, 0.5, 0.5),
}

NO_PARTNER = "(not linked)"
NO_LABEL = "(no label)"
UNCLASSIFIED = "(unclassified)"


def synapse_name(kind) -> str:
    """``RibbonPre`` -> ``Ribbon output``; a type without a plain name keeps its own."""
    try:
        member = StructureTypes.from_str(kind)
    except ValueError:
        return str(kind)
    return _SYNAPSE_NAMES.get(member, member.value)


def _type_rank(kind) -> int:
    try:
        return _TYPE_ORDER.index(StructureTypes.from_str(kind))
    except ValueError:
        return len(_TYPE_ORDER)


# -- partner classes ------------------------------------------------------
_WORD = re.compile(r"[A-Za-z0-9]+")


def partner_class(label: str | None) -> str:
    """``GC``, ``AC``, ``BC``, ``HC``, ``PR`` or ``""``, read from a label's words.

    A convenience for grouping, never a type of record: Viking's labels are
    free text.  A word ending in ``GC`` (GC, RGC, wfGC, btRGC), or *parasol*,
    *smooth*, *ganglion*, makes GC; a word ending in ``AC`` (AC, SAC, wfAC),
    *amacrine*, AII or A17 makes AC; a word ending in ``BC``, DB1 to DB6, or
    *bipolar* makes BC; H1, H2 or *horizontal* makes HC; *cone* or *rod* makes
    PR.  A label naming none, or more than one, is unclassified (``""``).
    Question marks are ignored: "GC??" is GC.  *midget* alone names no class
    (midget bipolar or midget ganglion cell).
    """
    found: set[str] = set()
    for word in _WORD.findall(label or ""):
        lower = word.lower()
        if word.endswith("GC") or lower in ("parasol", "smooth", "ganglion"):
            found.add("GC")
        elif word.endswith("AC") or lower in ("amacrine", "aii", "a17"):
            found.add("AC")
        elif word.endswith("BC") or re.fullmatch(r"DB[1-6][ab]?", word) or lower == "bipolar":
            found.add("BC")
        elif word in ("H1", "H2") or lower == "horizontal":
            found.add("HC")
        elif lower in ("cone", "cones", "rod", "rods"):
            found.add("PR")
    return next(iter(found)) if len(found) == 1 else ""


# -- the skeleton ---------------------------------------------------------
@dataclass
class _Skeleton:
    graph: nx.Graph
    soma_id: int
    xyz: dict[int, np.ndarray]
    radius: dict[int, float]
    section: dict[int, int]
    #: Path length from the soma along the skeleton, for every annotation reachable.
    from_soma: dict[int, float]
    #: The soma's shortest-path tree, directed away from it.
    tree: nx.DiGraph
    soma_fraction: float
    r_max: float


def _skeleton(neuron, soma_fraction: float = 0.8) -> _Skeleton:
    nodes = neuron.get_cell_nodes()
    if nodes.empty:
        raise ValueError(f"c{neuron.id} has no cell-body annotations")
    graph = neuron.graph(weighted=True)
    soma_id = int(neuron.get_soma_id())
    ids = nodes["ID"].astype(np.int64).to_numpy()
    xyz_all = nodes[["Xum", "Yum", "Zum"]].to_numpy(dtype=float)
    xyz = {int(i): xyz_all[k] for k, i in enumerate(ids)}
    radius = dict(zip((int(i) for i in ids), nodes["Rum"].astype(float), strict=True))
    section = dict(zip((int(i) for i in ids), nodes["Z"].astype(int), strict=True))
    if not graph.has_node(soma_id):
        graph.add_node(soma_id)
    preds, from_soma = nx.dijkstra_predecessor_and_distance(graph, soma_id, weight="weight")
    tree = nx.DiGraph()
    tree.add_node(soma_id)
    for child, parents in preds.items():
        if parents:
            tree.add_edge(int(parents[0]), int(child))
    return _Skeleton(graph, soma_id, xyz, radius, section,
                     {int(k): float(v) for k, v in from_soma.items()}, tree,
                     float(soma_fraction), float(nodes["Rum"].max()))


@dataclass
class _Place:
    """Where a synapse sits on the skeleton: on the link ``a``-``b``, at
    ``t`` of the way from ``a`` (``a == b`` for an annotation)."""

    a: int
    b: int
    t: float
    length: float
    #: The synapse annotation's distance from the skeleton's centerline.
    offset: float

    @property
    def nearest(self) -> int:
        return self.a if self.t <= 0.5 else self.b


def _place_synapses(skeleton: _Skeleton, points: np.ndarray, placement: str) -> list[_Place]:
    if placement not in PLACEMENTS:
        raise ValueError(f"placement must be one of {PLACEMENTS}, not {placement!r}")
    ids = np.fromiter(skeleton.xyz, dtype=np.int64)
    centers = np.stack([skeleton.xyz[int(i)] for i in ids])
    edges = [(int(a), int(b)) for a, b in skeleton.graph.edges()
             if int(a) in skeleton.xyz and int(b) in skeleton.xyz and a != b]
    if placement == "annotation" or not edges:
        out = []
        for point in points:
            d = np.linalg.norm(centers - point, axis=1)
            k = int(np.argmin(d))
            out.append(_Place(int(ids[k]), int(ids[k]), 0.0, 0.0, float(d[k])))
        return out
    a = np.array([e[0] for e in edges], dtype=np.int64)
    b = np.array([e[1] for e in edges], dtype=np.int64)
    pa = np.stack([skeleton.xyz[int(i)] for i in a])
    pb = np.stack([skeleton.xyz[int(i)] for i in b])
    ra = np.array([skeleton.radius[int(i)] for i in a])
    rb = np.array([skeleton.radius[int(i)] for i in b])
    seg = pb - pa
    length2 = np.einsum("ij,ij->i", seg, seg)
    length = np.sqrt(length2)
    out = []
    for point in points:
        with np.errstate(invalid="ignore", divide="ignore"):
            t = np.where(length2 > 0, np.einsum("ij,ij->i", point - pa, seg) / length2, 0.0)
        t = np.clip(t, 0.0, 1.0)
        foot = pa + t[:, None] * seg
        d = np.linalg.norm(point - foot, axis=1)
        r = np.maximum(ra + t * (rb - ra), 1e-9)
        # The link whose profile holds the synapse, or the nearest outside all
        # of them; among links that hold it, the one it is deepest in (a thin
        # process passing a thick one is not where the thick one's synapse is).
        outside = np.maximum(d - r, 0.0)
        k = int(np.lexsort((d / r, outside))[0])
        out.append(_Place(int(a[k]), int(b[k]), float(t[k]), float(length[k]), float(d[k])))
    return out


def _path_to(place: _Place, from_ref: dict[int, float], graph: nx.Graph | None = None) -> float:
    """Path length from the reference to the synapse's place; ``graph`` gives
    the link's length (the smoothed skeleton's) instead of the place's own."""
    length = place.length
    if graph is not None and place.a != place.b and graph.has_edge(place.a, place.b):
        length = float(graph[place.a][place.b]["weight"])
    ends = []
    if place.a in from_ref:
        ends.append(from_ref[place.a] + place.t * length)
    if place.b in from_ref:
        ends.append(from_ref[place.b] + (1.0 - place.t) * length)
    return float(min(ends)) if ends else float("nan")


def _runs(graph: nx.Graph) -> list[list[int]]:
    """The unbranched runs of a graph: paths between annotations not linked to
    exactly two others (branch points, tips), each run's ends included.  A
    closed ring with no such annotation is not a run (it is left as it is)."""
    ends = {v for v in graph if graph.degree(v) != 2}
    seen: set[tuple[int, int]] = set()
    out = []
    for end in ends:
        for first in graph[end]:
            if (end, first) in seen:
                continue
            run = [end, first]
            seen.update(((end, first), (first, end)))
            while run[-1] not in ends:
                step = next((x for x in graph[run[-1]] if x != run[-2]), None)
                if step is None or (run[-1], step) in seen:
                    break
                seen.update(((run[-1], step), (step, run[-1])))
                run.append(step)
            out.append(run)
    return out


#: Annotations on either side whose X and Y a smoothed run averages.
SMOOTH_HALF_WINDOW = 5


def smoothed_graph(skeleton: _Skeleton, half_window: int = SMOOTH_HALF_WINDOW) -> nx.Graph:
    """The skeleton with each link's length taken from a smoothed run.

    Along every unbranched run, an annotation's X and Y become the mean of
    its own and up to ``half_window`` annotations on each side (fewer near the
    run's ends, the same number on both sides); branch points, tips and every
    Z stay as they are.  The run's smoothed length over its traced length
    then scales each of its links, so a point keeps its place along the run
    (averaging alone slides unevenly spaced annotations along a straight
    line) and a straight run keeps its length exactly.

    Section-to-section jitter in X and Y adds length a process does not have:
    on Inferior c21768 the axon from the soma to its first branch point is
    98.3 µm with no section correction and 58.3 µm with Viking's; smoothed,
    47.8 and 47.5 µm, against 42.2 µm in a straight line (2026-12-10).  Only
    lengths change; nothing is drawn or stored at the smoothed positions.
    """
    graph = skeleton.graph.copy()
    if half_window <= 0:
        return graph
    for run in _runs(skeleton.graph):
        if len(run) < 3 or not all(v in skeleton.xyz for v in run):
            continue
        points = np.stack([skeleton.xyz[v] for v in run])
        moved = points.copy()
        for k in range(1, len(run) - 1):
            w = min(half_window, k, len(run) - 1 - k)
            moved[k, :2] = points[k - w:k + w + 1, :2].mean(axis=0)
        traced = float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())
        smooth = float(np.linalg.norm(np.diff(moved, axis=0), axis=1).sum())
        if not traced > 0:
            continue
        ratio = smooth / traced
        for a, b in zip(run[:-1], run[1:], strict=True):
            graph[a][b]["weight"] = float(skeleton.graph[a][b].get("weight", 0.0)) * ratio
    return graph


def _downstream(place: _Place, skeleton: _Skeleton, ref_id: int, below: set[int]) -> bool:
    """Past the reference, away from the soma: on a link whose far end (from
    the soma) is below the reference, or at an annotation that is or is below it."""
    if ref_id == skeleton.soma_id:
        return place.a in skeleton.from_soma
    if place.a == place.b:
        return place.a == ref_id or place.a in below
    da = skeleton.from_soma.get(place.a)
    db = skeleton.from_soma.get(place.b)
    if da is None or db is None:
        return False
    far = place.b if db >= da else place.a
    return far in below


# -- references -----------------------------------------------------------
@dataclass
class Reference:
    """A point distances are measured from."""

    #: ``soma``, ``first_branch`` or ``location``.
    kind: str
    #: What the figures and the table call it.
    name: str
    location_id: int
    xyz_um: tuple[float, float, float]
    section: int
    #: Along the skeleton from the soma, microns (NaN: not linked to the soma).
    path_from_soma_um: float
    #: How it was chosen, in a sentence.
    note: str = ""
    #: For a branch point, the cable (µm) and synapse count down each child.
    children: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "kind": self.kind, "name": self.name, "location_id": self.location_id,
            "xyz_um": [float(v) for v in self.xyz_um], "section": self.section,
            "path_from_soma_um": self.path_from_soma_um, "note": self.note,
            "children": self.children,
        }


def _subtree_totals(skeleton: _Skeleton, attached: dict[int, int]) -> tuple[dict, dict]:
    cable: dict[int, float] = {}
    count: dict[int, int] = {}
    graph = skeleton.graph
    for v in nx.dfs_postorder_nodes(skeleton.tree, skeleton.soma_id):
        total, n = 0.0, attached.get(v, 0)
        for c in skeleton.tree.successors(v):
            total += cable[c] + float(graph[v][c].get("weight", 0.0))
            n += count[c]
        cable[v], count[v] = total, n
    return cable, count


def _reference_at(skeleton: _Skeleton, location_id: int, kind: str, name: str,
                  note: str = "", children: list[dict] | None = None) -> Reference:
    point = skeleton.xyz[location_id]
    return Reference(kind, name, int(location_id),
                     (float(point[0]), float(point[1]), float(point[2])),
                     int(skeleton.section[location_id]),
                     float(skeleton.from_soma.get(location_id, float("nan"))),
                     note, children or [])


def _synapse_points(neuron) -> pd.DataFrame:
    """One annotation per synapse structure: ``SynapseID``, ``LocationID``, ``Z``, X/Y/Z µm."""
    markers = neuron.get_synapse_nodes()
    if markers.empty:
        return pd.DataFrame(columns=["SynapseID", "LocationID", "Z", "Xum", "Yum", "Zum"])
    out = markers[["ParentID", "ID", "Z", "Xum", "Yum", "Zum"]].rename(
        columns={"ParentID": "SynapseID", "ID": "LocationID"})
    return out.drop_duplicates("SynapseID").reset_index(drop=True)


def first_branch_point(neuron, *, min_branch_um: float = 5.0, soma_fraction: float = 0.8,
                       placement: str = "annotation", _skeleton_cache: _Skeleton | None = None
                       ) -> Reference:
    """The first branch point of the arbor that holds the most synapses.

    From the soma, the walk goes into the child subtree with the most
    synapses (then the most cable) and stops at the first annotation whose
    radius is under ``soma_fraction`` of the largest (out of the soma) that
    has two or more children each leading to at least ``min_branch_um`` of
    cable.  Raises ``ValueError`` when the arbor never branches.
    """
    skeleton = _skeleton_cache or _skeleton(neuron, soma_fraction)
    points = _synapse_points(neuron)
    attached: dict[int, int] = {}
    if not points.empty:
        places = _place_synapses(skeleton, points[["Xum", "Yum", "Zum"]].to_numpy(float), placement)
        for place in places:
            attached[place.nearest] = attached.get(place.nearest, 0) + 1
    cable, count = _subtree_totals(skeleton, attached)
    graph, tree = skeleton.graph, skeleton.tree
    soma_cut = skeleton.r_max * skeleton.soma_fraction
    passed = 0
    v = skeleton.soma_id
    while True:
        kids = list(tree.successors(v))
        reach = {c: cable[c] + float(graph[v][c].get("weight", 0.0)) for c in kids}
        big = [c for c in kids if reach[c] >= min_branch_um]
        if skeleton.radius[v] < soma_cut and len(big) >= 2:
            break
        if not kids:
            raise ValueError(
                f"c{neuron.id}: no branch point with two branches of {min_branch_um:g} µm or more "
                "along the arbor that holds the most synapses")
        nxt = max(kids, key=lambda c: (count[c], reach[c]))
        if skeleton.radius[v] < soma_cut:
            passed += sum(1 for c in kids if c != nxt)
        v = nxt
    total = count[skeleton.soma_id]
    children = [{"location_id": int(c), "cable_um": round(reach[c], 3), "synapses": int(count[c])}
                for c in sorted(kids, key=lambda c: -reach[c])]
    note = (f"First branch point of the arbor holding {count[v]} of {total} synapses: "
            f"{skeleton.from_soma.get(v, float('nan')):.1f} µm along the skeleton from the soma, "
            f"section {skeleton.section[v]}; branches under {min_branch_um:g} µm passed over"
            + (f" ({passed})" if passed else "") + ".")
    return _reference_at(skeleton, v, "first_branch", "First branch point", note, children)


def resolve_references(neuron, references=("soma",), *, min_branch_um: float = 5.0,
                       soma_fraction: float = 0.8, placement: str = "annotation",
                       _skeleton_cache: _Skeleton | None = None) -> list[Reference]:
    """``soma``, ``first_branch`` and Location IDs (ints or digit strings) as :class:`Reference`.

    A Location ID must be one of this cell's own annotations (not a synapse's).
    """
    skeleton = _skeleton_cache or _skeleton(neuron, soma_fraction)
    out: list[Reference] = []
    seen: set[int] = set()
    for item in references:
        key = str(item).strip()
        if not key:
            continue
        if key.lower() == "soma":
            ref = _reference_at(skeleton, skeleton.soma_id, "soma", "Soma",
                                "The center of the largest cell annotation (MATLAB getSomaID).")
        elif key.lower() in ("first_branch", "first-branch", "branch"):
            ref = first_branch_point(neuron, min_branch_um=min_branch_um,
                                     soma_fraction=soma_fraction, placement=placement,
                                     _skeleton_cache=skeleton)
        elif key.isdigit():
            location = int(key)
            if location not in skeleton.xyz:
                raise ValueError(
                    f"Location {location} is not an annotation of c{neuron.id} itself "
                    f"({neuron.source}); pick one on the cell, not on a synapse")
            ref = _reference_at(skeleton, location, "location", f"Location {location}",
                                "Picked by a person.")
        else:
            raise ValueError(f"A reference is 'soma', 'first_branch' or a Location ID, not {key!r}")
        if ref.location_id in seen:
            continue
        seen.add(ref.location_id)
        out.append(ref)
    if not out:
        raise ValueError("No reference point given")
    return out


# -- the table ------------------------------------------------------------
def positions_note(neuron) -> str:
    """Which positions the distances were measured between, in words."""
    parts = []
    reg = getattr(neuron, "registration_status", None) or {}
    corr = getattr(neuron, "correction_status", None) or {}
    if reg.get("applied"):
        group = reg.get("stos_group")
        parts.append("Viking's current section registration" + (f" ({group})" if group else ""))
    else:
        parts.append("Viking's stored volume positions")
    if corr.get("applied"):
        mode = corr.get("mode") or "neighbor"
        version = corr.get("service_version")
        parts.append(f"Viking's section correction ({mode}"
                     + (f", service {version}" if version else "") + ")")
    tag = str(getattr(neuron, "copy_tag", "") or "")
    if ".m" in tag:
        parts.append("a person's manual moves")
    return " + ".join(parts)


def _empty_table() -> pd.DataFrame:
    return pd.DataFrame(columns=TABLE_COLUMNS)


def synapse_distances(
    neuron,
    links: pd.DataFrame | None = None,
    *,
    references=("soma",),
    placement: str = "annotation",
    min_branch_um: float = 5.0,
    soma_fraction: float = 0.8,
    smooth_half_window: int = SMOOTH_HALF_WINDOW,
) -> pd.DataFrame:
    """Every synapse's distance from each reference, one row per synapse, partner and reference.

    ``links`` is :func:`sbfsem.network.links.all_linked_neurons`'s table (the
    neuron's own ``links`` when not given; with neither, the partner columns
    are blank).  A synapse linked to two partners has a row for each; one
    linked to none has one row with no partner.  ``attrs["references"]`` holds
    the :class:`Reference` list and ``attrs["positions"]`` :func:`positions_note`.
    """
    skeleton = _skeleton(neuron, soma_fraction)
    refs = resolve_references(neuron, references, min_branch_um=min_branch_um,
                              soma_fraction=soma_fraction, placement=placement,
                              _skeleton_cache=skeleton)
    note = positions_note(neuron)
    points = _synapse_points(neuron)
    if points.empty:
        table = _empty_table()
        table.attrs.update(references=refs, positions=note)
        return table
    xyz = points[["Xum", "Yum", "Zum"]].to_numpy(dtype=float)
    places = _place_synapses(skeleton, xyz, placement)

    synapses = getattr(neuron, "synapses", None)
    by_id = (synapses.drop_duplicates("ID").set_index("ID")
             if synapses is not None and not synapses.empty else pd.DataFrame())
    if links is None:
        links = getattr(neuron, "links", None)
    partners: dict[int, list[tuple]] = {}
    if links is not None and not links.empty:
        for row in links.itertuples(index=False):
            if pd.isna(row.NeuronID):
                continue
            label = str(row.NeuronLabel or "").strip() if not pd.isna(row.NeuronLabel) else ""
            entry = (int(row.NeuronID), label, str(row.Direction or ""))
            bucket = partners.setdefault(int(row.SynapseID), [])
            if entry[0] not in {p[0] for p in bucket}:
                bucket.append(entry)

    smooth = smoothed_graph(skeleton, smooth_half_window)
    rows = []
    for ref_rank, ref in enumerate(refs):
        from_ref = nx.single_source_dijkstra_path_length(skeleton.graph, ref.location_id,
                                                         weight="weight")
        from_ref_smooth = nx.single_source_dijkstra_path_length(smooth, ref.location_id,
                                                                weight="weight")
        below = (set(nx.descendants(skeleton.tree, ref.location_id))
                 if skeleton.tree.has_node(ref.location_id) else set())
        ref_xyz = np.asarray(ref.xyz_um, dtype=float)
        for k, syn in enumerate(points.itertuples(index=False)):
            sid = int(syn.SynapseID)
            place = places[k]
            info = by_id.loc[sid] if sid in by_id.index else None
            kind = str(info["LocalName"]) if info is not None and "LocalName" in info else ""
            try:
                member = StructureTypes.from_str(kind)
                default_dir = "pre" if member.is_pre else ("post" if member.is_post else "")
            except ValueError:
                default_dir = ""
            tag_status = str(info["TagStatus"]) if info is not None and "TagStatus" in info else ""
            delta = xyz[k] - ref_xyz
            common = {
                "Volume": neuron.source, "CellID": int(neuron.id),
                "CellLabel": str(getattr(neuron, "label", "") or "").strip(),
                "Reference": ref.name, "ReferenceLocationID": ref.location_id,
                "SynapseID": sid, "LocationID": int(syn.LocationID),
                "SynapseType": kind, "SynapseName": synapse_name(kind) if kind else "",
                "TagStatus": tag_status,
                "PathDistance_um": _path_to(place, from_ref),
                "SmoothedPathDistance_um": _path_to(place, from_ref_smooth, smooth),
                "RadialDistance_um": float(math.hypot(delta[0], delta[1])),
                "StraightDistance_um": float(np.linalg.norm(delta)),
                "Downstream": _downstream(place, skeleton, ref.location_id, below),
                "SkeletonLocationID": place.nearest,
                "OffsetFromSkeleton_um": place.offset,
                "Section": int(syn.Z),
                "SynapseX_um": float(xyz[k][0]), "SynapseY_um": float(xyz[k][1]),
                "SynapseZ_um": float(xyz[k][2]),
                "Positions": note,
                "_ref": ref_rank,
            }
            linked = partners.get(sid, [])
            if not linked:
                rows.append({**common, "Direction": default_dir, "PartnerID": pd.NA,
                             "PartnerLabel": "", "PartnerClass": "", "PartnersOfSynapse": 0})
            for pid, label, direction in linked:
                rows.append({**common, "Direction": direction or default_dir, "PartnerID": pid,
                             "PartnerLabel": label, "PartnerClass": partner_class(label),
                             "PartnersOfSynapse": len(linked)})
    table = pd.DataFrame(rows, columns=[*TABLE_COLUMNS, "_ref"])
    table["PartnerID"] = table["PartnerID"].astype("Int64")
    # The references in the order asked; in each, outputs, then inputs, by synapse.
    table = (table.assign(_order=table["SynapseType"].map(_type_rank))
             .sort_values(["_ref", "_order", "SynapseID", "PartnerID"],
                          kind="stable", na_position="last")
             .drop(columns=["_ref", "_order"]).reset_index(drop=True))
    table.attrs.update(references=refs, positions=note)
    return table


# -- groups and their numbers ---------------------------------------------
def _group_frame(table: pd.DataFrame, group_by: str) -> pd.DataFrame:
    """The rows a grouping counts, with a ``Group`` column and a ``_rank`` to order them by."""
    if group_by not in GROUPINGS:
        raise ValueError(f"group_by must be one of {sorted(GROUPINGS)}, not {group_by!r}")
    frame = table.copy()
    if frame.empty:
        frame["Group"] = pd.Series(dtype=str)
        frame["_rank"] = pd.Series(dtype=object)
        return frame
    linked = frame["PartnerID"].notna()
    label = frame["PartnerLabel"].fillna("").astype(str).where(lambda s: s != "", NO_LABEL)
    label = label.where(linked, NO_PARTNER)
    klass = frame["PartnerClass"].fillna("").astype(str).where(lambda s: s != "", UNCLASSIFIED)
    klass = klass.where(linked, NO_PARTNER)
    kind = frame["SynapseName"].fillna("").astype(str)
    type_rank = frame["SynapseType"].map(_type_rank)
    if group_by == "type":
        frame = frame.drop_duplicates(["ReferenceLocationID", "SynapseID"])
        frame["Group"] = kind.loc[frame.index]
        frame["_rank"] = list(zip(type_rank.loc[frame.index], frame["Group"], strict=True))
        return frame
    def tail(names: pd.Series) -> pd.Series:
        # The groups with no partner, label or class go last.
        return names.isin((NO_PARTNER, NO_LABEL, UNCLASSIFIED)).astype(int)

    if group_by == "partner":
        frame["Group"] = label
        frame["_rank"] = list(zip(tail(label), label.str.lower(), strict=True))
    elif group_by == "partner_class":
        frame["Group"] = klass
        frame["_rank"] = list(zip(tail(klass), klass, strict=True))
    elif group_by == "type_partner_class":
        frame["Group"] = kind + " → " + klass
        frame["_rank"] = list(zip(type_rank, tail(klass), klass, strict=True))
    else:
        frame["Group"] = kind + " → " + label
        frame["_rank"] = list(zip(type_rank, tail(label), label.str.lower(), strict=True))
    return frame


def _for_reference(table: pd.DataFrame, reference: int | None, downstream_only: bool) -> pd.DataFrame:
    if table.empty:
        return table
    ref = int(table["ReferenceLocationID"].iloc[0]) if reference is None else int(reference)
    rows = table[table["ReferenceLocationID"] == ref]
    if downstream_only:
        rows = rows[rows["Downstream"].astype(bool)]
    return rows


def distance_summary(table: pd.DataFrame, *, metric: str = "path", group_by: str = "type",
                     reference: int | None = None, downstream_only: bool = True) -> pd.DataFrame:
    """Per group: n, median, quartiles, min, max, mean and SD of one measure.

    One reference at a time (the first in the table unless named by Location
    ID); with ``downstream_only`` only the synapses past it, away from the soma.
    """
    column = METRICS[metric][0]
    cols = ["Group", "n", "median", "q25", "q75", "min", "max", "mean", "sd"]
    rows = _for_reference(table, reference, downstream_only)
    frame = _group_frame(rows, group_by)
    if frame.empty:
        return pd.DataFrame(columns=cols)
    out = []
    ranks = dict(zip(frame["Group"], frame["_rank"], strict=True))
    for group in sorted(ranks, key=lambda g: ranks[g]):
        values = frame.loc[frame["Group"] == group, column].dropna().to_numpy(dtype=float)
        if values.size == 0:
            out.append({"Group": group, "n": 0, **{c: float("nan") for c in cols[2:]}})
            continue
        q25, median, q75 = np.percentile(values, [25, 50, 75])
        out.append({"Group": group, "n": int(values.size), "median": float(median),
                    "q25": float(q25), "q75": float(q75), "min": float(values.min()),
                    "max": float(values.max()), "mean": float(values.mean()),
                    "sd": float(values.std(ddof=1)) if values.size > 1 else float("nan")})
    return pd.DataFrame(out, columns=cols)


# -- figures --------------------------------------------------------------
def _group_color(table_rows: pd.DataFrame, group_by: str, group: str):
    if group_by == "type":
        kind = table_rows["SynapseType"].iloc[0]
        try:
            return StructureTypes.from_str(kind).color
        except ValueError:
            return (0.3, 0.3, 0.3)
    if group_by in ("partner_class", "type_partner_class"):
        klass = table_rows["PartnerClass"].iloc[0] if table_rows["PartnerID"].notna().iloc[0] else ""
        return _CLASS_COLORS.get(str(klass or ""), _CLASS_COLORS[""])
    return (0.25, 0.25, 0.25)


def _reference_name(table: pd.DataFrame, reference: int | None) -> tuple[int, str]:
    if table.empty:
        return -1, ""
    rows = table if reference is None else table[table["ReferenceLocationID"] == int(reference)]
    if rows.empty:
        raise ValueError(f"No rows measured from Location {reference}")
    return int(rows["ReferenceLocationID"].iloc[0]), str(rows["Reference"].iloc[0])


def _cell_title(table: pd.DataFrame) -> str:
    if table.empty:
        return ""
    first = table.iloc[0]
    label = str(first["CellLabel"] or "")
    return f"{first['Volume']} c{int(first['CellID'])}" + (f" · {label}" if label else "")


def distance_plot(table: pd.DataFrame, *, metric: str = "path", group_by: str = "type",
                  reference: int | None = None, downstream_only: bool = True,
                  title: str | None = None):
    """A box per group (min, quartiles, median, max, as Patterson et al. 2022
    Fig. 2C) with every synapse over it as an open circle.  A matplotlib Figure."""
    import matplotlib

    matplotlib.use("Agg", force=False)
    from matplotlib.figure import Figure

    column, axis_label = METRICS[metric]
    ref_id, ref_name = _reference_name(table, reference)
    rows = _for_reference(table, reference, downstream_only)
    frame = _group_frame(rows, group_by)
    summary = distance_summary(table, metric=metric, group_by=group_by, reference=reference,
                               downstream_only=downstream_only)
    groups = [g for g, n in zip(summary["Group"], summary["n"], strict=True) if n > 0]
    horizontal = len(groups) > 6 or any(len(g) > 22 for g in groups)
    n_groups = max(len(groups), 1)
    if horizontal:
        # The labels' width (about 0.08 in a character at 10 pt) beside 4 in of plot.
        longest = max((len(g) for g in groups), default=10) + 8
        size = (min(4.2 + 0.08 * longest, 13.0), 1.9 + 0.34 * n_groups)
    else:
        size = (max(4.4, 1.3 + 1.1 * n_groups), 5.0)
    fig = Figure(figsize=size, dpi=100, layout="constrained")
    ax = fig.add_subplot()
    rng = np.random.default_rng(0)
    data, colors = [], []
    for group in groups:
        sub = frame[frame["Group"] == group]
        data.append(sub[column].dropna().to_numpy(dtype=float))
        colors.append(_group_color(sub, group_by, group))
    positions = np.arange(1, len(groups) + 1)
    if groups:
        ax.boxplot(data, positions=positions, widths=0.55, whis=(0, 100), vert=not horizontal,
                   showfliers=False, medianprops={"color": "black", "linewidth": 1.6},
                   boxprops={"linewidth": 1.4}, whiskerprops={"linewidth": 1.4},
                   capprops={"linewidth": 1.4})
        for pos, values, color in zip(positions, data, colors, strict=True):
            jitter = rng.uniform(-0.2, 0.2, values.size)
            x, y = (values, pos + jitter) if horizontal else (pos + jitter, values)
            ax.scatter(x, y, s=22, facecolors="none", edgecolors=[color], linewidths=1.1, zorder=3)
    labels = [f"{g}  (n={len(d)})" if horizontal else f"{g}\nn={len(d)}"
              for g, d in zip(groups, data, strict=True)]
    if horizontal:
        ax.set_yticks(positions, labels)
        ax.invert_yaxis()
        ax.set_xlabel(axis_label)
        ax.set_xlim(left=0)
    else:
        ax.set_xticks(positions, labels)
        ax.set_ylabel(axis_label)
        ax.set_ylim(bottom=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if not groups:
        ax.text(0.5, 0.5, "No synapses to show", ha="center", va="center", transform=ax.transAxes)
    head = title if title is not None else _cell_title(table)
    lines = [head, _from_words(ref_name, ref_id)]
    if downstream_only and ref_name != "Soma":
        lines.append("synapses past it, away from the soma")
    fig.suptitle("\n".join(x for x in lines if x), fontsize=10)
    return fig


def _from_words(ref_name: str, ref_id: int) -> str:
    if ref_name == "Soma" or ref_id < 0:
        return "Distance from the soma"
    if ref_name == "First branch point":
        return f"Distance from the first branch point (Location {ref_id})"
    return f"Distance from {ref_name}"



def topdown_plot(neuron, table: pd.DataFrame, *, title: str | None = None):
    """The cell seen from +Z (the viewer's XY1: X right, Y up): its skeleton,
    drawn thicker where its annotations are wider, every synapse as a dot in
    its type's color, the soma and each reference marked, and a scale bar."""
    import matplotlib

    matplotlib.use("Agg", force=False)
    from matplotlib.collections import LineCollection
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D
    from matplotlib.patches import Circle

    from ..export.pdfpage import nice_length

    skeleton = _skeleton(neuron)
    segments, widths = [], []
    for a, b in skeleton.graph.edges():
        if a in skeleton.xyz and b in skeleton.xyz:
            segments.append([skeleton.xyz[a][:2], skeleton.xyz[b][:2]])
            widths.append(float(np.clip(1.2 * (skeleton.radius[a] + skeleton.radius[b]), 0.35, 6.0)))
    pts = np.stack(list(skeleton.xyz.values()))[:, :2]
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    span = np.maximum(hi - lo, 1.0)
    aspect = span[1] / span[0]
    width = 7.0
    fig = Figure(figsize=(width, float(np.clip(width * aspect, 3.0, 9.0)) + 1.5), dpi=100,
                 layout="constrained")
    ax = fig.add_subplot()
    ax.add_collection(LineCollection(segments, linewidths=widths, colors="0.15",
                                     capstyle="round", zorder=1))
    soma = skeleton.xyz[skeleton.soma_id]
    soma_r = skeleton.radius[skeleton.soma_id]
    ax.add_patch(Circle((soma[0], soma[1]), soma_r, color="black", zorder=2))
    handles = []
    if not table.empty:
        first_ref = int(table["ReferenceLocationID"].iloc[0])
        syn = table[table["ReferenceLocationID"] == first_ref].drop_duplicates("SynapseID")
        order = syn["SynapseType"].map(_type_rank)
        syn = syn.assign(_o=order).sort_values("_o")
        for kind, group in syn.groupby("SynapseType", sort=False):
            try:
                color = StructureTypes.from_str(kind).color
            except ValueError:
                color = (0.3, 0.3, 0.3)
            ax.scatter(group["SynapseX_um"], group["SynapseY_um"], s=34, color=[color],
                       edgecolors="black", linewidths=0.5, alpha=0.85, zorder=3)
            handles.append(Line2D([], [], marker="o", linestyle="", markersize=6,
                                  markerfacecolor=color, markeredgecolor="black",
                                  label=f"{synapse_name(kind)} ({len(group)})"))
        markers = ["*", "^", "D", "s", "P", "X"]
        for k, ref in enumerate(table.attrs.get("references") or []):
            if ref.kind == "soma":
                handles.append(Line2D([], [], marker="o", linestyle="", markersize=9,
                                      color="black", label=f"Soma (Location {ref.location_id})"))
                continue
            marker = markers[k % len(markers)]
            ax.scatter([ref.xyz_um[0]], [ref.xyz_um[1]], marker=marker, s=260, color="#d62728",
                       edgecolors="white", linewidths=1.2, zorder=4)
            handles.append(Line2D([], [], marker=marker, linestyle="", markersize=12,
                                  color="#d62728", label=f"{ref.name} (Location {ref.location_id})"))
    pad = 0.06 * float(span.max())
    ax.set_xlim(lo[0] - pad, hi[0] + pad)
    ax.set_ylim(lo[1] - pad, hi[1] + pad)
    ax.set_aspect("equal")
    ax.set_axis_off()
    bar = nice_length(float(span[0]) / 5.0)
    x0, y0 = lo[0], lo[1] - 0.6 * pad
    ax.plot([x0, x0 + bar], [y0, y0], color="black", linewidth=3, solid_capstyle="butt")
    ax.text(x0 + bar / 2, y0 + 0.15 * pad, f"{bar:g} µm", ha="center", va="bottom", fontsize=9)
    if handles:
        fig.legend(handles=handles, loc="outside lower center", ncols=2, frameon=False,
                   fontsize=8)
    head = title if title is not None else _cell_title(table) or f"{neuron.source} c{neuron.id}"
    fig.suptitle(f"{head}\nseen from +Z (X right, Y up), {table.attrs.get('positions', '')}"
                 if table.attrs.get("positions") else f"{head}\nseen from +Z (X right, Y up)",
                 fontsize=9)
    return fig


def figure_bytes(fig, fmt: str = "png", *, dpi: int = 200) -> bytes:
    """A figure as ``png``, ``pdf`` or ``svg`` bytes."""
    if fmt not in ("png", "pdf", "svg"):
        raise ValueError("format must be png, pdf or svg")
    buffer = io.BytesIO()
    meta = {"png": None, "pdf": {"Creator": None, "Producer": None}, "svg": {"Creator": None}}[fmt]
    fig.savefig(buffer, format=fmt, dpi=dpi, metadata=meta)
    return buffer.getvalue()


# -- files ----------------------------------------------------------------
def _for_file(table: pd.DataFrame) -> pd.DataFrame:
    out = table.copy()
    for column in ("PathDistance_um", "RadialDistance_um", "StraightDistance_um",
                   "OffsetFromSkeleton_um", "SynapseX_um", "SynapseY_um", "SynapseZ_um"):
        if column in out.columns:
            out[column] = out[column].astype(float).round(4)
    return out


def distances_to_csv(table: pd.DataFrame) -> str:
    """CSV text of the table, IDs as integers, an unlinked synapse's partner blank."""
    out = _for_file(table)
    out["PartnerID"] = out["PartnerID"].map(lambda v: "" if pd.isna(v) else str(int(v)))
    return out.to_csv(index=False, lineterminator="\n")


def distances_to_xlsx(table: pd.DataFrame, *, about: dict | None = None,
                      summaries: dict[str, pd.DataFrame] | None = None) -> bytes:
    """A workbook: ``Distances`` (every row), a sheet per summary, and ``About``
    (the references, how they were chosen, the positions, the definitions)."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        _write_sheet(writer, _for_file(table), "Distances")
        for name, frame in (summaries or {}).items():
            _write_sheet(writer, frame.round(4), name[:31])
        lines = [(k, v) for k, v in (about or {}).items()]
        for ref in table.attrs.get("references") or []:
            lines.append((f"Reference: {ref.name}",
                          f"Location {ref.location_id}, section {ref.section}. {ref.note}"))
        lines.append(("Positions", table.attrs.get("positions", "")))
        for key, (column, label) in METRICS.items():
            lines.append((column, f"{label}. {_METRIC_HELP[key]}"))
        lines.extend(_COLUMN_HELP)
        _write_sheet(writer, pd.DataFrame(lines, columns=["Item", "Value"]), "About")
    return buffer.getvalue()


def _write_sheet(writer, frame: pd.DataFrame, name: str) -> None:
    frame.to_excel(writer, index=False, sheet_name=name)
    sheet = writer.sheets[name]
    for cells in sheet.columns:
        width = max(len(str(c.value)) if c.value is not None else 0 for c in cells)
        sheet.column_dimensions[cells[0].column_letter].width = min(max(10, width + 2), 60)
    sheet.freeze_panes = "A2"


_METRIC_HELP = {
    "path": "Along the traced skeleton (straight links between linked annotation centers, in 3-D) "
            "from the reference annotation to the synapse's place on it.",
    "path_smoothed": "The same path, each unbranched run shortened by what averaging its X and Y "
                     "over 5 annotations on either side takes off its length (branch points, tips "
                     "and Z kept), which takes out most section-to-section jitter; a straight run "
                     "keeps its length.",
    "radial": "Straight line in the section (XY) plane from the reference annotation's center to the "
              "synapse annotation; Z ignored (Patterson et al. 2022's radial distance).",
    "straight": "Straight line in 3-D from the reference annotation's center to the synapse annotation.",
}

_COLUMN_HELP = [
    ("Downstream", "TRUE when the synapse lies past the reference, away from the soma along the "
                   "skeleton. Every synapse linked to the soma is downstream of the soma."),
    ("PartnersOfSynapse", "How many partner cells the synapse is linked to; a ribbon dyad has a row "
                          "for each partner."),
    ("PartnerClass", "GC, AC, BC, HC or PR read from the partner label's words, blank when the label "
                     "names none or several; a convenience for grouping, not a record."),
    ("SkeletonLocationID", "The cell annotation the synapse was placed nearest on the skeleton."),
    ("OffsetFromSkeleton_um", "The synapse annotation's distance from the skeleton's centerline at "
                              "that place."),
    ("LocationID", "The synapse annotation measured: one per synapse structure, on the section "
                   "nearest the structure's median."),
]
