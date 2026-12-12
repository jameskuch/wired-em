"""Viking's polygons (``TypeCode`` 4) are traced outlines, as its closed curves (6) are.

Viking's ``LocationType`` (``AnnotationInterfaces/LocationType.cs``): 4 is a POLYGON,
an outline with straight edges; 6 is a CURVEPOLYGON, one Viking smooths with a curve
fit, the "closed curve" of the MATLAB toolbox.  MATLAB read 6 alone, so a polygon was
drawn by no technique that draws outlines: RC1 c9025's Location 1475124 on section 251,
CPED c934's 59 polygons beside one closed curve (DEVIATIONS.md §5.19).
"""

from __future__ import annotations

from urllib.parse import unquote

import httpx
import numpy as np
import pandas as pd
import pytest

from sbfsem.core.frames import (
    OUTLINE_TYPECODES,
    TYPECODE_CLOSED_CURVE,
    TYPECODE_DISC,
    TYPECODE_POLYGON,
    is_outline,
    normalize_nodes,
)
from sbfsem.core.structure import Neuron
from sbfsem.geometry.annotation_wire import annotation_wire
from sbfsem.geometry.closed_curve import (
    ClosedCurveAnnotation,
    annotations_from_geometries,
    build_curve_volume,
)
from sbfsem.geometry.cone_outline import cone_outlines_from_neuron
from sbfsem.io.cache import DiskCache
from sbfsem.io.loader import NeuronLoader
from sbfsem.io.odata import ODataClient
from sbfsem.service.facade import SbfsemService, annotation_ground_truth

SQUARE = np.array([[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0]])
HOLE = np.array([[1.0, 1.0], [2.0, 1.0], [2.0, 2.0], [1.0, 2.0]])


def _wkt(ring, offset=0.0) -> dict:
    points = ", ".join(f"{x + offset:g} {y + offset:g}" for x, y in [*ring, ring[0]])
    return {"Geometry": {"WellKnownText": f"POLYGON(({points}))"}}


def _row(loc, z, typecode, *, shape=True, radius=3.0):
    row = {"ID": loc, "ParentID": 9, "Z": z, "TypeCode": typecode, "Radius": radius,
           "X": 2.0, "Y": 2.0, "VolumeX": 2.0, "VolumeY": 2.0}
    if shape and typecode != TYPECODE_DISC:
        row["VolumeShape"] = _wkt(SQUARE)
    return row


def _client(handler, tmp_path):
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return ODataClient("i", client=http, cache=DiskCache(tmp_path, enabled=False))


def _viking(rows, urls, by_type=None):
    """A Viking that holds ``rows`` for structure 9 and answers a TypeCode query
    from ``by_type`` (its rows of that type, from ``rows`` when not given)."""
    def handler(request):
        url = str(request.url)
        urls.append(unquote(url))
        for code in (TYPECODE_POLYGON, TYPECODE_CLOSED_CURVE):
            if f"TypeCode eq {code}" in unquote(url):
                found = (by_type or {}).get(code)
                if found is None:
                    found = [r for r in rows if r.get("TypeCode") == code]
                return httpx.Response(200, json={"value": found})
        if "Structures(9)?" in url or url.endswith("Structures(9)/"):
            return httpx.Response(200, json={"ID": 9, "TypeID": 1})
        if "/Scale" in url:
            return httpx.Response(200, json={"X": {"Value": 7.5}, "Y": {"Value": 7.5},
                                             "Z": {"Value": 90}})
        if "Locations/" in url:
            return httpx.Response(200, json={"value": rows})
        return httpx.Response(200, json={"value": []})
    return handler


# -- the numbering -----------------------------------------------------------------
def test_viking_numbers_the_traced_outlines_four_and_six():
    assert (TYPECODE_DISC, TYPECODE_POLYGON, TYPECODE_CLOSED_CURVE) == (1, 4, 6)
    assert OUTLINE_TYPECODES == (4, 6)
    # 0 POINT, 2 ELLIPSE, 3 POLYLINE, 5 OPENCURVE (a synapse's line), 7 CLOSEDCURVE (a
    # ring of line segments with a width) are not a cell's body.
    assert is_outline([0, 1, 2, 3, 4, 5, 6, 7]).tolist() == [
        False, False, False, False, True, False, True, False]
    assert bool(is_outline(4)) and not bool(is_outline(1))


