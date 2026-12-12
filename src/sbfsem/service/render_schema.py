"""Every render option, declared once.

A render knob has a name, a default, a range, a label, a help text, a place in
the panel and rules for when it applies.  Until this module those facts were
copied by hand into eleven lists (four on the server, seven in the browser)
that agreed on every value and disagreed on which options each one named.  Now
they are declared here and everything else is checked against, or generated
from, this one list:

* ``src/sbfsem_web/static/js/render-schema.js`` is generated from it
  (``python -m sbfsem.service.render_schema > src/sbfsem_web/static/js/render-schema.js``)
  and the browser's option defaults, bounds, form and presets are built from
  that file.  A test fails when the shipped file is not the generator's output.
* The four server declarations stay hand-written -- ``mesh_params`` and
  ``_geometry_options`` in ``sbfsem_web/api/routes.py``, ``MeshOptionsBody``
  there, and ``SbfsemService.MESH_OPTION_DEFAULTS`` -- and
  ``tests/unit/test_render_schema.py`` introspects all four against this list:
  keys, defaults, bounds and patterns.  A knob added to one and not the others
  fails there, naming it.  (A cell's attached render, ``AttachedRenderBody``,
  is ``MeshOptionsBody`` plus the four ``view`` options the mesh route also
  takes, and is checked against the ``mesh`` wire the same way.)
* ``tests/fixtures/render_visibility.json`` is :func:`visibility_cases`: which
  fields hide and grey out for every method, pathway and MeshLab mode
  (``python -m sbfsem.service.render_schema --fixture >
  tests/fixtures/render_visibility.json``).  The node tests check the
  browser's evaluator against it, so the two cannot drift.

To add a knob: add its :class:`Field` here (in the order of the browser's
``DEFAULT_RENDER``), add it to the server declarations that carry it, add it to
``PANEL_SLOTS`` if it has a control, regenerate the JS and the fixture, and run
the tests.

The named techniques (:data:`PRESETS`) are declared here too: the render bar's
picker, every Render compare pane's picker and ``sbfsem-measure``'s
``--technique`` names are one list.

Two defaults differ between the library and the app on purpose (CLAUDE.md
ground rule 1): the bare API keeps the MATLAB-faithful ``original`` pathway and
the app starts on ``voxel2``; and the app joins a Closed curve surface's
separate bodies up to 5 um apart (``curve_tie_um``, the user's choice on
2026-10-16), where the library and the API join none.  A test fails on a third.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

__all__ = [
    "MOST_ACCURATE",
    "FIELDS",
    "FAMILIES",
    "LEVELS",
    "PANEL_LAYOUT",
    "PANEL_SLOTS",
    "PATHWAYLESS_METHODS",
    "APP_PRESETS",
    "PRESETS",
    "REQUIRES",
    "STEPS",
    "Field",
    "FieldState",
    "OptionRow",
    "Preset",
    "api_defaults",
    "app_defaults",
    "applies_text",
    "describe_options",
    "field_by_key",
    "field_state",
    "help_for",
    "match_preset",
    "most_accurate",
    "option_text",
    "fixture_source",
    "js_source",
    "preset_by_id",
    "technique_name",
    "technique_table",
    "techniques_of",
    "visibility_cases",
]


class _Same:
    """Marks "the app uses the API default" (``None`` is a real default)."""

    def __repr__(self) -> str:
        return "SAME"


SAME = _Same()

#: What a control that needs an optional server feature says when the server
#: lacks it.  Keyed by ``Field.requires``; the context flag is ``<name>Off``.
REQUIRES: dict[str, str] = {
    "meshlab": 'This server does not have pymeshlab installed (pip install "sbfsem[meshlab]")',
}


@dataclass(frozen=True, eq=False)
class Field:
    """One render option.

    ``kind`` is how it is edited and read: ``enum`` (a select over ``choices``),
    ``int`` / ``float`` (a number box), ``percent`` (a slider with a percent
    readout), ``numchoice`` (a box a number is typed into, with a list of
    named sizes beside it: any value in range, listed or not), ``optfloat`` (a
    number box where blank means none) or ``bool``.

    ``min``/``max`` are the browser's clamp and its controls' bounds;
    ``server`` says what the routes accept when that differs (a ``gt`` bound,
    or a wider range); ``step`` is the number box's step (``None`` leaves the
    browser's default).

    ``show`` hides the field unless every listed option holds one of the
    allowed values.  ``inert`` is a list of rules, each ``{"when": {option:
    (values...)}, "why": reason}``: the field is greyed (and its help prefixed
    with the reason) for the first rule whose options all hold one of their
    values, because the build ignores it then.
    """

    key: str
    kind: str
    label: str
    default: Any
    help: str = ""
    app_default: Any = SAME
    min: float | None = None
    max: float | None = None
    step: float | None = None
    server: tuple[tuple[str, float], ...] | None = None
    #: The server validates this enum with a ``^(a|b)$`` pattern over ``choices``.
    server_enum: bool = False
    choices: tuple[tuple[Any, str], ...] = ()
    #: ``strip`` (the render panel's row), ``more`` (its More menu) or ``None``.
    slot: str | None = None
    show: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    inert: tuple[Mapping[str, Any], ...] = ()
    #: Part of a technique's tuning: saved with "Save technique defaults".
    tune: bool = False
    #: ``geometry`` changes the surface; ``view`` is clipping/coloring, applied
    #: to a mesh after it is built and never part of what two panes compare.
    scope: str = "geometry"
    #: Which server declarations carry it: ``mesh`` (``mesh_params`` and
    #: ``render_mesh``), ``export`` (``_geometry_options``), ``body``
    #: (``MeshOptionsBody``) and ``facade`` (``MESH_OPTION_DEFAULTS``).
    wire: tuple[str, ...] = ()
    #: The legacy element ids the main panel keeps: ``wrapper``, ``control``,
    #: and ``out`` / ``side`` / ``menu`` (a ``numchoice``'s list of sizes) where
    #: the field has a second element.
    ids: Mapping[str, str] = field(default_factory=dict)
    ui: bool = True
    ui_reason: str = ""
    #: Another field this one's control also edits (Clip IPL carries keep_above).
    companion: str | None = None
    placeholder: str | None = None
    #: An optional server feature (``REQUIRES``) the control is disabled without.
    requires: str | None = None
    #: In the browser's ``DEFAULT_RENDER`` (everything but the API-only ``clip_z``).
    in_render: bool = True
    #: Set by the technique pickers, never by hand (Method and Pathway, 2.57.0): the
    #: control is built, so the form reads and writes it, and never shown.
    carried: bool = False
    #: Choices the API still accepts and the app no longer offers (2.57.0): the
    #: browser's select leaves them out, and ``normalizeRender`` reads them as
    #: what the app builds instead.  The server's pattern keeps them.
    retired_choices: tuple[Any, ...] = ()
    #: What the option does under one technique, where that differs from ``help``:
    #: ``{technique id: paragraph}`` (2.67.0).  The hover help shows the paragraph of
    #: the technique the panel is set to after the general text (:func:`help_for`), so
    #: it says what the option does to the surface being built, and stays short
    #: enough for its movie.
    help_by: Mapping[str, str] = field(default_factory=dict)
    #: A drawing for the hover help (``helpfigures.js``), for an option no movie shows.
    figure: str | None = None
    #: A choice listed only from a level of the 3D render's panel up (an index into
    #: ``LEVELS``): ``((value, level), ...)``; every other choice is listed at every
    #: level.  Outline detail's 0.0125 um is Expert's (2.71.0).
    choice_levels: tuple[tuple[Any, int], ...] = ()

    def app_value(self) -> Any:
        return self.default if self.app_default is SAME else self.app_default

    def server_bounds(self) -> tuple[tuple[str, float], ...]:
        """The routes' bounds: ``server`` if given, else ``[min, max]`` inclusive."""
        if self.server is not None:
            return self.server
        if self.min is not None and self.max is not None:
            return (("ge", self.min), ("le", self.max))
        return ()

    def server_pattern(self) -> str | None:
        if not self.server_enum:
            return None
        return "^(" + "|".join(str(value) for value, _ in self.choices) + ")$"

    def to_js(self) -> dict[str, Any]:
        """The browser's copy: camelCase keys, whole floats as integers."""
        return _plain({
            "key": self.key, "kind": self.kind, "label": self.label, "help": self.help,
            "default": self.default,
            "appDefault": None if self.app_default is SAME else self.app_default,
            "hasAppDefault": self.app_default is not SAME,
            "min": self.min, "max": self.max, "step": self.step,
            "server": [list(b) for b in self.server_bounds()],
            "choices": [list(c) for c in self.choices if c[0] not in self.retired_choices],
            "retiredChoices": list(self.retired_choices),
            "choiceLevels": [list(c) for c in self.choice_levels],
            "carried": self.carried,
            "slot": self.slot,
            "show": {k: list(v) for k, v in self.show.items()},
            "inert": [
                {"when": {k: list(v) for k, v in rule["when"].items()}, "why": rule["why"]}
                for rule in self.inert
            ],
            "tune": self.tune, "scope": self.scope, "wire": list(self.wire),
            "ids": dict(self.ids), "ui": self.ui, "uiReason": self.ui_reason,
            "companion": self.companion, "placeholder": self.placeholder,
            "requires": self.requires, "inRender": self.in_render,
            "helpBy": dict(self.help_by), "applies": applies_text(self), "figure": self.figure,
        })


