"""Screened Poisson from the annotations (2.55.0): the points and their
normals, the lids, the plan, the crumbs, and a solve where the optional
pymeshlab extra is installed."""

from __future__ import annotations

import sys
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from sbfsem.geometry import meshlab, poisson
from sbfsem.geometry.closed_curve import (
    ClosedCurveAnnotation,
    annotations_from_discs,
    build_curve_volume,
)
from sbfsem.geometry.mesh import Mesh, concatenate
from sbfsem.geometry.primitives import sphere
from sbfsem.service.facade import _poisson_plan_token

needs_meshlab = pytest.mark.skipif(not meshlab.available(),
                                   reason="the optional pymeshlab extra is not installed")

DZ = 0.09


def ring(radius: float, center=(0.0, 0.0), n: int = 64, clockwise: bool = False) -> np.ndarray:
    t = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    if clockwise:
        t = -t
    return np.column_stack([center[0] + radius * np.cos(t), center[1] + radius * np.sin(t)])


def stack(radii, center=(0.0, 0.0), first: int = 100) -> list[ClosedCurveAnnotation]:
    return [ClosedCurveAnnotation(ring(r, center), [], first + i, (first + i) * DZ,
                                  registered=True)
            for i, r in enumerate(radii)]


@pytest.mark.parametrize("clockwise", [False, True])
def test_ring_normals_face_out_whichever_way_it_winds(clockwise):
    p, n = poisson.ring_samples(ring(2.0, (5.0, -3.0), clockwise=clockwise), 0.05)
    assert len(p) == pytest.approx(2 * np.pi * 2.0 / 0.05, rel=0.02)
    radial = (p - [5.0, -3.0]) / np.linalg.norm(p - [5.0, -3.0], axis=1)[:, None]
    assert np.einsum("ij,ij->i", radial, n).min() > 0.99


def test_a_degenerate_ring_gives_no_points():
    p, n = poisson.ring_samples(np.array([[0.0, 0.0], [1.0, 1.0]]), 0.05)
    assert p.shape == (0, 2) and n.shape == (0, 2)


def test_a_cut_out_faces_into_its_hole():
    outline = ClosedCurveAnnotation(ring(2.0), [ring(0.5, clockwise=True)], 100, 100 * DZ,
                                    registered=True)
    pts = poisson.lateral_points([outline], DZ, 0.05, tilt=False)
    r = np.hypot(pts.points[:, 0], pts.points[:, 1])
    outward = np.einsum("ij,ij->i", pts.normals[:, :2], pts.points[:, :2]) / r
    assert (outward[r > 1.5] > 0.99).all()
    assert (outward[r < 1.0] < -0.99).all()


def test_overlapping_outlines_leave_no_points_inside_the_cell():
    """A disc's circle inside its link's run: only the union's boundary is
    sampled (Inferior c1178 came out in 397 pieces without it)."""
    run = ClosedCurveAnnotation(np.array([[-2.0, -0.6], [2.0, -0.6], [2.0, 0.6], [-2.0, 0.6]]),
                                [], 100, 100 * DZ, registered=True)
    disc = ClosedCurveAnnotation(ring(0.4, (0.5, 0.0)), [], 100, 100 * DZ, registered=True)
    pts = poisson.lateral_points([run, disc], DZ, 0.05, tilt=False)
    inside = (np.abs(pts.points[:, 0]) < 1.9) & (np.abs(pts.points[:, 1]) < 0.5)
    assert not inside.any()
    assert len(poisson.section_rings([run.rings(), disc.rings()])) == 1


def test_a_widening_process_leans_its_normals_down():
    """A cone growing 0.1 um a section: dr/dz = 0.1 / 0.09, so the normal of a
    middle section faces down by atan(1.11), and a cylinder's not at all."""
    cone = poisson.lateral_points(stack([1.0 + 0.1 * i for i in range(5)]), DZ, 0.05)
    middle = np.isclose(cone.points[:, 2], 102 * DZ)
    tilt = np.degrees(np.arctan2(-cone.normals[middle, 2],
                                 np.linalg.norm(cone.normals[middle, :2], axis=1)))
    assert np.median(tilt) == pytest.approx(np.degrees(np.arctan(0.1 / DZ)), abs=2.0)
    straight = poisson.lateral_points(stack([1.0] * 5), DZ, 0.05)
    assert np.abs(straight.normals[:, 2]).max() < 0.05