# -- straight edges ------------------------------------------------------------------
def test_a_polygon_is_drawn_with_its_straight_edges():
    """Viking draws a polygon as its vertices joined by straight lines; a closed
    curve's control points it smooths.  A polygon read from MosaicShape (not
    registered) is drawn as traced, its cut-outs too."""
    polygon = ClosedCurveAnnotation(SQUARE, [HOLE], 5, 0.45, polygon=True)
    np.testing.assert_array_equal(polygon.spline(), SQUARE)
    rings = polygon.rings()
    np.testing.assert_array_equal(rings[0], SQUARE)
    np.testing.assert_array_equal(rings[1], HOLE)
    # The same control points as a closed curve are splined: a rounded square.
    curve = ClosedCurveAnnotation(SQUARE, [HOLE], 5, 0.45)
    assert len(curve.spline()) > len(SQUARE)
    assert polygon.as_traced and not curve.as_traced


def test_the_outlines_table_says_which_rows_are_polygons():
    frame = pd.DataFrame([
        {"ID": 1, "ParentID": 9, "Z": 5, "Zum": 0.45, "Curve": [SQUARE], "Registered": False,
         "TypeCode": 4},
        {"ID": 2, "ParentID": 9, "Z": 6, "Zum": 0.54, "Curve": [SQUARE], "Registered": False,
         "TypeCode": 6},
    ])
    polygon, curve = annotations_from_geometries(frame)
    assert polygon.polygon and not curve.polygon
    np.testing.assert_array_equal(polygon.spline(), SQUARE)
    # A table written before TypeCode was kept (a JSON export, MATLAB's) is closed curves.
    old = annotations_from_geometries(frame.drop(columns="TypeCode"))
    assert not any(a.polygon for a in old)

    neuron = Neuron(9, "i", nodes=None, omitted_ids=[])
    neuron.geometries = frame
    cones = cone_outlines_from_neuron(neuron)
    assert [c.polygon for c in cones] == [True, False]
    np.testing.assert_array_equal(cones[0].rings()[0], SQUARE)
    assert len(cones[1].rings()[0]) > len(SQUARE)


# -- the loader ---------------------------------------------------------------------
def test_the_loader_reads_polygons_beside_closed_curves(tmp_path):
    """The cell's own list holds both kinds with their shapes: both are outlines,
    in the list's order, and Viking is not asked again."""
    rows = [_row(1, 5, TYPECODE_DISC), _row(2, 6, TYPECODE_CLOSED_CURVE),
            _row(3, 7, TYPECODE_POLYGON), _row(4, 8, 5)]
    urls: list[str] = []
    neuron = NeuronLoader("i", client=_client(_viking(rows, urls), tmp_path)).load(9)
    assert not any("TypeCode eq" in u for u in urls)
    assert neuron.has_closed_curves
    geometries = neuron.geometries.sort_values("ID")
    assert geometries["ID"].tolist() == [2, 3]
    assert geometries["TypeCode"].tolist() == [6, 4]
    assert geometries["Registered"].all()


def test_a_cell_traced_in_polygons_alone_has_outlines(tmp_path):
    """CPED c934: 59 polygons and one closed curve.  Its outlines were not even
    asked for when it had no closed curve."""
    rows = [_row(1, 5, TYPECODE_POLYGON), _row(2, 6, TYPECODE_POLYGON)]
    urls: list[str] = []
    neuron = NeuronLoader("i", client=_client(_viking(rows, urls), tmp_path)).load(9)
    assert neuron.has_closed_curves
    assert sorted(neuron.geometries["ID"].tolist()) == [1, 2]
    assert set(neuron.geometries["TypeCode"]) == {4}


@pytest.mark.parametrize(("listed", "asked"), [
    # Closed curves alone: the one query MATLAB made, and the test cassettes hold.
    ([_row(2, 6, 6, shape=False)], {6}),
    # Polygons among them: both kinds are asked for.
    ([_row(2, 6, 6, shape=False), _row(3, 7, 4, shape=False)], {4, 6}),
    ([_row(3, 7, 4, shape=False)], {4, 6}),
    # Nothing to go by: both.
    ([{"ID": 1}], {4, 6}),
    (None, {4, 6}),
])
def test_the_loader_asks_for_polygons_when_the_cell_may_have_them(tmp_path, listed, asked):
    urls: list[str] = []
    viking = [_row(2, 6, TYPECODE_CLOSED_CURVE), _row(3, 7, TYPECODE_POLYGON)]
    loader = NeuronLoader("i", client=_client(_viking(viking, urls), tmp_path))
    frame = loader.fetch_geometries(9, (7.5, 7.5, 90.0), listed)
    made = {code for code in (4, 6) if any(f"TypeCode eq {code}" in u for u in urls)}
    assert made == asked
    expected = [2, 3] if 4 in asked else [2]
    assert sorted(frame["ID"].tolist()) == expected