def _plain(value: Any) -> Any:
    """Whole floats as ints (JSON would print ``20.0``), recursively."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


# -- the help texts ---------------------------------------------------------
# Moved verbatim from the render panel's markup (index.html) by script, and
# the panel is now generated from them.
_HELP: dict[str, str] = {
    "method": (
        "How the surface is built from the annotations. Cylinder (Line3) fits a tangent frame per annotation and aligns each ring — the most faithful, and about 25x the work of Tube. Tube sweeps a variable-radius tube along the centerline. Closed curve rasterizes traced outlines into a voxel grid and runs marching cubes; a cell's discs join in as circles of their own radius, with the links between them (all of it, for a cell traced only with discs). Hybrid draws the traced outlines and the discs as one surface: the outlines join the discs' Voxel remesh field (Inferior c1178: 5 separate sheets became 1, its disc-drawn soma top no longer a shell of its own sitting on the traced soma). A blood vessel's discs are swept as tubes instead and laid beside its outlines, the field's work over a vessel's extent being minutes where tubes take seconds. Screened Poisson (Kazhdan and Hoppe 2013) reads the same annotations as Closed curve — traced outlines, and each disc as its circle with its links — as points on the surface, each facing out, and fits one watertight surface held to the points rather than averaged over them, on an octree that is fine only where the annotations are: thin processes keep their width and the soma costs no more than its surface. Disc, traced and mixed cells take the same three settings. RPC1 c262 (traced and disc processes 0.1 to 0.5 µm across): 0.026 µm from the annotations in 6 pieces, where Closed curve at 0.25 µm is 0.201 in 84, Hybrid 0.139 and Voxel remesh 0.260; Inferior c1178: 0.071 in one, Voxel remesh 0.593. It takes longer: about 20 s for either here."
    ),
    "pathway": (
        "How the surface is built and finished, measured on c1178 (soma faceting = mean angle between neighboring faces; volume against the analytic lofted-cone value of 13,563 µm³).\n"
        "\n"
        "Original — what MATLAB did, and the default of the Python library and the bare API. Fixed 10 vertices per ring and a full-weight Laplacian smoother. 37° faceting, 63% of the volume, 4 s.\n"
        "\n"
        "Adaptive ring + Taubin — ring vertices scale with radius, and Taubin smooths without collapsing. 20° faceting, 106% volume, 4 s, twice the triangles.\n"
        "\n"
        "Voxel remesh orig — thick segments are rebuilt from a distance field that reads each annotation the way it was drawn: a disc in its section plane, not a sphere. Runs of stacked discs (somas, thick trunks) are lofted so the surface passes through every disc; genuine tube steps stay capsules. Soma faceting drops from ~34–37° to ~3°, the body ends exactly where the annotations end, and the field reconstructs analytic test shapes to under 1%. About the same build time as Original (0.90–0.96 of it, CPU time on c1178, c21768 and c10912) and ~1.5–3× the triangles. Only segments at least 1.5 µm across are remeshed.\n"
        "\n"
        "Voxel remesh (this viewer's default) — the same disc-loft fields for the thick bodies as Voxel remesh orig, plus every thin stretch as an exact round-cone field, all contoured together on ONE whole-cell grid at dendrite resolution (about two voxels across the thinnest 2% of annotations). One surface: a dendrite leaving the soma is part of the soma's sheet instead of a separate tube pushed into it, so a wireframe or a translucent material shows one object (c106 went from 27 separate pieces to 1). Same deviation from the annotations as Voxel remesh orig; several times the build time and up to the face cap in triangles.\n"
        "\n"
        "Convolution surface — a published implicit-surface method (Frontiers in Neuroinformatics 2022): a finitely supported quartic kernel is integrated along every skeleton segment with a weight that makes a straight neurite reproduce its own radius, the contributions are summed, and the surface is the level set of the sum. Superposition blends branch points and the soma into crease-free junctions where the voxel pathways meet at an exact intersection curve; it also rounds the soma over a two-radius kernel and tapers neurite ends. Whole-cell grid like Voxel remesh; the most expensive of the three because a soma's kernels reach two radii out.\n"
        "\n"
        "Ultraliser (voxelized proxies) — the Blue Brain pipeline for watertight neuron meshes (Abdellah et al. 2023): proxy geometry (round cones between annotations, plus either our disc-loft soma or an icosphere of the soma's mean radius) is voxelized to an inside/outside grid, contoured, then smoothed with a Laplacian pass that re-inflates to protect thin parts, and coarsened. The half-voxel staircase of the binary grid is what the smoothing removes; its own default resolution is 0.2 µm (set Fine voxel to 0.2 to see it), ours sizes the grid from the annotations."
    ),
    "smooth_iterations": (
        "How many smoothing passes go over the finished mesh, before its triangles are counted down. What a pass does is the technique's own: a volume-keeping Taubin pass under Voxel remesh and Hybrid, MATLAB's Laplacian under Original."
    ),
    "reduce_fraction": (
        "Keeps this share of the mesh's triangles and collapses the rest. The shape barely changes; what shrinks is the download and how much your graphics card has to draw. A 10,000-annotation cell is 829,000 triangles at 100% and 249,000 at 30%. Try 30% when a cell is slow to appear or you are showing several at once."
    ),
    "pixel_size_um": (
        "The voxel the traced outlines are rasterized at, in microns: pick a size from the list beside the box or type one from 0.005 to 1 µm (Enter or leaving the box sets it; anything else goes back to what was there). Halving it doubles the voxel faces in the sections' planes and quadruples those between sections: for a cone pedicle, 0.10 µm takes under a second where 0.025 µm takes ten.\n"
        "\n"
        "The chip at the end of the row estimates the build for the selected cells as you choose: triangles, the server's memory and seconds (hover it for the reasoning). Amber is a long wait or a large share of the server's memory; red is a size past a limit, with the finest size that fits. A size too fine for a cell (more than 300 million raster voxels, more voxel faces than the server's memory for builds holds, more memory than the server gives a build, or a mesh too large for the browser) is built at the finest size that fits that cell, and a notice says which cell got which size. Closed curve may have up to 20 million voxel faces where the server's memory holds them (Hybrid 10 million); joining bodies keeps it at 10 million.\n"
        "\n"
        "Expert lists 0.0125 µm: under Closed curve with Join gaps off, for a whole traced cell, minutes of the server and most of its memory (RC1 c9025, measured on the server: 18.9 million triangles in 96 s, the server at 4.3 GB at its peak, 340 MB to download). Apply asks first for a build that needs more than half the server's memory, and says what the server is building; such a build waits until the server and its machine have the memory free, and other renders wait while it runs. Build them when the server is quiet."
    ),
    "curve_blur": (
        "How the raster of outlines and discs is averaged before the surface is drawn through it. Across 3 sections is MATLAB's (smooth3, a 3×3×3 box): each voxel is the mean of its own section and the sections above and below, so each outline is drawn as the mean of three, an outline that overlaps neither neighbor's is averaged away, and a process under about a pixel and a half in radius breaks into beads (Join gaps mends them). Within each section averages only the pixel steps in the section's plane: each section's outline stands through its own section, with a step where the next differs. None draws the raster as traced: each outline to within half a pixel, with a step at every section and every pixel.\n"
        "\n"
        "No annotation moves under any of them. Measured at Outline detail 0.05 µm, as the mean distance from the traced outlines to the surface and the outlines with a point more than 0.25 µm off, across 3 sections, within each section and none: RC1 c9025 0.051 µm and 378, 0.028 and 67, 0.018 and 0; RPC1 c2628 0.055 and 654, 0.032 and 149, 0.018 and 1; Inferior c16137, mostly discs, 0.057 and 10, 0.018 and 1, 0.017 and 1. Without the box the surface has 10 to 31 % more triangles (the cost chip counts them) and builds in about the same time; within each section has 3 to 5 times the box's creases, none 9 to 19 times. Most accurate's Screened Poisson is the closest smooth surface (c9025 0.018 µm); None is as close, steps and all."
    ),
    "voxel_smooth_um": (
        "Strength of the smoothing that turns the literal stack of annotated discs into a smooth outer envelope, in microns at a 5 µm body; larger bodies scale it up proportionally (a 10.9 µm soma gets about 1.1 µm at the default 0.5), because annotators' radius steps grow with the body. 0 shows the literal annotations, terraces and all; past about 1 genuine small features start to soften; 2 is deliberately too far."
    ),
    "tie_um": (
        "One cell should be one visual body, but Viking holds branches nobody ever linked (c1178 has seven), and a field can leave a thin process a hair from the rest. Any gap up to this many microns is closed with a 0.25 µm tie wire along the shortest crossing; wider gaps stay honestly open. 0 turns ties off and shows the raw pieces. Closed curve's Join gaps µm does the same for its bodies, with its own default."
    ),
    "voxel2_um": (
        "Detail: the edge of the whole-cell grid's voxel, in microns. 0 (automatic) sizes it from the annotations: two voxels across the thinnest 2 % of radii, never under 0.04 µm; a voxel typed here is honored down to 0.02 µm. Either way it coarsens if the raw sheet would pass three times the Face cap (10 million triangles at most, and with no cap), or the build would pass its evaluation budget; when a typed voxel comes out coarser, a notice says which voxel was used and why. Halving the voxel is about 4× the triangles and 3 to 4× the build time; the deviation from the annotations barely moves (c106: 0.092 µm at 0.05 and at 0.10)."
    ),
    "voxel2_faces": (
        "Triangle cap applied after smoothing. A whole-cell sheet spends triangles uniformly; quadric decimation takes them back off the flat soma and keeps them on the thin arbor. 0 keeps every triangle. The sheet marched before smoothing may be three times this, up to 10 million triangles (0 allows all 10 million), which is what limits how fine Detail can go."
    ),
    "voxel2_blend_um": (
        "Fillet radius, in microns, where bodies meet. 0 is the exact union: a crease along the true intersection curve; 0.2 to 0.4 rounds every dendrite root and branch point the way tissue does. Above 0 it also webs together surfaces of the same cell that pass within that distance of each other, and the fillet counts as unsupported surface in the deviation metric."
    ),
    "exact_tube_deg": (
        "A thin process is drawn as round cones from each disc to the next, and each cone ends in a ball a radius tall, so where a process crosses the sections steeply, its discs a section or two apart, the balls overlap across many sections and the tube takes the outer edge of every wobble of the annotated centers and radii. Above 0, a pair of discs on a stretch running within this many degrees of straight through the sections is drawn instead as the hull of the two discs, whose slice at each section is the disc exactly as annotated; an oblique process keeps its round cones, whose slice is the ellipse a slanted round process makes. No annotation moves. 0, the default, draws every pair as a round cone.\n"
        "\n"
        "Measured at 35° under Voxel remesh on eight cells (Inferior c943, c1178, c16137, c21768, c10912, Temporal c118, c106, c160). On the six with steep thin stretches, the tube's median cross-section through a steep disc falls from 1.16 to 1.73 times the disc's own area to 0.98 to 1.26 (Temporal c160 1.20 → 0.98, Inferior c1178 1.73 → 1.23). The mean distance from the annotations is the same or up to 7 % smaller (c160 0.090 → 0.084 µm, c21768 0.180 → 0.176; c106 0.5 % larger), and the volume up to 1.3 % smaller. The cost is a ring of creases at each section where one hull meets the next: creases per µm² of surface up to 3.6 times as many (c160 0.10 → 0.37, c21768 0.15 → 0.32, c1178 0.081 → 0.092). Smooth surface µm 0.5 takes most of them back out and keeps the closer fit (c118 0.27 → 0.16, against 0.13 with round cones; c21768 0.32 → 0.17, against 0.15). At 50° more pairs are hulls: c160's steep tubes 0.95 times, its mean distance 0.076 µm, its creases 0.63.\n"
        "\n"
        "Why it is not the default: annotators draw a disc at a process's width (0.85 of the traced half-width at every tilt, measured at 212 places where a traced outline links to a disc), so a tube exact to its discs is about 0.72 of a round process's traced cross-section, and the round cones' extra lands near the traced size on average. Exact tubes are closer to the annotations, not necessarily to the cell."
    ),
    "tube_depth_um": (
        "How far a tube between two linked discs may reach above and below its own axis, in µm. A disc says how wide a process is, never how deep, and each technique has guessed the depth its own way (below). Above 0 they draw the same tube: as wide as its discs, at most this deep, never thinner than the discs themselves. A process no wider than twice this stays round; a wider one keeps near its stacked discs. No annotation moves. 0, the default, leaves each technique as it was.\n"
        "\n"
        "What it cannot know: annotators draw a disc at a process's width, and a round process crossing the sections at a slant is longer in each section than it is wide. A depth under a process's radius draws it flatter than a round process would be. Beside Inferior c1178's left process its traced outlines measure 6.7 × 4.3 µm, the shape a round process 4.3 µm wide makes crossing the sections at about 40°; there the round tube is the closer of the two. The mean distance from the annotations cannot settle it either: it is measured to each disc in its own section plane, so it scores any depth as surface no annotation drew."
    ),
    "conv_support": (
        "Convolution surface only. Kernel radius per neurite radius (R = k·d). The paper's empirical value is 2: kernels reach two radii out, so junctions blend over about a radius and a soma is rounded over twice its radius. Smaller is crisper and closer to the annotations: 1.6 was closer than 2 on all four cells measured (rims unreached by the surface, Temporal c118 0.18 against 0.21 µm, Inferior c16137 0.27 against 0.36). Larger blends more and costs more, and it shrinks every short, fat body: the kernel's weight is set so an infinitely long process keeps its radius, and a soma about as tall as it is wide has too little length under a wide kernel to reach the surface. On c118 the rims unreached rise to 0.39 µm at 2.5, 0.74 at 3 and 1.23 at 4, where the soma is gone (none of its 67 soma discs inside the surface). So the box stops at 2.5; a value up to 4 is still accepted from the API and from a page that was open before 2.7.1."
    ),
    "ultra_soma": (
        "Ultraliser only. What stands in for the soma before voxelization. Discs: our disc-loft field, the reading every other pathway uses. Sphere: an icosphere of the soma's mean radius at its centroid — Ultraliser's own starting soma (it then pulls it toward the neurites, which is not reproduced here). Sphere shows what a skeleton tool makes of soma sections."
    ),
    "ultra_smooth": (
        "Ultraliser only. Iterations of the optimizer's Laplacian smoothing, each followed by an inflate step. Removes the half-voxel staircase of the binary grid; more shrinks thin parts unless Inflate keeps up."
    ),
    "ultra_lambda": (
        "Ultraliser only. The smoothing value: how far each vertex moves toward its neighbors' mean per iteration (0–1)."
    ),
    "ultra_inflate": (
        "Ultraliser only. The inflate step after each smoothing step, moving vertices back out from the new mean; Ultraliser adds it to dampen the shrinking of thin parts. Slightly above Smooth λ holds volume; 0 is plain Laplacian shrinkage."
    ),
    "ring_arc_um": (
        "Adaptive ring + Taubin and Wrap (cube fit). Target spacing between adjacent ring vertices, in microns (clamped 8–128 points per ring). This controls facet fineness, mostly visible on thin dendrites — it cannot fix the sharp creases where overlapping soma tubes fold through each other; that is structural to tube sweeping, and the Voxel remesh pathway is the fix for somas. The default 0.35 µm gives a 10.9 µm soma 128 points instead of the fixed pipeline's 10."
    ),
    "wrap_spacing_um": (
        "Wrap (cube fit) only. Size of the evaluation cubes in microns — the new surface's resolution. Smaller cubes follow finer shape at more cost."
    ),
    "wrap_blend": (
        "Wrap (cube fit) only. Neighborhood reach as a multiple of the cube size: how far each cube looks for mesh vertices when fitting its local plane. Larger values smooth more."
    ),
    "meshlab": (
        "Finish: remesh the finished surface with MeshLab (pymeshlab, run on the server in a process of its own), under any technique. It changes the triangles, not the accuracy: fidelity to the annotations is set by the technique.\n"
        "\n"
        "Isotropic: uniform, well-shaped triangles with edges about this long, kept within a tenth of an edge of the surface. Inferior c943: 147,700 → 10,916 faces at 0.25 µm, 0.014 µm from the original, slivers 2.3 % → 0.9 %. Best for exports to Blender and for meshing software that dislikes marching-cubes slivers.\n"
        "\n"
        "Quadric (QEM): collapses edges down to this share of the faces, keeping topology and normals. c943 at 25 %: 0.012 µm from the original. Better than Decimate at the same face count.\n"
        "\n"
        "MeshLab's Poisson finish, a new surface fitted to the finished one's vertices, is no longer offered (2.57.0): it returned its input (RPC1 c262 0.260 µm from the annotations before and after) and left more slivers. To fit a surface to the annotations, use the Screened Poisson technique.\n"
        "\n"
        "Exports follow what is on screen, so the exported file is the remeshed one."
    ),
    "meshlab_edge_um": (
        "Isotropic remesh: target edge length in microns. 0.25 suits a whole cell; 0.15 keeps more of a fine process and costs about twice the faces."
    ),
    "meshlab_fraction": (
        "Quadric decimation: the share of the faces to keep."
    ),
    "meshlab_depth": (
        "Screened Poisson: octree depth. Each step doubles the resolution; 9 is coarse for a large cell, 10 follows it."
    ),
    "curve_avg_discs": (
        "Moves the discs before the surface is built (never in Viking). Each disc's center (X and Y; never Z, so it stays in its own section) and radius are replaced by a smooth fit through its neighbors along its chain of links, over this many of its own radii, so a soma disc moves more than a dendrite disc. The two ends of every chain stay as annotated. 0, the default, draws every disc exactly as annotated; to smooth the finished surface without moving any annotation, use Smooth surface µm.\n"
        "\n"
        "How far, at 0.5: 72 to 91 % of a cell's discs move, a median 0.015 to 0.044 µm and 95 % of them under 0.10 to 0.20 µm (Inferior c1178, c16137, c943, Temporal c118); soma discs a median 0.16 to 0.24 µm and at most 0.77 µm; radii within 6 %. At 1, c118's soma discs move up to 1.56 µm. For scale, the section correction moves Inferior c1178 a median 0.109 µm, at most 3.99 µm. The distance from the annotations is measured to the discs as annotated, so it grows as they move."
    ),
    "curve_avg_paths": (
        "Moves the traced outlines before the surface is built (never in Viking), to average out their staircase from one section to the next: each outline is replaced by the average of its neighbors' along its chain of links, point for point, over this many microns of the chain. Microns, not sections, because sections are 70 nm apart in one volume and 90 nm in another; 0.25 µm is three or four sections. 0, the default, draws every outline exactly as traced; to smooth the finished surface without moving any outline, use Smooth surface µm.\n"
        "\n"
        "How far, at 0.25 µm: a median outline point moves 0.019 µm (RC1 c410, 1,959 outlines) to 0.070 µm (Inferior c1178's soma), 95 % of them under 0.13 to 0.33 µm, but a point where an outline changes shape sharply from one section to the next (a process leaving it) can move 2 to 3 µm; at 0.1 µm, 0.010 to 0.043 µm, at most 0.8 to 1.1 µm."
    ),
    "surface_smooth_um": (
        "Smooths the finished surface over this many microns and moves no annotation: the surface is drawn through the annotations as the technique draws it, then each vertex takes volume-keeping Taubin passes (no shrinking) for a length of this many microns, none where its process is only a pixel or two across, so a thin dendrite is not eroded. What it takes out is the fine grain a build leaves (below). Steps several sections tall that are in the tracing itself stay (Inferior c1178's traced soma keeps its plates at 1 µm): averaging those is what Smooth discs and Smooth outlines do, by moving the annotations. 0, the default, leaves the surface as built.\n"
        "\n"
        "Where it stops: a vertex takes at most 20 passes, a length of about 6.7 of the mesh's edges, and past it every setting builds the same surface. More passes would not reach further: Taubin takes out only grain a few edges long, and with no stop at all 2 µm moved c1178's surface at most 0.11 µm."
    ),
    "curve_links_um": (
        "A link between two discs is drawn as a straight band from one to the other, and a chain of long links as a zigzag with a corner at every disc. Above 0, a link whose discs are at least this many µm apart follows a smooth curve through the chain instead: it passes through both disc centers and takes its direction at each from the discs on the far side (a Catmull-Rom spline, in 3D, so a run that leaves a chain of discs climbing leaves it climbing). It stays straight at a chain's end, at a branch and where the chain turns back by more than 90°, never bends tighter than the process's own radius, and keeps within a quarter of its length of the straight band. 0 draws every link straight. 1 is the suggestion: a link under 1 µm is under four radii of a typical dendrite, reads as a joint rather than a band, and 95 % of them would stray under 0.05 µm."
    ),
    "curve_tie_um": (
        "One cell should be one body, but a Closed curve surface can come apart: the voxel grid's smoothing removes any process under about a pixel and a half in radius (at Outline detail 0.25 µm a 0.2 µm dendrite breaks into beads, and a thin traced process into specks), and Viking holds parts nobody linked. Bodies up to this many µm apart are joined by a tie drawn into the grid along the shortest crossing between their surfaces, a pixel and a half thick at least, so the surface stays one sheet; wider gaps stay open. 0 shows the bodies as they come. The viewer starts at 5 µm; the library and the API at 0. (Voxel remesh's Join gaps µm does the same for its pieces, with its own default.) A tie is surface no annotation drew (on Inferior c16137 at 0.25 µm, 5 µm moves the mean distance of the unsupported surface from the annotations from 0.064 to 0.108 µm).\n"
        "\n"
        "At Outline detail 0.25 µm Inferior c1178 is 44 bodies: 23 at 1 µm, 11 at 2 µm, 1 at 5 µm (58 ties, about 1.5 s); RPC1 c2628 70: 8, 3 and 1. At 0.1 µm c1178 is 2 bodies and 1 from 1 µm, c2628 94 and 1 from 2 µm (397 ties, about 2.5 s). A finer Outline detail keeps thin processes whole by itself."
    ),
    "curve_bridge_um": (
        "Annotators skip sections. Where a cell has nothing annotated on some sections and the sections annotated either side are at most this many µm apart, the gap is filled by blending everything traced on the section below into everything traced on the section above. No link says the two continue, so it is a guess, and it is kept short: 1 µm, the default (a constant until 2026-10-16), bridges 93 % of the untraced runs in the 160 most-traced structures of the eight volumes, 82 % of which are one or two sections. A longer gap stays open. It acts on traced outlines only: a cell drawn with discs alone has nothing to blend, and its links are drawn instead. 0 bridges nothing.\n"
        "\n"
        "Follow links µm is the other way across a gap: one Viking link, followed for its own branch even where the rest of the cell is annotated on the sections between, and trusted farther because the annotator drew it."
    ),
    "curve_link_bridge_um": (
        "A Viking link between two annotations more than a section apart says the process carries on through the sections between them. It is followed through them for that one branch, by a disc's run of circles or by blending the two traced outlines, even where other branches of the cell are annotated on those sections, which Bridge skips µm cannot see past (it fills only sections where the whole cell has nothing). This is the most Z, in µm, a link is followed across; a longer one is taken for a stray and not drawn. 5 µm, the default (a constant until 2026-10-16): the 1,597 section-skipping links of 18 surveyed cells span 0.56 µm or less, and Inferior c1178's longest cross the 22 sections nobody annotated (916 to 935), 1.98 µm. Lower it to drop such a link; 0 follows none across a skip. A link to the next section skips nothing and is always drawn."
    ),
    "poisson_um": (
        "The finest octree cell, in microns. 0 (automatic) sizes it from the annotations: half the radius of the thinnest 2 % of processes, at most 0.1 µm, coarser when the surface would draw more triangles than its budget (three times the Face cap, at most 3 million). The octree is refined only where the annotations are, so a thin process gets fine cells and the soma costs no more than its surface. Halving it draws about four times the triangles. RPC1 c262: automatic 0.042 µm, 2.4 million triangles before the cap, 0.023 µm from the annotations, 20 s; 0.088 µm, 0.5 million, 0.041 µm, 7 s."
    ),
    "poisson_weight": (
        "How strongly the surface is held to the annotations: the paper's screening weight α. 0 is the original, unscreened Poisson reconstruction, which averages: on RPC1 c262 it sat 0.032 µm from the annotations, in 7 pieces. The paper's 4, the default, holds the surface to them: 0.023 µm, 6 pieces (1: 0.025; 8: 0.022). The higher it is, the more closely the surface follows each outline's step from one section to the next, as ridges (edge sharpness on c262: 0.37 at 0, 0.66 at 1, 1.22 at 4, 1.49 at 8)."
    ),
    "poisson_faces": (
        "The most triangles the surface keeps; quadric decimation takes the rest off where the surface is flattest. It also sets the budget the automatic Detail is held to (three times the cap), so a lower cap builds faster. 0 keeps all of them (the automatic Detail then draws at most 3 million). RPC1 c262: 2.4 million drawn, 0.023 µm from the annotations, 20 s; 0.026 µm at 1,000,000 (the default); 0.037 µm at 400,000, 11 s."
    ),
    "post_order": (
        "Smoothing and decimation both run after the mesh is built, and the order changes the result. Smooth first works on the full-resolution mesh and gives a far better surface — measured on c1178 at 30% decimation, 26° faceting smoothing first against 53° decimating first. Decimate first is cheaper, because the smoother then has fewer vertices to move."
    ),
    "wrap_reject_sigma": (
        "Wrap (cube fit) only. Outlier cut in standard deviations: vertices whose distance from the cube's fitted plane exceeds this many σ lose their vote before the refit."
    ),
    "wrap_passes": (
        "Wrap (cube fit) only. How many reject-and-refit rounds each cube runs. 0 disables outlier rejection."
    ),
    "clip_ipl": (
        "Cuts every mesh at a stratification depth (0 = INL border, 1 = GCL border), keeping the side above or below: for isolating ON from OFF arbors. The depth is measured as the Settings tab says: along the layers' normals (the default), or straight along Z as MATLAB did. It lives with the render settings because the cut is applied on the server when the mesh is built; applied by Apply to selected / all. Above keeps the depths from the cut to the GCL (1), below those from the INL (0) to the cut. Needs the volume to have IPL boundary markers."
    ),
    "ipl_flatten": (
        "Draws every cell with its volume's INL and GCL flat: each point's Z becomes its IPL depth, measured as the Settings tab says, times the volume's median IPL thickness along the layers' normals (Inferior Monkey 27.7 µm, RC2 42.1 µm), so the INL is at Z = 0 and the GCL at that thickness in every volume, and X/Y:Z stays 1:1. Z is then depth from the INL in µm on an IPL of that one thickness; a cell's own IPL may be thinner or thicker there. The boundary sheets lie flat at 0 and at the thickness, and vessels and synapses follow. Annotation rings, markers, arrows and section slices are drawn in section coordinates, so they are hidden while the view is flattened. A point with no depth (beyond the boundary markers' fits) is left out. Needs IPL boundary markers: Cped, RPC1 and RPC2 have none."
    ),
}

#: What an option does under one technique, where that differs from its general
#: help (``Field.help_by``): the hover help shows the paragraph of the technique the
#: panel is set to (2.67.0).  Numbers are measured on this Mac (``sbfsem-measure`` and
#: the movies' builds) at the app's defaults but the option.
_HELP_BY: dict[str, dict[str, str]] = {
    "smooth_iterations": {
        "voxel2": (
            "Under Voxel remesh a pass is Taubin's, which keeps the volume: it takes out the marching cubes' "
            "staircase, not the shape. On Temporal c118 the distance from the annotations is 0.106 µm at 0 "
            "to 10 passes, while the creases per µm² of surface fall from 0.21 at 0 to 0.13 at 1 (the "
            "default), 0.11 at 2 and 0.07 at 10. More passes cost almost nothing: the vertex adjacency is "
            "built once and each pass is a single sparse multiply."
        ),
        "hybrid": (
            "Under Hybrid the one surface takes Voxel remesh's Taubin passes: on Inferior c1178, 3 passes instead of 1 move it at most 0.27 µm, and its mean distance from the annotations stays 0.127 µm."
        ),
        "original": (
            "Under Original a pass is MATLAB's full-weight Laplacian, which pulls the surface in as it smooths: Temporal c118 sits 0.118 µm from the annotations unsmoothed, 0.148 at 1 pass (the default) and 0.276 at 3, its surface moving up to 1.2 µm."
        ),
    },
    "reduce_fraction": {
        "voxel2": (
            "Under Voxel remesh the Face cap has already counted the surface down; this keeps a share of what the cap left."
        ),
        "original": (
            "Under Original every ring is MATLAB's ten points, so the tubes are coarse before any decimation and show it sooner: Temporal c118 at 30 % keeps 50,507 of 168,360 triangles, 0.148 → 0.155 µm from the annotations, its surface moving up to 0.8 µm."
        ),
        "tube": (
            "Under Tube every ring is MATLAB's ten points, so the tubes are coarse before any decimation and show it sooner: Temporal c118 at 30 % keeps 21,251 of 70,838 triangles, 0.136 → 0.148 µm from the annotations, its surface moving up to 0.8 µm."
        ),
    },
    "post_order": {
        "original": (
            "Under Original the smoother is MATLAB's Laplacian: on Temporal c118 at 30 %, decimating first moves the surface up to 0.84 µm from where smoothing first puts it, half its vertices by more than 0.05 µm (0.157 against 0.155 µm from the annotations)."
        ),
    },
    "pixel_size_um": {
        "closedcurve": (
            "Under Closed curve the cell's discs are rasterized at it too, as circles of their own radius with their links, so it is the whole surface's detail."
        ),
        "hybrid": (
            "Under Hybrid it is the traced outlines' own raster: they then join the discs' field, whose grid is Detail µm. Inferior c1178 at 0.25 µm instead of 0.1: its traced soma moves up to 0.37 µm, 527,036 triangles instead of 853,920, 0.138 against 0.127 µm from the annotations."
        ),
    },
    "voxel_smooth_um": {
        "hybrid": (
            "Under Hybrid it shapes the discs' part of the one field; the traced outlines are drawn as traced."
        ),
    },
    "tie_um": {
        "voxel2": (
            "Under Voxel remesh, which draws from the discs alone, Inferior c1178 is 3 pieces without ties: its traced soma is not drawn, and the disc-drawn pieces beside it are tied across up to 3.8 µm."
        ),
        "hybrid": (
            "Under Hybrid the traced outlines are part of what it joins: Inferior c1178 is 2 pieces without ties, apart where nobody annotated sections 916 to 935, and one tie makes it one."
        ),
    },
    "voxel2_um": {
        "hybrid": (
            "Under Hybrid it is the grid of the one field the discs and the traced outlines are drawn into together; Outline detail is the outlines' own raster before they join it."
        ),
    },
    "voxel2_faces": {
        "hybrid": (
            "Under Hybrid it caps the one surface: traced outlines and discs together."
        ),
    },
    "voxel2_blend_um": {
        "hybrid": (
            "Under Hybrid it rounds the joints of the discs' tubes; the traced outlines are drawn as traced."
        ),
    },
    "exact_tube_deg": {
        "hybrid": (
            "Under Hybrid it reaches the discs' tubes; the traced outlines are drawn as traced."
        ),
    },
    "tube_depth_um": {
        "poisson": (
            "Screened Poisson fits the points Closed curve draws, so a disc link is a ribbon two sections tall there too; above 0 its points come from the tube's slice on every section the tube reaches. Inferior c1178 at 0.6 µm: the surface moves up to 0.87 µm, 0.062 → 0.095 µm from the annotations, one body either way."
        ),
        "voxel2": (
            "Voxel remesh draws every tube round, as deep as it is wide, so a fat process crossing the sections at a slant rises a full radius above and below its stacked discs. Temporal c118 at 0.6 µm: the surface moves up to 0.75 µm, 0.106 → 0.099 µm from the annotations."
        ),
        "hybrid": (
            "Under Hybrid it reaches the discs' tubes, which are Voxel remesh's round ones; the traced outlines are drawn as traced. Inferior c1178 at Outline detail 0.25 µm, the soma's left process (discs 1.2 to 1.7 µm in radius): the surface's depth through the middle of each disc link, per width of its discs, 1.21 → 1.00 at 0.6 µm (a round tube is about 1); the mean distance from the annotations 0.157 → 0.135 µm, one body."
        ),
        "closedcurve": (
            "Closed curve draws each link on its own two sections only, so a process climbing at a shallow angle comes out a ribbon two sections tall. Inferior c1178 at Outline detail 0.25 µm, its thin links climbing under 20°: depth per width 0.44 → 0.89 at 0.6 µm; 42 → 32 separate bodies, creases per µm² of surface 1.19 → 0.57, build 1.7 → 3.6 s, the mean distance from the annotations 0.097 → 0.140 µm; Inferior c16137, traced with discs alone, 98 → 50 bodies."
        ),
    },
    "curve_avg_discs": {
        "poisson": (
            "Under Screened Poisson the moved discs' circles are the points the surface is fitted to: Inferior c1178 at 1 moves the surface up to 0.71 µm, 0.062 → 0.065 µm from the annotations as annotated."
        ),
        "voxel2": (
            "Why move them under Voxel remesh: a tube is the union of round cones from each disc to the next, so it takes the outer edge of every wobble in the annotators' centers and radii and comes out fatter than the process: Inferior c1178's thin discs a median 1.27 times their own area, 1.11 at 0.5. Temporal c118 at 1: the surface moves up to 1.3 µm."
        ),
        "hybrid": (
            "Under Hybrid it moves the discs of the one field, whose tubes take the outer edge of every wobble in the annotators' centers and radii; the traced outlines stay. Inferior c1178 at 1: the surface moves up to 0.62 µm."
        ),
        "original": (
            "Under Original each disc's tube is swept along the moved centers: Temporal c118 at 1 moves the surface up to 2.6 µm, where a chain of discs zigzagged."
        ),
        "tube": (
            "Under Tube the one tube along each chain is swept through the moved centers: Temporal c118 at 1 moves the surface up to 3.1 µm, where a chain of discs zigzagged."
        ),
        "closedcurve": (
            "Under Closed curve it also averages out the staircase of a cell traced with discs (a soma drawn as a stack of plates), and then smooths the finished surface over the same length, except where a process is only a pixel or two across: Inferior c16137 at Outline detail 0.1 µm, strength 1, creases per µm² of surface 1.08 → 0.45, the mean distance from the annotations 0.075 → 0.081 µm."
        ),
    },
    "curve_avg_paths": {
        "poisson": (
            "Under Screened Poisson the moved outlines are the points the surface is fitted to, and the screening holds it close to them: Inferior c1178 at 0.25 µm moves its traced soma up to 1.2 µm where a process leaves it, 0.062 → 0.083 µm from the outlines as traced."
        ),
        "closedcurve": (
            "Under Closed curve the finished surface is then smoothed over the same distance. RPC1 c2628 at Outline detail 0.1 µm: 0.25 cuts the creases per µm² of surface from 1.76 to 0.69 and raises the mean distance from the annotations from 0.111 to 0.138 µm; 0.1 is gentler (1.30, 0.121 µm), 0.5 stronger (0.42, 0.162 µm)."
        ),
        "hybrid": (
            "Under Hybrid the outlines move before they join the discs' field, and the discs stay: Inferior c1178 at 0.25 µm, its traced soma moves up to 1.06 µm where a process leaves it, 0.127 → 0.138 µm from the annotations."
        ),
    },
    "surface_smooth_um": {
        "poisson": (
            "Under Screened Poisson, whose solve draws a smooth surface already, it takes out what the decimation leaves: Inferior c1178 at 0.5 moves the surface at most 0.32 µm, 0.062 → 0.064 µm from the annotations, the build 25 → 29 s."
        ),
        "closedcurve": (
            "Under Closed curve it takes out the pixel-wide teeth where a contour crosses from one section's footprint to the next. Inferior c16137 at Outline detail 0.1 µm: creases per µm² of surface 1.08 → 0.78 at 0.1, 0.51 at 0.25, 0.32 at 0.5, the surface moving at most 0.02, 0.05 and 0.06 µm, the mean distance from the annotations the same within 0.003 µm. A coarse Outline detail has long edges, so small lengths are one pass (c1178 at 0.25 µm: 1.19 → 0.98 for anything up to 0.25, 0.70 at 0.5), and the stop is about 0.65 µm at Outline detail 0.1 µm and 1.3 µm at 0.25: so 0.25 to 0.5 at 0.1 µm, 0.5 to 1.25 at 0.25 µm."
        ),
        "hybrid": (
            "Under Hybrid it takes out the kinks where discs a section apart are joined across a small offset, and the traced outlines' pixel-wide teeth. Inferior c1178 at Outline detail 0.1 µm: creases per µm² of surface 0.196 → 0.161 at 0.1, 0.108 at 0.5, the surface moving at most 0.22 µm at 0.5 and the build taking 15 s instead of 7; RC1 c410 at 0.25 µm, 0.626 → 0.527 at 0.1, 0.380 at 0.5. It stops at about 0.8 µm at Outline detail 0.1 µm."
        ),
        "voxel2": (
            "Under Voxel remesh it changes little: Passes already smooths that surface (Temporal c118: "
            "creases 0.132 → 0.112 to 0.139; at 0.5 µm the surface moves at most 0.11 µm). What it is "
            "for here is the sharp creases Exact tubes leaves where one hull meets the next: 0.5 takes "
            "out most of them (c118 0.27 → 0.16 per µm², against 0.13 with round cones), while the "
            "bulge of each hull stays."
        ),
        "original": (
            "Under Original, whose Laplacian pass has smoothed the surface already, it changes little: Temporal c118 at 0.5 moves at most 0.15 µm."
        ),
        "tube": (
            "Tube is never smoothed otherwise, so this is its only smoothing: Temporal c118 at 0.5 moves the surface up to 1.2 µm, 0.136 → 0.156 µm from the annotations."
        ),
    },
    "curve_links_um": {
        "poisson": (
            "Under Screened Poisson the curve's run of circles is what the surface is fitted to in place of the straight band: Inferior c1178 at 1 µm moves the surface at most 0.38 µm, along its long disc links; its mean distance from the annotations stays 0.062 µm."
        ),
        "closedcurve": (
            "Under Closed curve, on Inferior c1178 at 1 µm, 163 of its 211 links that long curve, the turn at their discs falls from 29° to 13° (median), and the farthest a curve strays from its straight band is 0.58 µm, on a link that crosses 22 untraced sections; c16137: 33 of 37, 18° to 9°, 0.07 µm. It adds about a second to the build."
        ),
    },
    "curve_bridge_um": {
        "poisson": (
            "Under Screened Poisson it decides where the lids go: a section with nothing above or below it is closed by points facing up or down, and a bridged gap gets none, so the solve carries the surface across it. The discs count as annotated sections, as under Closed curve. RPC2 c774 at 0: the surface moves up to 0.13 µm at its one skipped section; Inferior c1178, whose traced soma skips no section, does not change.\n"
            "\n"
            "The slopes are not this setting's: whatever it is set to, an outline's slope is read from the same surface up to 1 µm above or below, across sections other branches fill, so only the lids follow it. At 3 µm, c774, RPC1 c262 and c2628, and c1178 build the same surface as at 1, since none of them has a section the whole cell skips for more than 0.35 µm. With Follow links 0, c1178's 1.89 µm gap at sections 916 to 935 is bridged at 3 µm and loses its lids: the surface moves up to 0.47 µm and stays in 7 pieces."
        ),
        "closedcurve": (
            "Under Closed curve the cell's discs count as annotated sections too, so a gap is bridged only where neither an outline nor a disc was drawn. RPC2 c774: one section skipped between a thin traced process and the body above it is filled at 1 µm and left as a slit at 0."
        ),
        "hybrid": (
            "Under Hybrid only the traced outlines' sections count: the outlines are rasterized before they join the discs' field, so a gap between traced sections is bridged even where discs were drawn on the sections between. RPC2 c774 at 0: the surface moves up to 0.59 µm, where traced outlines give way to discs; Inferior c1178, whose traced soma skips no section, does not change."
        ),
    },
    "curve_link_bridge_um": {
        "poisson": (
            "Under Screened Poisson a followed link is points the surface is fitted to (a disc link's run of circles) and no lids where it carries on. At 0 Inferior c1178's two disc links across sections 916 to 935 are not drawn: one body becomes 7, the surface moving up to 2.3 µm there."
        ),
        "closedcurve": (
            "Under Closed curve a disc link is drawn as the disc's run of circles through the sections it skips: at 0 Inferior c1178's two disc links across sections 916 to 935 are not drawn, and the process stops either side. RPC1 c2628: location 144100 on section 1121 links to 144101 on 1125 while other branches occupy 1122 to 1124, so Bridge skips cannot fill it; only this does."
        ),
        "hybrid": (
            "Under Hybrid it follows links between traced outlines only: the discs' links are the field's tubes, drawn at any length. A short skip is filled by Bridge skips anyway, so it shows where a link passes other branches: RPC1 c2628's 144100 (section 1121) to 144101 (1125). On Inferior c1178 and RPC2 c774, 0 moves the surface at most 0.22 µm."
        ),
    },
}

_GEOMETRY = ("mesh", "export", "body", "facade")
#: ``_cached_mesh`` takes these four as explicit arguments, not through the
#: facade's ``MESH_OPTION_DEFAULTS``.
_GEOMETRY_ARGS = ("mesh", "export", "body")
_VIEW = ("mesh",)

_METHODS = (
    ("cylinder", "Cylinder (Line3)"),
    ("curvemesh", "Tube (curveToMesh)"),
    ("closedcurve", "Closed curve volume"),
    ("hybrid", "Hybrid (discs + curves)"),
    ("poisson", "Screened Poisson"),
)

# Pathway order is the dropdown's, not PATHWAYS'.
_PATHWAYS = (
    ("original", "Original (MATLAB)"),
    ("adaptive_taubin", "Adaptive ring + Taubin"),
    ("voxel2", "Voxel remesh"),
    ("voxel", "Voxel remesh orig"),
    ("convolution", "Convolution surface"),
    ("ultraliser", "Ultraliser (voxelized proxies)"),
    ("wrap", "Wrap (cube fit)"),
)

#: The pathways no technique of the app's builds (2.57.0): Voxel remesh orig, Wrap,
#: Convolution and Ultraliser.  Adaptive ring + Taubin stays: a blood vessel's
#: Hybrid sweeps its discs as those tubes.
_RETIRED_PATHWAYS = ("voxel", "convolution", "ultraliser", "wrap")

_MESHLAB_MODES = (
    ("none", "none"),
    ("isotropic", "MeshLab isotropic remesh"),
    ("qem", "MeshLab quadric decimation"),
    ("poisson", "MeshLab screened Poisson"),
)

def _ids(wrapper: str, control: str, **more: str) -> dict[str, str]:
    return {"wrapper": wrapper, "control": control, **more}


# What each method actually uses (the ``inert`` rules below, and the pixel size's
# ``show``): measured, not assumed.  The closed-curve path (``_build_geometry``)
# receives the voxel size and nothing else: not the pathway, not its knobs, not
# Passes, Order or Decimate (c1178: the mesh is identical bit for bit with all of
# them changed).  ``smooth_iterations`` is ignored by the tube path only under the
# Original pathway (``cylinder_render`` skips the Laplacian smoother for method 2;
# Taubin, which every other pathway but Ultraliser uses, is applied to a tube
# too: c1178 moves up to 5.2 µm between 0 and 2 passes under Adaptive + Taubin)
# and by Ultraliser, which smooths the contour itself (identical for 0 and 2
# passes, cylinder and tube).  Showing live controls that the chosen method
# silently discards is worse than showing them greyed.  Hybrid takes both
# halves' knobs: the disc half all the cylinder controls, the curve half the voxel
# size.  Each pathway's own parameters appear only when that pathway is chosen:
# ties join the pieces the remesh pathways assemble; ring detail also drives the
# wrap's thin tubes and its fit input; the whole-cell field pathways (voxel2,
# convolution, ultraliser) share the grid and face-cap knobs, the fillet is
# voxel2's, the kernel support the convolution surface's, and the soma proxy and
# smoothing knobs Ultraliser's; MeshLab has one knob per mode.

#: The methods that read no pathway: their surface is not built by one.
PATHWAYLESS_METHODS = ("closedcurve", "poisson")
#: The methods that do: a pathway's own knobs show only under them (2.57.0;
#: under the other two they were greyed, and named like their own Detail and
#: Join gaps).
_DISC_METHODS = ("cylinder", "curvemesh", "hybrid")

#: The reason Closed curve and Screened Poisson give for every disc technique's option.
_NO_PATHWAY: tuple[Mapping[str, Any], ...] = ({
    "when": {"method": ("closedcurve",)},
    "why": "Closed curve builds its surface from a voxel grid of the outlines and ignores this.",
}, {
    "when": {"method": ("poisson",)},
    "why": "Screened Poisson fits its surface to points on the annotations and ignores this.",
})

#: In the order of the browser's ``DEFAULT_RENDER`` (the undo history compares
#: the JSON of the controls, so that order is not free to change), with the
#: API-only ``clip_z`` last.  Where a field sits in the panel is ``PANEL_SLOTS``.
FIELDS: tuple[Field, ...] = (
    Field(
        "method", "enum", "Method", "cylinder", help=_HELP["method"],
        choices=_METHODS, slot="strip", wire=_GEOMETRY_ARGS, carried=True,
        ids=_ids("method-field", "render-method"),
    ),
    Field(
        "pathway", "enum", "Pathway", "original", help=_HELP["pathway"], app_default="voxel2",
        choices=_PATHWAYS, server_enum=True, slot="strip", wire=_GEOMETRY, carried=True,
        retired_choices=_RETIRED_PATHWAYS,
        ids=_ids("pathway-field", "pathway"),
        inert=_NO_PATHWAY,
    ),
    Field(
        "smooth_iterations", "int", "Passes", 1, help=_HELP["smooth_iterations"], help_by=_HELP_BY["smooth_iterations"],
        min=0, max=10, server=(("ge", 0), ("le", 50)), slot="strip", tune=True,
        wire=_GEOMETRY_ARGS,
        inert=(
            {"when": {"method": ("closedcurve",)},
             "why": "Closed curve builds its surface from a voxel grid of the outlines and ignores "
                    "this; Smooth surface µm smooths it."},
            {"when": {"method": ("poisson",)},
             "why": "Screened Poisson fits its surface to the annotations and ignores this; "
                    "Fit α sets how closely."},
            {"when": {"method": ("curvemesh",), "pathway": ("original",)},
             "why": "Tube is not smoothed (MATLAB's curveToMesh never was) and ignores this."},
            {"when": {"pathway": ("ultraliser",)},
             "why": "Ultraliser smooths the contour itself (its Smoothing step) and ignores this."},
        ),
        ids=_ids("smooth-field", "smooth-iter"),
    ),
    Field(
        "post_order", "enum", "Order", "smooth_first", help=_HELP["post_order"], help_by=_HELP_BY["post_order"],
        choices=(("smooth_first", "smooth → decimate"), ("decimate_first", "decimate → smooth")),
        server_enum=True, slot="more", tune=True, wire=_GEOMETRY,
        ids=_ids("order-field", "post-order"),
        inert=(*_NO_PATHWAY, {
            # 2.67.0: measured, Temporal c118 under Tube at 30 %: the same surface either way.
            "when": {"method": ("curvemesh",), "pathway": ("original",)},
            "why": "Tube is not smoothed, so there is nothing to put before or after the "
                   "decimation: either order builds the same surface.",
        }, {
            "when": {"pathway": ("ultraliser",)},
            "why": "Ultraliser has no generic smoothing pass, so there is nothing to put before "
                   "or after the decimation.",
        }),
    ),
    Field(
        "voxel_detail", "float", "Voxel detail", 1.0, min=0.25, max=3.0,
        server=(("gt", 0.2), ("le", 3)), wire=_GEOMETRY, ui=False,
        ui_reason="API-only: it changes the voxel pathways but has never had a control",
        inert=_NO_PATHWAY,
    ),
    Field(
        "voxel_smooth_um", "float", "Envelope σ", 0.5, help=_HELP["voxel_smooth_um"], help_by=_HELP_BY["voxel_smooth_um"],
        min=0, max=2, step=0.1, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": _DISC_METHODS, "pathway": ("voxel", "voxel2", "ultraliser", "wrap")},
        ids=_ids("voxel-smooth-field", "voxel-smooth"),
        inert=_NO_PATHWAY,
    ),
    Field(
        "tie_um", "float", "Join gaps µm", 20.0, help=_HELP["tie_um"], help_by=_HELP_BY["tie_um"],
        min=0, max=100, step=1, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": _DISC_METHODS, "pathway": ("voxel", "wrap", "voxel2", "convolution", "ultraliser")},
        ids=_ids("tie-field", "tie-um"),
        inert=_NO_PATHWAY,
    ),
    Field(
        "ring_arc_um", "float", "Ring detail", 0.35, help=_HELP["ring_arc_um"],
        min=0.1, max=1.5, step=0.05, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("adaptive_taubin", "wrap")},
        inert=_NO_PATHWAY,
    ),
    Field(
        "wrap_spacing_um", "float", "Cube size", 0.4, help=_HELP["wrap_spacing_um"],
        min=0.15, max=2, step=0.05, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("wrap",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "wrap_blend", "float", "Blend", 2.0, help=_HELP["wrap_blend"],
        min=1.2, max=6, step=0.1, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("wrap",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "wrap_reject_sigma", "float", "Reject σ", 2.0, help=_HELP["wrap_reject_sigma"],
        min=0.5, max=6, step=0.25, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("wrap",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "wrap_passes", "int", "Refits", 2, help=_HELP["wrap_passes"],
        min=0, max=6, step=1, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("wrap",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "voxel2_um", "float", "Detail µm", 0.0, help=_HELP["voxel2_um"], help_by=_HELP_BY["voxel2_um"],
        min=0, max=0.3, step=0.01, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": _DISC_METHODS, "pathway": ("voxel2", "convolution", "ultraliser")},
        ids=_ids("voxel2-um-field", "voxel2-um"),
        inert=_NO_PATHWAY,
    ),
    Field(
        "voxel2_faces", "int", "Face cap", 400_000, help=_HELP["voxel2_faces"], help_by=_HELP_BY["voxel2_faces"],
        min=0, max=5_000_000, step=10_000, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": _DISC_METHODS, "pathway": ("voxel2", "convolution", "ultraliser")},
        ids=_ids("voxel2-faces-field", "voxel2-faces"),
        inert=_NO_PATHWAY,
    ),
    Field(
        "voxel2_blend_um", "float", "Junction fillet", 0.0, help=_HELP["voxel2_blend_um"], help_by=_HELP_BY["voxel2_blend_um"],
        min=0, max=1, step=0.05, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": _DISC_METHODS, "pathway": ("voxel2",)},
        ids=_ids("voxel2-blend-field", "voxel2-blend"),
        inert=_NO_PATHWAY,
    ),
    Field(
        "exact_tube_deg", "float", "Exact tubes °", 0.0, help=_HELP["exact_tube_deg"], help_by=_HELP_BY["exact_tube_deg"],
        min=0, max=60, step=5, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": _DISC_METHODS, "pathway": ("voxel2", "ultraliser")},
        ids=_ids("exact-tube-field", "exact-tube"),
        inert=_NO_PATHWAY,
    ),
    # 2026-11-24: the user's c1178 report (Hybrid ballooned a fat slanted process,
    # Closed curve flattened the shallow ones).  Off by default in every method.
    Field(
        "tube_depth_um", "float", "Tube depth µm", 0.0, help=_HELP["tube_depth_um"], help_by=_HELP_BY["tube_depth_um"],
        min=0, max=5, step=0.1, slot="strip", tune=True, wire=_GEOMETRY,
        ids=_ids("tube-depth-field", "tube-depth"),
        inert=({"when": {"method": ("cylinder", "curvemesh", "hybrid"),
                         "pathway": ("original", "adaptive_taubin", "voxel", "wrap", "convolution")},
                "why": "Only Voxel remesh, Hybrid's one field and Closed curve draw tubes this can "
                       "flatten; this technique ignores it."},),
    ),
    Field(
        "conv_support", "float", "Kernel R/d", 2.0, help=_HELP["conv_support"],
        # The panel stops where a soma still holds (2.7.1; convolution.py's notes);
        # the server keeps the range it always accepted.
        min=1.2, max=2.5, step=0.1, server=(("ge", 1.2), ("le", 4.0)),
        tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("convolution",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "ultra_soma", "enum", "Soma proxy", "discs", help=_HELP["ultra_soma"],
        choices=(("discs", "discs (ours)"), ("sphere", "sphere (Ultraliser)")),
        server_enum=True, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("ultraliser",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "ultra_smooth", "int", "Smoothing", 15, help=_HELP["ultra_smooth"],
        min=0, max=100, step=1, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("ultraliser",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "ultra_lambda", "float", "Smooth λ", 0.5, help=_HELP["ultra_lambda"],
        min=0, max=1, step=0.05, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("ultraliser",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "ultra_inflate", "float", "Inflate", 0.52, help=_HELP["ultra_inflate"],
        min=0, max=1, step=0.01, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"pathway": ("ultraliser",)},
        inert=_NO_PATHWAY,
    ),
    Field(
        "meshlab", "enum", "Finish", "none", help=_HELP["meshlab"],
        choices=_MESHLAB_MODES, server_enum=True, slot="more", tune=True, wire=_GEOMETRY,
        requires="meshlab", retired_choices=("poisson",), ids=_ids("meshlab-field", "meshlab-mode"),
    ),
    Field(
        "meshlab_edge_um", "float", "Edge µm", 0.25, help=_HELP["meshlab_edge_um"],
        min=0.05, max=2, step=0.05, slot="more", tune=True, wire=_GEOMETRY,
        show={"meshlab": ("isotropic",)},
        ids=_ids("meshlab-edge-field", "meshlab-edge"),
    ),
    Field(
        "meshlab_fraction", "float", "Keep", 0.25, help=_HELP["meshlab_fraction"],
        min=0.02, max=1, step=0.05, slot="more", tune=True, wire=_GEOMETRY,
        show={"meshlab": ("qem",)},
        ids=_ids("meshlab-fraction-field", "meshlab-fraction"),
    ),
    Field(
        "meshlab_depth", "int", "Depth", 9, help=_HELP["meshlab_depth"],
        min=5, max=11, step=1, tune=True, wire=_GEOMETRY, ui=False,
        ui_reason="retired from the app with the techniques that read it (2.57.0); the library and the API keep it",
        show={"meshlab": ("poisson",)},
    ),
    Field(
        "reduce_fraction", "percent", "Decimate", 1.0, help=_HELP["reduce_fraction"], help_by=_HELP_BY["reduce_fraction"],
        min=0.1, max=1, step=0.05, server=(("gt", 0), ("le", 1)), slot="strip", tune=True,
        wire=_GEOMETRY_ARGS,
        inert=({"when": {"method": ("closedcurve",)},
                "why": "Closed curve ignores this; Outline detail sets its triangles."},
               {"when": {"method": ("poisson",)},
                "why": "Screened Poisson ignores this; its Face cap sets the triangles."}),
        ids=_ids("reduce-field", "reduce-frac", out="reduce-out"),
    ),
    # Typed or picked (2026-10-16).  The floor is 0.005 um: 5 nm is the native XY
    # pixel of the Temporal and Nasal volumes (5.0 and 5.3 nm), finer than the
    # 7.5 nm of Inferior and 2.3 times the 2.2 nm of RC1, RC2, RPC1 and RPC2, and
    # 10 to 18 times finer than a section (50 to 90 nm): nothing an annotator drew
    # is finer, and MATLAB rasterized at 0.01.  The server's limits stop a whole
    # cell long before it (RPC1 c2628's finest is 0.021 um, Inferior c16137's
    # 0.011); a small structure can go that far.  The server still accepts any
    # pixel above 0 (its refusals name the finest that fits).
    Field(
        "pixel_size_um", "numchoice", "Outline detail", 0.05, help=_HELP["pixel_size_um"], help_by=_HELP_BY["pixel_size_um"],
        min=0.005, max=1, server=(("gt", 0), ("le", 1)), slot="strip", tune=True,
        wire=_GEOMETRY_ARGS,
        choices=((1, "1 µm (vessels)"), (0.25, "0.25 µm (whole cells)"), (0.1, "0.10 µm (coarse)"),
                 (0.05, "0.05 µm"), (0.025, "0.025 µm (fine)"), (0.0125, "0.0125 µm (expert)")),
        choice_levels=((0.0125, 3),),
        show={"method": ("closedcurve", "hybrid")},
        ids=_ids("pixel-field", "pixel-size", menu="pixel-size-menu"),
    ),
    # 2.74.0, the user's request of 2026-12-12 ("without leaving averaging or
    # rounding"): the 3x3x3 box is MATLAB's and stays the default everywhere.
    Field(
        "curve_blur", "enum", "Outline blur", "box", help=_HELP["curve_blur"],
        choices=(("box", "across 3 sections"), ("plane", "within each section"),
                 ("none", "none (as traced)")),
        server_enum=True, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve",)},
        ids=_ids("curve-blur-field", "curve-blur"),
    ),
    Field(
        "curve_avg_discs", "float", "Smooth discs ×r", 0.0, help=_HELP["curve_avg_discs"], help_by=_HELP_BY["curve_avg_discs"],
        min=0, max=3, step=0.1, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve", "cylinder", "curvemesh", "hybrid", "poisson")},
        ids=_ids("curve-avg-discs-field", "curve-avg-discs"),
    ),
    Field(
        "curve_avg_paths", "float", "Smooth outlines µm", 0.0, help=_HELP["curve_avg_paths"], help_by=_HELP_BY["curve_avg_paths"],
        min=0, max=2, step=0.05, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve", "hybrid", "poisson")},
        ids=_ids("curve-avg-paths-field", "curve-avg-paths"),
    ),
    Field(
        "surface_smooth_um", "float", "Smooth surface µm", 0.0, help=_HELP["surface_smooth_um"], help_by=_HELP_BY["surface_smooth_um"],
        min=0, max=2, step=0.05, slot="strip", tune=True, wire=_GEOMETRY,
        ids=_ids("surface-smooth-field", "surface-smooth"),
    ),
    Field(
        "curve_links_um", "float", "Curve links µm", 0.0, help=_HELP["curve_links_um"], help_by=_HELP_BY["curve_links_um"],
        min=0, max=20, step=0.25, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve", "poisson")},
        ids=_ids("curve-links-field", "curve-links"),
    ),
    Field(
        "curve_tie_um", "float", "Join gaps µm", 0.0, help=_HELP["curve_tie_um"], app_default=5.0,
        min=0, max=20, step=0.25, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve",)},
        ids=_ids("curve-tie-field", "curve-tie"),
    ),
    Field(
        "curve_bridge_um", "float", "Bridge skips µm", 1.0, help=_HELP["curve_bridge_um"], help_by=_HELP_BY["curve_bridge_um"],
        min=0, max=10, step=0.1, slot="more", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve", "hybrid", "poisson")},
        ids=_ids("curve-bridge-field", "curve-bridge"),
    ),
    Field(
        "curve_link_bridge_um", "float", "Follow links µm", 5.0,
        help=_HELP["curve_link_bridge_um"], help_by=_HELP_BY["curve_link_bridge_um"],
        min=0, max=50, step=0.5, slot="more", tune=True, wire=_GEOMETRY,
        show={"method": ("closedcurve", "hybrid", "poisson")},
        ids=_ids("curve-link-bridge-field", "curve-link-bridge"),
    ),
    # 2.55.0: Screened Poisson (Kazhdan and Hoppe 2013) from the annotations.
    Field(
        "poisson_um", "float", "Detail µm", 0.0, help=_HELP["poisson_um"],
        min=0, max=1, step=0.005, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("poisson",)},
        ids=_ids("poisson-um-field", "poisson-um"),
    ),
    Field(
        "poisson_weight", "float", "Fit α", 4.0, help=_HELP["poisson_weight"],
        min=0, max=32, step=0.5, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("poisson",)},
        ids=_ids("poisson-weight-field", "poisson-weight"),
    ),
    Field(
        "poisson_faces", "int", "Face cap", 1_000_000, help=_HELP["poisson_faces"],
        min=0, max=5_000_000, step=50_000, slot="strip", tune=True, wire=_GEOMETRY,
        show={"method": ("poisson",)},
        ids=_ids("poisson-faces-field", "poisson-faces"),
    ),
    Field(
        "color_by_strata", "bool", "Color by strata", False, scope="view", wire=_VIEW, ui=False,
        ui_reason="a per-cell display choice: the cell panel's depth coloring owns it, and "
                  "Apply keeps each cell's own",
    ),
    Field(
        "clip_ipl", "optfloat", "Clip IPL", None, help=_HELP["clip_ipl"], step=0.05,
        slot="more", scope="view", wire=_VIEW, companion="keep_above", placeholder="off",
        ids=_ids("clip-field", "clip-ipl", side="clip-side"), figure="clip",
    ),
    Field(
        "keep_above", "bool", "Keep above", True, scope="view", wire=_VIEW,
        choices=(("above", "above"), ("below", "below")), ui=False,
        ui_reason="edited by the Clip IPL control (its side select), not on its own",
    ),
    Field(
        "clip_z", "optfloat", "Clip Z", None, scope="view", wire=_VIEW, ui=False,
        in_render=False,
        ui_reason="API-only: a cut by section depth, which the app does by Hide above/below "
                  "(a view change, not a rebuild)",
    ),
    # 2026-10-22: James Anderson's request; one method for every volume.  The
    # library and the API keep MATLAB's column; the app measures along the normals.
    Field(
        "ipl_method", "enum", "IPL depth", "column", app_default="normal",
        choices=(("normal", "along the layers' normals"), ("column", "straight along Z (MATLAB)")),
        server_enum=True, scope="view", wire=_VIEW, ui=False, in_render=False,
        ui_reason="one choice for the whole page, the Settings tab's: how Clip IPL and depth "
                  "coloring measure depth, as the Stratification tab does",
    ),
    # 2026-10-22, the request's second stage: the cells drawn on a flattened IPL
    # depth axis, Z = fraction x the volume's median IPL thickness along the
    # normals (0 = INL), at 1:1 with X and Y.  Off everywhere by default.
    Field(
        "ipl_flatten", "bool", "Flatten IPL", False, help=_HELP["ipl_flatten"],
        scope="view", wire=_VIEW, ui=False, in_render=False,
        ui_reason="one choice for the whole view, the Display panel's: every cell is drawn on "
                  "the flattened axis or none is, as their layers are",
    ),
)

#: Where the controls sit, in DOM order: the render panel's row, then its More menu.
PANEL_SLOTS: dict[str, tuple[str, ...]] = {
    "strip": (
        "method", "pathway", "smooth_iterations", "reduce_fraction", "pixel_size_um", "curve_blur",
        "poisson_um", "poisson_weight", "poisson_faces", "curve_avg_discs", "curve_avg_paths",
        "surface_smooth_um", "curve_links_um", "curve_tie_um",
        "voxel_smooth_um", "tie_um", "voxel2_um", "voxel2_faces", "voxel2_blend_um", "exact_tube_deg",
        "tube_depth_um",
    ),
    "more": (
        "meshlab", "meshlab_edge_um", "meshlab_fraction", "post_order",
        "curve_bridge_um", "curve_link_bridge_um", "clip_ipl",
    ),
}

#: The render options panel's levels: each shows what the ones before it show,
#: and more.  An option set away from its technique's default shows at every level.
LEVELS: tuple[str, ...] = ("Simple", "Standard", "Advanced", "Expert")

#: The panel's steps, in the order a person decides (the render audit of
#: 2026-12-11): which technique, how fine and how closely held, what counts as
#: connected, how many triangles and what finishes them, and what is shown.
STEPS: tuple[tuple[str, str], ...] = (
    ("technique", "Technique"),
    ("detail", "Detail and fit"),
    ("connection", "Connection"),
    ("triangles", "Triangles and finishing"),
    ("view", "View"),
)

#: Where each control of the 3D render's panel sits: its step, in order, and the
#: level (an index into ``LEVELS``) that shows it.  Every option with a
#: ``PANEL_SLOTS`` place has one here (Render compare's panes keep the slots).
#: Simple holds each technique's own size and fit: Outline detail for Closed
#: curve, Detail and Fit for Screened Poisson, Detail, Envelope and Passes for
#: Voxel remesh.  Method and Pathway sit in the Technique step and never show
#: (``carried``): the technique picker there sets both.
PANEL_LAYOUT: dict[str, tuple[tuple[str, int], ...]] = {
    "technique": (("method", 2), ("pathway", 2)),
    "detail": (
        ("pixel_size_um", 0), ("curve_blur", 3), ("poisson_um", 0), ("voxel2_um", 0),
        ("smooth_iterations", 0), ("voxel_smooth_um", 0), ("poisson_weight", 0),
        ("surface_smooth_um", 1), ("voxel2_blend_um", 2),
    ),
    "connection": (
        ("curve_avg_discs", 1), ("curve_avg_paths", 1), ("curve_tie_um", 1), ("tie_um", 1),
        ("curve_link_bridge_um", 1), ("curve_bridge_um", 2), ("curve_links_um", 2),
        ("exact_tube_deg", 2), ("tube_depth_um", 2),
    ),
    "triangles": (
        ("reduce_fraction", 1), ("voxel2_faces", 1), ("poisson_faces", 1), ("post_order", 2),
        ("meshlab", 3), ("meshlab_edge_um", 3), ("meshlab_fraction", 3),
    ),
    "view": (("clip_ipl", 1),),
}

_BY_KEY = {f.key: f for f in FIELDS}


def field_by_key(key: str) -> Field:
    return _BY_KEY[key]


def api_defaults() -> dict[str, Any]:
    """Every option's default as the library and bare API have it."""
    return {f.key: f.default for f in FIELDS}