def test_lids_close_the_first_and_last_section_only():
    annotations = stack([1.0] * 4)
    volume = build_curve_volume(annotations, volume_scale=(7.5, 7.5, 90.0), pixel_size_um=0.05)
    caps = poisson.cap_points(volume)
    assert len(caps) and (caps.kind == 1).all()
    z = np.unique(np.round(caps.points[:, 2], 4))
    assert z == pytest.approx([99.5 * DZ, 103.5 * DZ], abs=1e-6)
    top = caps.points[:, 2] > 101 * DZ
    assert (caps.normals[top, 2] == 1).all() and (caps.normals[~top, 2] == -1).all()
    # Each lid covers the disc: pi r^2 at one point per pixel.
    assert np.count_nonzero(top) * 0.05 ** 2 == pytest.approx(np.pi, rel=0.1)


def test_the_raw_budget_follows_the_face_cap():
    assert poisson.poisson_raw_budget(0) == poisson.MAX_RAW_FACES
    assert poisson.poisson_raw_budget(100_000) == poisson.MIN_RAW_FACES
    assert poisson.poisson_raw_budget(500_000) == 1_500_000
    assert poisson.poisson_raw_budget(5_000_000) == poisson.MAX_RAW_FACES


def test_the_plan_sizes_the_detail_from_the_thinnest_processes():
    thin = stack([0.1] * 30) + stack([2.0] * 30, center=(10.0, 0.0))
    plan = poisson.plan_detail(thin, DZ)
    assert plan.reason == "auto"
    assert plan.detail_um == pytest.approx(0.05, rel=0.1)
    asked = poisson.plan_detail(thin, DZ, 0.08)
    assert (asked.detail_um, asked.reason) == (0.08, "asked")
    # A budget the automatic detail would overrun coarsens it.
    tight = poisson.plan_detail(thin, DZ, raw_budget=20_000)
    assert tight.reason == "faces" and tight.detail_um > plan.detail_um
    assert tight.raw_faces <= 20_000 * 1.01


def test_tube_depth_slices_are_left_out_of_the_plan():
    # A level run of discs: Tube depth slices each link's tube on the sections it
    # reaches, over the outlines already there.  Counting them priced that surface
    # several times and coarsened the detail (Inferior c1178: 0.078 to 0.133 um).
    xs = np.arange(12) * 0.6
    nodes = pd.DataFrame({"ID": np.arange(1, 13), "TypeCode": 1, "Xum": xs, "Yum": 0.0,
                          "Rum": np.r_[[0.12] * 6, [0.8] * 6], "Z": 100 + np.arange(12) % 3,
                          "Zum": (100 + np.arange(12) % 3) * DZ, "ParentID": 7})
    links = [(k, k + 1) for k in range(1, 12)]
    plain = annotations_from_discs(nodes, links)
    deep = annotations_from_discs(nodes, links, depth_um=0.66)
    slices = [a for a in deep if a.depth_slice]
    assert slices and not any(a.depth_slice for a in plain)
    assert len(deep) == len(plain) + len(slices)
    budget = 40_000
    want = poisson.plan_detail(plain, DZ, raw_budget=budget)
    got = poisson.plan_detail(deep, DZ, raw_budget=budget)
    assert got == want
    # Counted, the slices would have moved it.
    counted = [replace(a, depth_slice=False) for a in deep]
    assert poisson.plan_detail(counted, DZ, raw_budget=budget).area_um2 > 1.5 * want.area_um2


def test_only_a_poisson_build_with_tube_depth_gets_a_new_key():
    assert _poisson_plan_token("poisson", {"tube_depth_um": 0.66}) == "poisson-plan:depth"
    assert _poisson_plan_token("poisson", {"tube_depth_um": 0.0}) is None
    assert _poisson_plan_token("poisson", {}) is None
    assert _poisson_plan_token("closedcurve", {"tube_depth_um": 0.66}) is None
    assert _poisson_plan_token("hybrid", {"tube_depth_um": 0.66}) is None


def test_crumbs_beside_the_surface_go_and_a_small_piece_far_away_stays():
    body = sphere(1.0, divisions=24)
    crumb = sphere(0.02, divisions=4)
    near = Mesh(crumb.vertices + [1.05, 0.0, 0.0], crumb.faces)
    far = Mesh(crumb.vertices + [5.0, 0.0, 0.0], crumb.faces)
    joined = concatenate([body, near, far])
    kept, dropped = poisson.drop_crumbs(joined, 0.05)
    assert dropped == 1
    assert len(kept.faces) == len(body.faces) + len(crumb.faces)
    assert kept.vertices[:, 0].max() > 4.9
    # Nothing to drop in one piece.
    same, none = poisson.drop_crumbs(body, 0.05)
    assert none == 0 and same is body


