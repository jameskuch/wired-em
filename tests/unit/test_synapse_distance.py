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


# -- groups a person names (2.54.0) ------------------------------------------
#: 900 is the ganglion cell and 901 the amacrine cell of the dyad 501, 902 the
#: partner of 502; 503 is the axon ribbon before the branch point; 777 is no one.
GROUPS = {"Parasol": [900], "AC": [901, 902], "Axon": [503], "Odd": [777]}


def _grouped(groups=None):
    return SD.synapse_distances(_neuron(), _links(), references=("soma", "first_branch"),
                                placement="segment", groups=GROUPS if groups is None else groups)


def test_named_groups_by_synapse_and_partner_ids():
    plain = SD.synapse_distances(_neuron(), _links(), references=("soma", "first_branch"),
                                 placement="segment")
    assert "Groups" not in plain.columns   # without groups the table is as it was
    table = _grouped()
    at_branch = table[table["ReferenceLocationID"] == 12].set_index(["SynapseID", "PartnerID"])
    # A partner's ID puts the row with that partner in the group; a synapse's ID every row of it.
    assert at_branch.loc[(501, 900), "Groups"] == "Parasol"
    assert at_branch.loc[(501, 901), "Groups"] == "AC"
    assert at_branch.loc[(502, 902), "Groups"] == "AC"
    assert table[table["SynapseID"] == 503]["Groups"].eq("Axon").all()

    summary = SD.distance_summary(table, reference=12, group_by="group")
    # In the order given; an empty group is listed with n = 0; the dyad is in two groups.
    assert list(summary["Group"]) == ["Parasol", "AC", "Axon", "Odd"]
    assert list(summary["n"]) == [1, 2, 0, 0]
    assert summary.iloc[1]["median"] == pytest.approx((5.5 + 8.0) / 2)
    # From the soma the axon ribbon is past the point.
    assert SD.distance_summary(table, reference=1, group_by="group")["n"].tolist() == [1, 2, 1, 0]

    check = SD.group_check(table, reference=12)
    assert check.not_found == [777]
    rows = check.groups.set_index("Group")
    assert rows.loc["Parasol", "PartnerIDs"] == 1 and rows.loc["Parasol", "SynapseIDs"] == 0
    assert rows.loc["Axon", "SynapseIDs"] == 1 and rows.loc["Axon", "Synapses"] == 0
    assert rows.loc["Axon", "BeforePoint"] == 1 and rows.loc["Odd", "NotFound"] == "777"
    assert (check.in_several, check.ungrouped, check.before_point) == (1, 0, 1)

    # Matched twice in one group (by its own ID and by both partners), a synapse counts once.
    once = SD.distance_summary(_grouped({"Dyad": [501, 900, 901]}), reference=12, group_by="group")
    assert once["n"].tolist() == [1]
    # The synapses in no group, when asked for, are a last gray group.
    rest = SD.distance_summary(_grouped({"Parasol": [900]}), reference=12, group_by="group",
                               show_ungrouped=True)
    assert list(rest["Group"]) == ["Parasol", SD.NO_GROUP] and list(rest["n"]) == [1, 1]
    # Groups passed to the summary win over the table's own.
    other = SD.distance_summary(table, reference=12, group_by="group", groups={"SAC": [902]})
    assert list(other["Group"]) == ["SAC"] and list(other["n"]) == [1]

    with pytest.raises(ValueError, match="needs groups"):
        SD.distance_summary(plain, group_by="group")
    assert SD.normalize_groups([(" A ", [1, 2]), ("A", [2, "3"])]) == {"A": (1, 2, 3)}
    with pytest.raises(ValueError, match="name"):
        SD.normalize_groups({" ": [1]})