def app_defaults() -> dict[str, Any]:
    """Every option's default as the web app starts (``DEFAULT_RENDER``'s values)."""
    return {f.key: f.app_value() for f in FIELDS}


# -- the named techniques -----------------------------------------------------
@dataclass(frozen=True, eq=False)
class Preset:
    """A named technique: a method and pathway (and, for the MeshLab entries,
    a MeshLab mode) that fill the same form.

    One list feeds the render bar's picker, every Render compare pane's picker
    and ``sbfsem-measure``'s ``--technique`` names.  ``set`` is what the preset
    adds to the technique's defaults in the app; ``measure_set`` is what the
    command line adds on top, for a measurement that wants a fixed value the
    app seeds per cell instead (a tube is measured unsmoothed, a closed-curve
    volume at the 0.25 um the app uses for whole cells).  ``short`` is a
    narrower label for a pane header, where there is one.  ``requires`` names
    an optional server feature (``REQUIRES``) the preset needs.  ``family`` is
    the group the pickers list it under (``FAMILIES``).  ``also`` names other
    pathways that are this technique (a blood vessel's Hybrid sweeps its discs as
    Adaptive ring + Taubin tubes).  A ``retired`` technique (2.57.0) is in no
    picker of the app, which reads it as Voxel remesh; ``sbfsem-measure``, the
    library and the API keep it.
    """

    id: str
    label: str
    method: str
    pathway: str
    family: str
    short: str | None = None
    set: Mapping[str, Any] = field(default_factory=dict)
    measure_set: Mapping[str, Any] = field(default_factory=dict)
    requires: str | None = None
    also: tuple[str, ...] = ()
    retired: bool = False

    def meshlab(self) -> str:
        return str(self.set.get("meshlab", "none"))

    def to_js(self) -> dict[str, Any]:
        return _plain({
            "id": self.id, "label": self.label, "short": self.short, "method": self.method,
            "pathway": self.pathway, "family": self.family, "set": dict(self.set),
            "requires": self.requires, "also": list(self.also),
        })