def test_bad_solver_input_is_refused(monkeypatch):
    monkeypatch.setattr(meshlab, "available", lambda: True)
    pts = np.zeros((10, 3))
    with pytest.raises(ValueError):
        meshlab.poisson_points(pts, np.zeros((9, 3)), depth=8)
    with pytest.raises(ValueError):
        meshlab.poisson_points(pts, np.zeros((10, 3)), depth=0)


@needs_meshlab
def test_a_stack_of_circles_solves_to_a_closed_cylinder_of_their_radius():
    annotations = stack([1.0] * 12)
    volume = build_curve_volume(annotations, volume_scale=(7.5, 7.5, 90.0), pixel_size_um=0.05)
    points = poisson.OrientedPoints.join([poisson.lateral_points(annotations, DZ, 0.04),
                                          poisson.cap_points(volume)])
    mesh = poisson.reconstruct(points, 0.04)
    assert "pymeshlab" not in sys.modules
    assert mesh.meta["poisson_points"] > 0 and mesh.meta["poisson_caps"] > 0
    # A slab of 12 sections, one section thick each: pi r^2 * 12 dz.
    assert mesh.volume() == pytest.approx(np.pi * 12 * DZ, rel=0.08)
    middle = np.abs(mesh.vertices[:, 2] - 105.5 * DZ) < 0.2
    r = np.hypot(mesh.vertices[middle, 0], mesh.vertices[middle, 1])
    assert np.median(r) == pytest.approx(1.0, abs=0.03)


@needs_meshlab
def test_the_service_builds_it_with_its_own_cache_entry(c943):
    from sbfsem.service.facade import SbfsemService

    svc = SbfsemService(offline=True)
    svc.add_neuron(c943)
    mesh = svc.mesh_object(c943.id, c943.source, method="poisson", poisson_faces=50_000)
    assert 0 < len(mesh.faces) <= 50_000
    assert mesh.meta["poisson_reason"] == "auto"
    assert 0 < mesh.meta["poisson_detail_um"] <= poisson.MAX_AUTO_DETAIL_UM
    # The Poisson knobs key only its own surfaces.
    plain = svc.mesh_object(c943.id, c943.source, smooth_iterations=0)
    assert svc.mesh_object(c943.id, c943.source, smooth_iterations=0, poisson_weight=8) is plain


def test_the_build_gate_prices_the_solver_by_its_raw_triangles(c943):
    """The gate's price is the service's base, the solver child's and 750 bytes a raw
    triangle; a lower Face cap lowers the raw budget (RPC1 c262: 1.9 GB child at 2.3
    million raw triangles)."""
    from sbfsem.service import facade

    svc = facade.SbfsemService(offline=True)
    try:
        svc.add_neuron(c943)

        def peak(**kw):
            return svc.estimate_peak_mb(943, "i", method="poisson", curve_options=kw)

        floor = facade.SbfsemService.POISSON_BASE_MB + facade.SbfsemService.POISSON_CHILD_BASE_MB
        assert floor < peak() < floor + 750 * poisson.MAX_RAW_FACES / 1e6
        coarse = peak(poisson_um=0.2)
        assert floor < coarse < peak()
    finally:
        svc.close()


@pytest.mark.parametrize("detail", [0.3, 0.15, 0.1, 0.042])
def test_the_octree_cell_is_the_asked_detail(detail):
    """The depth is a whole number, so the box grows until a cell is the detail exactly
    (with the box fixed at 1.1, Inferior c1178 built one octree at 0.15 and 0.1 um)."""
    points = np.array([[0.0, 0.0, 0.0], [230.0, 120.0, 40.0]])
    depth, cell, box = poisson.octree_box(points, detail)
    assert cell == detail and box >= poisson.BOX_SCALE
    assert box * 230.0 / 2 ** depth == pytest.approx(detail)
    assert box < 2 * poisson.BOX_SCALE
    # Finer than depth 16 reaches: the finest it gives.
    depth, cell, box = poisson.octree_box(points, 1e-4)
    assert depth == 16 and cell > 1e-4 and box == poisson.BOX_SCALE
