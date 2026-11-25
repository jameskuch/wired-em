"""Tube depth µm: a disc link's tube at most this deep, in Voxel remesh and Closed curve (2.49.0).

The user's report of 2026-11-24 (Inferior c1178): Hybrid ballooned a fat process that
crosses the sections at a slant (its round cones rose a full radius above and below
the stacked discs), and Closed curve flattened the processes that climb at a shallow
angle (a link drawn on its own two sections only is a ribbon two sections tall).  A disc
says how wide a process is, never how deep; the cap draws both methods' tubes as wide
as their discs and at most this deep, never thinner than the discs.  0 is off.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from sbfsem.geometry.closed_curve import annotations_from_discs, build_curve_volume
from sbfsem.geometry.remesh import (
    _flat_tube_distance,
    _tube_distance,
    depth_scale,
    voxel_remesh_cell_fields,
)
from sbfsem.geometry.unify import DiscHull, FlatCapsule, unified_mesh
from sbfsem.io.legacy_json import read_legacy_json
from sbfsem.service.facade import SbfsemService


def test_the_squash_is_the_cap_over_the_wider_radius():
    assert depth_scale(0.5, 0.3, 0.0) == 1.0, "0 is off"
    assert depth_scale(0.5, 0.3, 0.5) == 1.0, "a cone no wider than the cap stays round"
    assert depth_scale(1.5, 1.0, 0.6) == pytest.approx(0.4)


def test_a_squashed_cone_is_as_wide_and_at_most_the_cap_deep():
    a, b = np.array([0.0, 0.0, 0.0]), np.array([4.0, 0.0, 0.0])
    scale = depth_scale(1.0, 1.0, 0.4)
    probe = np.array([[2.0, 0.0, 0.39], [2.0, 0.0, 0.41], [2.0, 0.99, 0.0], [2.0, 1.01, 0.0],
                      [2.0, 0.0, -0.39], [2.0, 0.0, -0.41]])
    d = _flat_tube_distance(probe, a, b, 1.0, 1.0, scale)
    assert list(d < 0) == [True, False, True, False, True, False]
    # Unsquashed, it is the round cone itself.
    pts = np.random.default_rng(0).uniform(-2, 6, (500, 3))
    assert np.array_equal(_flat_tube_distance(pts, a, b, 1.0, 0.7, 1.0), _tube_distance(pts, a, b, 1.0, 0.7))
    # Still 1-Lipschitz: the whole-cell grid skips blocks on that bound.
    other = pts + np.random.default_rng(1).normal(0, 0.3, pts.shape)
    step = np.linalg.norm(pts - other, axis=1)
    change = np.abs(_flat_tube_distance(pts, a, b, 1.0, 0.7, scale)
                    - _flat_tube_distance(other, a, b, 1.0, 0.7, scale))
    assert (change <= step + 1e-9).all()


def test_the_squashed_cone_holds_every_disc_between_its_two():
    """Never thinner than the annotations: the hull of the two discs is inside it."""
    a, b = np.array([0.0, 0.0, 0.0]), np.array([1.2, 0.3, 0.09])
    flat = FlatCapsule(a, b, 1.5, 1.2, depth_scale(1.5, 1.2, 0.3))
    hull = DiscHull(a.copy(), b.copy(), 1.5, 1.2)
    rng = np.random.default_rng(2)
    pts = np.column_stack([rng.uniform(-2, 3, 20000), rng.uniform(-2, 2, 20000), rng.uniform(0, 0.09, 20000)])
    inside = pts[hull.distance(pts) < 0]
    assert len(inside) > 1000
    assert (flat.distance(inside) <= 1e-9).all()
    lo, hi = flat.bounds()
    assert hi[2] - b[2] == pytest.approx(0.3)


def _level_stretch():
    """A process 1.2 um wide climbing 6 degrees: a disc every section, 0.86 um apart."""
    n = 12
    z = np.arange(n) * 0.09
    return np.column_stack([np.arange(n) * 0.86, np.zeros(n), z]), np.full(n, 0.6)


def _z_extent(mesh, x: float) -> float:
    near = mesh.vertices[np.abs(mesh.vertices[:, 0] - x) < 0.1]
    return float(np.ptp(near[:, 2]))


def test_voxel_remesh_draws_a_level_stretch_at_most_the_cap_deep():
    pts, radii = _level_stretch()
    items = [("stretch", pts, radii)]
    kw = {"voxel_um": 0.03, "max_raw_faces": 3_000_000}
    round_ = unified_mesh(items, **kw)
    capped = unified_mesh(items, **kw, tube_depth_um=0.3)
    loose = unified_mesh(items, **kw, tube_depth_um=0.6)
    x = float(pts[6, 0])
    assert _z_extent(round_, x) == pytest.approx(1.2, abs=0.08)
    assert _z_extent(capped, x) == pytest.approx(0.6, abs=0.08)
    # As wide as the discs either way.
    for mesh in (round_, capped):
        near = mesh.vertices[np.abs(mesh.vertices[:, 0] - x) < 0.1]
        assert float(np.ptp(near[:, 1])) == pytest.approx(1.2, abs=0.08)
    # A cap no narrower than every disc changes nothing.
    assert np.array_equal(loose.vertices, round_.vertices)


def test_a_fat_cluster_run_is_squashed_too():
    """c1178's left process: discs 1.2 to 1.7 um in radius running sideways are built in a
    cluster field (``travel_as_tube``), where Exact tubes never reached."""
    n = 30
    pts = np.column_stack([np.arange(n) * 0.25, np.zeros(n), np.arange(n) * 0.09])
    radii = np.full(n, 1.5)

    def depth_at_middle(depth: float) -> float:
        fields, covered = voxel_remesh_cell_fields([(pts, radii)], tube_depth_um=depth)
        assert len(fields) == 1 and covered[0].all()
        f = fields[0]
        i, j = np.rint((pts[15, :2] - f.lo[:2]) / f.voxel).astype(int)
        column = f.field[i, j, :] < f.level
        return float(column.sum() * f.voxel)

    round_, capped = depth_at_middle(0.0), depth_at_middle(0.5)
    assert round_ > 2.5
    assert capped < 0.75 * round_


def _disc_nodes(xs, zs, r):
    n = len(xs)
    return pd.DataFrame({"ID": np.arange(1, n + 1), "TypeCode": 1, "Xum": xs, "Yum": 0.0,
                         "Rum": r, "Z": zs, "Zum": np.asarray(zs) * 0.09, "ParentID": 7})


def test_closed_curve_draws_a_level_link_as_a_tube_on_the_sections_it_reaches():
    nodes = _disc_nodes([0.0, 0.6, 1.2], [100, 101, 102], 0.5)
    links = [(1, 2), (2, 3)]
    plain = annotations_from_discs(nodes, links)
    assert [(a.z_section, a.location_id) for a in annotations_from_discs(nodes, links, depth_um=0.0)] \
        == [(a.z_section, a.location_id) for a in plain]
    assert {a.z_section for a in plain} == {100, 101, 102}
    # Round (no wider than the cap): 0.5 um reaches 5 sections of 90 nm below and above.
    round_ = annotations_from_discs(nodes, links, depth_um=0.6)
    assert min(a.z_section for a in round_) == 95 and max(a.z_section for a in round_) == 107
    # Capped at 0.2 um: two sections.
    capped = annotations_from_discs(nodes, links, depth_um=0.2)
    assert min(a.z_section for a in capped) == 98 and max(a.z_section for a in capped) == 104
    # The slice of the top link 0.36 um above its upper disc: the round tube's circle there.
    top = [a.outline for a in round_ if a.z_section == 106 and not a.location_id]
    width = max(float(np.ptp(o[:, 1])) for o in top)
    assert width == pytest.approx(2 * 0.5 * np.sqrt(1 - (0.36 / 0.5) ** 2), abs=0.01)


def test_a_vertical_stack_reaches_at_most_the_cap_past_its_end_discs():
    nodes = _disc_nodes([0.0] * 6, list(range(200, 206)), 1.0)
    links = [(k, k + 1) for k in range(1, 6)]
    capped = annotations_from_discs(nodes, links, depth_um=0.2)
    assert min(a.z_section for a in capped) == 198 and max(a.z_section for a in capped) == 207
    volume = build_curve_volume(capped, volume_scale=(7.5, 7.5, 90.0), pixel_size_um=0.1)
    assert volume.sections[0] >= 198 and volume.sections[-1] <= 207


def test_the_service_draws_tube_depth_and_moves_no_annotation(i943_path):
    neuron = read_legacy_json(i943_path)
    before = neuron.nodes[["ID", "Xum", "Yum", "Zum", "Rum"]].copy()
    service = SbfsemService(offline=True)
    service.add_neuron(neuron)
    try:
        voxel2 = {"pathway": "voxel2", "voxel2_faces": 100_000}
        plain = service._build_mesh(neuron, "cylinder", 1, 1.0, 0.05, voxel2)
        capped = service._build_mesh(neuron, "cylinder", 1, 1.0, 0.05, {**voxel2, "tube_depth_um": 0.3})
        assert not np.array_equal(capped.vertices, plain.vertices)
        assert capped.volume() < plain.volume()
        # A cap wider than every disc is the round build.
        wide = service._build_mesh(neuron, "cylinder", 1, 1.0, 0.05, {**voxel2, "tube_depth_um": 50.0})
        assert np.array_equal(wide.vertices, plain.vertices)
        # Voxel remesh orig and Convolution build their tubes without it.
        for pathway in ("voxel", "convolution"):
            options = {"pathway": pathway, "voxel2_faces": 100_000}
            a = service._build_mesh(neuron, "cylinder", 1, 1.0, 0.05, options)
            b = service._build_mesh(neuron, "cylinder", 1, 1.0, 0.05, {**options, "tube_depth_um": 0.3})
            assert np.array_equal(a.vertices, b.vertices), pathway
        # Closed curve: its disc links grow deeper than the two sections they were.
        flat = service._build_mesh(neuron, "closedcurve", 1, 1.0, 0.25, {})
        deep = service._build_mesh(neuron, "closedcurve", 1, 1.0, 0.25, {"tube_depth_um": 0.6})
        assert deep.volume() > flat.volume()
        assert before.equals(neuron.nodes[["ID", "Xum", "Yum", "Zum", "Rum"]])
    finally:
        service.close()


def test_off_keeps_every_key_and_on_names_itself():
    """At 0 a surface keeps the key it had before the option existed; set, it is part of
    the key of every method that reads it."""
    options = SbfsemService._mesh_options()
    assert options["tube_depth_um"] == 0.0
    off = dict(SbfsemService._options_key(options, "hybrid"))
    assert "tube_depth_um" not in off
    for method in ("closedcurve", "cylinder", "curvemesh", "hybrid"):
        on = dict(SbfsemService._options_key({**options, "tube_depth_um": 0.6}, method))
        assert on["tube_depth_um"] == 0.6, method