#: The groups the technique pickers list the presets under (the render audit's
#: families, 2026-12-11): what each does with the annotations.  The app's
#: default first (2.57.0).
FAMILIES: tuple[tuple[str, str], ...] = (
    ("smooth", "Smooth"),
    ("faithful", "Held to the annotations"),
    ("matlab", "MATLAB"),
)

#: In the order the pickers list them: the six techniques of the app (the render
#: audit's section 7, built as 2.57.0), then the retired ones, which only
#: ``sbfsem-measure`` names.  (The tube is geometry-identical at 0, 1 and 3
#: smoothing passes, so it carries no ``smooth_iterations`` of its own and
#: shares the main view's cached mesh.)  The three MeshLab entries put Voxel
#: remesh through MeshLab, so a measurement can say what each remesh costs; in
#: the app MeshLab's isotropic and quadric remesh are the Finish choice of any
#: technique.
PRESETS: tuple[Preset, ...] = (
    Preset("voxel2", "Voxel remesh", "cylinder", "voxel2", "smooth"),
    # Kazhdan's solver is MeshLab's: offered only where the server has it.
    Preset("poisson", "Screened Poisson (annotations)", "poisson", "original", "faithful",
           short="Screened Poisson", requires="meshlab"),
    Preset("closedcurve", "Closed curve volume", "closedcurve", "original", "faithful",
           measure_set={"pixel_size_um": 0.25}),
    # Always the one field (2.57.0); a blood vessel's discs are swept as tubes,
    # the field's work over a vessel's extent being minutes where tubes are seconds.
    Preset("hybrid", "Hybrid (discs + curves)", "hybrid", "voxel2", "faithful",
           also=("adaptive_taubin",), measure_set={"pixel_size_um": 0.25}),
    Preset("original", "Original (MATLAB)", "cylinder", "original", "matlab"),
    Preset("tube", "Tube (curveToMesh)", "curvemesh", "original", "matlab",
           measure_set={"smooth_iterations": 0}),
    # Retired from the app in 2.57.0 (the render audit's measurements, section 7).
    Preset("voxel", "Voxel remesh orig", "cylinder", "voxel", "smooth", retired=True),
    Preset("convolution", "Convolution surface", "cylinder", "convolution", "smooth",
           retired=True),
    Preset("ultraliser", "Ultraliser (voxelized proxies)", "cylinder", "ultraliser", "smooth",
           short="Ultraliser", retired=True),
    Preset("adaptive", "Adaptive + Taubin", "cylinder", "adaptive_taubin", "matlab",
           retired=True),
    Preset("wrap", "Wrap (cube fit)", "cylinder", "wrap", "smooth", retired=True),
    Preset("voxel2_iso", "Voxel remesh + MeshLab isotropic", "cylinder", "voxel2", "smooth",
           set={"meshlab": "isotropic"}, requires="meshlab", retired=True),
    Preset("voxel2_qem", "Voxel remesh + MeshLab quadric", "cylinder", "voxel2", "smooth",
           set={"meshlab": "qem"}, requires="meshlab", retired=True),
    Preset("voxel2_poisson", "Voxel remesh + MeshLab Poisson", "cylinder", "voxel2", "smooth",
           set={"meshlab": "poisson"}, requires="meshlab", retired=True),
)

