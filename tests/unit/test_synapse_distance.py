"""Synapse distances from the soma, the first branch point or a Location ID
(sbfsem.analysis.synapse_distance), on a cell small enough to work by hand."""

from __future__ import annotations

import io
import math

import numpy as np
import pandas as pd
import pytest

from sbfsem.analysis import synapse_distance as SD
from sbfsem.analysis.synapse import synapse_soma_path_length
from sbfsem.core.structure import Neuron

#: One micron per pixel and per section, so a node's VolumeX/VolumeY/Z are µm.
SCALE = (1000.0, 1000.0, 1000.0)

# The cell, in µm.  A soma (1, radius 5) at z 20; a dendrite up (2, 3) with no
# synapses; an axon down (10, 11) with a 1 µm spur (20) at 11, to a branch point
# (12) at z 10, 10 µm along the skeleton from the soma; there it splits into a
# branch along +X (13, 14: 9 µm) and one along +Y (15, 16: 10 µm).
CELL = {
    1: (0, 0, 20, 5.0), 2: (0, 0, 22, 0.5), 3: (0, 0, 28, 0.5),
    10: (0, 0, 18, 1.0), 11: (0, 0, 14, 0.5), 20: (1, 0, 14, 0.3), 12: (0, 0, 10, 0.5),
    13: (3, 0, 10, 0.4), 14: (9, 0, 10, 0.4), 15: (0, 4, 10, 0.4), 16: (0, 10, 10, 0.4),
}
LINKS = [(1, 2), (2, 3), (1, 10), (10, 11), (11, 20), (11, 12), (12, 13), (13, 14), (12, 15), (15, 16)]
# Synapse structure -> (its annotation's ID, x, y, z, Viking TypeID, tags).
SYNAPSES = {
    501: (5001, 5.5, 0.3, 10, 73, ""),             # ribbon, on 13-14, 2.5 µm past 13
    502: (5002, 0.3, 8.0, 10, 35, "Conventional"),  # conventional PSD, on 15-16
    503: (5003, 0.2, 0.0, 16, 73, ""),              # ribbon on the axon, before the branch
}


def _neuron(cell=CELL, links=LINKS, synapses=SYNAPSES) -> Neuron:
    rows = [(i, 100, x, y, z, r) for i, (x, y, z, r) in cell.items()]
    rows += [(loc, sid, x, y, z, 0.2) for sid, (loc, x, y, z, *_rest) in synapses.items()]
    nodes = pd.DataFrame(rows, columns=["ID", "ParentID", "VolumeX", "VolumeY", "Z", "Radius"])
    nodes["X"] = nodes["VolumeX"]
    nodes["Y"] = nodes["VolumeY"]
    nodes["OffEdge"] = False
    nodes["Terminal"] = False
    nodes["TypeCode"] = 1
    edges = pd.DataFrame([(100, a, b) for a, b in links], columns=["ID", "A", "B"])
    syn = pd.DataFrame([
        {"ID": sid, "ParentID": 100, "TypeID": t, "Tags": tags, "Label": ""}
        for sid, (_loc, _x, _y, _z, t, tags) in synapses.items()])
    return Neuron(100, "i", nodes=nodes, edges=edges, synapses=syn, volume_scale=SCALE,
                  viking={"Label": "giant BC"})


def _links() -> pd.DataFrame:
    # 501 is a dyad (a ganglion cell and an amacrine cell), 502 has one partner, 503 none.
    return pd.DataFrame([
        {"NeuronID": 900, "SynapseID": 501, "SynapseType": "RibbonPre", "NeuronLabel": " ON parasol GC",
         "Direction": "pre", "PartnerSynapseID": 1},
        {"NeuronID": 901, "SynapseID": 501, "SynapseType": "RibbonPre", "NeuronLabel": "wf AC",
         "Direction": "pre", "PartnerSynapseID": 2},
        {"NeuronID": 902, "SynapseID": 502, "SynapseType": "ConvPost", "NeuronLabel": "SAC (SSP)",
         "Direction": "post", "PartnerSynapseID": 3},
        {"NeuronID": None, "SynapseID": 503, "SynapseType": "RibbonPre", "NeuronLabel": "",
         "Direction": "pre", "PartnerSynapseID": None},
    ])


def _one(table, ref_id, synapse_id):
    rows = table[(table["ReferenceLocationID"] == ref_id) & (table["SynapseID"] == synapse_id)]
    return rows.iloc[0]


def test_the_first_branch_point_passes_spurs_and_the_dendrite():
    ref = SD.first_branch_point(_neuron())
    assert ref.location_id == 12 and ref.kind == "first_branch"
    assert ref.path_from_soma_um == pytest.approx(10.0)
    assert ref.section == 10
    assert [c["location_id"] for c in ref.children] == [15, 13]   # longest first
    assert [c["cable_um"] for c in ref.children] == [pytest.approx(10.0), pytest.approx(9.0)]
    assert "(1)" in ref.note   # the 1 µm spur at 11 was passed over

    # A spur longer than the threshold is a branch: 11 is then the first branch point.
    assert SD.first_branch_point(_neuron(), min_branch_um=0.5).location_id == 11
    # An arbor that never branches has none.
    straight = {k: v for k, v in CELL.items() if k in (1, 10, 11, 12)}
    with pytest.raises(ValueError, match="no branch point"):
        SD.first_branch_point(_neuron(straight, [(1, 10), (10, 11), (11, 12)], {}))


