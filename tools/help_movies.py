"""Build the render options' hover-help movies: what a knob does to the final surface.

The user, 2026-10-17: "Can this be taken even further to include a graphical movie
representation of what the parameter is related to in the final wireframe/surface?
like, if this value gets bigger this happens to the final render and if this value gets
smaller this happens (shown graphically)?"

Every movie is real: one piece of a real cell, built by this package's own geometry
code at each of a sweep of the knob's values (every other option at the viewer's
default for that technique), framed by one fixed camera and drawn as the viewer draws
it, a surface with its wireframe over it.  Each frame carries the build's measured
numbers (triangles, build seconds, mean distance from the annotations).  Frames are
rendered by three.js in headless Chrome for Testing, packed side by side into one WebP
per movie under ``src/sbfsem_web/static/help/``, and described in ``movies.json``
there, which the help pop reads (``static/js/helpmovies.js``).

Run it on the Mac after a change to how a knob builds (it takes about half an hour,
one build at a time, a couple of GB at most)::

    .venv/bin/python tools/help_movies.py                 # every movie
    .venv/bin/python tools/help_movies.py voxel_smooth_um # just these
    .venv/bin/python tools/help_movies.py --list
    .venv/bin/python tools/help_movies.py --texts         # words and labels only, no builds

Cells come from the OData disk cache (or Viking) at their stored positions, with no
section correction, so a rebuild draws the same frames while the annotations stay as
they are.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import logging
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from check_dropdowns import Chrome, find_chrome  # noqa: E402

from sbfsem.geometry.meshdiff import annotation_deviation  # noqa: E402
from sbfsem.service.facade import SbfsemService, annotation_ground_truth  # noqa: E402
from sbfsem.service.render_schema import (  # noqa: E402
    APP_PRESETS,
    app_defaults,
    field_by_key,
    match_preset,
    preset_by_id,
    technique_name,
)

OUT = ROOT / "src" / "sbfsem_web" / "static" / "help"
#: What a frame is drawn at (CSS pixels) and the device-pixel ratio it is stored at.
FRAME_W, FRAME_H, DPR = 316, 178, 2
WEBP_QUALITY = 74
#: The viewer's own colors: the dark viewport and a cell's surface.
BACKGROUND = "#151a21"
SURFACE = "#c9b13c"
WIRE = "#14181d"
#: The most annotation rings a frame draws over the surface.
RINGS = 36

log = logging.getLogger("help_movies")


# -- the pieces of cells the movies look at -------------------------------------------------
@dataclass(frozen=True)
class View:
    """A camera on one piece of a cell: the point it looks at, the direction it looks
    along (from the camera toward the point), the width of the view in microns, and the
    box of the mesh kept for drawing (a margin round what is in view)."""

    cell: int
    volume: str
    center: tuple[float, float, float]
    looking: tuple[float, float, float]
    width_um: float
    name: str
    #: The disc annotations' rings over the surface (the truth the knob is held to).
    rings: bool = False

    def box(self) -> tuple[np.ndarray, np.ndarray]:
        c = np.asarray(self.center, dtype=float)
        half = 0.75 * self.width_um
        return c - half, c + half


INFERIOR = "NeitzInferiorMonkey"
TEMPORAL = "NeitzTemporalMonkey"
RPC1 = "RPC1"
RPC2 = "RPC2"
#: Inferior c1178 (dM1 ipRGC): its soma is 130 traced outlines with a disc-drawn top,
#: its arbor discs.  Temporal c118: a soma and arbor drawn with discs alone.
VIEWS = {
    "c1178-soma": View(1178, INFERIOR, (44.0, 186.0, 106.0), (0.0, 1.0, -0.12), 56.0,
                       "Inferior c1178, the soma from the side"),
    "c1178-left": View(1178, INFERIOR, (21.0, 187.0, 107.0), (0.35, 1.0, -0.25), 15.0,
                       "Inferior c1178, the process leaving the soma's left end", rings=True),
    "c1178-top": View(1178, INFERIOR, (48.0, 185.0, 110.5), (0.0, 1.0, -0.35), 22.0,
                      "Inferior c1178, the soma's top: traced outlines below, discs above"),
    # Where Join bodies lays two ties at Voxel 0.25 um, and where two of its links
    # skip 22 untraced sections (5.4 and 5.8 um long).
    "c1178-ties": View(1178, INFERIOR, (66.0, 212.0, 89.5), (0.0, 1.0, -0.15), 18.0,
                       "Inferior c1178, two dendrites the Voxel size breaks"),
    "c1178-links": View(1178, INFERIOR, (138.4, 104.0, 83.1), (0.0, 0.35, -1.0), 12.0,
                        "Inferior c1178, two links across 22 untraced sections, from above",
                        rings=True),
    # Where Smooth surface moves c1178's Closed curve surface most (Voxel 0.1 um): the
    # soma's traced wall, close enough that its pixel-wide grain shows (a whole soma
    # puts a 0.05 um move under a pixel).
    "c1178-wall": View(1178, INFERIOR, (46.0, 178.2, 105.9), (-0.99, -0.16, -0.3), 3.0,
                       "Inferior c1178, 3 µm of the soma's traced wall, close up"),
    # Thin processes climbing at a shallow angle, from the side: Closed curve draws each
    # link on its own two sections, a ribbon (Tube depth µm, 2.49.0).
    "c1178-level": View(1178, INFERIOR, (100.0, 195.0, 86.0), (0.0, 1.0, -0.12), 16.0,
                        "Inferior c1178, thin processes climbing at a shallow angle, from the side"),
    # The one gap Tie gaps closes on c1178 under Hybrid (0.7 um).
    "c1178-tie": View(1178, INFERIOR, (28.5, 206.9, 99.4), (0.0, 1.0, -0.2), 7.0,
                      "Inferior c1178, the gap between two pieces Viking never linked"),
    # Bridge skips: RPC2 c774's one skipped section with no link across it (732,
    # 0.07 um): a thin traced process ends on 731 and a wider traced body starts on
    # 733, two pieces with no bridge and one at 1 um (measured 2026-12-12; c1178's
    # discs fill every section, so its bridges change nothing).
    "c774-skip": View(774, RPC2, (52.0, 63.9, 51.0), (0.35, 1.0, -0.12), 6.0,
                      "RPC2 c774, one section skipped between a thin process and the body above it"),
    # Hybrid's outline raster counts only the traced sections, so it bridges from the
    # outlines on section 1108 across the discs drawn on 1109 to 1121 (measured
    # 2026-12-12: 0.59 µm at Bridge skips 0).
    "c774-hybrid": View(774, RPC2, (57.0, 63.6, 77.7), (0.35, 1.0, -0.12), 5.0,
                        "RPC2 c774, where its traced outlines give way to discs", rings=True),
    # A link between traced outlines across sections other branches occupy: 144100 on
    # section 1121 to 144101 on 1125, beside 133347/133348 and 140663/140664, which
    # fill 1122 to 1124, so Bridge skips cannot fill it.  From +Y, the branches behind.
    "c2628-link": View(2628, RPC1, (42.2, 42.0, 78.6), (0.3, -1.0, -0.15), 8.0,
                       "RPC1 c2628, a link across three sections other branches occupy"),
}


def _discover_views(service: SbfsemService) -> None:
    """Views of Temporal c118 found from its annotations: its soma, the trunk where
    a dendrite leaves it, and a thin dendrite."""
    service.load_neuron(118, TEMPORAL, live_registration=False, section_corrections=False,
                        include_synapses=False)
    n = service.neuron(118, TEMPORAL)
    nodes = n.get_cell_nodes()
    discs = nodes[nodes["TypeCode"] == 1]
    xyz = discs[["Xum", "Yum", "Zum"]].to_numpy(float)
    r = discs["Rum"].to_numpy(float)
    fat = r >= max(2.0, np.percentile(r, 97))
    soma = np.average(xyz[fat], axis=0, weights=r[fat] ** 2)
    soma_r = float(np.percentile(r[fat], 90))
    # Framed on the soma's discs: its height (Z) and width (X), with a margin.
    lo = (xyz[fat] - r[fat, None] * np.array([1, 1, 0])).min(axis=0)
    hi = (xyz[fat] + r[fat, None] * np.array([1, 1, 0])).max(axis=0)
    mid = (lo + hi) / 2
    width = 1.6 * max(hi[0] - lo[0], (hi[2] - lo[2]) * FRAME_W / FRAME_H)
    VIEWS["c118-soma"] = View(118, TEMPORAL, tuple(mid), (0.0, 1.0, -0.15), float(width),
                              "Temporal c118, the soma from the side", rings=True)
    # A thin dendrite: the median of the discs of radius at most 0.3 um that lie 25 to
    # 45 um from the soma, and the junction nearest the soma among the forks.
    d = np.linalg.norm(xyz - soma, axis=1)
    thin = (r <= 0.3) & (d > 25) & (d < 45)
    if thin.any():
        pick = xyz[thin][np.argsort(d[thin])[len(np.flatnonzero(thin)) // 2]]
        VIEWS["c118-thin"] = View(118, TEMPORAL, tuple(pick), (0.2, 1.0, -0.4), 6.0,
                                  "Temporal c118, a thin dendrite", rings=True)
    import networkx as nx

    g = nx.Graph()
    g.add_edges_from(zip(n.edges["A"].astype(int), n.edges["B"].astype(int), strict=True))
    by_id = discs.set_index("ID")
    forks = [i for i in by_id.index if i in g and g.degree(i) >= 3 and by_id.loc[i, "Rum"] < 1.0]
    if forks:
        fx = by_id.loc[forks, ["Xum", "Yum", "Zum"]].to_numpy(float)
        near = fx[np.argmin(np.abs(np.linalg.norm(fx - soma, axis=1) - 2.5 * soma_r))]
        VIEWS["c118-fork"] = View(118, TEMPORAL, tuple(near), (0.25, 1.0, -0.5), 7.0,
                                  "Temporal c118, a branch point", rings=True)


# -- the movies ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Movie:
    """A knob swept over ``values`` on one view.  ``base`` sets the technique (method,
    pathway and any other option the knob needs to act); every option not named is
    the viewer's default.  ``less``/``more`` say in words what the frames at each end
    show.  ``variant`` is the technique (a preset id) the movie is for when a knob has
    one per technique (2.67.0; the method before, which Voxel remesh and Original
    share).  ``also`` names the other techniques it stands for: where the knob does
    the same to their surface (a disc-only cell's Hybrid is its Voxel remesh, and
    MeshLab's Finish remeshes any surface alike); ``tests/unit/test_help_movies.py``
    holds every technique that uses a knob to a movie built under it or standing
    for it.  The ``technique`` movie sweeps the technique picker itself: its values
    are preset ids."""

    key: str
    view: str
    values: tuple
    base: dict = field(default_factory=dict)
    less: str = ""
    more: str = ""
    labels: tuple | None = None
    variant: str | None = None
    also: tuple[str, ...] = ()


#: The technique picker's own movie: one piece of a cell under each technique.
TECHNIQUE = "technique"

V2 = {"method": "cylinder", "pathway": "voxel2"}
CC = {"method": "closedcurve"}
#: c1178 is traced with outlines and discs: the viewer loads it on Hybrid.
HY = {"method": "hybrid", "pathway": "voxel2", "pixel_size_um": 0.1}
PO = {"method": "poisson"}
#: Hybrid on a cell drawn with discs alone is its Voxel remesh, byte for byte (Temporal
#: c118, measured 2026-12-12), so the Voxel remesh movies on c118 stand for Hybrid.
SAME_ON_DISCS = ("hybrid",)
#: MeshLab's Finish remeshes whatever surface a technique built, alike.
EVERY_OTHER = ("poisson", "closedcurve", "hybrid", "original", "tube")
OR = {"method": "cylinder", "pathway": "original"}
TU = {"method": "curvemesh", "pathway": "original"}
MOVIES: tuple[Movie, ...] = (
    # Every movie was rebuilt on 2026-12-12 (2.67.0), when each technique that uses an
    # option got a movie built under it or one that stands for it.
    Movie("smooth_iterations", "c118-thin", (0, 1, 2, 5, 10), V2, also=SAME_ON_DISCS,
          less="the contour as marched", more="smoother facets; Taubin keeps the volume"),
    Movie("smooth_iterations", "c118-fork", (0, 1, 3, 5), OR, variant="original",
          less="the tubes as swept", more="MATLAB's Laplacian: smoother, and pulled in"),
    Movie("reduce_fraction", "c118-fork", (1.0, 0.3, 0.1, 0.03), V2, also=SAME_ON_DISCS,
          labels=("100%", "30%", "10%", "3%"),
          less="every triangle", more="fewer, larger triangles; the shape holds until ~10%"),
    Movie("reduce_fraction", "c118-fork", (1.0, 0.3, 0.1), OR, variant="original",
          labels=("100%", "30%", "10%"),
          less="every triangle of the ten-point rings", more="fewer triangles: the tubes go faceted sooner"),
    Movie("reduce_fraction", "c118-fork", (1.0, 0.3, 0.1), TU, variant="tube",
          labels=("100%", "30%", "10%"),
          less="every triangle of the ten-point rings", more="fewer triangles: the tubes go faceted sooner"),
    Movie("post_order", "c118-fork", ("smooth_first", "decimate_first"),
          {**V2, "reduce_fraction": 0.3}, also=SAME_ON_DISCS,
          labels=("smooth → decimate", "decimate → smooth"),
          less="smoothing on the full mesh", more="cheaper, coarser facets"),
    Movie("post_order", "c118-fork", ("smooth_first", "decimate_first"),
          {**OR, "reduce_fraction": 0.3}, variant="original",
          labels=("smooth → decimate", "decimate → smooth"),
          less="smoothing on the full mesh", more="the Laplacian on fewer vertices: a different surface"),
    Movie("voxel_smooth_um", "c118-soma", (0.0, 0.25, 0.5, 1.0, 2.0), V2, also=SAME_ON_DISCS,
          less="the literal disc stack: terraces", more="a smooth envelope; past 1 µm features soften"),
    # Join gaps µm: c1178 under Voxel remesh is three pieces without ties, tied at the
    # soma's left end (3.8 µm); under Hybrid two, tied across sections 916 to 935.
    Movie("tie_um", "c1178-left", (0.0, 20.0), V2, labels=("0 (none)", "20"),
          less="the pieces apart", more="gaps up to this wide are tied"),
    Movie("tie_um", "c1178-links", (0.0, 20.0), HY, variant="hybrid", labels=("0 (none)", "20"),
          less="the pieces apart", more="gaps up to this wide are tied"),
    Movie("voxel2_um", "c118-thin", (0.3, 0.2, 0.12, 0.08, 0.0), V2, also=SAME_ON_DISCS,
          labels=("0.3", "0.2", "0.12", "0.08", "auto"),
          less="a coarse grid: thin processes go lumpy", more="a fine grid follows the thinnest discs"),
    Movie("voxel2_faces", "c118-fork", (25_000, 60_000, 150_000, 400_000, 0), V2, also=SAME_ON_DISCS,
          labels=("25 k", "60 k", "150 k", "400 k", "no cap"),
          less="few triangles, kept where the shape bends", more="every triangle the grid made"),
    Movie("voxel2_blend_um", "c118-fork", (0.0, 0.2, 0.4, 0.8), V2, also=SAME_ON_DISCS,
          less="an exact crease where branches meet", more="a rounded fillet, the way tissue joins"),
    Movie("exact_tube_deg", "c118-fork", (0.0, 35.0, 50.0), V2, also=SAME_ON_DISCS,
          labels=("0 (round cones)", "35°", "50°"),
          less="round cones: the outer edge of every wobble",
          more="steep stretches exact to each disc, with a ring at each section"),
    Movie("tube_depth_um", "c1178-left", (0.2, 0.4, 0.8, 0.0), V2,
          labels=("0.2", "0.4", "0.8", "0 (round)"),
          less="the tubes near their stacked discs", more="off: round tubes, a radius above and below"),
    Movie("tube_depth_um", "c1178-left", (0.2, 0.4, 0.8, 0.0), HY, variant="hybrid",
          labels=("0.2", "0.4", "0.8", "0 (round)"),
          less="the tubes near their stacked discs", more="off: round tubes, a radius above and below"),
    Movie("tube_depth_um", "c1178-level", (0.0, 0.2, 0.4, 0.8), {**CC, "pixel_size_um": 0.1},
          variant="closedcurve", labels=("0 (off)", "0.2", "0.4", "0.8"),
          less="each link on its own two sections: a ribbon", more="round tubes as deep as they are wide"),
    Movie("tube_depth_um", "c1178-level", (0.0, 0.2, 0.4, 0.8), PO,
          variant="poisson", labels=("0 (off)", "0.2", "0.4", "0.8"),
          less="fitted to each link's ribbon", more="fitted to tubes as deep as they are wide"),
    Movie("pixel_size_um", "c1178-soma", (1.0, 0.5, 0.25, 0.1, 0.05), CC,
          less="a coarse raster: blocky, fast", more="a fine raster: section-by-section detail"),
    Movie("pixel_size_um", "c1178-soma", (1.0, 0.5, 0.25, 0.1), HY, variant="hybrid",
          less="the traced outlines blocky; the discs' tubes as they were",
          more="the traced outlines in section-by-section detail"),
    Movie("curve_avg_discs", "c118-fork", (0.0, 0.5, 1.0, 2.0), V2,
          less="the union of every annotated wobble", more="tubes through the discs, moved toward their neighbors"),
    Movie("curve_avg_discs", "c1178-left", (0.0, 0.5, 1.0, 2.0), HY, variant="hybrid",
          less="the union of every annotated wobble", more="tubes through the discs, moved toward their neighbors"),
    Movie("curve_avg_discs", "c118-soma", (0.0, 0.5, 1.0, 2.0), {**CC, "pixel_size_um": 0.1},
          variant="closedcurve",
          less="the stack of plates, as drawn", more="the discs moved: the staircase averaged out"),
    Movie("curve_avg_discs", "c118-fork", (0.0, 0.5, 1.0, 2.0), OR, variant="original",
          less="a tube through each disc as annotated", more="the tubes swept through the moved centers"),
    Movie("curve_avg_discs", "c118-fork", (0.0, 0.5, 1.0, 2.0), TU, variant="tube",
          less="one tube through the discs as annotated", more="the tube swept through the moved centers"),
    Movie("curve_avg_discs", "c1178-left", (0.0, 0.5, 1.0, 2.0), PO, variant="poisson",
          less="fitted to the discs as annotated", more="fitted to the moved discs"),
    Movie("curve_avg_paths", "c1178-soma", (0.0, 0.1, 0.25, 0.5, 1.0), {**CC, "pixel_size_um": 0.1},
          less="the traced outlines' staircase", more="the outlines moved along their chain: smoothed"),
    Movie("curve_avg_paths", "c1178-left", (0.0, 0.25, 0.5, 1.0), HY, variant="hybrid",
          less="the outlines as traced", more="the outlines moved along their chain, then joined to the discs"),
    Movie("curve_avg_paths", "c1178-left", (0.0, 0.25, 0.5, 1.0), PO, variant="poisson",
          less="fitted to the outlines as traced", more="fitted to the moved outlines"),
    Movie("surface_smooth_um", "c1178-wall", (0.0, 0.1, 0.25, 0.5, 1.0), {**CC, "pixel_size_um": 0.1},
          less="the surface as the method drew it: a pixel-wide grain",
          more="the grain smoothed, the traced steps kept; from ~0.65 µm at this Outline detail, no further"),
    Movie("surface_smooth_um", "c118-fork", (0.0, 0.25, 0.5, 1.0), {**V2, "exact_tube_deg": 35.0},
          variant="voxel2", also=SAME_ON_DISCS,
          less="with Exact tubes at 35°: a ring at each section", more="the sharpest creases softened; each hull's bulge stays"),
    Movie("surface_smooth_um", "c1178-wall", (0.0, 0.25, 0.5, 1.0), HY, variant="hybrid",
          less="the surface as built", more="smoothed; the traced steps kept"),
    Movie("surface_smooth_um", "c118-fork", (0.0, 0.25, 0.5, 1.0), OR, variant="original",
          less="the Laplacian's surface", more="little more: it is smooth already"),
    Movie("surface_smooth_um", "c118-fork", (0.0, 0.25, 0.5, 1.0), TU, variant="tube",
          less="the tube as swept: its only smoothing", more="the ten-point rings rounded"),
    Movie("surface_smooth_um", "c1178-wall", (0.0, 0.25, 0.5, 1.0), PO, variant="poisson",
          less="the solve's surface, decimated", more="what the decimation left, smoothed"),
    Movie("curve_links_um", "c1178-links", (0.0, 1.0, 3.0), {**CC, "pixel_size_um": 0.1},
          labels=("0 (straight)", "1", "3"),
          less="a straight band from disc to disc", more="long links curve through the chain"),
    Movie("curve_links_um", "c1178-links", (0.0, 1.0, 3.0), PO, variant="poisson",
          labels=("0 (straight)", "1", "3"),
          less="fitted to straight bands", more="fitted to links curved through the chain"),
    # Outline blur (2.74.0): the soma's traced wall close up, where the box's mean of
    # three sections rounds every step and none leaves each section's outline standing.
    Movie("curve_blur", "c1178-wall", ("box", "plane", "none"), {**CC, "pixel_size_um": 0.05},
          labels=("across 3 sections", "within each section", "none"),
          less="each outline averaged with the sections either side: smooth, off the tracing",
          more="each outline through its own section, as traced: a step at every section"),
    Movie("curve_tie_um", "c1178-ties", (0.0, 1.0, 5.0), {**CC, "pixel_size_um": 0.25},
          less="separate bodies stay apart", more="bodies this close are joined"),
    Movie("curve_bridge_um", "c774-skip", (0.0, 1.0), {**CC, "pixel_size_um": 0.1},
          labels=("0 (none)", "1"),
          less="a skipped section is a gap: the outlines either side stay apart",
          more="a skip this short is filled between the outlines either side"),
    Movie("curve_bridge_um", "c774-hybrid", (0.0, 1.0), HY, variant="hybrid",
          labels=("0 (none)", "1"),
          less="the traced outlines end; the discs carry on",
          more="the outlines blended across the sections drawn with discs"),
    Movie("curve_bridge_um", "c774-skip", (0.0, 1.0), PO, variant="poisson",
          labels=("0 (none)", "1"),
          less="lids either side of the skipped section", more="no lids: the solve carries the surface across"),
    # Follow links µm (2.62.0, asked for 2026-12-12): c1178's two disc links across the
    # 22 untraced sections 916 to 935, 1.98 µm in Z, the longest of its skips; any setting
    # under 1.98 drops them as 0 does here.  Hybrid follows only links between traced
    # outlines: RPC1 c2628's across sections other branches occupy.
    Movie("curve_link_bridge_um", "c1178-links", (0.0, 5.0), {**CC, "pixel_size_um": 0.1},
          labels=("0 (none)", "5"),
          less="a link across untraced sections is not drawn: the process stops either side",
          more="each link drawn through the untraced sections, joining the pieces"),
    Movie("curve_link_bridge_um", "c2628-link", (0.0, 5.0), {**HY, "pixel_size_um": 0.25},
          variant="hybrid", labels=("0 (none)", "5"),
          less="the outlines either side of the link stay apart", more="the link followed through the sections between"),
    Movie("curve_link_bridge_um", "c1178-links", (0.0, 5.0), PO, variant="poisson",
          labels=("0 (none)", "5"),
          less="nothing fitted across the untraced sections: separate pieces",
          more="the links' circles fitted through them, joining the pieces"),
    # Screened Poisson (2.55.0): its finest cell, its fit to the annotations, its triangles.
    Movie("poisson_um", "c1178-left", (0.4, 0.2, 0.1, 0.0), PO,
          labels=("0.4", "0.2", "0.1", "0 (automatic)"),
          less="coarse cells: thin processes rounded or lost", more="cells sized to the thinnest processes"),
    Movie("poisson_weight", "c1178-level", (0.0, 1.0, 4.0, 16.0), PO,
          labels=("0 (unscreened)", "1", "4", "16"),
          less="averaged: thin processes thinned or broken", more="held to the outlines, their steps kept as ridges"),
    Movie("poisson_faces", "c1178-wall", (50_000, 200_000, 1_000_000, 0), PO,
          labels=("50,000", "200,000", "1,000,000", "0 (no cap)"),
          less="few triangles: facets", more="every triangle the solver drew"),
    # Finish (2.57.0): MeshLab's two remeshes of any technique's surface; its Poisson
    # finish is retired with the Voxel remesh + MeshLab Poisson technique.
    Movie("meshlab", "c118-fork", ("none", "isotropic", "qem"), V2, also=EVERY_OTHER,
          labels=("none", "isotropic", "quadric"),
          less="the technique's own triangles", more="the same surface, its triangles remade by MeshLab"),
    Movie("meshlab_edge_um", "c118-fork", (0.1, 0.25, 0.5), {**V2, "meshlab": "isotropic"},
          also=EVERY_OTHER, less="short edges: many triangles", more="long edges: few triangles"),
    Movie("meshlab_fraction", "c118-fork", (0.05, 0.25, 0.6), {**V2, "meshlab": "qem"},
          also=EVERY_OTHER, labels=("5%", "25%", "60%"), less="few triangles kept", more="most triangles kept"),
    # The technique picker: the soma's top, traced outlines below and discs above, under
    # each of the six at its defaults.
    Movie(TECHNIQUE, "c1178-top", tuple(p.id for p in APP_PRESETS), {},
          labels=tuple(technique_name(p) for p in APP_PRESETS),
          less="Voxel remesh: one smooth surface over the discs",
          more="Tube: MATLAB's tubes, overlapping where outlines were traced"),
)


def _movie_id(movie: Movie) -> str:
    return movie.key if movie.variant is None else f"{movie.key}@{movie.variant}"


# -- building ---------------------------------------------------------------------------------
def _options(movie: Movie, value) -> tuple[str, int, float, float, dict]:
    """``_build_geometry``'s arguments for one frame: the viewer's defaults, the
    technique's base, the knob at ``value``."""
    opts: dict[str, Any] = {k: v for k, v in app_defaults().items()
                            if field_by_key(k).scope == "geometry"}
    opts.update(movie.base)
    if movie.key == TECHNIQUE:
        # A frame per technique: the preset's method, pathway and own settings.
        preset = preset_by_id(value)
        opts.update({"method": preset.method, "pathway": preset.pathway, **preset.set})
    else:
        opts[movie.key] = value
    method = str(opts.pop("method"))
    passes = int(opts.pop("smooth_iterations"))
    reduce = float(opts.pop("reduce_fraction"))
    pixel = float(opts.pop("pixel_size_um"))
    # A closed-curve raster the viewer seeds per cell (0.25 um for a whole cell) unless
    # the movie names one.
    if "pixel_size_um" not in movie.base and movie.key != "pixel_size_um":
        pixel = 0.25
    return method, passes, reduce, pixel, opts


def _crop(mesh, view: View) -> tuple[np.ndarray, np.ndarray]:
    lo, hi = view.box()
    v = np.asarray(mesh.vertices, dtype=float)
    f = np.asarray(mesh.faces, dtype=np.int64)
    inside = ((v >= lo) & (v <= hi)).all(axis=1)
    keep = inside[f].any(axis=1)
    f = f[keep]
    used = np.unique(f)
    remap = np.full(len(v), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return v[used].astype(np.float32), remap[f].astype(np.uint32)


def _rings(neuron, view: View) -> np.ndarray:
    """Each disc in view as a 48-point ring in its section plane, ``(n, 48, 3)``."""
    lo, hi = view.box()
    nodes = neuron.get_cell_nodes()
    discs = nodes[nodes["TypeCode"] == 1]
    c = discs[["Xum", "Yum", "Zum"]].to_numpy(float)
    r = discs["Rum"].to_numpy(float)
    sel = np.flatnonzero(((c >= lo) & (c <= hi)).all(axis=1))
    # At most RINGS of them, evenly through the section order: a soma drawn every
    # section is a solid wall of rings.
    sel = sel[np.argsort(c[sel, 2], kind="stable")]
    if len(sel) > RINGS:
        sel = sel[np.linspace(0, len(sel) - 1, RINGS).round().astype(int)]
    t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ring = np.stack([np.cos(t), np.sin(t), np.zeros_like(t)], axis=1)
    return (c[sel, None, :] + r[sel, None, None] * ring[None]).astype(np.float32)


def build_frames(service: SbfsemService, movie: Movie, work: Path) -> list[dict]:
    view = VIEWS[movie.view]
    service.load_neuron(view.cell, view.volume, live_registration=False,
                        section_corrections=False, include_synapses=False)
    neuron = service.neuron(view.cell, view.volume)
    truth = annotation_ground_truth(neuron)
    frames = []
    for i, value in enumerate(movie.values):
        method, passes, reduce, pixel, opts = _options(movie, value)
        t0 = time.time()
        mesh = service._build_mesh(neuron, method, passes, reduce, pixel, opts)
        seconds = time.time() - t0
        dev = annotation_deviation(mesh, *truth, samples=20_000) if not mesh.is_empty else None
        v, f = _crop(mesh, view)
        stem = f"{_movie_id(movie)}-{i}".replace("@", "_")
        (work / f"{stem}.v").write_bytes(v.tobytes())
        (work / f"{stem}.f").write_bytes(f.tobytes())
        frame = {"value": value, "stem": stem, "faces": int(len(mesh.faces)),
                 "seconds": round(seconds, 1),
                 "deviation_um": round(float(dev.mean_um), 3) if dev is not None else None}
        log.info("%s = %s: %s faces, %.1f s, %s um", _movie_id(movie), value, f"{len(mesh.faces):,}",
                 seconds, frame["deviation_um"])
        frames.append(frame)
    if view.rings:
        (work / f"{_movie_id(movie).replace('@', '_')}-rings.v").write_bytes(_rings(neuron, view).tobytes())
    return frames


# -- drawing ----------------------------------------------------------------------------------
PAGE = """<!doctype html><meta charset="utf-8"><body style="margin:0;background:%(bg)s">
<canvas id="c"></canvas>
<script type="module">
import * as THREE from '/static/vendor/three/three.module.min.js';
const W = %(w)d, H = %(h)d, DPR = %(dpr)d;
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true,
                                           preserveDrawingBuffer: true });
renderer.setPixelRatio(DPR);
renderer.setSize(W, H);
renderer.setClearColor('%(bg)s');
async function buffer(url, Type) {
  const res = await fetch(url);
  if (!res.ok) return null;
  return new Type(await res.arrayBuffer());
}
window.draw = async (spec) => {
  const scene = new THREE.Scene();
  scene.add(new THREE.AmbientLight(0xffffff, 0.9));
  const camDir = new THREE.Vector3(...spec.looking).normalize();
  const up = new THREE.Vector3(0, 0, 1);
  const half = spec.width / 2;
  const cam = new THREE.OrthographicCamera(-half, half, half * H / W, -half * H / W, -1000, 1000);
  const center = new THREE.Vector3(...spec.center);
  cam.position.copy(center).addScaledVector(camDir, -200);
  cam.up.copy(up);
  cam.lookAt(center);
  const key = new THREE.DirectionalLight(0xffffff, 2.2);
  key.position.copy(cam.position).add(new THREE.Vector3(0, 0, 120)).add(new THREE.Vector3().crossVectors(camDir, up).multiplyScalar(80));
  const fill = new THREE.DirectionalLight(0xffffff, 1.1);
  fill.position.copy(cam.position).add(new THREE.Vector3(0, 0, -60));
  scene.add(key, fill);
  const v = await buffer('/movie/' + spec.stem + '.v', Float32Array);
  const f = await buffer('/movie/' + spec.stem + '.f', Uint32Array);
  if (v && f && f.length) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(v, 3));
    g.setIndex(new THREE.BufferAttribute(f, 1));
    g.computeVertexNormals();
    const surface = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({
      color: '%(surface)s', roughness: 0.55, metalness: 0.0, side: THREE.DoubleSide,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 }));
    // The wireframe as the viewer draws it, faded where its triangles are only a few
    // pixels across in this frame (a whole soma's): there it would hide the surface.
    let edge = 0, n = Math.min(f.length / 3, 20000);
    for (let i = 0; i < n; i += 1) {
      const a = f[3 * i] * 3, b = f[3 * i + 1] * 3;
      edge += Math.hypot(v[a] - v[b], v[a + 1] - v[b + 1], v[a + 2] - v[b + 2]);
    }
    const px = (edge / Math.max(n, 1)) * W / spec.width;
    const wire = new THREE.Mesh(g, new THREE.MeshBasicMaterial({
      color: '%(wire)s', wireframe: true, transparent: true,
      opacity: Math.min(0.5, Math.max(0.06, (px - 1.5) / 8)) }));
    scene.add(surface, wire);
  }
  if (spec.rings) {
    const r = await buffer('/movie/' + spec.rings + '-rings.v', Float32Array);
    if (r && r.length) {
      const pts = [];
      for (let i = 0; i < r.length / 3; i += 48) {
        for (let k = 0; k < 48; k += 1) {
          const a = (i + k) * 3, b = (i + (k + 1) %% 48) * 3;
          pts.push(r[a], r[a + 1], r[a + 2], r[b], r[b + 1], r[b + 2]);
        }
      }
      const lg = new THREE.BufferGeometry();
      lg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      scene.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({
        color: 0x6fd3ff, transparent: true, opacity: 0.55, depthTest: false })));
    }
  }
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL('image/png');
};
window.ready = true;
</script>"""


class _Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, work: Path, **kwargs):
        self.work = work
        super().__init__(*args, directory=str(ROOT / "src" / "sbfsem_web"), **kwargs)

    def translate_path(self, path):
        if path.startswith("/movie/"):
            return str(self.work / path[len("/movie/"):].split("?")[0])
        return super().translate_path(path)

    def log_message(self, *args):  # quiet
        pass


def render(movies: list[tuple[Movie, list[dict]]], work: Path, chrome_path: str | None) -> None:
    from PIL import Image

    (work / "page.html").write_text(PAGE % {"bg": BACKGROUND, "w": FRAME_W, "h": FRAME_H, "dpr": DPR,
                                            "surface": SURFACE, "wire": WIRE}, encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Handler, work=work))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page = Chrome(find_chrome(chrome_path), width=FRAME_W + 40, height=FRAME_H + 40)
    try:
        page.send("Page.navigate", url=f"http://127.0.0.1:{server.server_port}/movie/page.html")
        if not page.wait_for("window.ready === true", 60):
            raise RuntimeError("the drawing page did not start")
        manifest = json.loads((OUT / "movies.json").read_text(encoding="utf-8")) \
            if (OUT / "movies.json").exists() else {}
        for movie, frames in movies:
            view = VIEWS[movie.view]
            movie_id = _movie_id(movie)
            images = []
            for frame in frames:
                spec = {"stem": frame["stem"], "center": view.center, "looking": view.looking,
                        "width": view.width_um,
                        "rings": movie_id.replace("@", "_") if view.rings else None}
                url = page.ev(f"window.draw({json.dumps(spec)})", wait=True)
                images.append(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB"))
            w, h = images[0].size
            sheet = Image.new("RGB", (w * len(images), h))
            for i, im in enumerate(images):
                sheet.paste(im, (i * w, 0))
            name = f"{movie_id.replace('@', '_')}.webp"
            sheet.save(OUT / name, "WEBP", quality=WEBP_QUALITY, method=6)
            manifest[movie_id] = {
                "key": movie.key, "variant": movie.variant, "image": name, "frames": len(frames),
                "width": FRAME_W, "height": FRAME_H, "view": view.name,
                "values": list(movie.values),
                "faces": [fr["faces"] for fr in frames], "seconds": [fr["seconds"] for fr in frames],
                "deviation_um": [fr["deviation_um"] for fr in frames],
                **_words(movie),
            }
            log.info("wrote %s (%d frames, %d KB)", name, len(frames), (OUT / name).stat().st_size // 1024)
        (OUT / "movies.json").write_text(json.dumps(dict(sorted(manifest.items())), indent=1,
                                                    ensure_ascii=False) + "\n", encoding="utf-8")
    finally:
        page.close()
        server.shutdown()


def _label(value) -> str:
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _built_under(movie: Movie):
    """The app's technique the frames were built under (2.57.0; method and pathway
    before, which the panel no longer shows)."""
    preset = match_preset({**app_defaults(), **movie.base})
    if preset is None:
        raise ValueError(f"{_movie_id(movie)} is built under a technique the app does not offer")
    if movie.variant is not None and movie.variant != preset.id:
        raise ValueError(f"{_movie_id(movie)} is built under {preset.id}, not its variant")
    return preset


def _technique(movie: Movie) -> str:
    """What the caption names: the technique the frames were built under, as the
    help names it; every technique for the picker's own movie."""
    if movie.key == TECHNIQUE:
        return "each technique at its defaults"
    return technique_name(_built_under(movie))


def _techniques(movie: Movie) -> list[str]:
    """The techniques the movie stands for: the one it was built under, then ``also``."""
    if movie.key == TECHNIQUE:
        return []
    ids = [_built_under(movie).id, *movie.also]
    for i in ids:
        preset_by_id(i)  # a name that is not a technique fails here
    return ids


def _words(movie: Movie) -> dict[str, Any]:
    """What the manifest says of a movie besides its frames."""
    ids = _techniques(movie)
    return {"less": movie.less, "more": movie.more, "technique": _technique(movie),
            "techniques": ids, "technique_names": [technique_name(preset_by_id(i)) for i in ids],
            "label": _movie_label(movie),
            "labels": list(movie.labels) if movie.labels else [_label(v) for v in movie.values]}


def _movie_label(movie: Movie) -> str:
    return "Technique" if movie.key == TECHNIQUE else field_by_key(movie.key).label


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("keys", nargs="*", help="movies to build (an option key, or key@technique)")
    parser.add_argument("--list", action="store_true", help="list the movies and exit")
    parser.add_argument("--chrome", help="Chrome for Testing's binary")
    parser.add_argument("--texts", action="store_true",
                        help="rewrite the manifest's words and labels from MOVIES, building nothing")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("sbfsem").setLevel(logging.ERROR)
    if args.list:
        for movie in MOVIES:
            print(f"{_movie_id(movie):24s} {movie.view:12s} {movie.values}")
        return 0
    if args.texts:
        path = OUT / "movies.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for movie in MOVIES:
            entry = manifest.get(_movie_id(movie))
            if entry is None:
                continue
            entry.update(_words(movie))
        path.write_text(json.dumps(dict(sorted(manifest.items())), indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        return 0
    wanted = [m for m in MOVIES if not args.keys or _movie_id(m) in args.keys or m.key in args.keys]
    if not wanted:
        parser.error(f"no movie named {args.keys}")
    OUT.mkdir(parents=True, exist_ok=True)
    service = SbfsemService(offline=False)
    try:
        _discover_views(service)
        with tempfile.TemporaryDirectory(prefix="help-movies-") as tmp:
            work = Path(tmp)
            built = []
            for movie in wanted:
                if movie.view not in VIEWS:
                    log.warning("no view %s: %s skipped", movie.view, _movie_id(movie))
                    continue
                built.append((movie, build_frames(service, movie, work)))
            render(built, work, args.chrome)
    finally:
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