#: The techniques the app offers, in the pickers' order.
APP_PRESETS: tuple[Preset, ...] = tuple(p for p in PRESETS if not p.retired)

_PRESET_BY_ID = {p.id: p for p in PRESETS}


def preset_by_id(preset_id: str) -> Preset:
    return _PRESET_BY_ID[preset_id]


def technique_table() -> dict[str, dict[str, Any]]:
    """The presets as render options, as ``sbfsem-measure`` names them."""
    return {
        p.id: {"method": p.method, "pathway": p.pathway, **p.set, **p.measure_set}
        for p in PRESETS
    }


# -- the most accurate render -------------------------------------------------
#: The render the app builds closest to the annotations, whatever it costs
#: (2.68.0): the Expert level's Most accurate button writes it into the render
#: panel over the app's defaults (:func:`most_accurate`), and ``sbfsem-measure``
#: names it ``accurate``.  It sets every option Screened Poisson reads:
#:
#: * Fit α at its most (32), so the solve is held to the annotations' points as
#:   hard as the panel allows: 0 is unscreened Poisson, which averages them;
#: * the automatic Detail (half the radius of the thinnest 2 % of processes, at
#:   most 0.1 µm, coarser only past the solver's 3 million triangles) and no Face
#:   cap, so nothing is decimated away;
#: * Bridge skips and Follow links at the app's 1 and 5 µm, which join a cell's
#:   pieces across skipped sections without moving an outline;
#: * nothing that moves an annotation or smooths the surface (Smooth discs, Smooth
#:   outlines, Smooth surface, Curve links, Tube depth 0) and no Finish, which would
#:   remesh the surface it fitted.
#:
#: Measured with ``sbfsem-measure`` (2.66.0), the mean distance from the
#: annotations' rims to the surface, and how many pieces: RC1 c9025 (12 discs,
#: 2,634 traced outlines) 0.018 µm, 1 piece, against 0.020 at Fit α 4 and the Face
#: cap 1,000,000, 0.041 for Closed curve at 0.035 µm, and 0.041 in 20 pieces at
#: Fit α 0; no outline more than 0.25 µm off, where Closed curve left 285 (its
#: 3×3×3 smoothing of the raster votes across three sections).  Against Fit α 4
#: with the Face cap 1,000,000, the same distance on RPC1 c262 went from 0.024 to
#: 0.018 µm, Inferior c1178 0.055 to 0.043 and c943 (discs only) 0.069 to 0.067,
#: in about the same time (20, 20 and 2.6 s here).  The options the
#: technique does not read are left at the app's defaults; those of the view
#: (Clip IPL) are the panel's own.
MOST_ACCURATE: Mapping[str, Any] = MappingProxyType({
    "method": "poisson",
    "pathway": "original",
    "poisson_weight": 32.0,
    "poisson_um": 0.0,
    "poisson_faces": 0,
    "curve_bridge_um": 1.0,
    "curve_link_bridge_um": 5.0,
    "curve_avg_discs": 0.0,
    "curve_avg_paths": 0.0,
    "surface_smooth_um": 0.0,
    "curve_links_um": 0.0,
    "tube_depth_um": 0.0,
    "meshlab": "none",
})