def test_distances_by_hand_on_a_link():
    table = SD.synapse_distances(_neuron(), _links(), references=("soma", "first_branch"),
                                 placement="segment")
    ribbon = _one(table, 1, 501)
    # Along the skeleton: soma -> 12 is 10 µm, 12 -> 13 is 3, then 2.5 along 13-14.
    assert ribbon["PathDistance_um"] == pytest.approx(15.5)
    assert ribbon["RadialDistance_um"] == pytest.approx(math.hypot(5.5, 0.3))
    assert ribbon["StraightDistance_um"] == pytest.approx(math.sqrt(5.5**2 + 0.3**2 + 10**2))
    assert ribbon["OffsetFromSkeleton_um"] == pytest.approx(0.3)
    assert ribbon["SkeletonLocationID"] == 13
    assert ribbon["Downstream"]
    past = _one(table, 12, 501)
    assert past["PathDistance_um"] == pytest.approx(5.5)
    assert past["RadialDistance_um"] == pytest.approx(math.hypot(5.5, 0.3))
    assert past["Downstream"]

    psd = _one(table, 12, 502)
    assert psd["SynapseType"] == "ConvPost" and psd["SynapseName"] == "Conventional input"
    assert psd["PathDistance_um"] == pytest.approx(8.0)
    assert psd["Downstream"]

    # On the axon above the branch point: 4 µm from the soma, 6 from the branch, not past it.
    axon = _one(table, 12, 503)
    assert axon["PathDistance_um"] == pytest.approx(6.0)
    assert not axon["Downstream"]
    assert _one(table, 1, 503)["PathDistance_um"] == pytest.approx(4.0)
    assert _one(table, 1, 503)["Downstream"]


def test_annotation_placement_is_matlab_nearest_annotation():
    neuron = _neuron()
    table = SD.synapse_distances(neuron, references=("soma",))   # the library default
    ribbon = _one(table, 1, 501)
    assert ribbon["SkeletonLocationID"] == 13              # nearest center, 2.52 µm away
    assert ribbon["PathDistance_um"] == pytest.approx(13.0)
    # And so the soma path is the MATLAB port's, synapse by synapse, on a tree.
    port = synapse_soma_path_length(neuron, "RibbonPre").set_index("SynapseID")["PathLength"]
    ours = table.drop_duplicates("SynapseID").set_index("SynapseID")["PathDistance_um"]
    for sid, value in port.items():
        assert ours[sid] == pytest.approx(value)


def test_one_row_per_partner_and_partner_classes():
    table = SD.synapse_distances(_neuron(), _links(), references=("soma",), placement="segment")
    assert len(table) == 4                      # the dyad twice, the PSD, the unlinked ribbon
    dyad = table[table["SynapseID"] == 501]
    assert list(dyad["PartnerID"]) == [900, 901]
    assert list(dyad["PartnerLabel"]) == ["ON parasol GC", "wf AC"]   # trimmed
    assert list(dyad["PartnerClass"]) == ["GC", "AC"]
    assert set(dyad["PartnersOfSynapse"]) == {2}
    lone = table[table["SynapseID"] == 503].iloc[0]
    assert pd.isna(lone["PartnerID"]) and lone["PartnersOfSynapse"] == 0
    assert lone["Direction"] == "pre"
    assert set(table["Volume"]) == {"NeitzInferiorMonkey"} and set(table["CellID"]) == {100}
    assert list(table.columns) == SD.TABLE_COLUMNS


@pytest.mark.parametrize(("label", "klass"), [
    ("ON parasol GC", "GC"), ("GC??", "GC"), ("btRGC", "GC"), ("wfGC? diving - SSP", "GC"),
    ("partial parasol, Children not annotated", "GC"), ("ON smooth - SSP", "GC"),
    ("wf AC", "AC"), ("SAC (SSP)", "AC"), ("wfAC- sk", "AC"), ("AC-SK", "AC"),
    ("AC (merge 87453?); wavy multistratified narrow field?", "AC"), ("Semilunar, wf AC", "AC"),
    ("DB5 BC BJG", "BC"), ("DB4 BC", "BC"), ("DB5 MAS", "BC"), ("BC  =C27974?", "BC"),
    ("SK", ""), ("(NGS/jmo)", ""), ("", ""), ("ON midget", ""), ("AC or GC?", ""),
])
def test_partner_class_from_label_words(label, klass):
    assert SD.partner_class(label) == klass