def test_a_row_answered_twice_is_read_once(tmp_path):
    """A server that answers the polygon query with a closed curve (or with a row
    it already gave) does not double an outline."""
    curve = _row(2, 6, TYPECODE_CLOSED_CURVE)
    untyped = {k: v for k, v in _row(3, 7, TYPECODE_POLYGON).items() if k != "TypeCode"}
    urls: list[str] = []
    handler = _viking([], urls, by_type={6: [curve], 4: [curve, untyped]})
    frame = NeuronLoader("i", client=_client(handler, tmp_path)).fetch_geometries(
        9, (7.5, 7.5, 90.0), None)
    assert frame["ID"].tolist().count(2) == 1
    assert sorted(frame["ID"].tolist()) == [2, 3]


# -- what is drawn and measured ------------------------------------------------------
def _cell_with_a_polygon() -> Neuron:
    """Two discs, a closed curve and a polygon, each on its own section."""
    nodes = normalize_nodes(pd.DataFrame({
        "ID": [1, 2, 3, 4], "ParentID": [9] * 4,
        "X": [2.0] * 4, "Y": [2.0] * 4, "VolumeX": [2.0] * 4, "VolumeY": [2.0] * 4,
        "Z": [5, 6, 7, 8], "Radius": [3.0, 3.0, 145.0, 145.0],
        "TypeCode": [1, 1, 6, 4],
    }))
    neuron = Neuron(9, "i", nodes=nodes, volume_scale=(7.5, 7.5, 90.0), omitted_ids=[])
    neuron.geometries = pd.DataFrame([
        {"ID": 3, "ParentID": 9, "Z": 7, "Zum": 0.63, "Curve": [SQUARE], "Registered": True,
         "TypeCode": 6},
        {"ID": 4, "ParentID": 9, "Z": 8, "Zum": 0.72, "Curve": [SQUARE + 0.5],
         "Registered": True, "TypeCode": 4},
    ])
    return neuron


def test_the_panel_counts_a_polygon_as_a_traced_outline(tmp_path):
    neuron = _cell_with_a_polygon()
    svc = SbfsemService(offline=True, cache_dir=tmp_path)
    try:
        summary = svc._summary(neuron)
    finally:
        svc.close()
    assert summary.n_disc_annotations == 2
    assert summary.n_curve_annotations == 2
    assert summary.has_geometry


def test_a_polygon_is_measured_by_its_outline_not_as_a_disc():
    """The polygon's stored radius (RC1 1475124's says 1.09 um) is not a disc: the
    measurement holds the surface to its outline, as a closed curve's."""
    centers, radii, polygons = annotation_ground_truth(_cell_with_a_polygon())
    assert len(centers) == 2 and len(polygons) == 2
    np.testing.assert_array_equal(polygons[1][0], SQUARE + 0.5)


def test_the_annotation_wireframe_draws_a_polygon_from_its_outline():
    nodes = pd.DataFrame({
        "ID": [3, 4], "Xum": [2.0, 2.5], "Yum": [2.0, 2.5], "Zum": [0.63, 0.72],
        "Rum": [1.09, 1.09], "Z": [7, 8], "TypeCode": [6, 4],
    })
    wire = annotation_wire(nodes, [(3, 4)], {3: SQUARE, 4: SQUARE + 0.5}, gain=0)
    assert [r.kind for r in wire.rings] == ["curve", "curve"]
    # Its radius is the outline's (the square's equal-area circle), not the stored 1.09 um.
    assert wire.rings[1].radius_um == pytest.approx(4.0 / np.sqrt(np.pi))


def test_closed_curve_rasterizes_a_cell_of_polygons():
    """Before 2.65.0 a cell traced in polygons alone built nothing under Closed
    curve and Hybrid (CPED c934: 0 faces)."""
    frame = pd.DataFrame([
        {"ID": k, "ParentID": 9, "Z": 5 + k, "Zum": (5 + k) * 0.09, "Curve": [SQUARE],
         "Registered": False, "TypeCode": 4}
        for k in range(3)
    ])
    annotations = annotations_from_geometries(frame)
    assert all(a.polygon for a in annotations)
    volume = build_curve_volume(annotations, volume_scale=(7.5, 7.5, 90.0), pixel_size_um=0.1)
    inside = volume.contains(np.array([[2.0, 2.0, 6 * 0.09], [3.9, 3.9, 6 * 0.09]]))
    assert inside.all()
    # A straight edge: the corner's neighborhood is filled to the corner, and
    # nothing bulges past the square's side, as a spline through the corners would.
    assert not volume.contains(np.array([[2.0, 4.3, 6 * 0.09]])).any()