def test_group_colors():
    table = _grouped()
    by_type = SD.group_colors(table, reference=12)
    from matplotlib.colors import to_hex

    from sbfsem.core.types import StructureTypes
    assert by_type["Ribbon output"] == to_hex(StructureTypes.RibbonPre.color)
    # Labels take the palette in the summary's order; no partner is gray.
    labels = SD.group_colors(table, reference=1, group_by="partner")
    assert list(labels) == ["ON parasol GC", "SAC (SSP)", "wf AC", SD.NO_PARTNER]
    assert list(labels.values()) == [*SD._PALETTE[:3], SD._GRAY]
    assert SD.group_colors(table, reference=1, group_by="partner",
                           colors={"wf AC": "red", "elsewhere": "#00f"})["wf AC"] == "#ff0000"
    # A named group keeps its place in the palette when one before it is empty.
    named = SD.group_colors(table, reference=12, group_by="group")
    assert named == {"Parasol": SD._PALETTE[0], "AC": SD._PALETTE[1], "Axon": SD._PALETTE[2],
                     "Odd": SD._PALETTE[3]}
    # A default passes over the palette's colors close to one chosen: Set1's red is taken for
    # Parasol, so tab10's red (31 apart) goes to no one, and Odd takes the next.
    chosen = SD.group_colors(table, reference=12, group_by="group", colors={"Parasol": "#e41a1c"})
    assert chosen == {"Parasol": "#e41a1c", "AC": SD._PALETTE[0], "Axon": SD._PALETTE[1],
                      "Odd": SD._PALETTE[2]}
    chosen = SD.group_colors(table, reference=12, group_by="group",
                             colors={"Parasol": "#e41a1c", "AC": SD._PALETTE[2]})
    assert chosen["Axon"] == SD._PALETTE[0] and chosen["Odd"] == SD._PALETTE[1]
    assert SD._near("#e41a1c", "#d62728") and not SD._near("#d62728", "#ff7f0e")
    with pytest.raises(ValueError, match="not a color"):
        SD.group_colors(table, reference=12, colors={"Ribbon output": "no such color"})


def test_named_groups_in_figures_and_files():
    from matplotlib.colors import to_rgba
    from openpyxl import load_workbook

    neuron = _neuron()
    table = _grouped()
    box = SD.distance_plot(table, reference=12, group_by="group", colors={"AC": "#123456"})
    dots = [c for c in box.axes[0].collections if len(c.get_offsets())]
    # Parasol (1 dot, the palette's first) then AC (2 dots, the color given); empty groups drawn not.
    assert [len(c.get_offsets()) for c in dots] == [1, 2]
    assert tuple(dots[1].get_edgecolors()[0]) == pytest.approx(to_rgba("#123456"))
    assert tuple(dots[0].get_edgecolors()[0]) == pytest.approx(to_rgba(SD._PALETTE[0]))

    top = SD.topdown_plot(neuron, table, groups=GROUPS, colors={"AC": "#123456"})
    labels = [t.get_text() for t in top.legends[0].get_texts()]
    # From the soma (the table's first point), every synapse in each group counted; the dyad
    # (Parasol and AC) filled in Parasol's color and ringed in AC's.
    assert labels[:4] == ["Parasol (1)", "AC (2)", "Axon (1)", "Odd (0)"]
    assert any(label.startswith("1 in two or more groups") for label in labels)
    dots = max(top.axes[0].collections, key=lambda c: len(c.get_offsets()))   # the synapses
    assert len(dots.get_offsets()) == 3
    ringed = [tuple(e[:3]) for e, w in zip(dots.get_edgecolors(), dots.get_linewidths(), strict=True)
              if w > 1]
    assert ringed == [pytest.approx(to_rgba("#123456")[:3])]
    typed = SD.topdown_plot(neuron, table, colors={"Ribbon output": "#123456"})
    assert any(label.startswith("Ribbon output") for label in
               (t.get_text() for t in typed.legends[0].get_texts()))

    back = pd.read_csv(io.StringIO(SD.distances_to_csv(table)))
    assert list(back.columns) == [*SD.TABLE_COLUMNS, "Groups"]
    colors = SD.group_colors(table, reference=12, group_by="group", colors={"AC": "#123456"})
    book = load_workbook(io.BytesIO(SD.distances_to_xlsx(
        table, colors=colors, check=SD.group_check(table, reference=12),
        summaries={"Summary First branch": SD.distance_summary(table, reference=12, group_by="group")})))
    assert book.sheetnames == ["Distances", "Summary First branch", "Groups", "Colors", "About"]
    groups = list(book["Groups"].iter_rows(values_only=True))
    assert groups[0][:3] == ("Group", "IDs", "IDsGiven")
    assert groups[4][0] == "Odd" and groups[4][2] == "777" and groups[4][5] == "777"
    swatches = list(book["Colors"].iter_rows(min_row=2, max_col=2, values_only=True))
    assert swatches[1] == ("AC", "#123456")
    assert book["Colors"].cell(row=3, column=3).fill.start_color.rgb.endswith("123456")
    about = {row[0] for row in book["About"].iter_rows(min_row=2, values_only=True)}
    assert {"Groups", "Groups sheet"} <= about