def test_location_references_must_be_the_cells_own():
    neuron = _neuron()
    refs = SD.resolve_references(neuron, ["soma", "first_branch", "13", 12, "soma"])
    assert [r.location_id for r in refs] == [1, 12, 13]   # the repeat of 12 and soma dropped
    assert refs[2].name == "Location 13" and refs[2].kind == "location"
    with pytest.raises(ValueError, match="not an annotation of c100"):
        SD.resolve_references(neuron, ["5001"])           # a synapse's annotation
    with pytest.raises(ValueError, match="soma"):
        SD.resolve_references(neuron, ["axon"])


def test_a_synapse_on_an_unlinked_piece_has_no_path():
    cell = {**CELL, 30: (20, 20, 10, 0.4), 31: (21, 20, 10, 0.4)}
    synapses = {**SYNAPSES, 504: (5004, 20.5, 20.2, 10, 73, "")}
    neuron = _neuron(cell, [*LINKS, (30, 31)], synapses)
    table = SD.synapse_distances(neuron, references=("soma", "first_branch"), placement="segment")
    piece = table[table["SynapseID"] == 504]
    assert piece["PathDistance_um"].isna().all()
    assert not piece["Downstream"].any()
    assert piece["RadialDistance_um"].notna().all()


def test_smoothing_takes_out_jitter_and_leaves_straight_runs():
    # A run along Z whose annotations step 0.5 µm left and right: 2 µm of real length
    # per link in Z, the zigzag adding the rest.
    cell = {1: (0, 0, 40, 4.0)}
    links = []
    previous = 1
    for k in range(1, 21):
        cell[100 + k] = (0.5 if k % 2 else -0.5, 0, 40 - 2 * k, 0.3)
        links.append((previous, 100 + k))
        previous = 100 + k
    neuron = _neuron(cell, links, {601: (6001, 0.2, 0, 0, 73, "")})
    table = SD.synapse_distances(neuron, references=("soma",), placement="segment")
    row = table.iloc[0]
    raw, smooth = row["PathDistance_um"], row["SmoothedPathDistance_um"]
    assert raw > smooth
    assert smooth == pytest.approx(40.0, abs=0.6)   # the run's 40 µm along Z
    # A straight run is not shortened.
    flat = SD.synapse_distances(_neuron(), references=("soma",), placement="segment")
    assert (flat["SmoothedPathDistance_um"] - flat["PathDistance_um"]).abs().max() < 1e-9


def test_summary_and_groups():
    table = SD.synapse_distances(_neuron(), _links(), references=("soma", "first_branch"),
                                 placement="segment")
    by_type = SD.distance_summary(table, reference=12)
    # Past the branch point: the ribbon dyad (once) and the PSD; the axon ribbon left out.
    assert list(by_type["Group"]) == ["Ribbon output", "Conventional input"]
    assert list(by_type["n"]) == [1, 1]
    assert by_type.iloc[0]["median"] == pytest.approx(5.5)
    everything = SD.distance_summary(table, reference=12, downstream_only=False)
    assert list(everything["n"]) == [2, 1]
    partners = SD.distance_summary(table, reference=1, group_by="type_partner_class")
    assert list(partners["Group"]) == ["Ribbon output → AC", "Ribbon output → GC",
                                       "Ribbon output → (not linked)", "Conventional input → AC"]
    radial = SD.distance_summary(table, reference=12, metric="radial", group_by="partner")
    assert set(radial["Group"]) == {"ON parasol GC", "wf AC", "SAC (SSP)"}
    with pytest.raises(ValueError, match="group_by"):
        SD.distance_summary(table, group_by="color")


def test_figures_and_files():
    neuron = _neuron()
    table = SD.synapse_distances(neuron, _links(), references=("soma", "first_branch"),
                                 placement="segment")
    box = SD.distance_plot(table, reference=12, group_by="type_partner")
    assert SD.figure_bytes(box, "png", dpi=50).startswith(b"\x89PNG")
    assert SD.figure_bytes(box, "pdf").startswith(b"%PDF")
    assert b"<svg" in SD.figure_bytes(SD.topdown_plot(neuron, table), "svg")
    with pytest.raises(ValueError):
        SD.figure_bytes(box, "gif")

    text = SD.distances_to_csv(table)
    back = pd.read_csv(io.StringIO(text))
    assert list(back.columns) == SD.TABLE_COLUMNS and len(back) == len(table)

    from openpyxl import load_workbook

    book = load_workbook(io.BytesIO(SD.distances_to_xlsx(
        table, about={"Cell": "c100"},
        summaries={"Summary First branch": SD.distance_summary(table, reference=12)})))
    assert book.sheetnames == ["Distances", "Summary First branch", "About"]
    about = {row[0]: row[1] for row in book["About"].iter_rows(min_row=2, values_only=True)}
    assert about["Cell"] == "c100"
    assert "Location 12" in about["Reference: First branch point"]
    assert np.isfinite(book["Distances"].max_row)