def most_accurate(current: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Every render option for the most accurate render: the app's defaults,
    the view's options from ``current`` (the panel as it stands), and
    :data:`MOST_ACCURATE` over them.  ``renderpanel.js``'s ``mostAccurateRender``
    does the same in the browser."""
    options = app_defaults()
    for f in FIELDS:
        if f.scope == "view" and current is not None and f.key in current:
            options[f.key] = current[f.key]
    options.update(MOST_ACCURATE)
    return options


# -- when a field applies ---------------------------------------------------
@dataclass(frozen=True)
class FieldState:
    hidden: bool
    inert: bool
    why: str
    disabled: bool
    title: str


def field_state(
    options: Mapping[str, Any] | None = None, ctx: Mapping[str, Any] | None = None,
) -> dict[str, FieldState]:
    """Which fields hide, grey out or disable for ``options``.

    The reference evaluator: ``renderoptions.js``'s ``fieldState`` does the same
    in the browser and is checked against :func:`visibility_cases`.  A field is
    hidden unless every ``show`` rule holds; a visible field is inert when every
    option of one of its ``inert`` rules holds one of the rule's values (the first
    rule says why); a field that ``requires``
    a server feature is disabled when ``ctx`` has ``<feature>Off``.  A hidden
    field is never inert: nobody can see it.
    """
    full = {**app_defaults(), **(options or {})}
    ctx = ctx or {}
    out: dict[str, FieldState] = {}
    for f in FIELDS:
        hidden = any(full.get(k) not in allowed for k, allowed in f.show.items())
        inert, why = False, ""
        if not hidden:
            for rule in f.inert:
                if all(full.get(k) in values for k, values in rule["when"].items()):
                    inert, why = True, rule["why"]
                    break
        disabled = bool(f.requires and ctx.get(f"{f.requires}Off"))
        out[f.key] = FieldState(
            hidden=hidden, inert=inert, why=why, disabled=disabled,
            title=REQUIRES[f.requires] if disabled and f.requires else "",
        )
    return out


#: Techniques the help names other than by their label's first words.
_HELP_NAMES = {"closedcurve": "Closed curve"}


def technique_name(preset: Preset) -> str:
    """A technique as the help names it: its short name, else its label without
    the words in brackets ("Hybrid (discs + curves)" is Hybrid; "Closed curve
    volume" is Closed curve, as every help text says)."""
    return _HELP_NAMES.get(preset.id) or preset.short or preset.label.split(" (")[0]


def techniques_of(f: Field) -> list[Preset]:
    """The app's techniques that show ``f`` and read it, in the pickers' order.

    Each technique at its defaults, with the field's own conditions that are not
    the technique's met (Edge µm shows when Finish is isotropic): the field counts
    when it is neither hidden nor greyed there.  What the help's first line says,
    and what ``tests/unit/test_help_movies.py`` holds each movie to."""
    out = []
    for p in APP_PRESETS:
        options = {**app_defaults(), "method": p.method, "pathway": p.pathway, **p.set}
        for key, allowed in f.show.items():
            if key not in ("method", "pathway") and options.get(key) not in allowed:
                options[key] = allowed[0]
        state = field_state(options)[f.key]
        if not state.hidden and not state.inert:
            out.append(p)
    return out


def applies_text(f: Field) -> str:
    """The help's first line: which techniques use the option ("Used by Closed
    curve, Hybrid and Screened Poisson."), from the rules that show and grey it,
    so it cannot disagree with the panel.  Empty for an option no technique uses."""
    names = [technique_name(p) for p in techniques_of(f)]
    if not names:
        return ""
    if len(names) == len(APP_PRESETS):
        return "Used by every technique."
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f"Used by {listed}."


def help_for(f: Field, state: FieldState | None = None, technique: str | None = None) -> str:
    """The hover help of ``f`` for a panel in ``state`` set to ``technique`` (a
    preset id): why it is greyed, when it is; which techniques use it; the general
    text; and what it does under ``technique``, when that has words of its own.
    ``renderoptions.js``'s ``helpFor`` composes the same."""
    inert = bool(state and state.inert)
    parts = [state.why if inert and state else "", applies_text(f), f.help,
             "" if inert or not technique else f.help_by.get(technique, "")]
    return "\n\n".join(p for p in parts if p)


def match_preset(options: Mapping[str, Any], retired: bool = False) -> Preset | None:
    """The named technique a set of options is, as the browser's ``matchPreset``
    names it: the presets of its method and pathway (or one of its ``also``), the
    one with its MeshLab mode first; ``None`` for a method and pathway no preset
    has.  A method that reads no pathway (Closed curve, Screened Poisson) is its
    preset whatever the pathway says: picked from the Method list, it keeps the
    app's Voxel remesh pathway, and was "Custom…" until 2.55.0.  The app's six
    techniques only, unless ``retired``: then the app's first, the retired after."""
    method = options.get("method")
    pathway = options.get("pathway")
    pool = PRESETS if retired else APP_PRESETS
    same = [p for p in pool if p.method == method
            and (method in PATHWAYLESS_METHODS or p.pathway == pathway or pathway in p.also)]
    meshlab = options.get("meshlab", "none") or "none"
    for preset in same:
        if preset.meshlab() == meshlab:
            return preset
    return same[0] if same else None


#: Options whose 0 is a setting of its own, as their help says.
_ZERO_MEANS = {"voxel2_um": "automatic", "voxel2_faces": "no cap", "poisson_um": "automatic",
               "poisson_faces": "no cap"}


def option_text(f: Field, value: Any) -> str:
    """An option's value as the panel shows it: an enum by its label, a percent
    as one, a blank optional number as "none", numbers without trailing zeros
    and whole counts with thousands separators."""
    if f.choices:
        for choice, label in f.choices:
            if choice == value:
                return str(label)
    if f.key in _ZERO_MEANS and value is not None and float(value) == 0:
        return f"0 ({_ZERO_MEANS[f.key]})"
    if value is None:
        return "none"
    if f.kind == "bool":
        return "on" if value else "off"
    if f.kind == "percent":
        return f"{float(value) * 100:g} %"
    if isinstance(value, bool):
        return "on" if value else "off"
    if isinstance(value, int) or (f.kind == "int" and float(value).is_integer()):
        return f"{int(value):,}"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


@dataclass(frozen=True)
class OptionRow:
    """One render option of a set, in words: its label, the value (``text``),
    the technique's default (``default_text``), whether the value is not that
    default (``changed``), and whether the build ignores it here (``inert``,
    with ``why``)."""

    key: str
    label: str
    value: Any
    text: str
    default_text: str
    changed: bool
    inert: bool
    why: str


def describe_options(options: Mapping[str, Any]) -> list[OptionRow]:
    """The geometry options a build with ``options`` shows, in the panel's
    order and words: every option the technique does not hide, against the
    defaults the app starts the technique with (the app's defaults with the
    preset's method, pathway and own settings on top; a person's saved
    technique defaults live in their browser and are not known here).  What
    the report prints for a rendering."""
    full = {**app_defaults(), **dict(options)}
    preset = match_preset(full)
    defaults = {**app_defaults(), **({"method": preset.method, "pathway": preset.pathway,
                                      **preset.set} if preset else {})}
    states = field_state(full)
    rows: list[OptionRow] = []
    for f in FIELDS:
        if f.scope != "geometry" or "body" not in f.wire or states[f.key].hidden:
            continue
        value, default = full.get(f.key), defaults.get(f.key)
        if isinstance(value, float) and isinstance(default, (int, float)):
            changed = abs(float(value) - float(default)) > 1e-12 * max(1.0, abs(float(default)))
        else:
            changed = value != default
        rows.append(OptionRow(
            key=f.key, label=f.label, value=value, text=option_text(f, value),
            default_text=option_text(f, default), changed=bool(changed),
            inert=states[f.key].inert, why=states[f.key].why,
        ))
    return rows


def visibility_cases() -> list[dict[str, Any]]:
    """Every method x pathway x MeshLab mode, with and without MeshLab on the
    server: what :func:`field_state` says, in the form the node tests read."""
    cases: list[dict[str, Any]] = []
    for meshlab_off in (False, True):
        for method, _ in field_by_key("method").choices:
            for pathway, _ in field_by_key("pathway").choices:
                for mode, _ in field_by_key("meshlab").choices:
                    options = {"method": method, "pathway": pathway, "meshlab": mode}
                    states = field_state(options, {"meshlabOff": meshlab_off})
                    cases.append({
                        "options": options,
                        "ctx": {"meshlabOff": meshlab_off},
                        "hidden": [k for k, s in states.items() if s.hidden],
                        "inert": {k: s.why for k, s in states.items() if s.inert},
                        "disabled": {k: s.title for k, s in states.items() if s.disabled},
                    })
    return cases


def fixture_source() -> str:
    """``tests/fixtures/render_visibility.json``."""
    return json.dumps(visibility_cases(), ensure_ascii=False, indent=1) + "\n"


# -- the browser's copy -----------------------------------------------------
def js_source() -> str:
    """``src/sbfsem_web/static/js/render-schema.js``: the schema as data."""
    lines = [
        "// Generated by `python -m sbfsem.service.render_schema > src/sbfsem_web/static/js/render-schema.js`.",
        "// Do not edit by hand: tests/unit/test_render_schema.py asserts it matches the Python",
        "// schema (src/sbfsem/service/render_schema.py), which is where a render option is declared.",
        "//",
        "// Data only: renderoptions.js builds the defaults, bounds and rules from it,",
        "// and renderform.js builds the controls.",
        "",
        "export const RENDER_FIELDS = [",
    ]
    for f in FIELDS:
        lines.append("  " + json.dumps(f.to_js(), ensure_ascii=False) + ",")
    lines += [
        "];",
        "",
        "// Where the controls sit, in DOM order.",
        "export const RENDER_SLOTS = "
        + json.dumps({k: list(v) for k, v in PANEL_SLOTS.items()}, ensure_ascii=False) + ";",
        "",
        "// What a control says when the server lacks the optional feature it needs.",
        "export const RENDER_REQUIRES = " + json.dumps(REQUIRES, ensure_ascii=False) + ";",
        "",
        "// The methods that read no pathway (a preset of theirs matches any pathway).",
        "export const RENDER_PATHWAYLESS = " + json.dumps(list(PATHWAYLESS_METHODS)) + ";",
        "",
        "// The 3D render panel's levels, steps and layout: { step: [[key, level], ...] }.",
        "export const RENDER_LEVELS = " + json.dumps(list(LEVELS)) + ";",
        "export const RENDER_STEPS = " + json.dumps([list(x) for x in STEPS], ensure_ascii=False) + ";",
        "export const RENDER_LAYOUT = "
        + json.dumps({k: [list(x) for x in v] for k, v in PANEL_LAYOUT.items()}, ensure_ascii=False) + ";",
        "",
        "// The groups the technique pickers list the presets under.",
        "export const RENDER_FAMILIES = " + json.dumps([list(x) for x in FAMILIES], ensure_ascii=False) + ";",
        "",
        "// The named techniques, in the order the pickers list them.",
        "export const RENDER_PRESETS = [",
    ]
    for p in APP_PRESETS:
        lines.append("  " + json.dumps(p.to_js(), ensure_ascii=False) + ",")
    lines += [
        "];",
        "",
        "// The most accurate render the app builds (2.68.0): the Expert level's Most accurate",
        "// button writes it over the app's defaults (renderpanel.js mostAccurateRender).",
        "export const RENDER_MOST_ACCURATE = "
        + json.dumps(_plain(dict(MOST_ACCURATE)), ensure_ascii=False) + ";",
        "",
        "// The techniques retired from the app (2.57.0): a render that names one loads",
        "// as Voxel remesh, and these name what it was.",
        "export const RENDER_RETIRED = [",
    ]
    for p in PRESETS:
        if p.retired:
            lines.append("  " + json.dumps(p.to_js(), ensure_ascii=False) + ",")
    lines += ["];"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    # ``python -m sbfsem.service.render_schema`` writes the browser's copy;
    # ``--fixture`` writes the visibility fixture the node tests read.
    sys.stdout.write(fixture_source() if "--fixture" in sys.argv[1:] else js_source())
