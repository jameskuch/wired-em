// The Render compare tab: one cell, several renderings, side by side.
//
// Each pane owns a full Renderer3D over the same cell, with the cameras kept in
// lockstep so orbiting one pane orbits them all -- the eye compares surfaces,
// not viewpoints.  A pane holds up to four surface LAYERS drawn together (a
// layer is one rendering of the cell: its own technique and options, color,
// opacity, visibility, surface, wire and, when ticked, the annotations of the copy
// of the cell it is built from), plus the Position shift layer.  A pane can also be a Difference: mesh A colored by its
// signed distance to mesh B (computed server-side with the measurement's own
// resolution reported), which turns "these look different" into microns.
//
// Everything that takes time is a server job (api.mesh, api.deviationJob,
// api.diffJob), so nothing here can hit the gateway's timeout; each pane shows
// its job on a progress card and its failure on a banner (jobcard.js).  A LAYER
// is always in one state -- idle, queued, building, measuring, ready, stale,
// error-build, error-measure or stopped (CompareView._stateOf) -- the pane's is
// the worst of its layers' (comparelayers.js worstState), and the header chips,
// the card, the legend dimming and the toolbar's summary line are all drawn
// from them.
//
// A technique layer owns a complete, private set of render options
// (`layer.config.options`): the same ones, from the same schema, that the 3D
// render panel edits, shown by the same form in the options panel the pane's
// header arrow opens (compareoptions.js) for the layer being edited.  Its preset
// select only names what the options are, and is re-derived from them after
// every edit.  Editing rebuilds nothing: the layer goes out of date, and Compare
// rebuilds the ones that are.
//
// Work is scheduled per pane: one serial queue each, at most three panes
// working at once (comparelayers.js WorkQueues), and a mesh downloaded for one
// layer is shared by every layer that asks for the same one (MeshCache), so a
// technique in three panes is built and parsed once.
//
// Two rules the measurements depend on:
//   * A layer measures the surface it HOLDS, not the settings it shows now.
//     `layer.builtOptions` / `layer.builtKey` are the options that produced
//     `layer.mesh`, set together with it; the error map and a Difference are
//     requested from that snapshot, never from `_layerOptions(layer)`.  Changing
//     a knob makes the layer stale (the chip says so); it does not change what
//     is measured.
//   * A measurement result carries no geometry.  It is attached to the layer's
//     own mesh only when it names that mesh (`mesh_id`, `n_vertices`);
//     otherwise the mesh is fetched again once and measured again, and a
//     second mismatch is an error rather than a wrong picture.

import { api } from './api.js';
import { Renderer3D } from './render3d.js';
import { ViewCube } from './viewcube.js';
import { ENDED as PIVOT_ENDED, pivotAtPointer } from './pivot.js';
import { loadGeneration } from './state.js';
import { JobCard, formatElapsed } from './jobcard.js';
import { SliceState, SHIFT_DEFAULTS, normalizeShiftDisplay, pairsFor } from './shifts.js';
import {
  applySliceKey, buildLayer, drawLayer, sliceCenters, syncSlice, thresholdsForPair, ThresholdMemory,
} from './shiftlayer.js';
import { buildShiftStrip } from './shiftpanel.js';
import { ShiftLegend, legendBlocks } from './shiftlegend.js';
import {
  RENDER_REQUIRES, MESH_OPTION_KEYS, CURVE_METHODS, matchPreset, presetOptions,
  curvePixelSeed, techniqueDefaults, hybridPathwayFor, DEFAULT_RENDER,
} from './renderoptions.js';
import { mostAccurateRender, techniqueGroups } from './renderpanel.js';
import {
  sectionAtFraction, sectionLanes, signedErrorPaint, signedFaintGradient, stripScale, stripSegments, worstSpots,
} from './errorpaint.js';
import {
  OptionsPanel, paneOptions, presetById, geometryOf, techniqueName, copyTuning, resetOptions,
  saveTuning,
} from './compareoptions.js';
import {
  MAX_LAYERS, MAX_PANES, MIN_PANES, GHOST_OPACITY, DISC_COLOR, DISC_OPACITY,
  newLayerStyle, nextColor, clampOpacity, wireColorFor, shortName, pickOptions, stableKey, meshKey,
  worstState, moveItem, normalizeZRange, normalizeHex, MeshCache, WorkQueues,
} from './comparelayers.js';
import {
  normalizeRegistration, registrationTag, registrationOfTag, registrationLabel, registrationShort,
  registrationChoices, copyLoadBody, correctionName, copyLabel,
} from './registrations.js';
import { SETTINGS_VERSION, keptLayer, restoredSettings } from './comparesettings.js';

/** The render options the measurement endpoints accept: the whole of a layer's
 * snapshot (`builtOptions`).  They come from the render schema, so a layer, the
 * 3D render panel and the server name the same set. */
export { MESH_OPTION_KEYS };

/** Diverging blue–white–red colors for signed distances at ±scale. */
function divergingColors(values, scale) {
  const colors = new Float32Array(values.length * 3);
  const neg = [0.23, 0.45, 0.92];   // A inside B
  const pos = [0.86, 0.22, 0.22];   // A outside B
  for (let i = 0; i < values.length; i += 1) {
    let t = values[i] / scale;
    if (t > 1) t = 1; else if (t < -1) t = -1;
    const end = t < 0 ? neg : pos;
    const w = Math.abs(t);
    colors[3 * i] = 1 + (end[0] - 1) * w;
    colors[3 * i + 1] = 1 + (end[1] - 1) * w;
    colors[3 * i + 2] = 1 + (end[2] - 1) * w;
  }
  return colors;
}

/**
 * Error colors for absolute distances, 0 to `scale`: light gray where the
 * render and the annotations agree, amber half way, red at the scale and
 * beyond.  Gray rather than a dark end, so the part that is right is still a
 * surface you can see on the dark viewport.
 */
const ERROR_STOPS = [[0.85, 0.87, 0.90], [1.0, 0.69, 0.0], [0.85, 0.12, 0.23]];
const ERROR_GRADIENT = `linear-gradient(to right, ${ERROR_STOPS.map(
  (stop) => `rgb(${stop.map((c) => Math.round(c * 255)).join(',')})`).join(', ')})`;

function errorColors(values, scale) {
  const colors = new Float32Array(values.length * 3);
  for (let i = 0; i < values.length; i += 1) {
    const t = Math.min(1, Math.max(0, values[i] / scale)) * 2;
    const [from, to] = t < 1 ? [ERROR_STOPS[0], ERROR_STOPS[1]] : [ERROR_STOPS[1], ERROR_STOPS[2]];
    const w = t < 1 ? t : t - 1;
    for (let c = 0; c < 3; c += 1) colors[3 * i + c] = from[c] + (to[c] - from[c]) * w;
  }
  return colors;
}

/** Whether an error map carries its sides (2.63.0): a signed distance for every
 * vertex of the mesh on screen.  A map from an older server has none. */
function signedMap(dev, mesh) {
  return Array.isArray(dev?.vertex_signed_um) && !!mesh
    && dev.vertex_signed_um.length === mesh.n_vertices;
}

/** A share of the surface's area as a percent: 0.4 % rather than 0 %. */
function percentText(share) {
  const p = 100 * (share || 0);
  return `${p > 0 && p < 1 ? p.toFixed(1) : Math.round(p)} %`;
}

// The Position shift layer of a pane lives under its own key: it does not depend
// on the pane's layers, so a failed build or a cleared layer leaves it alone.
const SHIFT_KEY = 'cmp-shift';
// A layer's annotations overlay (its annotations box, 2.66.0): the annotations of the copy of the
// cell the layer is built from, under a key of its own beside the layer's surface (`L3`, `A3`).
// (A key never holds a '/': the renderer reads the text before one as a volume.)
const annotationKey = (id) => `A${id}`;
// Display → Mark damaged sections (the main page's box): its rings in a pane.
const DAMAGED_KEY = 'cmp-damaged';
const layerKey = (id) => `L${id}`;

// A pane narrower than this (px) shows its layers as dots: the names are in the
// tooltips and the editor.
const NARROW_PX = 260;

// How many columns the grid has for each pane count (app.css, .compare-grid.panes-N): the view
// cube sits in the last pane of the top row, the grid's top-right corner.
const COLUMNS = [1, 1, 2, 3, 2, 3, 3];

// A one-layer pane whose chips' line has less than this (px) shows its state as a dot, not a word: "out of
// date" is 71 px, the layer's chip at its narrowest 66, and the gaps between them (set when a pane's
// annotations had a 66 px chip of their own there, before 2.66.0).
const CHIP_DOT_BELOW_PX = 215;

// The page-wide popups a control of the layer editor opens (colorpicker.js; the in-page list of selectpicker.js
// stops its own clicks, so none of them reaches here today): a click in one is not a click away from the editor.
const POPUPS_OF_THE_EDITOR = ['.color-pop', '.sel-pop'];

/** Does a measurement result describe exactly this mesh?  The server's copy
 * can differ from the layer's (the cell was reloaded, the cache evicted and the
 * surface rebuilt differently); painting a result over a different mesh would
 * be a wrong picture, so ids and vertex counts must both agree. */
function sameSurface(mesh, result) {
  return !!mesh && !!result
    && (mesh.mesh_id ?? null) === (result.mesh_id ?? null)
    && mesh.n_vertices === result.n_vertices;
}

/** A hover explanation in the app's own panel (data-help), after a long pause. */
function help(node, text) {
  node.dataset.help = text;
  node.dataset.helpDelay = '2000';
  return node;
}

const el = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

const textButton = (text, className, helpText) => {
  const node = el('button', className, text);
  node.type = 'button';
  if (helpText) help(node, helpText);
  return node;
};

/** A labeled checkbox: `{ wrap, box }`; `wrap`'s first child is the box. */
function checkbox(label, checked, onChange, helpText) {
  const wrap = el('label', 'compare-check');
  if (helpText) help(wrap, helpText);
  const box = document.createElement('input');
  box.type = 'checkbox';
  box.checked = checked;
  box.addEventListener('change', () => onChange(box.checked));
  wrap.append(box, document.createTextNode(` ${label}`));
  return { wrap, box };
}

/** The header chip for each state that needs one: [text, what it means]. */
const CHIPS = {
  queued: ['waiting', 'Waiting for its turn: at most three panes build at once, and the layers '
    + 'of a pane are built one after another.'],
  stale: ['out of date',
    'Out of date: you changed this pane’s settings, or the cell, or added a layer, after it was '
    + 'built, so what is shown is the earlier build. Press Compare to rebuild it. Ticking error '
    + 'here rebuilds it with the new settings first, then measures.'],
  stopped: ['stopped',
    'Stopped before it finished. Whatever was built earlier is still shown. '
    + 'Press Compare to carry on.'],
  'error-build': ['failed', 'This pane failed; the red banner over it says why and has Retry.'],
  'error-measure': ['failed', 'This pane’s measurement failed; the red banner over it says '
    + 'why and has Retry. The surface is unchanged.'],
  // A Difference has no surface of its own to keep: its map is removed.
  'error-diff': ['failed', 'This Difference could not be measured; the red banner over it says '
    + 'why and has Retry. The pane shows no map until it succeeds.'],
};

/** What a layer's own chip says beside its name (a pane with several layers only). */
const LAYER_STATE_WORDS = {
  idle: 'not built', queued: 'waiting', building: 'building', measuring: 'measuring',
  stale: 'out of date', stopped: 'stopped', 'error-build': 'failed', 'error-measure': 'failed',
};

/** The Hide within slider's steps between 0 and the error scale. */
const THRESHOLD_STEPS = 200;
// A worst spot (2.73.0) is the error within 2 µm of a point: the camera flies to this distance from it.
const SPOT_VIEW_UM = 8;

/** A volume in µm³ to two figures or more. */
function volumeText(v) {
  if (!Number.isFinite(v)) return '—';
  return v >= 10 ? v.toFixed(1) : v >= 0.1 ? v.toFixed(2) : v.toPrecision(2);
}

/** A distance in µm: three decimals under 0.1 µm, else two. */
function umText(v) {
  return Number.isFinite(v) ? v.toFixed(v < 0.1 ? 3 : 2) : '—';
}

export class CompareView {
  /**
   * `caps()` says what the server can do ({ meshlabOff }), so a MeshLab
   * technique is offered only where it can run; `cell()` is the compared
   * cell's record before the first Compare has made it `this.record`.
   * `mainSettings()` is what the 3D render panel's controls say now, and
   * `sendToMain(options)` puts a layer's geometry options into them (the two
   * bridges to the 3D render; every other bridge stays inside the view).
   * `panel` is the options panel's element and `errorToggle` the toolbar's
   * Error checkbox (both found by id when not given).
   * `onSettings(settings)`, set later (the app sets it once it knows who is signed in), is
   * given every setting of the view (`settings`) a moment after each change, to keep.
   * `onContextMenu({ record, pane, candidates, clientX, clientY })` is a right click in
   * a pane: the app opens the compared cell's menu (what a pane shows is that cell).
   * `volumeInfo(source)` is a volume's `/api/volumes` entry: where its current section
   * transforms are not read (`has_transforms` false), the Position shift offers the
   * section correction alone.
   * `estimates` (renderestimate.js's EstimateCache) puts the server's estimate of a
   * Closed curve or Hybrid layer on the options panel's chip, and marks the settings
   * of a layer that will not build as set (an outline method's Voxel size, a whole-cell
   * field's Fine voxel and Face cap) with the fixes, as the 3D render panel does;
   * `fitPixel(record, options)` answers `{ pixel, why }` when that layer's Voxel size
   * is too fine for the cell: the layer is then built at `pixel` (both optional).
   * `onPivotOff()` is told when the last pane lets go of its pivot point and the label that
   * said so goes (the app takes its hover help down with it).
   * `level` is the 3D render panel's level, `{ get(), set(n) }`: the options panel shows
   * as many options as that panel does, and its own level buttons change both.
   */
  constructor(grid, {
    onStatus, summary, onRunningChange, shiftHost, caps, cell, mainSettings, sendToMain, panel,
    errorToggle, onContextMenu, volumeInfo, estimates, fitPixel, onPivotOff, level,
  } = {}) {
    this.grid = grid;
    this.volumeInfo = volumeInfo || (() => null);
    this.onStatus = onStatus || (() => {});
    this.onRunningChange = onRunningChange || null;
    this.caps = caps || (() => ({}));
    this.cell = cell || (() => this.record);
    this.mainSettings = mainSettings || null;
    this.sendToMain = sendToMain || null;
    this.onContextMenu = onContextMenu || null;
    this.fitPixel = fitPixel || null;
    this.onPivotOff = onPivotOff || null;
    // The pane whose options the window shows, and whether it is up.  The layer it
    // edits is that pane's `editing` layer, and it is that one layer's (`_optionsFor`):
    // another layer in its place closes it.
    this.focus = 0;
    this._optionsOpen = false;
    this._optionsFor = null;
    this._optionsFrom = null;   // what opened it: where it is placed, and where focus goes back
    const host = panel || grid.parentElement?.querySelector?.('#panel-compare-options') || null;
    this.optionsPanel = host ? new OptionsPanel(host, {
      caps: () => this.caps() || {},
      estimates: estimates || null,
      onInput: (key, event) => this._optionsEdited(key, event),
      onTechnique: (value) => this._panelTechnique(value),
      onBridge: (id) => this._bridge(id),
      onAccurate: () => this._mostAccurate(),
      onPick: (set) => this._fixPicked(set),
      onClose: (how) => this._closeFromPanel(how),
      level: level || null,
    }) : null;
    // Its Technique step lists the editor's techniques but Difference, which has no options.
    if (this.optionsPanel?.techSelect) {
      const select = this.optionsPanel.techSelect;
      this._fillTechniques(select, 'voxel2');
      for (const option of [...select.options]) if (option.value === 'diff') option.remove();
    }
    // The toolbar's one-line account of every pane (ready, working, failed).
    this.summaryEl = summary || grid.parentElement?.querySelector('.compare-summary') || null;
    // The toolbar's Error toggle: error paint on every solid surface layer, and back.
    this.errorToggle = errorToggle || grid.parentElement?.querySelector?.('#compare-error') || null;
    this.errorToggle?.addEventListener?.('change', () => this.setErrorAll(this.errorToggle.checked));
    // Every setting, kept between visits (comparesettings.js): told after each change, a moment
    // later (`_remember`), and never while kept settings are being put back.
    this.onSettings = null;
    this._rememberTimer = null;
    this._rememberedText = null;
    this._restoring = false;
    this.panes = [];
    this.record = null;      // the compared cell's record, as last built
    this.errorScale = null;  // pinned error scale, null = automatic
    // The error map by side draws what is nearer the annotations than this (µm) as a ghost,
    // in every error layer (2.72.0: the legend's Hide within slider); 0 hides nothing.
    this.errorThreshold = 0;
    this.syncEnabled = true;
    this._syncing = false;
    this._outdated = false;  // the cell picker now names another cell or load
    this._annotations = new Map(); // `${cell}#${load}@${copy}` -> the annotations, fetched once
    // Display → Mark damaged sections, set by the main page (setDamaged): off at every load.
    this._damagedOn = false;
    this._damaged = new Map(); // `${cell}#${load}@${copy}` -> the /damaged-sections answer, asked once
    this._copies = new Map();  // `${cell}#${load}|${tag}` -> { tag, summary }: a registration's copy, loaded once
    this.maximized = null;   // the pane that fills the grid, if one does
    this.viewCube = null;    // the view cube in the grid's top-right corner (setViewCube)
    // The pivot point (pivot.js), each pane's renderer's own: with Sync cameras one point for
    // every pane (`_pivotChanged` carries it from the pane it was set in), without it each
    // pane's.  `_pivotQuiet` stops that while the view itself sets or lets go of pivots
    // (framing, Sync); `pivotChip` is the label under the view cube that says one is on.
    this._pivotQuiet = false;
    this.pivotChip = null;
    this._pop = null;        // the popover open now: { pane, which, el, anchor }
    this._layerSeq = 0;
    // The Position shift layer, shared by every pane that has its box ticked: one
    // set of settings (Compare-local, started from the compared cell's own), one
    // slice, one layer built once and drawn in each pane through its own renderer.
    this.shiftHost = shiftHost || grid.parentElement?.querySelector?.('.compare-shifts') || null;
    this._shift = {
      display: normalizeShiftDisplay({ ...SHIFT_DEFAULTS, showShift: true }),
      slices: new SliceState(),
      thresholds: new ThresholdMemory(),
      touched: false,        // the user changed a setting here: a new load does not reset it
      // One layer per copy of the cell (a pane draws the copy its first layer is built from):
      // tag ('' for the tab's own) -> { sig, promise, layer, nodes }.
      copies: new Map(),
      strip: null,
    };
    // Downloaded meshes, shared by every layer (a technique in three panes is one download).
    this.meshes = new MeshCache();
    // One serial queue per pane, at most three panes working at once.
    this._queues = new WorkQueues();
    this._tasks = new Set();
    this._inflight = new Set();   // the promise of every task queued or running
    this._notes = [];        // what the work of this run did, for the closing status
    this._queued = null;     // a Compare pressed while work was running
    this._runKind = null;    // 'build' (a Compare) or 'pane' (one layer's own work)
    this._runStartedAt = 0;
    this._ticker = null;
    // A popover closes on a click outside it and on Esc.
    document.addEventListener?.('click', (event) => this._clickAway(event));
    document.addEventListener?.('keydown', (event) => {
      if (event.key === 'Escape' && this._pop) this._closePop({ focus: true });
    });
    // It was placed for this window: another size puts it somewhere else.
    if (typeof window !== 'undefined') window.addEventListener?.('resize', () => this._closePop());
  }

  /** True while any layer has work queued or running. */
  get running() { return this._tasks.size > 0; }

  /** Default technique per pane index: the recommended render, the MATLAB
   * baseline, the tube sweep, the first two measured against each other,
   * and — at five or six panes — the two held to the annotations that every
   * server builds (Screened Poisson needs MeshLab).  Preset ids. */
  static DEFAULTS = ['voxel2', 'original', 'tube', 'diff', 'closedcurve', 'hybrid'];

  /** A new pane's first layer: its default technique at your saved defaults for it. */
  _defaultConfig(index) {
    const tech = CompareView.DEFAULTS[index] || 'voxel2';
    const preset = presetById(tech) ?? presetById('voxel2');
    return {
      tech,                     // a preset id, 'custom' (options no preset names) or 'diff'
      // The whole option set the layer builds, resolved once: changing the saved
      // technique defaults later never alters a layer that already exists.
      options: paneOptions(presetOptions(preset)),
      seededPixel: null,        // the outline raster this view chose, if it did (see _seedRaster)
      // The outline raster is the user's: typed in the panel, or brought by a bridge.  Then
      // it is kept whatever it is, 0.05 µm included (a technique's untouched raster is
      // not told from a chosen 0.05 by its value).
      pixelChosen: false,
      ...newLayerStyle(0),      // color, opacity (applied live), visible, surface, wire
      error: false,             // color by distance from the annotations
      annotations: false,       // draw the annotations of the copy the layer is built from
      a: 0,                     // diff sources: pane numbers
      b: 1,
      scale: null,              // diff color scale, null = server suggestion
      // Which copy of the cell the layer is built from (registrations.js): null is the cell
      // as the page loaded it, else { live, corrections }, that registration's own copy.
      registration: null,
    };
  }

  /**
   * Show `count` panes (1 to 6).  Panes are added or removed at the end: the ones
   * that stay keep their layers, options, toggles, surfaces and renderers, so
   * changing the count never destroys what you set up.  Work belonging to a
   * removed pane is stopped; the rest carries on.
   */
  setPaneCount(count) {
    const want = Math.min(MAX_PANES, Math.max(MIN_PANES, Math.round(Number(count)) || MIN_PANES));
    if (this.maximized) this._maximize(null);
    while (this.panes.length > want) this._removePane(this.panes[this.panes.length - 1]);
    while (this.panes.length < want) this._addPane(this.panes.length, this._defaultConfig(this.panes.length));
    this.grid.className = `compare-grid panes-${want}`;
    this.focus = Math.min(this.focus, want - 1);
    // A diff pane built mid-loop only saw the panes created before it, so its
    // source dropdowns stopped at that point (at six panes, a diff in pane 4
    // listed panes 1-3 and nothing after). Rebuild them now that the full
    // roster exists.
    this._refreshDiffEditors();
    // A new pane has no surfaces; the caller decides when to build.
    this._refresh();
    // A kept pane keeps its Position shift box ticked: it draws it (it already does, in a kept renderer).
    for (const pane of this.panes) if (pane.shift) this._applyShifts(pane);
    this._shiftStrip();
    this._syncOptions();
    this._placeCube();
  }

  /** Rebuild every Difference pane's editor so its source lists are current. */
  _refreshDiffEditors(except = null) {
    for (const pane of this.panes) {
      if (pane !== except && this._isDiff(pane)) this._fillEditor(pane);
    }
  }

  /** A pane whose one layer is a Difference. */
  _isDiff(pane) { return pane.layers.length === 1 && pane.layers[0].config.tech === 'diff'; }

  _addPane(index, config) {
    const pane = {
      index,
      layers: [],
      editing: 0,             // the layer the editor and the options panel are on
      state: 'idle',          // the worst of the layers' (see _renderState)
      shift: false,           // the Position shift layer (shared settings, the strip)
      spots: false,           // the error map's Worst spots list is open (2.73.0)
      bySection: false,       // the error map's By section strip is shown (2.74.0)
      shiftLayer: null,       // the Position shift layer this pane draws (shiftlayer.js)
      damagedDrawn: null,     // which cell load and copy its damaged-section rings are of
      zRange: null,           // { min, max } µm shown, null = all
      bannerLayer: null,      // the layer whose failure the banner shows
      framedFor: null,        // the cell load the camera was last framed for
      get error() { return this.layers.find((l) => l.error)?.error ?? null; },
      // What the header holds, set by _buildHead and the painters.
      chip: null,             // the pane's state chip
      chipDot: false,         // ... shown as a dot, its word in the tooltip (see _fitChips)
      chipsEl: null,          // the layer chips
      techSelect: null,       // the technique select (in the editor)
      optsButton: null,       // the arrow that opens the layer's options (technique layers)
      errorBox: null,         // the error checkbox (in the editor)
      el: document.createElement('div'),
    };
    pane.el.className = 'compare-pane';

    const head = document.createElement('div');
    head.className = 'compare-head';
    const viewport = document.createElement('div');
    viewport.className = 'compare-viewport';
    const legend = document.createElement('div');
    legend.className = 'compare-legend';
    legend.hidden = true;
    pane.el.append(head, viewport, legend);
    pane.head = head;
    pane.viewport = viewport;
    pane.legend = legend;
    // Clicking a pane's header makes it the focused pane, the one the options
    // panel shows.  The viewport does not: a click there orbits.  Keyboard focus
    // arriving in a header does not either: Tab runs through every header on the
    // way to the panel, and the panel must stay where it is for that (and a
    // mouse press focuses a button before its click, so a focus rule would move
    // the panel first and the arrow's click would then close it).
    head.addEventListener('click', () => this._focusPane(pane));
    this.grid.append(pane.el);

    pane.renderer = new Renderer3D(viewport);
    pane.renderer.onContextMenu = (request) => this.onContextMenu?.({
      ...request, record: this.record || this.cell(), pane: pane.index,
    });
    pane.renderer.controls.addEventListener('change', () => this._syncFrom(pane));
    // P, a click the pane waits for, or the right-click menu: a pivot from the pane's own layers.
    pane.renderer.onPivotRequest = (x, y) => { this.pivotAt(pane.index, x, y); };
    pane.renderer.onPivotChange = (change) => this._pivotChanged(pane, change);
    // Every pane draws every frame it is in sight; the cube reads the one it shows.
    pane.renderer.onFrame = () => this.viewCube?.update();
    // Slice keys on any pane step the shared slice (a pane has no annotation selection).
    pane.renderer.onSliceStep = (event) => this._sliceKey(event, pane);
    // After the renderer, so its layer sits over the canvas.
    pane.card = new JobCard(viewport, {
      onStop: () => this._stopPane(pane),
      // Stop, Retry and Dismiss remove the control that had focus: the
      // pane's first layer chip is the nearest place to carry on from.
      focusFallback: () => pane.head.querySelector?.('.layer-name'),
    });
    // The layers' chips drop their names in a narrow pane.
    if (typeof ResizeObserver !== 'undefined') {
      pane.observer = new ResizeObserver(() => this._sized(pane));
      pane.observer.observe(pane.el);
    }
    this.panes.push(pane);
    this._newLayer(pane, config);
    this._buildHead(pane);
  }

  /** Take a pane away for good: its work, its renderer, its elements. */
  _removePane(pane) {
    for (const layer of pane.layers) this._dropTask(layer);
    if (this._pop?.pane === pane) this._closePop();
    pane.observer?.disconnect();
    pane.renderer.dispose();
    pane.card.destroy();
    pane.el.remove();
    this.panes.splice(this.panes.indexOf(pane), 1);
    if (!this._tasks.size) this._runEnded({ announce: false });
  }

  _sized(pane) {
    const width = pane.el.clientWidth;
    pane.el.classList.toggle('narrow', width > 0 && width < NARROW_PX);
    this._placeChips(pane);
    this._fitChips(pane);
  }

  /**
   * How the chips are drawn in the width they have.  The line they are in takes the width the buttons leave
   * and never more (css: a basis of 0), so it says how much there is whatever the chips hold.  The pane's
   * state is a dot, its word in the tooltip, where the pane has several layers (each chip carries its own
   * word), is narrow, or has under CHIP_DOT_BELOW_PX there.  When the chips at their narrowest (names at their
   * floor, the state words gone) still overflow the line, the pane is `tight`: a dot and a small arrow each,
   * as in a narrow pane.  Both follow from the width and the counts alone, never from a state, so a chip that
   * comes or goes does not change what the others look like.  A pane out of sight has no width: it waits.
   */
  _fitChips(pane) {
    const line = pane.chipsEl;
    const width = line?.clientWidth || 0;
    const narrow = pane.el.classList.contains('narrow');
    pane.chipDot = pane.layers.length > 1 || narrow || (width > 0 && width < CHIP_DOT_BELOW_PX);
    pane.chip.classList.toggle('dot', pane.chipDot);
    if (!(width > 0)) return;
    pane.el.classList.remove('tight');
    if (!narrow && line.scrollWidth > width + 1) pane.el.classList.add('tight');
  }

  // -- layers -----------------------------------------------------------------

  /** A new layer at the end of the pane, with its slot in the legend. */
  _newLayer(pane, config) {
    const id = ++this._layerSeq;
    const legend = el('div', 'legend-section');
    legend.hidden = true;
    pane.legend.append(legend);
    const layer = {
      id,
      key: layerKey(id),      // its key in the pane's renderer
      pane,
      config,
      state: 'idle',
      task: null,             // the work queued or running for this layer
      error: null,            // { kind: 'build' | 'measure' | 'diff', error } until dismissed
      stopped: false,         // the last work was stopped before it finished
      // The mesh a technique layer holds and the options that produced it. A
      // measurement is requested from these, never from the layer's settings.
      mesh: null,
      builtRequest: null,     // the full options the mesh job was asked for
      builtOptions: null,     // their measurement subset (MESH_OPTION_KEYS)
      builtKey: null,         // stableKey(builtOptions)
      builtGen: null,         // the cell load (record.loadGen) it was built for
      builtRegistration: null, // the registration it was built under (null: the cell as loaded)
      builtCopy: null,        // that copy's tag on the server (null: the tab's own copy)
      builtSummary: null,     // that copy's load summary: what its transforms and correction did
      missed: '',             // what of its registration that copy did not get, in words ('' for none)
      deviation: null,        // last deviation result, measured on `mesh`
      // A Difference layer: the result, which panes it measured, and the key
      // (their built keys) it was measured from.
      diff: null,
      diffSources: null,
      diffKey: null,
      colored: false,         // the surface on screen carries vertex colors (an error map or a difference)
      painted: null,          // what the error map on screen was drawn from
      legendRefs: null,       // the error legend's boxes, kept so a repaint edits them in place
      legend,
      chip: null,             // { el, dot, name, state } once the pane's chips are built
      // Its annotations overlay, when its box is ticked: the cell load and copy the rings on
      // screen were drawn for (a token), and that copy's tag (null: the tab's).
      annotationsDrawn: null,
      annotationsCopy: null,
    };
    pane.layers.push(layer);
    return layer;
  }

  _editingLayer(pane) {
    return pane.layers[Math.min(pane.editing, pane.layers.length - 1)];
  }

  _layerIndex(layer) { return layer.pane.layers.indexOf(layer); }

  /** "Pane 2" for a pane with one layer, "Pane 2 layer 3" for a layer of several. */
  _where(layer) {
    const n = layer.pane.index + 1;
    return layer.pane.layers.length > 1 ? `Pane ${n} layer ${this._layerIndex(layer) + 1}` : `Pane ${n}`;
  }

  /** The layer's technique in full ("Original (MATLAB)"), or "Difference". */
  _layerTitle(layer) {
    if (layer.config.tech === 'diff') return 'Difference';
    const reg = layer.config.registration;
    return techniqueName(layer.config.options) + (reg ? `, ${this._regLabel(reg)}` : '');
  }

  /** A registration in words ("Current transforms + Residual field"), for the compared cell's volume. */
  _regLabel(reg, { short = false, compact = false } = {}) {
    const hasTransforms = this._hasTransforms(this.record ?? this.cell());
    return short || compact ? registrationShort(reg, { hasTransforms, compact })
      : registrationLabel(reg, { hasTransforms });
  }

  /** Is this layer still part of the page (its pane not removed, itself not removed)? */
  _owns(layer) { return this.panes.includes(layer.pane) && layer.pane.layers.includes(layer); }

  /** Add a render layer after the pane's last: a copy of `source`'s options in the next color. */
  addLayer(pane, source = null) {
    if (this._isDiff(pane) || pane.layers.length >= MAX_LAYERS) return null;
    const from = source ?? this._editingLayer(pane);
    const config = {
      ...from.config,
      options: { ...from.config.options },
      registration: normalizeRegistration(from.config.registration),
      ...newLayerStyle(pane.layers.length, nextColor(pane.layers.map((l) => l.config.color))),
      error: false,
      // Off: a copy built from the same copy of the cell would draw the same rings again.
      annotations: false,
    };
    const layer = this._newLayer(pane, config);
    pane.editing = pane.layers.length - 1;
    this._deriveTech(layer);
    this._layersChanged(pane);
    this.onStatus(`${this._where(layer)} added: ${this._layerTitle(layer)}. Press Compare to build it.`);
    return layer;
  }

  /**
   * The options of a Registration select: "As loaded" (the tab's copy, named by what it
   * is) and every registration the compared cell's volume offers.  Filled again only when
   * the volume or the tab's copy changed since.
   */
  _fillRegistrations(select) {
    const record = this.record ?? this.cell();
    const hasTransforms = this._hasTransforms(record);
    const loaded = registrationOfTag(record?.summary?.copy_tag);
    const sig = `${hasTransforms}|${record?.summary?.copy_tag ?? ''}`;
    if (select.dataset.sig === sig) return;
    const value = select.value;
    select.replaceChildren(new Option(loaded
      ? `As loaded (${registrationShort(loaded, { hasTransforms })})` : 'As loaded', ''));
    for (const reg of registrationChoices({ hasTransforms })) {
      select.append(new Option(registrationLabel(reg, { hasTransforms }), registrationTag(reg)));
    }
    select.dataset.sig = sig;
    select.value = value;
  }

  /** Put a layer on another copy of the cell (a registration; null: the cell as loaded). */
  setLayerRegistration(layer, registration) {
    if (layer.config.tech === 'diff') return;
    const reg = normalizeRegistration(registration);
    if (registrationTag(reg) === registrationTag(layer.config.registration)) return;
    layer.config.registration = reg;
    this._renderChip(layer);
    this._syncEditor(layer.pane);
    if (this._optionsLayer() === layer) this._syncOptions();
    this._touch(layer);
    // The layer's annotations, and the pane's arrows (its first layer's copy), follow at the next build.
  }

  /**
   * Set up the same rendering under several registrations (the Registrations… dialog): the
   * layer being edited in the focused pane (its technique and every option) is copied once
   * per registration, into one pane each (`target` 'panes': the grid gets as many panes,
   * each with that one layer) or as the layers of the focused pane ('layers').  Nothing is
   * built: Compare builds them.  Returns what was set up, or `{ problem }`.  Two that name
   * one copy (a retired correction and the residual field) are one registration.
   */
  sweepRegistrations(registrations, { target = 'panes' } = {}) {
    const seen = new Set();
    const regs = registrations.map(normalizeRegistration).filter((reg) => {
      const tag = registrationTag(reg);
      if (!reg || seen.has(tag)) return false;
      seen.add(tag);
      return true;
    });
    const source = this._sweepSource();
    if (!source) return { problem: 'There is no technique layer to copy: give a pane a technique first.' };
    const most = target === 'layers' ? MAX_LAYERS : MAX_PANES;
    if (!regs.length || regs.length > most) {
      return { problem: `Choose 1 to ${most} registrations ${target === 'layers' ? 'for one pane' : 'for the grid'}.` };
    }
    const base = {
      ...source.config, options: { ...source.config.options }, error: source.config.error, a: 0, b: 1, scale: null,
    };
    const what = techniqueName(source.config.options);
    if (target === 'layers') {
      const pane = source.pane;
      this._resetPane(pane, regs.map((reg, k) => ({
        ...base, options: { ...base.options }, registration: reg, ...newLayerStyle(k),
      })));
      this.onStatus(`Pane ${pane.index + 1}: ${what} under ${regs.length} registrations, one layer each. `
        + 'Press Compare to build them.');
      return { panes: 1, layers: regs.length };
    }
    this.setPaneCount(regs.length);
    regs.forEach((reg, i) => {
      this._resetPane(this.panes[i], [{ ...base, options: { ...base.options }, registration: reg, ...newLayerStyle(0) }]);
    });
    this._focusPane(this.panes[0]);
    this.onStatus(`${what} under ${regs.length} registrations, one pane each. Press Compare to build them.`);
    return { panes: regs.length, layers: 1 };
  }

  /** What the Registrations… dialog says and offers: the compared cell, whether its volume's transforms
   * are read here, its default correction, the tab's own registration, and the layer a sweep copies. */
  sweepContext() {
    const record = this.cell() ?? this.record;
    const info = record ? this.volumeInfo(record.source) : null;
    const source = this._sweepSource();
    const loaded = /^((?:off|neighbor|curvefit|all)\.[01])/.exec(record?.summary?.copy_tag ?? '');
    return {
      cell: record ? `c${record.id}` : 'the cell',
      hasTransforms: this._hasTransforms(record),
      defaultCorrection: info?.default_correction ?? 'neighbor',
      loadedTag: loaded ? registrationTag(registrationOfTag(loaded[1])) : null,
      source: source ? techniqueName(source.config.options) : null,
      where: source ? this._where(source).toLowerCase() : '',
      pane: source ? source.pane.index + 1 : 1,
    };
  }

  /** The layer a sweep copies: the focused pane's layer being edited, else the first technique layer. */
  _sweepSource() {
    const focused = this.panes[this.focus];
    if (focused && !this._isDiff(focused)) return this._editingLayer(focused);
    return this.panes.find((p) => !this._isDiff(p))?.layers[0] ?? null;
  }

  /** Give a pane these layers in place of its own (their work stopped, their content gone), editing
   * the one at `editing`.  A Difference among `configs` must be the only one. */
  _resetPane(pane, configs, { editing = 0 } = {}) {
    for (const layer of pane.layers) {
      this._dropTask(layer);
      if (pane.bannerLayer === layer) { pane.card.clearError(); pane.bannerLayer = null; }
      pane.renderer.removeAll(layer.key);
      pane.renderer.removeDiscs(annotationKey(layer.id));
      pane.renderer.setLayerOrder(layer.key, null);
      layer.legend.remove();
    }
    const wasDiff = this._isDiff(pane);
    pane.layers = [];
    for (const config of configs) {
      const layer = this._newLayer(pane, config);
      if (config.tech !== 'diff') this._deriveTech(layer);
    }
    pane.editing = Math.min(Math.max(0, editing), pane.layers.length - 1);
    // A Difference pane and a technique pane have different headers (no options arrow on a Difference).
    if (wasDiff !== this._isDiff(pane)) this._buildHead(pane);
    this._legendLayout(pane);
    this._layersChanged(pane);
    this._repaintErrors();
    this._applyShifts(pane);
    for (const layer of pane.layers) this._applyAnnotations(layer);
  }

  /** Take a layer off its pane (the last one stays: a pane always draws something). */
  removeLayer(layer) {
    const { pane } = layer;
    if (pane.layers.length <= 1 || !pane.layers.includes(layer)) return false;
    const index = this._layerIndex(layer);
    this._dropTask(layer);
    if (pane.bannerLayer === layer) { pane.card.clearError(); pane.bannerLayer = null; }
    pane.renderer.removeAll(layer.key);
    pane.renderer.removeDiscs(annotationKey(layer.id));
    pane.renderer.setLayerOrder(layer.key, null);
    layer.legend.remove();
    pane.layers.splice(index, 1);
    this._legendLayout(pane);
    // The layer being edited stays the same one; if it was the one removed, the next takes its place.
    if (pane.editing > index) pane.editing -= 1;
    pane.editing = Math.min(pane.editing, pane.layers.length - 1);
    this._layersChanged(pane);
    this._repaintErrors();
    this._frame(pane);
    return true;
  }

  /** Move a layer `delta` places in the draw order (the first draws first and wins ties). */
  moveLayer(layer, delta) {
    const { pane } = layer;
    const from = this._layerIndex(layer);
    const to = Math.min(pane.layers.length - 1, Math.max(0, from + delta));
    if (from < 0 || to === from) return false;
    const editing = this._editingLayer(pane);
    pane.layers = moveItem(pane.layers, from, to);
    // The legend sections follow the order too.
    pane.legend.replaceChildren(...pane.layers.map((l) => l.legend));
    this._legendLayout(pane);
    pane.editing = pane.layers.indexOf(editing);
    this._layersChanged(pane);
    return true;
  }

  /** Show only this layer, or (when it is already the only one shown) all of them again. */
  soloLayer(layer) {
    const { pane } = layer;
    const others = pane.layers.filter((l) => l !== layer);
    const alone = layer.config.visible && others.every((l) => !l.config.visible);
    layer.config.visible = true;
    for (const other of others) other.config.visible = alone;
    for (const l of pane.layers) this._styleLayer(l, l.colored);
    this._syncHead(pane);
  }

  /**
   * Where the layer chips are in the header's DOM, which is the order Tab walks it in (CSS `order` moves
   * what is seen and not what Tab visits).  One layer's chips sit among the buttons, after the badge; several
   * (or any in a narrow pane) take a line of their own under the buttons.  Tab then goes the way the eye does.
   */
  _placeChips(pane) {
    if (!pane.chipsEl || pane.chipsEl.parentElement !== pane.head) return;
    // On a line of their own (css): several layers, or a pane too narrow to hold them beside the buttons.
    const own = pane.layers.length > 1 || pane.el.classList.contains('narrow');
    const before = own ? pane.paneMenu : pane.addButton;
    if (before && pane.chipsEl.nextSibling !== before && before.parentElement === pane.head) {
      pane.head.insertBefore(pane.chipsEl, before);
    }
  }

  /** The layer list of a pane changed: order, count, who is editing. */
  _layersChanged(pane) {
    pane.el.dataset.layers = String(pane.layers.length);
    this._placeChips(pane);
    for (const layer of pane.layers) this._styleLayer(layer, layer.colored);
    this._applyZRange(pane);
    this._buildChips(pane);
    this._fillEditor(pane, { keepOpen: true });
    this._syncHead(pane);
    this._refreshDiffEditors(pane);
    this._refresh();
    this._syncOptions();
  }

  // -- the header ---------------------------------------------------------------

  /**
   * (Re)build one pane's header: the number badge (double-click maximizes), the
   * state chip, the layer chips, `+`, the options arrow, the shift box and the
   * menu, with the popovers they open.  The editor is the layer's controls.
   */
  _buildHead(pane) {
    const head = pane.head;
    const reopen = this._pop?.pane === pane && this._pop.which === 'editor';
    const refocus = this._editorFocus(pane);
    head.replaceChildren();

    // The number a Difference pane's dropdowns and legend refer to; double-click maximizes.
    const num = el('span', 'compare-num', String(pane.index + 1));
    help(num, `Pane ${pane.index + 1} — what "pane ${pane.index + 1}" means in a Difference pane’s `
      + 'dropdowns and legend. Double-click it to make this pane fill the grid (again to put it back).');
    num.addEventListener('dblclick', () => this.toggleMaximize(pane));
    head.append(num);

    // The state chip: only for states that need a word (waiting, out of date, stopped, failed); the
    // progress card says the rest.  It lives in the chips' own element, first in it (_buildChips): that
    // element takes the width left on the header's first line and no more, so a chip that comes or goes
    // cannot push a button to another line, and the header keeps its height.
    pane.chip = el('span', 'compare-chip');
    pane.chip.hidden = true;

    pane.chipsEl = el('div', 'compare-layers');
    head.append(pane.chipsEl);

    // `+` adds a render layer (2.66.0: a layer's annotations are a box in its editor, so the menu that
    // offered the two is gone).
    pane.addButton = textButton('+', 'compare-add',
      'Add a render layer to this pane: a copy of the layer being edited, in the next color and '
      + 'translucent, to build another way or tune differently and see against the first. Up to four '
      + 'layers per pane; Compare builds it. A Difference pane takes none. A layer’s annotations are '
      + 'a box in its editor (click its name).');
    pane.addButton.setAttribute('aria-label', `Add a render layer to pane ${pane.index + 1}`);
    pane.addButton.addEventListener('click', () => {
      this._closePop();
      // The keyboard goes to the layer just added (its chip), which the next Tab would otherwise skip past.
      this.addLayer(pane)?.chip?.name?.focus?.();
    });
    head.append(pane.addButton);

    pane.optsButton = null;
    if (!this._isDiff(pane) && this.optionsPanel) {
      // The layer's render options: the same controls as the 3D render panel, in a
      // window of their own over the page, under this arrow.
      const arrow = el('button', 'compare-opts');
      arrow.type = 'button';
      arrow.setAttribute('aria-controls', 'panel-compare-options');
      arrow.setAttribute('aria-haspopup', 'dialog');
      arrow.setAttribute('aria-label', `Render options of pane ${pane.index + 1}`);
      help(arrow, 'Open the render options of the layer being edited, in a window over the page: '
        + 'the same controls as the 3D render panel, for this layer only. Nothing rebuilds as you '
        + 'edit; OK or a click away closes it and the layer keeps them; press Compare.');
      arrow.addEventListener('click', () => this._toggleOptions(pane));
      pane.optsButton = arrow;
      head.append(arrow);
      this._syncArrow(pane);
    }

    // The Position shift is the pane's, whatever its layers: the layer is independent of them.
    const shift = checkbox('shift', pane.shift, (on) => {
      pane.shift = on;
      this._shiftToggled(pane);
    }, 'Position shift: an arrow from where each annotation was to where '
      + 'it is drawn, with the settings in the strip below the panes (shared by every pane that has '
      + 'this ticked). Nothing about the surface changes.');
    pane.shiftBox = shift.box;
    head.append(shift.wrap);

    pane.moreButton = textButton('⋯', 'compare-more', 'This pane’s tools: reset the view, save a '
      + 'picture, fill the grid with it, and cut it to a range of Z.');
    pane.moreButton.setAttribute('aria-haspopup', 'true');
    pane.moreButton.setAttribute('aria-expanded', 'false');
    pane.moreButton.setAttribute('aria-label', `Pane ${pane.index + 1} tools`);
    pane.moreButton.addEventListener('click', (event) => this._togglePop(pane, 'more', { keyboard: event?.detail === 0 }));
    head.append(pane.moreButton);

    pane.paneMenu = this._buildPaneMenu(pane);
    pane.editor = el('div', 'compare-pop compare-editor');
    pane.editor.hidden = true;
    pane.editor.setAttribute('role', 'dialog');
    head.append(pane.paneMenu, pane.editor);
    this._fillEditor(pane);
    this._buildChips(pane);
    this._placeChips(pane);
    this._syncHead(pane);
    this._renderState(pane);
    if (reopen) this._openPop(pane, 'editor');
    this._editorFocus(pane, refocus);
  }

  /** Which of the editor's controls has keyboard focus (a name), or put focus back on the one named. */
  _editorFocus(pane, restore = null) {
    const names = ['techSelect', 'registrationSelect', 'moveLeft', 'moveRight', 'duplicateButton', 'removeButton',
      'opacityInput'];
    if (restore === null) {
      if (typeof document === 'undefined') return null;
      return names.find((name) => pane[name] && document.activeElement === pane[name]) ?? null;
    }
    // A button that is now disabled (the layer reached an end) hands focus to its neighbor; one with no
    // neighbor (Duplicate at four layers, Remove at one) to the editor's first control, so the keyboard
    // stays in the editor and does not fall to the page.
    const order = restore === 'moveLeft' ? ['moveLeft', 'moveRight'] : restore === 'moveRight' ? ['moveRight', 'moveLeft'] : [restore];
    const target = [...order, 'techSelect'].map((name) => pane[name]).find((node) => node && !node.disabled);
    target?.focus?.();
    return restore;
  }

  /** The `⋯` menu: view tools and the pane's Z range. */
  _buildPaneMenu(pane) {
    const menu = el('div', 'compare-pop compare-menu');
    menu.hidden = true;
    menu.setAttribute('role', 'menu');
    const reset = textButton('Reset view', '', 'Frame the pane’s layers again (with Sync cameras, '
      + 'every pane follows).');
    reset.addEventListener('click', () => {
      this._closePop({ focus: true });
      pane.renderer.resetView();
      this._syncFrom(pane);
    });
    const snap = textButton('Save picture', '', 'Save this pane’s view as a PNG file.');
    snap.addEventListener('click', () => {
      this._closePop({ focus: true });
      pane.renderer.snapshot?.(`sbfsem-compare-pane-${pane.index + 1}.png`);
    });
    pane.maximizeItem = textButton('Maximize', '', 'Make this pane fill the whole grid; the others '
      + 'keep their layers and wait. Double-clicking its number does the same, and so does '
      + 'this again.');
    pane.maximizeItem.addEventListener('click', () => {
      this._closePop({ focus: true });
      this.toggleMaximize(pane);
    });
    const zRow = el('div', 'compare-zrange');
    help(zRow, 'Show only the part of the pane between these two Z levels, in µm (the volume’s own '
      + 'Z): a cut-away of every layer and the annotations, to read overlapping surfaces apart. '
      + 'Blank = open on that side.');
    const zText = el('span', '', 'Z µm');
    const field = (name) => {
      const input = document.createElement('input');
      input.type = 'number';
      input.step = 'any';
      input.className = 'compare-z';
      input.setAttribute('aria-label', `${name} Z in µm`);
      input.placeholder = name;
      input.addEventListener('change', () => this.setZRange(pane, pane.zMin.value, pane.zMax.value));
      return input;
    };
    pane.zMin = field('from');
    pane.zMax = field('to');
    const clear = textButton('Clear', '', 'Show the whole pane again.');
    clear.addEventListener('click', () => {
      pane.zMin.value = '';
      pane.zMax.value = '';
      this.setZRange(pane, '', '');
    });
    zRow.append(zText, pane.zMin, document.createTextNode('–'), pane.zMax, clear);
    menu.append(reset, snap, pane.maximizeItem, zRow);
    return menu;
  }

  /**
   * The layer editor: the controls of the layer being edited, in a popover under
   * its chip.  Built again whenever the layer being edited or its kind changes;
   * the values of an unchanged editor are kept in line by `_syncHead`.
   */
  _fillEditor(pane, { keepOpen = false } = {}) {
    const layer = this._editingLayer(pane);
    const { config } = layer;
    const diff = config.tech === 'diff';
    const editor = pane.editor;
    const open = keepOpen && this._pop?.pane === pane && this._pop.which === 'editor';
    const refocus = this._editorFocus(pane);
    editor.replaceChildren();
    const k = this._layerIndex(layer) + 1;
    editor.setAttribute('aria-label', pane.layers.length > 1
      ? `Layer ${k} of pane ${pane.index + 1}` : `Pane ${pane.index + 1} layer`);

    const title = el('div', 'pop-title');
    pane.editorTitle = el('span', 'pop-name');
    const close = textButton('✕', 'pop-close', 'Close this.');
    close.setAttribute('aria-label', 'Close the layer editor');
    close.addEventListener('click', () => this._closePop({ focus: true }));
    title.append(pane.editorTitle, close);
    editor.append(title);

    const row = (labelText, ...controls) => {
      const node = el('div', 'pop-row');
      if (labelText) node.append(el('span', 'pop-label', labelText));
      node.append(...controls);
      editor.append(node);
      return node;
    };

    const tech = document.createElement('select');
    help(tech, 'This layer’s technique. Picking one fills the layer’s render options with that '
      + 'technique at your saved defaults for it; the name always follows the options, so '
      + 'a combination no technique names reads Custom…. A Difference is a pane of its own: it '
      + 'needs a pane with one layer.');
    this._fillTechniques(tech, config.tech, layer);
    tech.addEventListener('change', () => this._techniquePicked(layer, tech.value));
    pane.techSelect = tech;
    row('', tech);

    pane.errorBox = null;
    pane.annotationsBox = null;
    pane.colorInput = null;
    pane.registrationSelect = null;
    pane.retryButton = null;
    pane.moveLeft = null;
    pane.moveRight = null;
    pane.duplicateButton = null;
    pane.removeButton = null;
    if (diff) {
      this._diffControls(layer, row);
    } else {
      const color = document.createElement('input');
      color.type = 'color';
      color.value = config.color;
      color.className = 'layer-color';
      help(color, 'This layer’s color. Layers get a palette that stays apart for color-blind eyes; '
        + 'the first is the yellow every pane has always had. An error map shows its own colors '
        + 'instead while it is on.');
      color.addEventListener('input', () => this.setLayerColor(layer, color.value));
      pane.colorInput = color;
      row('Color', color);

      const registration = document.createElement('select');
      registration.className = 'layer-registration';
      this._fillRegistrations(registration);
      help(registration, 'Which copy of the cell this layer is built from: Viking’s current section '
        + 'transforms on or off, and Viking’s section correction, its residual field, off or on (a layer saved '
        + 'with Curve fit or Field + fit, which Viking stopped running on 2026-10-27, is on the residual '
        + 'field). As loaded is the cell as the 3D render has it, your own moves '
        + 'included; any other is that registration’s own copy, without moves, loaded on the server the '
        + 'first time a layer asks for it. The layer’s error map is measured against its own copy’s '
        + 'annotations, and so are its annotations; a pane’s shift arrows are its first layer’s copy. '
        + 'Registrations… under the panes sets up several side by side.');
      registration.addEventListener('change', () => this.setLayerRegistration(layer,
        registration.value ? registrationOfTag(registration.value) : null));
      pane.registrationSelect = registration;
      row('Registration', registration);
    }

    const alpha = document.createElement('input');
    alpha.type = 'number';
    alpha.min = 0.05; alpha.max = 1; alpha.step = 0.05;
    alpha.value = config.opacity;
    help(alpha, 'Layer opacity, applied live — turn it down to see the layers and annotations '
      + 'inside it. A translucent layer does not hide what is behind it. Alpha blending of shells '
      + 'that cross is not exact from every angle: reorder the layers, cut the pane with a Z range, '
      + 'or use Ghost to read them.');
    alpha.addEventListener('change', () => this.setLayerOpacity(layer, alpha.value, { echo: alpha }));
    pane.opacityInput = alpha;
    const ghost = textButton('Ghost', '', `Set this layer to ${GHOST_OPACITY} opacity: a faint shape to read the other layers through.`);
    ghost.addEventListener('click', () => this.setLayerOpacity(layer, GHOST_OPACITY));
    row('α', alpha, ghost);

    const show = checkbox('show', config.visible, (on) => this.setLayerVisible(layer, on),
      'Draw this layer. A hidden layer still builds, so showing it again is instant. '
      + 'The dot on its chip does the same (shift-click: only this layer).');
    const surface = checkbox('surface', config.surface, (on) => {
      config.surface = on;
      this._styleLayer(layer, layer.colored);
    }, 'Draw this layer’s filled surface.');
    const wire = checkbox('wire', config.wire, (on) => {
      config.wire = on;
      this._styleLayer(layer, layer.colored);
    }, 'Draw this layer’s triangle edges, in its own hue (the yellow layer’s are near-black).');
    // (The surface and wire boxes call _styleLayer, which keeps the settings: _remember.)
    pane.showBox = show.box;
    pane.surfaceBox = surface.box;
    pane.wireBox = wire.box;
    row('', show.wrap, surface.wrap, wire.wrap);

    if (!diff) {
      const annotations = checkbox('annotations', config.annotations,
        (on) => this.setLayerAnnotations(layer, on),
        'Draw the annotations this layer is built from: each disc as a ring at its radius and each '
        + 'traced outline, in black lines one pixel wide at any zoom, almost opaque, drawn through the '
        + 'surface. They are those of the layer’s own Registration, so two layers on two registrations '
        + 'show where each copy of the cell puts them. Hidden with the layer (show). Drawn once the '
        + 'cell is compared.');
      pane.annotationsBox = annotations.box;
      const error = checkbox('error', config.error, (on) => {
        config.error = on;
        this._applyError(layer);
        this._syncErrorToggle();
      }, 'Show the error this render is scored by, by side: the surface red where '
        + 'it is too big (outside the annotations) and blue where it is too small '
        + '(inside them, short of their rims), and points along every annotation\'s '
        + 'rim, red where the render encloses the rim and blue where it stops short. '
        + 'Gray agrees; every layer shares one scale. '
        + 'Measured on the surface the layer shows now; if you changed its settings '
        + 'since, the layer is rebuilt first.');
      pane.errorBox = error.box;
      row('', annotations.wrap, error.wrap);

      pane.retryButton = textButton('Retry', '', 'This layer failed: try its work again.');
      pane.retryButton.hidden = !layer.error;
      // The popover closes with the button that had the keyboard in it: the keyboard goes back to the chip.
      pane.retryButton.addEventListener('click', () => { this._closePop({ focus: true }); this._retry(layer); });

      pane.moveLeft = textButton('◀', '', 'Draw this layer earlier: layers draw in the order of their '
        + 'chips, the first first, and where two surfaces touch the earlier one wins.');
      pane.moveRight = textButton('▶', '', 'Draw this layer later.');
      pane.moveLeft.setAttribute('aria-label', 'Move this layer earlier');
      pane.moveRight.setAttribute('aria-label', 'Move this layer later');
      pane.moveLeft.addEventListener('click', () => this.moveLayer(layer, -1));
      pane.moveRight.addEventListener('click', () => this.moveLayer(layer, 1));
      pane.duplicateButton = textButton('Duplicate', '', 'Add a copy of this layer after the last: the '
        + 'same options, the next color. Change one thing and compare.');
      pane.duplicateButton.addEventListener('click', () => this.addLayer(pane, layer));
      pane.removeButton = textButton('Remove', '', 'Take this layer off the pane. A pane keeps at '
        + 'least one.');
      pane.removeButton.addEventListener('click', () => this.removeLayer(layer));
      row('', pane.moveLeft, pane.moveRight, pane.duplicateButton, pane.removeButton);
      row('', pane.retryButton);
      if (this.optionsPanel) {
        const all = textButton('All options…', '', 'Open the render options of this layer in a '
          + 'window over the page: every knob the 3D render has, for this layer only. OK, Esc or a '
          + 'click anywhere else closes it, and the layer keeps what you set (Compare builds it).');
        all.addEventListener('click', () => {
          const shown = this._editingLayer(pane);
          this._closePop();
          // Under the layer's chip: the editor it was opened from has gone.
          this._toggleOptions(pane, {
            open: true, from: shown.chip?.el ?? pane.head, back: shown.chip?.name ?? null,
          });
        });
        row('', all);
      }
    }
    this._syncEditor(pane);
    if (open) this._openPop(pane, 'editor');
    this._editorFocus(pane, refocus);
  }

  /** The values in the editor follow the layer being edited. */
  _syncEditor(pane) {
    const layer = this._editingLayer(pane);
    const { config } = layer;
    const n = this._layerIndex(layer);
    if (pane.editorTitle) {
      pane.editorTitle.textContent = pane.layers.length > 1
        ? `Layer ${n + 1} · ${this._layerTitle(layer)}` : this._layerTitle(layer);
    }
    if (pane.techSelect && pane.techSelect.value !== config.tech) pane.techSelect.value = config.tech;
    if (pane.colorInput && pane.colorInput.value !== config.color) pane.colorInput.value = config.color;
    if (pane.registrationSelect) {
      this._fillRegistrations(pane.registrationSelect);
      const tag = registrationTag(config.registration) ?? '';
      if (pane.registrationSelect.value !== tag) pane.registrationSelect.value = tag;
    }
    if (pane.opacityInput && document.activeElement !== pane.opacityInput) pane.opacityInput.value = config.opacity;
    if (pane.showBox) pane.showBox.checked = config.visible;
    if (pane.surfaceBox) pane.surfaceBox.checked = config.surface;
    if (pane.wireBox) pane.wireBox.checked = config.wire;
    if (pane.errorBox) pane.errorBox.checked = config.error;
    if (pane.annotationsBox) pane.annotationsBox.checked = !!config.annotations;
    if (pane.retryButton) pane.retryButton.hidden = !layer.error;
    if (pane.moveLeft) pane.moveLeft.disabled = n <= 0;
    if (pane.moveRight) pane.moveRight.disabled = n >= pane.layers.length - 1;
    if (pane.removeButton) pane.removeButton.disabled = pane.layers.length <= 1;
    if (pane.duplicateButton) pane.duplicateButton.disabled = pane.layers.length >= MAX_LAYERS;
    this._remember();
  }

  /** The head's boxes, menus and chips follow the pane's facts (values only: nothing is rebuilt). */
  _syncHead(pane) {
    if (pane.shiftBox) pane.shiftBox.checked = pane.shift;
    const diff = this._isDiff(pane);
    if (pane.addButton) {
      const full = pane.layers.length >= MAX_LAYERS;
      pane.addButton.disabled = diff || full;
      pane.addButton.title = diff ? 'A Difference pane takes no more layers.'
        : full ? `A pane holds up to ${MAX_LAYERS} layers.` : '';
    }
    if (pane.maximizeItem) pane.maximizeItem.textContent = this.maximized === pane ? 'Restore' : 'Maximize';
    if (pane.moreButton) pane.moreButton.classList.toggle('active', !!pane.zRange);
    if (pane.zMin && pane.zMax) {
      pane.zMin.value = pane.zRange?.min ?? '';
      pane.zMax.value = pane.zRange?.max ?? '';
    }
    this._syncEditor(pane);
    for (const layer of pane.layers) this._renderChip(layer);
    this._syncArrow(pane);
  }

  /** One chip per layer (colored dot, short name, state). */
  _buildChips(pane) {
    const host = pane.chipsEl;
    host.replaceChildren(pane.chip);
    pane.el.dataset.layers = String(pane.layers.length);
    for (const layer of pane.layers) {
      const chip = el('span', 'layer-chip');
      const dot = el('button', 'layer-dot');
      dot.type = 'button';
      dot.addEventListener('click', (event) => {
        if (event?.shiftKey) { this.soloLayer(layer); return; }
        this.setLayerVisible(layer, !layer.config.visible);
      });
      const name = el('button', 'layer-name');
      name.type = 'button';
      name.setAttribute('aria-haspopup', 'dialog');
      name.addEventListener('click', (event) => this._openEditor(layer, { keyboard: event?.detail === 0 }));
      const state = el('span', 'layer-state');
      chip.append(dot, name, state);
      host.append(chip);
      layer.chip = { el: chip, dot, name, state };
    }
    for (const layer of pane.layers) this._renderChip(layer);
    // The editor's anchor was one of the chips just replaced: a popover left pointing at a chip that is no
    // longer in the page would give the keyboard to nothing when it closes.
    if (this._pop?.pane === pane && this._pop.which === 'editor') {
      this._pop.anchor = this._popAnchor(pane, 'editor');
      this._pop.anchor?.setAttribute?.('aria-expanded', 'true');
    }
    this._fitChips(pane);
  }

  /** A layer's chip from the layer's facts, in place. */
  _renderChip(layer) {
    const { chip, config, pane } = layer;
    if (!chip) return;
    const many = pane.layers.length > 1;
    const diff = config.tech === 'diff';
    // A layer on its own registration says it first: where several panes hold one technique under
    // several registrations, that is what tells them apart when the chip is cut short.
    const reg = diff ? null : config.registration;
    const name = diff ? 'Difference'
      : (reg ? `${this._regLabel(reg, { compact: true })} · ` : '') + shortName(techniqueName(config.options));
    const full = this._layerTitle(layer);
    const k = this._layerIndex(layer) + 1;
    const state = layer.state;
    const failed = state === 'error-build' || state === 'error-measure';
    chip.name.textContent = name;
    // The dot: the layer's color, a hollow ring when hidden, a small ramp while error-painted.
    const color = diff ? '#db3838' : config.color;
    chip.dot.style.background = !config.visible ? 'transparent'
      : (config.error && !diff ? ERROR_GRADIENT : color);
    chip.dot.style.borderColor = color;
    chip.dot.setAttribute('aria-pressed', String(config.visible));
    chip.dot.setAttribute('aria-label', `${config.visible ? 'Hide' : 'Show'} ${name}${many ? ` (layer ${k})` : ''}`);
    help(chip.dot, `${config.visible ? 'Hide' : 'Show'} this layer (it still builds while hidden). `
      + 'Shift-click shows only this layer, and everything again.');
    // The state word beside the name (a pane with several layers only); it is also in the tooltip, because a
    // chip that is crowded cuts it short (see .compare-layers).
    const word = many && state !== 'ready' ? LAYER_STATE_WORDS[state] ?? '' : '';
    help(chip.name, `${many ? `Layer ${k}: ` : ''}${full}, opacity ${config.opacity}`
      + `${config.visible ? '' : ', hidden'}${word ? `, ${word}` : ''}. Click to edit its color, opacity and technique.`
      + (failed && layer.error ? ` It failed: ${layer.error.error?.serverDetail || layer.error.error?.detail
        || layer.error.error?.message || layer.error.error}` : '')
      + (layer.mesh && layer.missed ? ` Built ${layer.missed.replace(/^\w/, (c) => c.toLowerCase())}` : ''));
    chip.state.textContent = word;
    chip.state.hidden = !word;
    chip.el.className = 'layer-chip'
      + `${pane.editing === k - 1 ? ' editing' : ''}${config.visible ? '' : ' off'}`
      + `${failed ? ' failed' : ''}${state === 'stale' ? ' stale' : ''}`;
  }

  // -- popovers ---------------------------------------------------------------

  _popEl(pane, which) {
    return which === 'editor' ? pane.editor : pane.paneMenu;
  }

  _popAnchor(pane, which) {
    if (which === 'editor') return this._editingLayer(pane).chip?.name ?? pane.addButton;
    return pane.moreButton;
  }

  _togglePop(pane, which, { keyboard = false } = {}) {
    if (this._pop?.pane === pane && this._pop.which === which) this._closePop({ focus: true });
    else this._openPop(pane, which, { keyboard });
  }

  _openPop(pane, which, { keyboard = false } = {}) {
    this._closePop();
    const node = this._popEl(pane, which);
    if (!node) return;
    this._focusPane(pane);
    this._syncHead(pane);
    const anchor = this._popAnchor(pane, which);
    node.hidden = false;
    anchor?.setAttribute?.('aria-expanded', 'true');
    this._pop = { pane, which, el: node, anchor };
    if (which === 'more') this._zPlaceholders(pane);
    this._placePop(pane, node, anchor);
    // Opened from the keyboard, the popover is a long way on in the tab order: go to it.
    if (keyboard) (which === 'editor' ? pane.techSelect : node.children?.[0])?.focus?.();
  }

  /** Close the open popover; with `focus`, give focus back to what opened it. */
  _closePop({ focus = false } = {}) {
    const pop = this._pop;
    if (!pop) return;
    this._pop = null;
    pop.el.hidden = true;
    pop.anchor?.setAttribute?.('aria-expanded', 'false');
    if (focus) pop.anchor?.focus?.();
  }

  _clickAway(event) {
    const pop = this._pop;
    if (!pop) return;
    const target = event?.target;
    if (target && (pop.el.contains?.(target) || pop.anchor?.contains?.(target))) return;
    // The editor's own controls open popups of their own, in the page and not in the editor: the color
    // picker of the Color swatch and the in-page list of a select.  A click in one of them is a click
    // in the editor (it was the picker's palette that closed the editor under it, hiding the controls
    // of the layer being colored).
    if (target && POPUPS_OF_THE_EDITOR.some((selector) => target.closest?.(selector))) return;
    // A control that rebuilt itself while it was clicked (a reorder, a duplicate) is no longer in
    // the page: that click was on the popover, not outside it.
    if (target && target.isConnected === false) return;
    this._closePop();
  }

  /** Under its anchor, pulled back inside the window when it would run off the right edge. */
  _placePop(pane, node, anchor) {
    if (typeof window === 'undefined' || !anchor?.getBoundingClientRect || !pane.head.getBoundingClientRect) return;
    const a = anchor.getBoundingClientRect();
    const h = pane.head.getBoundingClientRect();
    const width = node.offsetWidth || 260;
    let left = a.left - h.left;
    const over = a.left + width - (window.innerWidth - 8);
    if (over > 0) left -= over;
    node.style.left = `${Math.max(8 - h.left, left)}px`;
    // Under the header, as the stylesheet has it; where that runs off the bottom of the window (the bottom
    // row of panes on a short window) above the header if it fits there, else cut short and scrollable.
    node.style.top = '';
    node.style.bottom = '';
    node.style.maxHeight = '';
    node.style.overflowY = '';
    const room = window.innerHeight - 8;
    const box = node.getBoundingClientRect?.();
    if (!box || !box.height || box.bottom <= room) return;
    if (h.top - 8 >= box.height) {
      node.style.top = 'auto';
      node.style.bottom = 'calc(100% + 2px)';
    } else {
      node.style.maxHeight = `${Math.max(120, Math.floor(room - box.top))}px`;
      node.style.overflowY = 'auto';
    }
  }

  /** The Z range boxes show the pane's extent as their hint. */
  _zPlaceholders(pane) {
    const b = pane.renderer.bounds;
    if (!b || b.isEmpty?.() || !pane.zMin) return;
    const round = (v) => (Math.round(v * 10) / 10).toString();
    pane.zMin.placeholder = round(b.min.z);
    pane.zMax.placeholder = round(b.max.z);
  }

  /** The chip's name button: open the editor on that layer (or close it when it is already there). */
  _openEditor(layer, { keyboard = false } = {}) {
    const { pane } = layer;
    const index = this._layerIndex(layer);
    const sameOpen = this._pop?.pane === pane && this._pop.which === 'editor' && pane.editing === index;
    if (sameOpen) { this._closePop({ focus: true }); return; }
    pane.editing = index;
    this._focusPane(pane);
    this._fillEditor(pane);
    // In place: the button that was clicked must stay in the page, or the click that opened
    // the editor would read as a click outside it.
    for (const l of pane.layers) this._renderChip(l);
    this._openPop(pane, 'editor', { keyboard });
    this._syncOptions();
  }

  // -- layer settings -------------------------------------------------------

  setLayerColor(layer, color) {
    const hex = normalizeHex(color);
    if (!hex) return;
    layer.config.color = hex;
    this._styleLayer(layer, layer.colored);
    this._syncHead(layer.pane);
  }

  setLayerOpacity(layer, value, { echo = null } = {}) {
    layer.config.opacity = clampOpacity(value);
    // The box shows what is applied (blank or out of range is put back in range).
    if (echo) echo.value = layer.config.opacity;
    this._styleLayer(layer, layer.colored);
    this._syncHead(layer.pane);
  }

  setLayerVisible(layer, visible) {
    layer.config.visible = !!visible;
    this._styleLayer(layer, layer.colored);
    this._syncHead(layer.pane);
  }

  /** Draw a layer's annotations (those of the copy of the cell it is built from), or take them away.
   * A Difference draws none. */
  setLayerAnnotations(layer, on) {
    if (layer.config.tech === 'diff') return;
    layer.config.annotations = !!on;
    this._syncEditor(layer.pane);
    this._applyAnnotations(layer);
  }

  /** Cut a pane to a range of Z (µm; blank = open on that side) for every layer and the annotations. */
  setZRange(pane, min, max) {
    pane.zRange = normalizeZRange(min, max);
    this._applyZRange(pane);
    this._syncHead(pane);
  }

  _applyZRange(pane) {
    const range = pane.zRange ?? {};
    for (const layer of pane.layers) {
      pane.renderer.setZHide(layer.key, range);
      pane.renderer.setZHide(annotationKey(layer.id), range);
    }
    pane.renderer.setZHide(DAMAGED_KEY, range);
  }

  /** Make `pane` fill the grid (the others keep everything and wait), or put the grid back. */
  toggleMaximize(pane) {
    this._maximize(this.maximized === pane ? null : pane);
  }

  _maximize(pane) {
    const front = this.maximized;
    this.maximized = pane;
    for (const p of this.panes) {
      const away = !!pane && p !== pane;
      p.el.hidden = away;
      p.el.classList.toggle('maximized', p === pane);
      p.renderer.setPaused(away);
    }
    this.grid.classList.toggle('has-maximized', !!pane);
    this._placeCube();
    this._closePop();
    for (const p of this.panes) this._syncHead(p);
    if (pane) {
      this.onStatus(`Pane ${pane.index + 1} fills the grid. Double-click its number to put it back.`);
    } else if (front) {
      this._settleCameras(front);
      // The grid is back: the line that said one pane fills it is not true any more.
      if (!this.running) this._announce();
      else if (this.record) this.onStatus(this._comparingLine(this.record));
    }
  }

  /**
   * The grid is back after `front` filled it.  A pane that was built while it was out of sight was
   * framed against no size at all and frames itself again, by its renderer's own resize, the first
   * time it has one -- and that late framing is a camera change like an orbit, which Sync copies from
   * the pane that made it into every other, the orbit the user had arranged in `front` included.  The
   * panes take their size here, with Sync held, and then the camera of the pane that was in front.
   */
  _settleCameras(front) {
    const was = this._syncing;
    this._syncing = true;
    try {
      // A late framing lets go of that pane's pivot alone; with Sync the front pane's is every pane's again below.
      this._quietPivots(() => { for (const p of this.panes) if (p !== front) p.renderer.updateSize?.(); });
      if (!this.syncEnabled) return;
      // The pane that was in front, or, when it never drew anything (its build failed while it was in front),
      // the first of the others that has now framed itself: the one camera every pane takes.
      const ref = front.renderer.framed ? front : this.panes.find((p) => p !== front && p.renderer.framed);
      if (ref) {
        for (const p of this.panes) {
          if (p === ref) continue;
          this._copyCamera(ref, p);
          this._copyPivot(ref, p);
        }
      }
    } finally {
      this._syncing = was;
    }
  }

  // -- a layer's technique and options -----------------------------------------

  /** The technique list every layer's select shows: the shared presets by family, as
   * the 3D render's pickers group them (Smooth, Held to the annotations, MATLAB),
   * then Custom… (options no preset names) and Difference.  A MeshLab preset is
   * disabled, with the reason, on a server without pymeshlab. */
  _fillTechniques(select, value, layer = null) {
    for (const [label, presets] of techniqueGroups()) {
      const group = document.createElement('optgroup');
      group.label = label;
      group.append(...presets.map((p) => new Option(p.short || p.label, p.id)));
      select.append(group);
    }
    select.append(new Option('Custom…', 'custom'));
    select.append(new Option('Difference', 'diff'));
    this._gateTechniques(select, layer);
    select.value = value;
  }

  _gateTechniques(select, layer = null) {
    const caps = this.caps() || {};
    // A Difference is a pane of its own: not an option for a pane with several layers.
    const crowded = !!layer && layer.pane.layers.length > 1;
    for (const option of select.options) {
      const preset = presetById(option.value);
      const off = !!preset?.requires && !!caps[`${preset.requires}Off`];
      const noDiff = option.value === 'diff' && crowded;
      option.disabled = off || noDiff;
      option.title = off ? RENDER_REQUIRES[preset.requires]
        : noDiff ? 'A Difference is a pane of its own: remove this pane’s other layers first.' : '';
    }
  }

  /** The server's capabilities became known (or changed). */
  refreshCaps() {
    for (const pane of this.panes) {
      if (pane.techSelect) this._gateTechniques(pane.techSelect, this._editingLayer(pane));
    }
    if (this.optionsPanel?.techSelect) this._gateTechniques(this.optionsPanel.techSelect);
    const shown = this._optionsLayer();
    if (shown && this.optionsPanel?.open) this.optionsPanel.refreshCaps(this._layerOptions(shown));
  }

  /** The 3D render panel's level changed: the options panel shows as many options. */
  levelChanged() { this.optionsPanel?.levelChanged(); }

  /** The cell the next Compare builds: the one the picker names, else the last one compared. */
  _compareRecord() { return this.cell() || this.record || null; }

  /** The technique named after the options: a preset id, or 'custom'. */
  _deriveTech(layer) {
    const match = matchPreset(layer.config.options);
    layer.config.tech = match ? match.id : 'custom';
    const { pane } = layer;
    if (pane.techSelect && this._editingLayer(pane) === layer) pane.techSelect.value = layer.config.tech;
    this._renderChip(layer);
  }

  /**
   * A layer made ready for the cell it builds, as the 3D render makes a cell's
   * render: Hybrid's pathway (`_seedHybrid`) and the outline raster
   * (`_seedRaster`).  True when either changed.
   */
  _seedForCell(layer, record) {
    const hybrid = this._seedHybrid(layer, record);
    return this._seedRaster(layer, record) || hybrid;
  }

  /**
   * Hybrid's pathway follows the cell, as in the 3D render (renderoptions.js
   * hybridPathwayFor): the one field, but a blood vessel's discs swept as
   * Adaptive ring + Taubin tubes, seconds where the field takes 11+ minutes on
   * RC2 c1.  The technique is Hybrid either way.  True when it changed.
   */
  _seedHybrid(layer, record) {
    const { config } = layer;
    if (config.options.method !== 'hybrid') return false;
    const pathway = hybridPathwayFor(record.summary);
    if (config.options.pathway === pathway) return false;
    config.options = { ...config.options, pathway };
    return true;
  }

  /**
   * Closed curve and Hybrid on a cell traced with outlines run past the server's
   * voxel limit at the 0.05 µm default, so a layer whose raster is still that
   * default gets the one the 3D render would use for the cell (1 µm for vessels,
   * 0.25 µm otherwise), written into the options so the form shows what is built.
   * A raster the user chose (`pixelChosen`: a typed 0.05 µm included), or saved as
   * a technique default, is left alone.  One this view chose for another cell is
   * chosen again, and given back to the technique's own when the next cell has no
   * outlines.  True when it changed.
   */
  _seedRaster(layer, record) {
    const { config } = layer;
    if (config.pixelChosen) return false;
    const now = config.options.pixel_size_um;
    const own = config.seededPixel !== null && now === config.seededPixel;
    // An untouched raster is what the technique starts at; a seeded one is judged from there.
    const start = own
      ? techniqueDefaults(config.options.method, config.options.pathway).pixel_size_um
      : now;
    const seeded = curvePixelSeed(record, { ...config.options, pixel_size_um: start });
    if (!own && seeded === null) return false;
    const next = seeded ?? start;
    config.seededPixel = seeded;
    if (next === now) return false;
    config.options = { ...config.options, pixel_size_um: next };
    return true;
  }

  /** The preset select was changed: a technique, Custom… or Difference. */
  _techniquePicked(layer, value) {
    const { pane, config } = layer;
    const wasDiff = config.tech === 'diff';
    this._focusPane(pane);
    if (value === 'custom') {
      // Not a technique to switch to (the name follows the options): it takes
      // you to the options, which is where a combination no preset names is made.
      if (pane.techSelect) pane.techSelect.value = config.tech;
      if (config.tech !== 'diff') {
        this._closePop();
        this._toggleOptions(pane, { open: true, from: layer.chip?.el ?? pane.head, back: layer.chip?.name ?? null });
      }
      return;
    }
    if (value === 'diff') {
      if (pane.layers.length > 1) { if (pane.techSelect) pane.techSelect.value = config.tech; return; }
      config.tech = 'diff';
    } else {
      const preset = presetById(value);
      if (!preset) { if (pane.techSelect) pane.techSelect.value = config.tech; return; }
      config.options = paneOptions(presetOptions(preset));
      config.seededPixel = null;
      config.pixelChosen = false;
      const record = this._compareRecord();
      if (record) this._seedForCell(layer, record);
      this._deriveTech(layer);
    }
    // A Difference pane and a technique pane hold different kinds of
    // content (a distance map over A's mesh; a surface with an error map):
    // leaving either under the other's controls would be wrong.
    const nowDiff = config.tech === 'diff';
    if (wasDiff !== nowDiff) {
      this._clearContent(layer);
      // A Difference draws no annotations of its own.
      if (nowDiff) {
        config.annotations = false;
        this._applyAnnotations(layer);
      }
      this._buildHead(pane);
    } else {
      this._renderChip(layer);
      this._syncEditor(pane);
    }
    // Every diff pane lists "the other technique panes", and this pane
    // just joined or left that set.
    this._refreshDiffEditors(pane);
    this._touch(layer);
    this._syncOptions();
  }

  // -- the options panel -------------------------------------------------------

  /** The pane the panel shows: the focused one, unless the layer being edited is a Difference (it has no options). */
  _optionsPane() {
    return this._optionsLayer()?.pane ?? null;
  }

  /** The layer the panel edits: the focused pane's editing layer, unless it is a Difference. */
  _optionsLayer() {
    const pane = this.panes[this.focus];
    const layer = pane ? this._editingLayer(pane) : null;
    return layer && layer.config.tech !== 'diff' ? layer : null;
  }

  /** The layer's name for the panel's title and the status line. */
  _paneName(layer) {
    const where = layer.pane.layers.length > 1
      ? `Pane ${layer.pane.index + 1} · layer ${this._layerIndex(layer) + 1}`
      : `Pane ${layer.pane.index + 1}`;
    return `${where} — ${techniqueName(layer.config.options)}`;
  }

  /** The pane's arrow button says whether its options are up. */
  _syncArrow(pane) {
    if (!pane.optsButton) return;
    const on = !!this.optionsPanel?.open && this._optionsPane() === pane;
    pane.optsButton.setAttribute('aria-expanded', String(on));
    pane.optsButton.textContent = on ? '▴' : '▾';
  }

  /**
   * Make `pane` the focused pane: its header takes the accent and the panel
   * follows it (hiding when the layer being edited is a Difference, which has
   * no options).
   */
  _focusPane(pane) {
    if (this.focus === pane.index && this.panes[this.focus] === pane) return;
    this.focus = pane.index;
    this._syncOptions();
    this._remember();
  }

  /**
   * The pane's arrow, or the editor's All options…: open the window on the layer
   * being edited, under `from` (the arrow, unless told), or close it when the arrow
   * that opened it is pressed again.  Focus goes into it, to its technique: it is a
   * long way on in the tab order.  `back` is where focus goes when it closes (the
   * arrow, unless told).
   */
  _toggleOptions(pane, { open = false, from = null, back = null } = {}) {
    if (this._isDiff(pane) || this._editingLayer(pane).config.tech === 'diff') return;
    if (this._optionsOpen && this.focus === pane.index && !open) {
      this._optionsOpen = false;
      this._syncOptions();
      return;
    }
    this.focus = pane.index;
    this._optionsOpen = true;
    this._optionsFor = this._editingLayer(pane);
    this._optionsFrom = { anchor: from ?? pane.optsButton ?? pane.head, back: back ?? pane.optsButton };
    this._syncOptions({ place: true });
    if (this._optionsOpen) this.optionsPanel?.focusFirst();
  }

  /**
   * OK, Esc or a click away: commit what is being typed, close the window (the layer
   * keeps every setting: they went into it as they were made), and give focus back to
   * what opened it -- not after a click away, which put it where it was clicked.
   */
  _closeFromPanel({ away = false } = {}) {
    if (!this._optionsOpen) return;
    this.optionsPanel?.commit();
    const back = this._optionsFrom?.back;
    this._setOptionsOpen(false);
    if (!away) back?.focus?.();
  }

  /** A technique picked in the window's Technique step: as picked in the layer's editor. */
  _panelTechnique(value) {
    const layer = this._optionsLayer();
    if (!layer || !this._optionsOpen) return;
    // Custom… is where the window already is: nothing to switch to.
    if (value !== 'custom') this._techniquePicked(layer, value);
    // Picked or refused, the step shows the layer's technique.
    if (this._optionsOpen) this._syncOptions();
  }

  /** Open or close the panel on the focused pane. */
  _setOptionsOpen(open) {
    this._optionsOpen = open;
    this._syncOptions();
  }

  /**
   * Bring the panel, the arrows and the focus accent in line with `this.focus`
   * and `this._optionsOpen`; point the panel at the focused pane's editing layer.
   */
  _syncOptions({ place = false } = {}) {
    const panel = this.optionsPanel;
    const layer = this._optionsLayer();
    // The window belongs to one layer with options: a Difference (or no pane at all,
    // once the pane count shrinks past the focus) closes it, and so does another layer
    // in its place (another pane focused, another chip's editor opened, the layer
    // removed); it stays closed until it is opened again, not when some header is
    // touched later.
    if (!layer || (this._optionsFor && layer !== this._optionsFor)) this._optionsOpen = false;
    const open = !!panel && this._optionsOpen;
    if (!open) {
      this._optionsFor = null;
      this._optionsFrom = null;
    }
    if (panel) panel.show(open, place && open ? { anchor: this._optionsFrom?.anchor } : {});
    if (open) {
      panel.bind({
        title: this._paneName(layer), options: this._layerOptions(layer), record: this._compareRecord(),
        tech: layer.config.tech, color: layer.config.color,
      });
    }
    for (const p of this.panes) {
      p.el.classList.toggle('focused', p.index === this.focus);
      this._syncArrow(p);
    }
  }

  /** A control of the options panel was edited (`input`: while typing, `change`: committed). */
  _optionsEdited(key, event) {
    const layer = this._optionsLayer();
    if (!layer || !this.optionsPanel?.open) return;
    layer.config.options = paneOptions(this.optionsPanel.read());
    // The pixel size is now the user's, whatever it says: this view no longer owns it.
    if (key === 'pixel_size_um') {
      layer.config.seededPixel = null;
      layer.config.pixelChosen = true;
    } else if (key === 'method') {
      // A new method is seeded (or given back its own raster) as picking the technique would,
      // so the box and the cost chip show what Compare will build.
      const record = this._compareRecord();
      if (record && this._seedForCell(layer, record)) {
        layer.config.options = paneOptions(layer.config.options);
        this.optionsPanel.write(layer.config.options);
      }
    }
    this._deriveTech(layer);
    this.optionsPanel.update({
      options: layer.config.options, record: this._compareRecord(), title: this._paneName(layer),
      tech: layer.config.tech,
    });
    // Typing is never rewritten under the cursor; a committed value is shown as it will be built.
    if (event?.type === 'change') this.optionsPanel.write(layer.config.options);
    this._syncEditor(layer.pane);
    this._touch(layer);
  }

  /**
   * A fix from the panel's row for settings that will not build as set: its
   * settings go into the layer the panel edits, and only that one, as if typed
   * (a Voxel size becomes the user's); Compare builds it.
   */
  _fixPicked(set) {
    const layer = this._optionsLayer();
    if (!layer || !this.optionsPanel?.open) return;
    layer.config.options = paneOptions({ ...this._layerOptions(layer), ...set });
    if ('pixel_size_um' in set) {
      layer.config.seededPixel = null;
      layer.config.pixelChosen = true;
    }
    this._deriveTech(layer);
    this.optionsPanel.write(layer.config.options);
    this.optionsPanel.update({
      options: layer.config.options, record: this._compareRecord(), title: this._paneName(layer),
      tech: layer.config.tech,
    });
    this._syncEditor(layer.pane);
    this._touch(layer);
  }

  /**
   * Replace a layer's options wholesale (a bridge), and say so.  They come from
   * somewhere that already decided their raster, so it is kept as it is
   * (`pixelChosen`) -- except for Reset, whose options are the technique's
   * untouched ones and are seeded for the cell like a freshly picked technique.
   */
  _setLayerOptions(layer, options, message, { pixelChosen = true } = {}) {
    layer.config.options = paneOptions(options);
    layer.config.seededPixel = null;
    // A raster nobody saw is not a choice: only one the bridged technique shows (a curve
    // method), or one that is not the untouched default, is kept as the user's.
    layer.config.pixelChosen = pixelChosen && (CURVE_METHODS.has(layer.config.options.method)
      || layer.config.options.pixel_size_um !== DEFAULT_RENDER.pixel_size_um);
    const record = this._compareRecord();
    if (record) this._seedForCell(layer, record);
    this._deriveTech(layer);
    this._touch(layer);
    this._syncOptions();
    this.onStatus(`${message} Press Compare to rebuild.`);
  }

  /** Expert's Most accurate, for the layer the window edits: Screened Poisson, Fit α 32,
   * nothing that moves an annotation (renderpanel.js mostAccurateRender, as in the 3D render). */
  _mostAccurate() {
    const layer = this._optionsLayer();
    if (!layer || this.caps()?.meshlabOff) return;
    this._setLayerOptions(layer, mostAccurateRender(this._layerOptions(layer)),
      `${this._where(layer)} is set to the most accurate render: Screened Poisson, Fit α 32.`,
      { pixelChosen: false });
  }

  /** A bridge in the panel's More menu, for the layer the panel edits. */
  _bridge(id) {
    const layer = this._optionsLayer();
    if (!layer) return;
    const who = this._where(layer);
    const options = this._layerOptions(layer);
    if (id === 'main') {
      const settings = this.mainSettings?.();
      if (!settings) return;
      this._setLayerOptions(layer, settings, `${who} now uses the 3D render panel’s settings.`);
    } else if (id === 'cell') {
      const render = this._compareRecord()?.render;
      if (!render) {
        this.onStatus('Pick a loaded cell first: its settings are what this would use.', 'error');
        return;
      }
      const cell = this._compareRecord();
      this._setLayerOptions(layer, render, `${who} now uses the settings of c${cell.id} · ${cell.source}.`);
    } else if (id === 'send') {
      if (!this.sendToMain) return;
      this.sendToMain(geometryOf(options), `${who} — ${techniqueName(options)}`);
    } else if (id === 'copy') {
      const targets = this.panes.flatMap((p) => p.layers)
        .filter((l) => l !== layer && l.config.tech !== 'diff');
      let touched = 0;
      for (const target of targets) {
        const { options: next, changed } = copyTuning(options, this._layerOptions(target));
        if (!changed.length) continue;
        target.config.options = next;
        // Only a raster that was copied becomes the user's; one left alone stays as it was.
        if (changed.includes('pixel_size_um')) {
          target.config.seededPixel = null;
          target.config.pixelChosen = true;
        }
        this._deriveTech(target);
        this._touch(target);
        touched += 1;
      }
      const noun = targets.every((l) => l.pane.layers.length === 1) ? 'pane' : 'layer';
      this.onStatus(touched
        ? `${who}’s tuning copied to ${touched} other ${noun}${touched === 1 ? '' : 's'}. `
          + 'Press Compare to rebuild them.'
        : `No other ${noun} shares a knob that differs from ${who.toLowerCase()}’s.`);
    } else if (id === 'reset') {
      this._setLayerOptions(layer, resetOptions(options),
        `${who} is back to the defaults of ${techniqueName(options)}.`, { pixelChosen: false });
    } else if (id === 'save') {
      saveTuning(options);
      this.onStatus(`Saved as your defaults for ${techniqueName(options)}. The 3D render’s picker `
        + 'and the panes use them from now on.');
    }
  }

  /** Full render options for one technique layer: complete, clamped, view fields pinned. */
  _layerOptions(layer) {
    return paneOptions(layer.config.options);
  }

  /** The key of the options this layer's settings would build now. */
  _configKey(layer) {
    return this._buildKeyOf(pickOptions(this._layerOptions(layer)), layer.config.registration);
  }

  /** The key of a build: its options, and the copy (registration) it is built from. */
  _buildKeyOf(picked, registration) {
    const tag = registrationTag(registration);
    return `${stableKey(picked)}${tag ? `@${tag}` : ''}`;
  }

  // -- what each layer is, as facts ------------------------------------------

  /** The layer holds a surface built with the settings it shows now, for the
   * load of the cell that was compared: nothing to rebuild. */
  _meshCurrent(layer) {
    return !!layer.mesh && !!this.record && layer.config.tech !== 'diff'
      && layer.builtGen === this.record.loadGen
      && layer.builtKey === this._configKey(layer);
  }

  /** What the layer shows no longer matches: other settings, or the picker
   * now names another cell or another load of it. */
  _meshStale(layer) {
    if (!layer.mesh || layer.config.tech === 'diff') return false;
    return this._outdated || !this._meshCurrent(layer);
  }

  /** Which two technique layers (the first of two panes) a Difference measures, or why none. */
  _diffSources(layer) {
    const tech = this.panes.filter((p) => !this._isDiff(p)).map((p) => p.layers[0]);
    const src = (i) => {
      const pane = this.panes[i];
      return pane && !this._isDiff(pane) ? pane.layers[0] : tech[0];
    };
    const a = src(layer.config.a);
    const picked = src(layer.config.b);
    const b = picked === a ? tech.find((l) => l !== a) : picked;
    if (!a || !b) {
      return { problem: 'A Difference pane needs two different technique panes, and this '
        + 'layout has fewer. Add panes or change another pane’s technique.' };
    }
    return { a, b };
  }

  _diffKey(a, b) {
    return JSON.stringify([a.pane.index, b.pane.index, a.builtKey, b.builtKey, a.builtGen, b.builtGen]);
  }

  _diffStale(layer) {
    if (!layer.diff) return false;
    if (this._outdated) return true;
    const { a, b, problem } = this._diffSources(layer);
    if (problem) return true;
    return this._diffKey(a, b) !== layer.diffKey || this._meshStale(a) || this._meshStale(b);
  }

  /** The layer's state, from the facts. Work in progress wins, then a failure
   * nobody has dismissed, then a stop; what is left is whether the content
   * on screen still matches the settings. */
  _stateOf(layer) {
    if (layer.task) return layer.task.phase;
    if (layer.error) return layer.error.kind === 'build' ? 'error-build' : 'error-measure';
    if (layer.stopped) return 'stopped';
    if (layer.config.tech === 'diff') {
      if (!layer.diff) return 'idle';
      return this._diffStale(layer) ? 'stale' : 'ready';
    }
    if (!layer.mesh) return 'idle';
    return this._meshStale(layer) ? 'stale' : 'ready';
  }

  _renderState(pane) {
    for (const layer of pane.layers) layer.state = this._stateOf(layer);
    const state = worstState(pane.layers.map((l) => l.state));
    pane.state = state;
    pane.el.dataset.state = state;
    const failedDiff = state === 'error-measure' && pane.layers.some((l) => l.error?.kind === 'diff');
    const chip = CHIPS[failedDiff ? 'error-diff' : state];
    if (pane.chip) {
      if (chip) {
        pane.chip.hidden = false;
        pane.chip.textContent = chip[0];
        pane.chip.className = `compare-chip ${state}${pane.chipDot ? ' dot' : ''}`;
        help(pane.chip, chip[1]);
      } else {
        pane.chip.hidden = true;
      }
    }
    for (const layer of pane.layers) {
      this._renderChip(layer);
      // A legend whose numbers predate the current settings.
      layer.legend.classList.toggle('stale', layer.state === 'stale' && !layer.legend.hidden);
    }
    this._syncEditor(pane);
  }

  _refresh() {
    for (const pane of this.panes) {
      this._renderState(pane);
      // Whatever took a banner down (another layer's card, a layer removed, work stopped), a pane with
      // nothing left to do and a failed layer shows that failure.
      this._reshowFailure(pane);
    }
    this._syncErrorToggle();
    this._refreshStrips();
    this._renderSummary();
    this._remember();
  }

  /** "3 of 6 panes ready, pane 4 measuring, 41 s". */
  _renderSummary() {
    const host = this.summaryEl;
    if (!host) return;
    if (!this.record) { host.textContent = ''; host.classList.remove('has-failures'); return; }
    const by = (...states) => this.panes.filter((p) => states.includes(p.state));
    const parts = [`${by('ready').length} of ${this.panes.length} panes ready`];
    const active = by('building', 'measuring');
    if (active.length) {
      parts.push(active.map((p) => {
        const layer = p.layers.find((l) => l.state === 'building' || l.state === 'measuring');
        return `${this._where(layer).toLowerCase()} ${layer.state}`;
      }).join(', '));
    }
    const waiting = by('queued').length;
    if (waiting) parts.push(`${waiting} waiting`);
    const failed = by('error-build', 'error-measure').length;
    if (failed) parts.push(`${failed} failed`);
    const stale = by('stale').length;
    if (stale) parts.push(`${stale} out of date`);
    const stopped = by('stopped').length;
    if (stopped) parts.push(`${stopped} stopped`);
    if (this.running) parts.push(formatElapsed(Date.now() - this._runStartedAt));
    host.textContent = parts.join(', ');
    host.classList.toggle('has-failures', failed > 0);
  }

  /** A setting of this layer changed: what is shown no longer matches it. */
  _touch(layer) {
    if (layer) layer.stopped = false;
    if (this.record) this.onStatus('Settings changed — press Compare to rebuild.');
    this._refresh();
  }

  // -- the work: a queue per pane ---------------------------------------------

  _newTask(layer, kind, record) {
    this._abortLayer(layer);
    const task = {
      layer, pane: layer.pane, kind, record, phase: 'queued',
      controller: new AbortController(), phaseController: null,
      onlyForMeasure: false,   // started by ticking error: unticking cancels it
      quiet: false,            // canceled on purpose: not a "stopped" layer
    };
    if (!this._tasks.size) this._runStarted();
    layer.task = task;
    layer.stopped = false;
    // A new attempt answers the failure it follows (its banner goes with it).
    this._clearFailure(layer);
    this._tasks.add(task);
    this._refresh();
    return task;
  }

  /** The layer's failure is over: the error, and the banner when the banner is about this layer. */
  _clearFailure(layer) {
    layer.error = null;
    if (layer.pane.bannerLayer === layer) {
      layer.pane.card.clearError();
      layer.pane.bannerLayer = null;
    }
  }

  /**
   * Queue `work(task)` on the layer's pane, behind the work already queued there;
   * at most three panes work at once.  `after` (promises) holds the task until
   * they have settled without taking a place meanwhile.  Never rejects.
   */
  _enqueue(task, work, { after = [] } = {}) {
    const { layer, pane } = task;
    const run = async () => {
      try {
        if (task.controller.signal.aborted || layer.task !== task) return;
        // The cell was unloaded while this waited its turn: the user's own
        // doing, so the work stands down quietly (no request, no banner).
        if (task.record && loadGeneration(task.record.key) === 0) {
          task.quiet = true;
          return;
        }
        await work(task);
      } catch (error) {
        // work() answers for its own failures; anything reaching here is a
        // bug, and it is shown rather than swallowed.
        if (this._owns(layer)) {
          this._failLayer(layer, task.kind === 'diff' ? 'diff' : 'build', error, { what: 'unexpected error' });
        }
      } finally {
        if (layer.task === task) {
          if (task.controller.signal.aborted && !task.quiet) layer.stopped = true;
          layer.task = null;
          pane.card.hide();
        }
        this._tasks.delete(task);
        this._refresh();
        if (!this._tasks.size) this._runEnded();
      }
    };
    const promise = this._queues.enqueue(pane, run, { after });
    this._inflight.add(promise);
    promise.then(() => this._inflight.delete(promise));
    return promise;
  }

  /** Cancel the layer's work on purpose and let go of it at once.  The task
   * may still sit in the queue (or be unwinding); it is skipped when its turn
   * comes, but the layer no longer waits on it: a new task can start now. */
  _abortLayer(layer) {
    const task = layer.task;
    if (!task) return;
    task.quiet = true;
    task.controller.abort();
    layer.task = null;
    // The run that held the card ends only when its poll notices the abort, and by then the
    // layer may be gone, or its task replaced: its end hides the card only for a task the layer
    // still holds.  The card describes work, and this work is over.
    this._settleCard(layer.pane);
  }

  /** As `_abortLayer`, and the run no longer counts the task (the layer or its pane is going away). */
  _dropTask(layer) {
    const task = layer.task;
    if (!task) return;
    this._abortLayer(layer);
    this._tasks.delete(task);
  }

  /** Take the pane's progress card down when no layer of the pane has work left. */
  _settleCard(pane) {
    if (pane.card.running && !pane.layers.some((l) => l.task)) pane.card.hide();
  }

  /** True while the compared cell is still loaded: the polls stand down
   * quietly when the user unloads it. */
  _alive(record) {
    return () => loadGeneration(record.key) !== 0;
  }

  /** The pane's own Stop button: everything this pane has queued or running. */
  _stopPane(pane) {
    for (const layer of pane.layers) layer.task?.controller.abort();
  }

  /** Stop everything: every poll is abandoned and every still-queued job
   * canceled on the server (a running one finishes there, into the cache). */
  stopAll() {
    this._queued = null;
    for (const task of this._tasks) task.controller.abort();
    this.onStatus('Stopping…');
  }

  /** The card's title: a pane with several layers names the one that is working. */
  _taskTitle(task, text) {
    const { layer } = task;
    return layer.pane.layers.length > 1
      ? `Layer ${this._layerIndex(layer) + 1} · ${this._layerTitle(layer)}: ${text}` : text;
  }

  _phase(task, phase, title, working = '') {
    task.phase = phase;
    task.pane.card.show({ title: this._taskTitle(task, title), working });
    // Showing the card took any banner down: no layer's failure is on show now.
    task.pane.bannerLayer = null;
    this._refresh();
  }

  _onJob(pane, job) {
    pane.card.update(job);
    this._renderSummary();
  }

  _runStarted() {
    this._runStartedAt = Date.now();
    clearInterval(this._ticker);
    this._ticker = setInterval(() => this._renderSummary(), 500);
    this.onRunningChange?.(true);
  }

  _runEnded({ announce = true } = {}) {
    const wasRunning = !!this._ticker;
    clearInterval(this._ticker);
    this._ticker = null;
    if (wasRunning) this.onRunningChange?.(false);
    this._renderSummary();
    if (announce && wasRunning) this._announce();
    this._runKind = null;
    this._notes = [];
  }

  /** What the status line says of a Compare that is under way or has just ended. */
  _comparingLine(record) {
    return `Comparing c${record.id} · ${record.source} — drag any pane to orbit all of them.`;
  }

  /** The status line after work ends, from the panes' facts: never a success
   * line over a failure. */
  _announce() {
    const n = this.panes.length;
    const ready = this.panes.filter((p) => p.state === 'ready').length;
    const failed = this.panes.filter((p) => p.error);
    const stopped = this.panes.filter((p) => p.layers.some((l) => l.stopped));
    const rec = this.record;
    if (failed.length) {
      this.onStatus(`${failed.length} of ${n} panes failed (`
        + `${failed.map((p) => `pane ${p.index + 1}`).join(', ')}) — the red banner on `
        + `${failed.length === 1 ? 'it says' : 'each says'} why.`, 'error');
    } else if (stopped.length) {
      this.onStatus(`Stopped — ${ready} of ${n} panes ready.`);
    } else if (this._outdated) {
      // The picker moved on (or the cell was loaded again) while this ran:
      // every pane reads "out of date", whatever it was building.
      this.onStatus('Cell changed — press Compare to rebuild every pane.');
    } else if (this._runKind === 'build' && rec) {
      // A registration a copy did not get stays said: the layer shows the cell without it.
      const missed = this._allLayers().filter((l) => l.mesh && l.missed);
      this.onStatus([this._comparingLine(rec), ...missed.map((l) => `${this._where(l)}: ${l.missed}`)].join(' '),
        missed.length ? 'error' : undefined);
    } else {
      this.onStatus(this._notes.at(-1) || `${ready} of ${n} panes ready.`);
    }
  }

  // -- drawing -------------------------------------------------------------

  /** Frame a pane the first time it holds this cell load, and line its
   * camera up with the panes framed before it.  Per pane, not per view: a
   * pane added by a pane-count change, or one whose first build failed and
   * was retried, was never framed by the view-wide flag this replaces. */
  _frame(pane) {
    const rec = this.record;
    if (!rec) return;
    const token = `${rec.key}#${rec.loadGen}`;
    if (pane.framedFor === token || pane.renderer.bounds.isEmpty()) return;
    const ref = this.panes.find((p) => p !== pane && p.framedFor === token
      && !p.renderer.bounds.isEmpty());
    // Framing lets go of the pane's own pivot, and of no other pane's.
    this._quietPivots(() => pane.renderer.resetView());
    pane.framedFor = token;
    if (ref) {
      this._copyCamera(ref, pane);
      // Sync's one pivot reaches a pane that is framed after it was set.
      if (this.syncEnabled) this._copyPivot(ref, pane);
    }
  }

  _copyCamera(from, to) {
    const src = from.renderer;
    const dst = to.renderer;
    const was = this._syncing;
    this._syncing = true;
    try {
      dst.camera.position.copy(src.camera.position);
      dst.controls.target.copy(src.controls.target);
      dst.camera.up.copy(src.camera.up);
      // The orbit frame follows the up, as every change of it in the renderer does: with the
      // old pole, the update below pushed a view down that pole (XY1 after a turn from the 3D
      // view) 1e-6 rad off it, OrbitControls' clamp short of the pole.
      dst._syncControlsUp?.();
      dst.camera.zoom = src.camera.zoom;
      dst.camera.near = src.camera.near;
      dst.camera.far = src.camera.far;
      dst.camera.updateProjectionMatrix();
      dst.controls.update();
    } finally {
      this._syncing = was;
    }
  }

  /** Orbiting one pane orbits the rest (when sync is on). */
  _syncFrom(source, { force = false } = {}) {
    if ((!this.syncEnabled && !force) || this._syncing) return;
    for (const pane of this.panes) {
      if (pane !== source) this._copyCamera(source, pane);
    }
  }

  // -- the view cube ---------------------------------------------------------------

  /**
   * Show or hide the view cube (viewcube.js) in the grid's top-right corner, the same cube
   * as the 3D render's.  It sits in the viewport of whichever pane is there (the last of
   * the top row, or the pane that fills the grid), shows the focused pane's camera, and
   * turns every pane.  With Sync cameras the focused pane turns and Sync carries the others
   * along, frame by frame; without it each pane turns to the same direction about its own
   * pivot, keeping its own zoom, and a drag on the cube orbits each by the same amount.
   * The house is Reset view: the focused pane's, followed by the rest with Sync, every
   * pane's own without it.
   */
  setViewCube(on) {
    if (!on && !this.viewCube) return;
    if (!this.viewCube) {
      const lead = () => this._cubeLead().renderer;
      const view = {
        get flipZ() { return lead().flipZ; },
        viewFrame: () => lead().viewFrame(),
        turnTo: (dir, up) => this._cubeTurn(dir, up),
        spinBy: (yaw, pitch) => { for (const r of this._cubeTargets()) r.spinBy(yaw, pitch); },
        endSpin: () => { for (const r of this._cubeTargets()) r.endSpin(); },
      };
      this.viewCube = new ViewCube(this.grid, view, { onHome: () => this._cubeHome() });
    }
    this.viewCube.setVisible(on);
    this._placeCube();
  }

  /** The pane whose camera the cube shows: the one filling the grid, else the focused
   * pane, else the first with something drawn. */
  _cubeLead() {
    if (this.maximized) return this.maximized;
    const drawn = (p) => p && !p.renderer.bounds.isEmpty();
    const focused = this.panes[this.focus];
    return drawn(focused) ? focused : (this.panes.find(drawn) ?? focused ?? this.panes[0]);
  }

  /** The renderers a turn of the cube moves itself: with Sync cameras the shown pane alone
   * (Sync copies it into the rest), without it every pane with something drawn. */
  _cubeTargets() {
    if (this.syncEnabled) return [this._cubeLead().renderer];
    return this.panes.filter((p) => !p.renderer.bounds.isEmpty()).map((p) => p.renderer);
  }

  async _cubeTurn(dir, up) {
    const lead = this._cubeLead();
    const arrived = await Promise.all(this._cubeTargets().map((r) => r.turnTo(dir, up)));
    // The glide's last step is too small for the controls to call it a change, so Sync never
    // copied the arrival itself (the other pane stopped 1.1e-6 rad short of an edge view,
    // measured): the other panes take it here.
    if (this.syncEnabled && this.panes.includes(lead)) this._syncFrom(lead);
    return arrived.some(Boolean);
  }

  _cubeHome() {
    if (!this.syncEnabled) {
      for (const p of this.panes) p.renderer.resetView();
      return;
    }
    const lead = this._cubeLead();
    lead.renderer.resetView();
    this._syncFrom(lead);
  }

  /** Put the cube in the viewport of the pane at the grid's top right; that pane's Position
   * shift legend moves to its bottom right (app.css). */
  _placeCube() {
    const cube = this.viewCube;
    const host = this._cubeHost();
    if (cube) {
      for (const p of this.panes) p.viewport.classList.toggle('has-viewcube', cube.visible && p === host);
      if (host) cube.attach(host.viewport);
    }
    // The pivot's label goes with it (or would, with the cube hidden).
    this._pivotUi();
  }

  /** The pane at the grid's top right, or the one filling it: where the cube and the pivot's label go. */
  _cubeHost() {
    return this.maximized ?? this.panes[Math.min(COLUMNS[this.panes.length] ?? 1, this.panes.length) - 1] ?? null;
  }

  /** The Sync cameras checkbox.  Turning it on lines everything up with the
   * first pane that has a surface, rather than waiting for the next drag. */
  setSync(on) {
    this.syncEnabled = !!on;
    this._remember();
    // Off, every pane keeps the pivot it has, each its own from now on.
    if (!on) {
      this._pivotUi();
      return;
    }
    const ref = this.panes.find((p) => !p.renderer.bounds.isEmpty());
    if (!ref) return;
    this._syncFrom(ref, { force: true });
    // One camera, one pivot: that pane's, or none.
    for (const p of this.panes) if (p !== ref) this._copyPivot(ref, p);
  }

  // -- the pivot point (pivot.js) ---------------------------------------------------

  /**
   * Put pane `index`'s pivot where the pointer is (P, a click the pane waits for, the
   * right-click menu), as the 3D render does: on the middle of the annotation there, so a
   * process turns about its own axis, or on the point drawn there.  The annotations are
   * those of the copy each layer was built from (fetched once per load and copy, with the
   * overlay's).  Not on a layer in particular: hiding the layer it is on keeps it, as the
   * cell is still there in the others.  With Sync cameras every pane then turns about it
   * (`_pivotChanged`).  Resolves true when a pivot was set.
   */
  async pivotAt(index, clientX, clientY) {
    const pane = this.panes[index];
    if (!pane) return false;
    const cells = await this._pivotCells(pane);
    if (!this.panes.includes(pane)) return false;
    const place = pivotAtPointer(pane.renderer, clientX, clientY, cells, pane.viewport.clientHeight);
    if (!place) {
      this.onStatus(pane.renderer.pivotArmed
        ? `Pane ${pane.index + 1}: click on the cell, and turns will pivot about that point (P or Esc to stop)`
        : 'Point at the cell and press P: turns will pivot about that point');
      return false;
    }
    return pane.renderer.setPivot(place.point);
  }

  /** What `nearestAnnotation` reads in a pane, `{ key, nodes, source }`: each built layer with the
   * annotations of the copy it was built from, and each annotations overlay with its own.  A copy whose
   * annotations could not be fetched is left out (the pivot then goes on the point drawn there). */
  async _pivotCells(pane) {
    const record = this.record;
    if (!record || this._isDiff(pane)) return [];
    const wanted = pane.layers.filter((l) => l.mesh && l.config.tech !== 'diff')
      .map((l) => ({ key: l.key, copy: l.builtCopy ?? null }));
    for (const l of pane.layers) {
      if (l.annotationsDrawn) wanted.push({ key: annotationKey(l.id), copy: l.annotationsCopy ?? null });
    }
    const lists = await Promise.all(wanted.map(({ copy }) => this._loadAnnotations(record, copy)
      .then((a) => a.nodes, () => null)));
    return wanted.map((w, i) => ({ key: w.key, nodes: lists[i], source: null })).filter((c) => c.nodes?.length);
  }

  /**
   * A pane's pivot was set, let go or armed (its renderer's onPivotChange).  With Sync cameras
   * the panes share one camera and so one pivot: set in one, every other turns about the same
   * point; let go in one (P, Esc, Reset view, the point leaving the picture, a zoom out), every
   * pane lets go.  Without Sync each pane keeps its own.  The label and the status line follow.
   */
  _pivotChanged(pane, { on, armed, reason }) {
    if (this._pivotQuiet) return;
    if (this.syncEnabled && !armed) {
      const point = on ? pane.renderer.pivotPoint() : null;
      this._quietPivots(() => {
        for (const p of this.panes) {
          if (p === pane) continue;
          if (point) p.renderer.setPivot(point);
          else p.renderer.clearPivot(reason);
        }
      });
    } else {
      this._pivotUi();
    }
    const who = this.syncEnabled ? '' : `Pane ${pane.index + 1}: `;
    if (armed) this.onStatus(`Pane ${pane.index + 1}: click the point to turn about (P or Esc to stop)`);
    else if (on) {
      this.onStatus(`${this.syncEnabled ? 'Every pane rotates' : `Pane ${pane.index + 1} rotates`} about the ringed `
        + 'point — P, Esc or the label turns it off');
    } else if (PIVOT_ENDED[reason]) this.onStatus(`${who}rotating about the middle of the view again: ${PIVOT_ENDED[reason]}`);
    else this.onStatus(`${who}rotating about the middle of the view again`);
  }

  /** Set or let go of pivots without `_pivotChanged` carrying them to the other panes; the label follows. */
  _quietPivots(fn) {
    const was = this._pivotQuiet;
    this._pivotQuiet = true;
    try {
      fn();
    } finally {
      this._pivotQuiet = was;
    }
    this._pivotUi();
  }

  /** Give pane `to` the pivot pane `from` has, or let go of its own when `from` has none. */
  _copyPivot(from, to) {
    const point = from.renderer.pivotPoint();
    this._quietPivots(() => {
      if (point) to.renderer.setPivot(point);
      else to.renderer.clearPivot('off');
    });
  }

  /** Whether any pane turns about a chosen point, or waits for a click to say where. */
  get pivotOn() {
    return this.panes.some((p) => p.renderer.pivotPoint?.() || p.renderer.pivotArmed);
  }

  /** Whether a header popover is open (Esc closes it first). */
  get popoverOpen() { return !!this._pop; }

  /** Every pane turns about the middle of its picture again (the label, Esc).  True when any pane had a pivot. */
  clearPivots(reason = 'off') {
    const was = this.pivotOn;
    this._quietPivots(() => { for (const p of this.panes) p.renderer.clearPivot(reason); });
    if (was) this.onStatus('Rotating about the middle of the view again');
    return was;
  }

  /** P with the keyboard elsewhere on the page: the pane under the pointer does what its own P does;
   * with the pointer on no pane, every pane lets go. */
  pivotKey() {
    const under = this.panes.find((p) => !p.el.hidden && p.renderer.pointerInView);
    if (under) return under.renderer.togglePivot();
    return this.clearPivots('off');
  }

  /**
   * The label that says turns pivot about a chosen point: under the view cube, or in the corner of
   * the same pane with the cube hidden (app.css).  With Sync cameras, or with every pane turning
   * about one, it says so plainly, else which panes do.  A click lets go of every pivot.
   */
  _pivotUi() {
    const set = this.panes.filter((p) => p.renderer.pivotPoint?.());
    if (!set.length && !this.pivotChip) return;
    const chip = this.pivotChip ??= this._makePivotChip();
    const was = !chip.hidden;
    chip.hidden = !set.length;
    if (!set.length) {
      if (was) this.onPivotOff?.();
      return;
    }
    const drawn = this.panes.filter((p) => !p.renderer.bounds.isEmpty());
    const every = this.syncEnabled || drawn.every((p) => set.includes(p));
    const names = set.map((p) => p.index + 1);
    chip.label.textContent = every ? 'Rotating about a point'
      : set.length === 1 ? `Pane ${names[0]} rotates about a point`
        : `Panes ${names.slice(0, -1).join(', ')} and ${names.at(-1)} rotate about points`;
    const host = this._cubeHost();
    if (host && chip.parentElement !== host.viewport) host.viewport.append(chip);
  }

  _makePivotChip() {
    const chip = el('button', 'pivot-chip');
    chip.type = 'button';
    chip.hidden = true;
    chip.dataset.help = 'Turns pivot about the ringed point, so it stays where it is on the screen: with Sync '
      + 'cameras one point for every pane, without it each pane its own. To turn about the middle of the picture '
      + 'again: click here, or press P or Esc. It also turns off by itself with Reset view or the view cube’s house, '
      + 'when the point leaves the picture, or when you zoom out to more than 4× the scale it was set at. Hiding a '
      + 'layer keeps it.';
    chip.dataset.helpDelay = '300';
    const ring = el('span', 'pivot-chip-ring');
    ring.setAttribute('aria-hidden', 'true');
    chip.label = el('span', '', 'Rotating about a point');
    const x = el('span', 'pivot-chip-x', '×');
    x.setAttribute('aria-hidden', 'true');
    chip.append(ring, chip.label, x);
    chip.addEventListener('click', () => this.clearPivots('off'));
    return chip;
  }

  /**
   * What a layer looks like, in its renderer: surface and wire on or off, the
   * wire's hue, color (a plain surface only: a map has its own), opacity,
   * visibility, its place in the draw order and the pane's Z range.  The order
   * is the layer's index in the pane, so the first layer draws first and wins a
   * tie; nothing here touches the camera or rebuilds a mesh.  A layer carrying
   * vertex colors keeps its wireframe in those colors.
   */
  _styleLayer(layer, colored = false) {
    const { pane, config, key } = layer;
    const r = pane.renderer;
    if (!colored) r.setWireframeStyle(key, { color: wireColorFor(config.color), opacity: 1 });
    r.setSurface(key, config.surface);
    r.setWireframe(key, config.wire);
    r.setStyle(key, { ...(colored ? {} : { color: config.color }), opacity: config.opacity, visible: config.visible });
    r.setLayerOrder(key, this._layerIndex(layer));
    r.setZHide(key, pane.zRange ?? {});
    this._styleAnnotations(layer);
    this._remember();
  }

  /** A layer's annotations follow its show box and the pane's Z range. */
  _styleAnnotations(layer) {
    if (!layer.annotationsDrawn) return;
    const key = annotationKey(layer.id);
    layer.pane.renderer.setStyle(key, { visible: layer.config.visible });
    layer.pane.renderer.setZHide(key, layer.pane.zRange ?? {});
  }

  /** Draw the layer's mesh (flat, or with `vertexColors`) and style it. */
  _drawSurface(layer, vertexColors = null, { keepCamera = false } = {}) {
    const { pane, config } = layer;
    const saved = keepCamera ? pane.renderer.cameraState() : null;
    pane.renderer.setMesh(layer.key, layer.mesh, vertexColors
      ? { vertexColors, opacity: config.opacity }
      : { color: config.color, opacity: config.opacity });
    layer.colored = !!vertexColors;
    this._styleLayer(layer, layer.colored);
    if (saved) pane.renderer.restoreCamera(saved);
  }

  /** The surface this layer holds, plain: no error colors, no map. */
  _showPlain(layer) {
    const { pane } = layer;
    pane.renderer.removePoints(layer.key);
    this._drawSurface(layer, null, { keepCamera: true });
    this._legendHide(layer);
    layer.painted = null;
    this._repaintErrors();
  }

  /** Remember a freshly built mesh with the options that produced it, and the copy it is of
   * (`built`: its `registration`, the server's `copy` tag and that copy's `summary`). */
  _setMesh(layer, mesh, request, record, { registration = null, copy = null, summary = null } = {}) {
    layer.mesh = mesh;
    layer.builtRequest = request;
    layer.builtOptions = pickOptions(request);
    layer.builtRegistration = normalizeRegistration(registration);
    layer.builtCopy = copy;
    layer.builtSummary = summary;
    layer.builtKey = this._buildKeyOf(layer.builtOptions, layer.builtRegistration);
    layer.builtGen = record.loadGen;
    layer.deviation = null;   // measured on the mesh that was just replaced
  }

  /** The copy a layer's surface was built from, as `_setMesh` takes it (to fetch it again). */
  _builtCopyOf(layer) {
    return { registration: layer.builtRegistration, copy: layer.builtCopy, summary: layer.builtSummary };
  }

  /** Everything this layer shows, and what it knew about it. */
  _clearContent(layer) {
    this._abortLayer(layer);
    layer.pane.renderer.removeAll(layer.key);
    layer.mesh = null;
    layer.builtRequest = null;
    layer.builtOptions = null;
    layer.builtKey = null;
    layer.builtGen = null;
    layer.builtRegistration = null;
    layer.builtCopy = null;
    layer.builtSummary = null;
    layer.missed = '';
    layer.deviation = null;
    layer.diff = null;
    layer.diffSources = null;
    layer.diffKey = null;
    layer.colored = false;
    layer.error = null;
    layer.stopped = false;
    layer.legendRefs = null;
    layer.painted = null;
    layer.legend.replaceChildren();
    layer.legend.classList.remove('stale');
    this._legendHide(layer);
    if (layer.pane.bannerLayer === layer) { layer.pane.card.clearError(); layer.pane.bannerLayer = null; }
    this._settleCard(layer.pane);
  }

  // -- the legend -----------------------------------------------------------

  _legendHide(layer) {
    layer.legend.hidden = true;
    this._legendLayout(layer.pane);
  }

  _legendShow(layer) {
    layer.legend.hidden = false;
    this._legendLayout(layer.pane);
  }

  /** The pane's legend shows while some layer has a map; the ramp once, on the first section. */
  _legendLayout(pane) {
    pane.legend.hidden = pane.layers.every((l) => l.legend.hidden);
    let first = true;
    for (const layer of pane.layers) {
      const lead = !layer.legend.hidden && first;
      layer.legend.classList.toggle('lead', lead);
      if (!layer.legend.hidden) first = false;
    }
  }

  // -- error maps ----------------------------------------------------------

  /** Every layer in every pane. */
  _allLayers() { return this.panes.flatMap((p) => p.layers); }

  /** The color scale every error layer shares: pinned, else the largest the
   * measured layers suggest, so the same color means the same microns in all.
   * A map by side (2.63.0) is scaled by its signed distances' 98th percentile. */
  _errorScale() {
    if (this.errorScale) return this.errorScale;
    const scales = this._allLayers().filter((l) => l.config.error && l.deviation)
      .map((l) => (signedMap(l.deviation, l.mesh) ? l.deviation.signed_scale_um : null)
        ?? l.deviation.scale_um);
    return scales.length ? Math.max(...scales) : 1;
  }

  /** The toolbar's Error toggle follows the layers: on when every solid layer has error, mixed when some do. */
  _syncErrorToggle() {
    const toggle = this.errorToggle;
    if (!toggle) return;
    const solid = this._allLayers().filter((l) => l.config.tech !== 'diff');
    const on = solid.filter((l) => l.config.error).length;
    toggle.checked = solid.length > 0 && on === solid.length;
    toggle.indeterminate = on > 0 && on < solid.length;
  }

  /** The toolbar's Error toggle: error paint on every solid layer in every pane, or off again. */
  setErrorAll(on) {
    for (const pane of this.panes) {
      for (const layer of pane.layers) {
        if (layer.config.tech === 'diff' || layer.config.error === !!on) continue;
        layer.config.error = !!on;
        this._applyError(layer);
      }
      this._syncEditor(pane);
    }
    this._syncErrorToggle();
  }

  /** The error checkbox was ticked or cleared. */
  _applyError(layer) {
    if (layer.config.tech === 'diff') return;
    const task = layer.task;
    if (!layer.config.error) {
      // Off: stop a measurement under way (and a rebuild that existed only
      // to measure), and bring the plain surface back.
      if (task?.phase === 'measuring') task.phaseController?.abort();
      else if (task?.onlyForMeasure) this._abortLayer(layer);
      if (layer.mesh) this._showPlain(layer);
      this._refresh();
      return;
    }
    const record = this.record;
    // Nothing compared yet: Compare measures every layer that has it ticked.
    if (!record) return;
    // The layer has work of its own queued or building; it measures when it
    // gets there, because the box is ticked by then.
    if (task && !task.controller.signal.aborted && !task.phaseController?.signal.aborted) return;
    if (layer.error?.kind === 'measure') this._clearFailure(layer);
    if (this._meshCurrent(layer) && layer.deviation) {
      this._repaintErrors();
      this._refresh();
      return;
    }
    this._runKind = this._runKind || 'pane';
    this._scheduleLayer(layer, record, { reason: layer.mesh ? 'stale-tick' : 'tick' });
  }

  /** Paint every layer that has a map and whose picture is not already that
   * map at the current scale.  A layer whose map and scale have not changed is
   * left alone: repainting rebuilds its geometry, and its legend holds a scale
   * box that may be under the user's fingers. */
  _repaintErrors(except = null) {
    const scale = this._errorScale();
    for (const layer of this._allLayers()) {
      if (layer === except || !layer.config.error || !layer.deviation || !layer.mesh) continue;
      if (layer.painted?.deviation === layer.deviation && layer.painted.scale === scale
        && layer.painted.threshold === this.errorThreshold) continue;
      this._paintError(layer);
    }
  }

  _paintError(layer) {
    const { pane } = layer;
    const dev = layer.deviation;
    const scale = this._errorScale();
    // The layer's own mesh, colored by the measured per-vertex distances.  The
    // distances are not attached to `layer.mesh` itself: setMesh would color
    // any mesh that has `vertex_data` by depth, and the plain surface must
    // stay in its layer color whenever the map is off.
    // By side (2.63.0): red where the surface is outside the annotations (too
    // big), blue inside them (too small); a server that sent no sides gets the
    // old gray-to-red ramp of the distance alone.  Where they agree it is faint
    // (2.68.0: the gray at 0.125 opacity, solid from half the scale out), surface
    // and rim points alike, so the red and the blue read through it.  2.72.0: the color
    // starts past the tolerance, the error every render has, and the legend's threshold
    // draws what is nearer than it as a ghost (`_paintOptions`).
    const signed = signedMap(dev, layer.mesh);
    const opts = this._paintOptions(layer);
    this._drawSurface(layer, signed ? signedErrorPaint(dev.vertex_signed_um, scale, null, opts)
      : errorColors(dev.vertex_um, scale), { keepCamera: true });
    const rimSigned = signed && dev.rim_signed_um?.length === dev.rim_um?.length;
    pane.renderer.setPoints(layer.key, dev.rim_xyz, rimSigned
      ? signedErrorPaint(dev.rim_signed_um, scale, null, opts) : errorColors(dev.rim_um, scale));
    // The points are a new object, visible until told otherwise: the style just applied to the
    // surface did not reach them, so a hidden layer would show its rim points on nothing.
    pane.renderer.setStyle(layer.key, { visible: layer.config.visible });
    layer.painted = { deviation: dev, scale, threshold: this.errorThreshold };
    this._legendShow(layer);
    this._errorLegend(layer, dev, scale);
    this._renderState(pane);
  }

  /** How a layer's map by side is painted: its own tolerance (the server's half gap
   * between annotated sections; 0 from a server that sent none) and the shared threshold. */
  _paintOptions(layer) {
    const tolerance = Number(layer.deviation?.signed?.tolerance_um);
    return {
      tolerance: Number.isFinite(tolerance) && tolerance > 0 ? tolerance : 0,
      threshold: this.errorThreshold,
    };
  }

  /**
   * The legend's Hide within (2.72.0): draw what is nearer the annotations than `um` as a
   * ghost, in every error layer.  The colors are rewritten where they are (no mesh is built
   * again), so the slider can be dragged; a layer drawn otherwise is painted again.
   */
  setErrorThreshold(um) {
    const v = Number(um);
    // To the nanometer: what the slider reads, and what is kept.
    const next = Number.isFinite(v) && v > 0 ? Math.round(v * 1000) / 1000 : 0;
    if (next === this.errorThreshold) return;
    this.errorThreshold = next;
    const scale = this._errorScale();
    for (const layer of this._allLayers()) {
      const dev = layer.deviation;
      if (!layer.config.error || !dev || !layer.mesh || !layer.painted) continue;
      if (!signedMap(dev, layer.mesh)) continue;
      const opts = this._paintOptions(layer);
      const buffers = layer.paintBuffers || (layer.paintBuffers = {});
      buffers.surface = signedErrorPaint(dev.vertex_signed_um, scale, buffers.surface, opts);
      const rimSigned = dev.rim_signed_um?.length === dev.rim_um?.length;
      buffers.rims = rimSigned ? signedErrorPaint(dev.rim_signed_um, scale, buffers.rims, opts) : null;
      const { renderer } = layer.pane;
      const done = renderer.recolorMesh?.(layer.key, buffers.surface)
        && (!buffers.rims || !dev.rim_xyz?.length || renderer.recolorPoints?.(layer.key, buffers.rims));
      if (!done || layer.painted.scale !== scale) {
        this._paintError(layer);
        continue;
      }
      layer.painted = { ...layer.painted, threshold: next };
      this._errorLegend(layer, dev, scale);
    }
    this._remember();
  }

  /** The error map's legend: built once per layer and updated in place, so a
   * repaint (another layer finishing) never replaces a scale box being edited. */
  _errorLegend(layer, dev, scale) {
    const d = dev.deviation;
    const sides = signedMap(dev, layer.mesh);
    const side = sides ? dev.signed : null;
    const unit = this.errorScale ? 'µm (pinned)' : 'µm';
    const mid = sides ? `too small · 0 · too big, ${unit}` : `render ↔ annotations, ${unit}`;
    const sideText = side
      ? `too big ${percentText(side.too_big_share)}`
        + (side.too_big_mean_um != null ? ` (mean ${side.too_big_mean_um.toFixed(3)})` : '')
        + ` · too small ${percentText(side.too_small_share)}`
        + (side.too_small_mean_um != null ? ` (mean ${side.too_small_mean_um.toFixed(3)})` : '')
        + ` · within ±${side.tolerance_um.toFixed(3)} µm`
        + ` ${percentText(Math.max(0, 1 - side.too_big_share - side.too_small_share))}`
        + (side.hidden_share > 0 ? ` · buried ${percentText(side.hidden_share)} (faint, not scored)` : '')
      : '';
    const statsText = d
      ? (sideText ? `${sideText}\n` : '')
        + `surface→annotation ${d.surface_um.toFixed(3)}`
        + ` · annotation→surface ${d.annotation_um.toFixed(3)} · mean ${d.mean_um.toFixed(3)}`
        + ` · p95 ${d.p95_um.toFixed(2)} · max ${d.max_um.toFixed(2)} µm`
      : '';
    const rims = d
      ? (dev.rim_stride > 1
        ? `Every ${dev.rim_stride}th of ${dev.n_rims.toLocaleString()} rim points is drawn; the numbers use all of them. `
        : `${dev.n_rims.toLocaleString()} rim points. `)
        + `Against ${d.n_discs} discs` + (d.n_curves ? ` + ${d.n_curves} outlines.` : '.')
      : '';
    const statsHelp = !d ? '' : sides
      ? 'Red is where the render is too big: the surface lies outside the annotations. '
        + 'Blue is where it is too small: the surface lies inside them, short of their rims. '
        + 'Where they agree it is gray and faint (0.125 opacity), so the red and the blue read '
        + 'through it' + (side ? `; within ±${side.tolerance_um.toFixed(3)} µm, the error every render `
          + 'has between sections, counts as agreeing, and the color starts past it' : '')
        + ', solid from half way to the scale. The annotations are taken as a solid: every disc and traced '
        + 'outline filled, and as thick as half the gap between annotated sections above and below '
        + 'its plane, so a stack of them is one body. A vertex outside that solid is too big by its '
        + 'distance to it; one inside is too small by how far it is from the solid\'s nearest open '
        + 'face (its rim, or its top or bottom where the next section has no annotation over it). '
        + 'Surface buried inside the render itself (a tube inside the soma, one piece inside '
        + 'another) cannot be seen and is drawn as where they agree, faint, and not scored. '
        + 'The points are samples along every annotation\'s rim: red where the render encloses the '
        + 'rim (the surface passes outside it), blue where it does not (the surface stops short), '
        + 'by their distance to the surface. '
        + (side ? `The first line is the area of the surface that can be seen on each side, past `
          + `±${side.tolerance_um.toFixed(3)} µm (half the gap between annotated sections: the error a `
          + 'perfect render still shows between sections), the mean distance on each side, and the '
          + 'share of the whole surface that is buried. ' : '')
        + 'The second line is the distances without their sides: surface→annotation is the area '
        + 'average from the surface, annotation→surface the average from the rims. '
        + rims
      : 'The surface is colored by each vertex\'s distance to the nearest annotation '
        + '(a disc in its section plane, or a traced outline); its area average is surface→annotation. '
        + 'The points are samples along every annotation\'s rim, colored by their distance to the '
        + 'surface; their average is annotation→surface. '
        + rims + ' All distances are absolute.';
    let refs = layer.legendRefs;
    if (!refs || refs.kind !== 'error' || !!refs.stats !== !!d || refs.sides !== sides) {
      refs?.hide?.observer?.disconnect();
      layer.legend.replaceChildren();
      const bar = document.createElement('div');
      bar.className = 'diff-bar';
      // A map by side's bar is drawn below, with its tolerance and threshold.
      bar.style.background = sides ? '' : ERROR_GRADIENT;
      const labels = document.createElement('div');
      labels.className = 'diff-labels';
      const pin = document.createElement('input');
      pin.type = 'number';
      pin.min = 0.01; pin.step = 0.05;
      pin.className = 'error-scale';
      help(pin, (sides
        ? 'The distance drawn full red (too big) and full blue (too small), in every error layer. '
        : 'The distance drawn full red, in every error layer. ')
        + 'Clear it to go back to automatic (the largest 98th percentile among the measured layers).');
      pin.addEventListener('change', () => {
        const v = Number(pin.value);
        this.errorScale = Number.isFinite(v) && v > 0 ? v : null;
        this._repaintErrors();
        this._remember();
      });
      const right = document.createElement('span');
      right.append(pin);
      const left = document.createElement('span');
      left.textContent = '0';
      const middle = document.createElement('span');
      labels.append(left, middle, right);
      layer.legend.append(bar, labels);
      // Hide within (2.72.0): a map by side keeps only what is at least this far off.
      let hide = null;
      if (sides) {
        hide = { row: document.createElement('div') };
        hide.row.className = 'error-threshold';
        const word = document.createElement('span');
        word.textContent = 'Hide within ±';
        hide.slider = document.createElement('input');
        hide.slider.type = 'range';
        hide.slider.min = 0; hide.slider.max = THRESHOLD_STEPS; hide.slider.step = 1;
        hide.slider.setAttribute('aria-label', 'Hide the error map within this distance of the annotations');
        hide.out = document.createElement('output');
        help(hide.row, 'Drag to keep only the worst of the map: surface and rim points nearer the '
          + 'annotations than this, on either side, are drawn as a ghost (0.04 opacity), so what is '
          + 'left is what is at least this far off, still in its place on the cell. Every error layer '
          + 'follows it. At the left it hides nothing. It changes the picture only: the numbers are '
          + 'of the whole surface.');
        hide.slider.addEventListener('input', () => {
          const s = this._errorScale();
          this.setErrorThreshold(Number(hide.slider.value) / THRESHOLD_STEPS * s);
        });
        // Worst spots (2.73.0): the list under the row, opened and closed per pane.
        hide.spots = document.createElement('button');
        hide.spots.type = 'button';
        hide.spots.className = 'spots-toggle';
        help(hide.spots, 'The places where this render is most wrong past the tolerance, largest first, '
          + 'no two within 2 µm. Too big is read from the surface (its area times its distance past '
          + 'the tolerance), too small from the annotations\' rims (the stretch of rim and section each '
          + 'rim point stands for, times its distance past it), so a process the render leaves out is '
          + 'listed too. The number is its rank by that excess in µm³; Hide within leaves out the '
          + 'spots whose worst is nearer than it. Click one to fly there and turn about it.');
        hide.spots.addEventListener('click', (e) => {
          e.stopPropagation?.();
          this.setSpotsOpen(layer.pane, !layer.pane.spots);
        });
        // By section (2.74.0): the strip under the list, shown and hidden per pane.
        hide.bySection = document.createElement('button');
        hide.bySection.type = 'button';
        hide.bySection.className = 'sections-toggle';
        hide.bySection.textContent = 'By section';
        help(hide.bySection, 'A strip of this render\'s error section by section, from the first annotated '
          + 'section to the last: a red bar up where the render is too big there, a blue bar down where it '
          + 'is too small, each as tall as the mean distance past the tolerance. Every pane\'s strip has '
          + 'the same scale, the tallest bar in any of them. A vertex counts on the section of its nearest '
          + 'annotation, a rim point on its own. A gray block is a run of sections with no annotation; the '
          + 'surface that bridges it counts on the sections at its ends, so a hole in the annotations '
          + 'shows as a spike on each side. Point at a section to read it; click to fly to its farthest '
          + 'point.');
        hide.bySection.addEventListener('click', (e) => {
          e.stopPropagation?.();
          this.setBySection(layer.pane, !layer.pane.bySection);
        });
        // The two buttons wrap together, under the slider in a narrow pane.
        const buttons = document.createElement('span');
        buttons.className = 'error-buttons';
        buttons.append(hide.bySection, hide.spots);
        // The slider shrinks before its label or value moves: the three stay on one line.
        const within = document.createElement('span');
        within.className = 'hide-within';
        within.append(word, hide.slider, hide.out);
        hide.row.append(within, buttons);
        hide.list = document.createElement('ol');
        hide.list.className = 'worst-spots';
        hide.list.hidden = true;
        hide.strip = document.createElement('div');
        hide.strip.className = 'section-strip';
        hide.strip.hidden = true;
        hide.canvas = document.createElement('canvas');
        hide.canvas.setAttribute('aria-label', 'The error by section: too big above, too small below');
        const axis = document.createElement('div');
        axis.className = 'section-axis';
        hide.from = document.createElement('span');
        hide.readout = document.createElement('span');
        hide.readout.className = 'readout';
        hide.to = document.createElement('span');
        axis.append(hide.from, hide.readout, hide.to);
        hide.strip.append(hide.canvas, axis);
        const at = (e) => {
          const box = hide.canvas.getBoundingClientRect?.();
          return box && box.width > 0 ? sectionAtFraction(hide.lanes, (e.clientX - box.left) / box.width) : null;
        };
        hide.canvas.addEventListener('pointermove', (e) => this._stripHover(layer, at(e)));
        hide.canvas.addEventListener('pointerleave', () => this._stripHover(layer, null));
        hide.canvas.addEventListener('click', (e) => {
          e.stopPropagation?.();
          const section = at(e);
          if (section !== null) this.flyToSection(layer, section);
        });
        if (typeof ResizeObserver !== 'undefined') {
          hide.observer = new ResizeObserver(() => this._drawStrip(layer));
          hide.observer.observe(hide.canvas);
        }
        layer.legend.append(hide.row, hide.list, hide.strip);
      }
      let stats = null;
      if (d) {
        stats = document.createElement('div');
        stats.className = 'diff-stats';
        layer.legend.append(stats);
      }
      refs = { kind: 'error', bar, pin, left, middle, stats, sides, hide };
      layer.legendRefs = refs;
    }
    if (sides) {
      // The bar draws the paint: the tolerance's band and the threshold's ghost included.
      const opts = this._paintOptions(layer);
      refs.bar.style.background = signedFaintGradient(scale, opts);
      const thr = this.errorThreshold;
      if (typeof document === 'undefined' || document.activeElement !== refs.hide.slider) {
        refs.hide.slider.value = String(Math.round(Math.min(1, thr / scale) * THRESHOLD_STEPS));
      }
      refs.hide.out.textContent = thr > 0 ? `${thr.toFixed(thr < 0.1 ? 3 : 2)} µm` : 'off';
      refs.hide.row.classList.toggle('on', thr > 0);
      this._renderSpots(layer);
      this._renderStrip(layer);
    }
    // The box being typed in keeps what the user typed.
    if (typeof document === 'undefined' || document.activeElement !== refs.pin) {
      refs.pin.value = scale.toFixed(2);
    }
    refs.left.textContent = sides ? `−${scale.toFixed(2)}` : '0';
    refs.middle.textContent = mid;
    if (refs.stats) {
      refs.stats.textContent = statsText;
      help(refs.stats, statsHelp);
      // Which layer a line is about, when the pane has several.
      const many = layer.pane.layers.length > 1;
      refs.stats.style.borderLeft = many ? `3px solid ${layer.config.color}` : '';
      refs.stats.style.paddingLeft = many ? '5px' : '';
    }
  }

  // -- the worst spots (2.73.0) ------------------------------------------------

  /** Open or close the Worst spots list of every error layer in `pane`; kept with the settings. */
  setSpotsOpen(pane, on) {
    if (!this.panes.includes(pane)) return;
    pane.spots = !!on;
    for (const layer of pane.layers) this._renderSpots(layer);
    this._remember();
  }

  /**
   * A layer's Worst spots: the button on its Hide within row and, while its pane has the list
   * open, the list under it (the server's `signed_spots`; errorpaint.js `worstSpots`).  Drawn
   * again only when the map, the threshold, the open spot or the cell changed.
   */
  _renderSpots(layer) {
    const hide = layer.legendRefs?.kind === 'error' ? layer.legendRefs.hide : null;
    if (!hide?.list) return;
    const dev = layer.deviation;
    // A server before 2.73.0 sends none: no button.
    const known = Array.isArray(dev?.signed_spots);
    const open = known && !!layer.pane.spots;
    hide.spots.hidden = !known;
    hide.spots.textContent = `Worst spots ${open ? '▾' : '▸'}`;
    hide.spots.setAttribute('aria-expanded', String(open));
    hide.list.hidden = !open;
    const focus = layer.spotFocus?.deviation === dev ? layer.spotFocus.rank : null;
    const volume = this.record?.source ?? '';
    const drawn = { dev, open, threshold: this.errorThreshold, focus, volume };
    const was = hide.drawn;
    if (was && Object.keys(drawn).every((k) => was[k] === drawn[k])) return;
    hide.drawn = drawn;
    hide.list.replaceChildren();
    if (!open) return;
    const { rows, hidden } = worstSpots(dev.signed_spots, { threshold: this.errorThreshold });
    const tol = Number(dev.signed?.tolerance_um);
    const tolText = Number.isFinite(tol) && tol > 0 ? `±${umText(tol)} µm` : 'the tolerance';
    const note = (text) => {
      const li = document.createElement('li');
      li.className = 'note';
      li.textContent = text;
      hide.list.append(li);
    };
    if (!rows.length) {
      note(hidden ? `Every spot is nearer than Hide within (${umText(this.errorThreshold)} µm).`
        : `Nothing past ${tolText} on either side.`);
      return;
    }
    for (const r of rows) {
      const li = document.createElement('li');
      const go = document.createElement('button');
      go.type = 'button';
      go.className = r.side > 0 ? 'too-big' : 'too-small';
      go.dataset.spot = String(r.rank);
      if (r.rank === focus) go.setAttribute('aria-current', 'true');
      const swatch = document.createElement('span');
      swatch.className = 'swatch';
      const text = document.createElement('span');
      text.textContent = `${r.rank}. ${r.side > 0 ? 'too big' : 'too small'} · ${volumeText(r.excess)} µm³`
        + ` · to ${umText(r.max)} µm` + (r.section !== null ? ` · section ${r.section}` : '');
      go.append(swatch, text);
      const what = r.side > 0
        ? 'the render is too big: its surface lies outside the annotations'
        : 'the render is too small: it stops short of the annotations\' rims';
      help(go, `Fly here and turn about it. Within 2 µm of this point ${what}, by `
        + `${umText(r.mean)} µm on average where it is past ${tolText} and ${umText(r.max)} µm at worst: `
        + `${volumeText(r.excess)} µm³ past ${tolText}, ${percentText(r.share)} of this layer's error past it. `
        + (r.annotationId !== null
          ? `Annotation ${volume} ${r.annotationId}${r.section !== null ? `, section ${r.section},` : ''} `
            + 'accounts for most of it.'
          : ''));
      go.addEventListener('click', (e) => {
        e.stopPropagation?.();
        this.flyToSpot(layer, r);
      });
      li.append(go);
      hide.list.append(li);
    }
    if (hidden) note(`${hidden} more nearer than ${umText(this.errorThreshold)} µm (Hide within)`);
  }

  /**
   * Fly pane's camera to a worst spot (a row of `worstSpots`) and turn about it there: the
   * pivot's ring marks the place, and with Sync cameras every pane goes and turns with it.
   * Resolves true when it got there.
   */
  async flyToSpot(layer, spot) {
    const { pane } = layer;
    if (!this.panes.includes(pane) || !spot || typeof pane.renderer.flyTo !== 'function') return false;
    layer.spotFocus = { deviation: layer.deviation, rank: spot.rank };
    this._renderSpots(layer);
    if (!await this._flyAndTurn(layer, spot.xyz)) return false;
    this.onStatus(`Pane ${pane.index + 1}: worst spot ${spot.rank}, ${spot.side > 0 ? 'too big' : 'too small'} `
      + `by up to ${umText(spot.max)} µm` + (spot.section !== null ? ` at section ${spot.section}` : '')
      + ` — ${this.syncEnabled ? 'every pane turns' : 'it turns'} about the ringed point`);
    return true;
  }

  /** Fly a layer's pane to `xyz` (µm, the mesh's frame) and turn about it there: the pivot's ring
   * marks it, and with Sync cameras every pane goes too.  True when it got there. */
  async _flyAndTurn(layer, xyz) {
    const { pane } = layer;
    const r = pane.renderer;
    // The map's points are drawn under the layer's key, which names no volume (`L3`).
    const point = r.toWorld(xyz, null);
    await r.flyTo(point, { distance: SPOT_VIEW_UM });
    if (!this.panes.includes(pane) || !pane.layers.includes(layer)) return false;
    r.setPivot?.(point);
    return true;
  }

  // -- the error by section (2.74.0) --------------------------------------------

  /** Show or hide the By section strip of every error layer in `pane`; kept with the settings. */
  setBySection(pane, on) {
    if (!this.panes.includes(pane)) return;
    pane.bySection = !!on;
    for (const layer of pane.layers) this._renderStrip(layer);
    this._remember();
  }

  /**
   * A layer's By section strip (the server's `signed_sections`; errorpaint.js `sectionLanes`):
   * the button on its Hide within row and, while its pane shows it, the strip, its ends and
   * its readout.  The lanes are made again only when the map, the scale or the tolerance changed.
   */
  _renderStrip(layer) {
    const hide = layer.legendRefs?.kind === 'error' ? layer.legendRefs.hide : null;
    if (!hide?.strip) return;
    const dev = layer.deviation;
    const prof = dev?.signed_sections;
    const scale = this._stripScale();
    const tol = Number(dev?.signed?.tolerance_um);
    const tolerance = Number.isFinite(tol) && tol > 0 ? tol : 0;
    const was = hide.lanesFor;
    if (!was || was.prof !== prof || was.scale !== scale || was.tolerance !== tolerance) {
      hide.lanes = prof ? sectionLanes(prof, scale) : null;
      hide.lanesFor = { prof, scale, tolerance };
      if (was?.prof !== prof) hide.hover = null;
    }
    // A server before 2.74.0 sends none: no button.
    const known = !!hide.lanes;
    const open = known && !!layer.pane.bySection;
    hide.bySection.hidden = !known;
    hide.bySection.setAttribute('aria-pressed', String(open));
    hide.bySection.classList.toggle('on', open);
    hide.strip.hidden = !open;
    if (!open) return;
    hide.from.textContent = String(hide.lanes.first);
    hide.to.textContent = String(hide.lanes.last);
    this._stripReadout(layer);
    this._drawStrip(layer);
  }

  /** What the strip's readout says: the section pointed at, else the one flown to, else the lanes. */
  _stripReadout(layer) {
    const hide = layer.legendRefs?.hide;
    if (!hide?.readout || !hide.lanes) return;
    const prof = layer.deviation?.signed_sections;
    const focus = layer.sectionFocus?.deviation === layer.deviation ? layer.sectionFocus.section : null;
    const section = hide.hover ?? focus;
    const tol = hide.lanesFor?.tolerance || 0;
    const past = tol > 0 ? `past ±${umText(tol)} µm` : '';
    if (section === null || section === undefined) {
      hide.readout.textContent = `▲ too big · ▼ too small, mean ${past}`.trimEnd()
        + ` · full height ${umText(hide.lanes.scale)} µm`;
      return;
    }
    const k = hide.lanes.row[section - hide.lanes.first] ?? -1;
    if (k < 0) {
      hide.readout.textContent = `section ${section}: no annotation`;
      return;
    }
    const worst = prof.worst[k];
    hide.readout.textContent = `section ${section}: ▲ ${umText(prof.too_big[k])} µm (${percentText(prof.too_big_share[k])})`
      + ` · ▼ ${umText(prof.too_small[k])} µm (${percentText(prof.too_small_share[k])})`
      + (worst ? ` · worst ${worst > 0 ? '+' : '−'}${umText(Math.abs(worst))} µm` : '');
  }

  /** The section pointed at on a layer's strip (null: none): the readout follows, and the mark. */
  _stripHover(layer, section) {
    const hide = layer.legendRefs?.hide;
    if (!hide?.lanes || hide.hover === section) return;
    hide.hover = section;
    this._stripReadout(layer);
    this._drawStrip(layer);
  }

  /** The scale every By section strip shares (errorpaint.js `stripScale`): the largest section
   * mean past the tolerance in any measured error layer, 1 µm when none is past. */
  _stripScale() {
    return stripScale(this._allLayers().filter((l) => l.config.error && l.deviation?.signed_sections)
      .map((l) => l.deviation.signed_sections)) ?? 1;
  }

  /** Every layer's By section strip, at the shared scale: after a map arrives, goes or is turned off. */
  _refreshStrips() {
    for (const layer of this._allLayers()) this._renderStrip(layer);
  }

  /** Paint a layer's strip at its width on screen: red bars up from the middle line and blue bars
   * down from it, a gray block over sections with no annotation, and a mark on the section pointed
   * at or flown to.  Nothing where there is no canvas to paint. */
  _drawStrip(layer) {
    const hide = layer.legendRefs?.hide;
    const canvas = hide?.canvas;
    if (!canvas || hide.strip.hidden || !hide.lanes || typeof canvas.getContext !== 'function') return;
    const dpr = (typeof window !== 'undefined' && window.devicePixelRatio) || 1;
    const w = Math.max(1, Math.round((canvas.clientWidth || 0) * dpr));
    const lane = Math.round(11 * dpr);
    const mid = Math.max(1, Math.round(dpr));
    const h = 2 * lane + mid;
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, w, h);
    const css = (rgba, k) => `rgba(${Math.round(rgba[4 * k] * 255)},${Math.round(rgba[4 * k + 1] * 255)},`
      + `${Math.round(rgba[4 * k + 2] * 255)},${rgba[4 * k + 3].toFixed(3)})`;
    const { lanes } = hide;
    for (const seg of stripSegments(lanes, w)) {
      const width = seg.x1 - seg.x0;
      if (seg.big < 0 && seg.small < 0) {
        // No annotation on these sections.
        ctx.fillStyle = 'rgba(255,255,255,0.09)';
        ctx.fillRect(seg.x0, 0, width, h);
        continue;
      }
      ctx.fillStyle = 'rgba(255,255,255,0.3)';
      ctx.fillRect(seg.x0, lane, width, mid);
      const up = seg.big >= 0 ? Math.round(lanes.bigH[seg.big] * lane) : 0;
      if (up > 0) {
        ctx.fillStyle = css(lanes.big, seg.big);
        ctx.fillRect(seg.x0, lane - up, width, up);
      }
      const down = seg.small >= 0 ? Math.round(lanes.smallH[seg.small] * lane) : 0;
      if (down > 0) {
        ctx.fillStyle = css(lanes.small, seg.small);
        ctx.fillRect(seg.x0, lane + mid, width, down);
      }
    }
    const focus = layer.sectionFocus?.deviation === layer.deviation ? layer.sectionFocus.section : null;
    for (const [section, color] of [[focus, '#ffffff'], [hide.hover, 'rgba(255,255,255,0.7)']]) {
      if (section === null || section === undefined) continue;
      const x = Math.floor(((section - lanes.first + 0.5) * w) / lanes.count);
      ctx.fillStyle = color;
      ctx.fillRect(Math.max(0, x - Math.round(dpr / 2)), 0, Math.max(1, Math.round(dpr)), h);
    }
  }

  /**
   * Fly to a section's farthest point (the server's `worst_xyz`) and turn about it, as a worst
   * spot does; the strip marks the section.  Resolves true when it got there.
   */
  async flyToSection(layer, section) {
    const { pane } = layer;
    const prof = layer.deviation?.signed_sections;
    const k = Array.isArray(prof?.section) ? prof.section.indexOf(section) : -1;
    if (!this.panes.includes(pane) || k < 0 || typeof pane.renderer.flyTo !== 'function') return false;
    const xyz = prof.worst_xyz.slice(3 * k, 3 * k + 3);
    if (xyz.length < 3 || !xyz.every(Number.isFinite)) return false;
    layer.sectionFocus = { deviation: layer.deviation, section };
    this._stripReadout(layer);
    this._drawStrip(layer);
    if (!await this._flyAndTurn(layer, xyz)) return false;
    const tol = Number(layer.deviation?.signed?.tolerance_um);
    const past = Number.isFinite(tol) && tol > 0 ? ` past ±${umText(tol)} µm` : '';
    const worst = prof.worst[k];
    this.onStatus(`Pane ${pane.index + 1}: section ${section}, too big ${umText(prof.too_big[k])} µm and too small `
      + `${umText(prof.too_small[k])} µm on average${past}`
      + (worst ? `, its farthest point (${worst > 0 ? '+' : '−'}${umText(Math.abs(worst))} µm) ringed` : ', its middle ringed')
      + ` — ${this.syncEnabled ? 'every pane turns' : 'it turns'} about it`);
    return true;
  }

  // -- annotations (the overlay) -----------------------------------------------

  /** The cell's annotations and closed-curve outlines in one copy of it (`copy`, a tag; null:
   * the tab's), fetched once per load and copy and shared by every pane that asks while the
   * fetch is in the air. */
  _loadAnnotations(record, copy = null) {
    const key = this._annotationsToken(record, copy);
    let promise = this._annotations.get(key);
    if (!promise) {
      // Another load of the cell, or another cell: what was fetched for it is not asked for again.
      for (const old of this._annotations.keys()) if (!this._sameLoad(old, record)) this._annotations.delete(old);
      const asked = { copy: copy ?? undefined };
      // Closed curves are drawn as their traced outlines; [] for a disc-only cell.
      promise = Promise.all([
        api.nodes(record.source, record.id, true, asked),
        api.closedCurves(record.source, record.id, asked).catch(() => []),
      ]).then(([nodes, outlines]) => ({ nodes, outlines }));
      this._annotations.set(key, promise);
      // A failed fetch is not remembered: the next tick asks again.
      promise.catch(() => { if (this._annotations.get(key) === promise) this._annotations.delete(key); });
    }
    return promise;
  }

  /** Which load of which cell, and which copy of it, the annotations on screen are of (or would be). */
  _annotationsToken(record, copy = null) {
    return record ? `${record.key}#${record.loadGen}${copy ? `@${copy}` : ''}` : null;
  }

  /** Is a token (`_annotationsToken`) of this load of this cell, in whichever copy? */
  _sameLoad(token, record) {
    if (!record || typeof token !== 'string') return false;
    const load = `${record.key}#${record.loadGen}`;
    return token === load || token.startsWith(`${load}@`);
  }

  // -- registration: which copy of the cell a layer is built from ----------------

  /**
   * The copy a registration names, loaded on the server when it is not held there:
   * `{ tag, summary }` (the server's copy_tag and that load's summary), or the tab's
   * own (`tag` null) for the cell as loaded.  One load per cell load and registration,
   * shared by every layer and pane that asks; the server keeps it beside the tab's copy.
   */
  _copyFor(record, registration) {
    const reg = normalizeRegistration(registration);
    if (!reg) return Promise.resolve({ tag: null, summary: record.summary });
    const key = `${record.key}#${record.loadGen}|${registrationTag(reg)}`;
    let promise = this._copies.get(key);
    if (!promise) {
      promise = api.loadCopy(copyLoadBody(record, reg))
        .then((detail) => ({ tag: detail.summary.copy_tag, summary: detail.summary }));
      this._copies.set(key, promise);
      // A failed load is not remembered: the next build asks again.
      promise.catch(() => { if (this._copies.get(key) === promise) this._copies.delete(key); });
    }
    return promise;
  }

  /**
   * What a copy asked for and did not get, in words ('' when it got all of it): the
   * corrections service down, or a volume whose transforms are not read here.  The
   * server then drew the cell without it, so the layer is the same as one without.
   */
  _regMissed(registration, summary) {
    const reg = normalizeRegistration(registration);
    if (!reg || !summary) return '';
    const missed = [];
    const sc = summary.section_correction;
    if (reg.corrections !== 'off' && sc && !sc.applied) {
      missed.push(`${correctionName(reg.corrections)} was not applied${sc.note ? ` (${sc.note})` : ''}`);
    }
    const lr = summary.live_registration;
    if (reg.live && this._hasTransforms(this.record) && lr && !lr.applied) {
      missed.push(`the current transforms were not applied${lr.note ? ` (${lr.note})` : ''}`);
    }
    return missed.length ? `${missed.join('; ')}, so this layer is drawn without ${missed.length > 1 ? 'them' : 'it'}.` : '';
  }

  /** The registration a layer's annotations are of: its own, as built (or as set, before it is built). */
  _layerRegistration(layer) {
    if (!layer || layer.config.tech === 'diff') return null;
    return layer.mesh ? layer.builtRegistration : normalizeRegistration(layer.config.registration);
  }

  /** The registration a pane's shift arrows and damaged-section rings are of: its first layer's. */
  _paneRegistration(pane) {
    return this._layerRegistration(pane.layers[0]);
  }

  /** What a pane's layers and overlays look like, without refetching anything. */
  async _applyDisplay(pane) {
    for (const layer of pane.layers) this._styleLayer(layer, layer.colored);
    // Never throws, and is not waited for, so it cannot hold up the annotations.
    this._applyShifts(pane);
    this._applyDamaged(pane);
    await Promise.all(pane.layers.map((layer) => this._applyAnnotations(layer)));
  }

  /**
   * Display → Mark damaged sections, from the main page: a ring in every pane where the
   * compared cell crosses a damaged section, in the copy each pane draws (its first
   * layer's registration).  Off, nothing is asked for and the rings go.
   */
  setDamaged(on) {
    this._damagedOn = !!on;
    for (const pane of this.panes) this._applyDamaged(pane);
  }

  /** One pane's damaged-section rings: asked once per cell load and copy.  Never throws. */
  async _applyDamaged(pane) {
    const { record } = this;
    if (!this._damagedOn || !record || this._isDiff(pane)) {
      pane.renderer.removeDamaged(DAMAGED_KEY);
      pane.damagedDrawn = null;
      return;
    }
    const registration = this._paneRegistration(pane);
    const tag = registrationTag(registration) ?? '';
    const wanted = () => this._damagedOn && this.panes.includes(pane) && !this._isDiff(pane)
      && this.record === record && (registrationTag(this._paneRegistration(pane)) ?? '') === tag;
    let answer;
    let token;
    try {
      const { tag: copy } = await this._copyFor(record, registration);
      token = this._annotationsToken(record, copy);
      let promise = this._damaged.get(token);
      if (!promise) {
        for (const old of this._damaged.keys()) if (!this._sameLoad(old, record)) this._damaged.delete(old);
        promise = api.damagedSections(record.source, record.id, { copy: copy ?? undefined });
        this._damaged.set(token, promise);
        promise.catch(() => { if (this._damaged.get(token) === promise) this._damaged.delete(token); });
      }
      answer = await promise;
    } catch (error) {
      if (!wanted()) return;
      this.onStatus(`Pane ${pane.index + 1}: the damaged sections could not be asked for: `
        + `${error?.detail || error?.message || error}`, 'error');
      return;
    }
    if (!wanted() || pane.damagedDrawn === token) return;
    pane.renderer.setDamaged(DAMAGED_KEY, answer.marks || []);
    pane.renderer.setZHide(DAMAGED_KEY, pane.zRange ?? {});
    pane.damagedDrawn = token;
  }

  /**
   * A layer's annotations overlay: the annotations of the copy of the cell it is built from (as
   * built, or as set before it is built), drawn once per cell load and copy, taken away when its
   * box is cleared.  Nothing is drawn before the first Compare: there is no cell yet.
   */
  async _applyAnnotations(layer) {
    // A layer taken off (or its pane) draws nothing, and its renderer may be gone.
    if (!this._owns(layer)) return;
    const { pane } = layer;
    const key = annotationKey(layer.id);
    const record = this.record;
    if (!layer.config.annotations || !record || layer.config.tech === 'diff') {
      if (layer.annotationsDrawn) pane.renderer.removeDiscs(key);
      layer.annotationsDrawn = null;
      layer.annotationsCopy = null;
      return;
    }
    // Still wanted when the fetch comes back?  The layer may have been taken off (or its pane),
    // turned into a Difference, un-ticked, put on another registration or moved to another cell.
    const registration = this._layerRegistration(layer);
    const wanted = () => this._owns(layer) && layer.config.tech !== 'diff'
      && layer.config.annotations && this.record === record
      && registrationTag(this._layerRegistration(layer)) === registrationTag(registration);
    let annotations;
    let copy = null;
    try {
      ({ tag: copy } = await this._copyFor(record, registration));
      annotations = await this._loadAnnotations(record, copy);
    } catch (error) {
      if (!wanted()) return;
      // Said on the pane, and the box cleared so it matches the picture.  While a layer has a
      // job on the card, the banner would be wiped by the job's next phase, so then the status
      // line says it.
      layer.config.annotations = false;
      if (layer.annotationsDrawn) pane.renderer.removeDiscs(key);
      layer.annotationsDrawn = null;
      layer.annotationsCopy = null;
      this._syncEditor(pane);
      const title = `${this._where(layer)}: the annotations could not be loaded`;
      if (pane.layers.some((l) => l.task)) {
        this.onStatus(`${title}: ${error?.detail || error?.message || error}`, 'error');
      } else {
        pane.bannerLayer = null;
        pane.card.fail({
          title,
          error,
          onRetry: () => this.setLayerAnnotations(layer, true),
          onDismiss: () => this._refresh(),
        });
      }
      return;
    }
    if (!wanted()) return;
    const token = this._annotationsToken(record, copy);
    if (layer.annotationsDrawn !== token) {
      // Thin black lines (2.63.0): a ring at each disc's radius and each traced
      // outline, one pixel at any zoom, drawn through the surface.
      pane.renderer.setDiscs(key, annotations.nodes, {
        color: DISC_COLOR, opacity: DISC_OPACITY, lines: true, outlines: annotations.outlines,
      });
      layer.annotationsDrawn = token;
      layer.annotationsCopy = copy;
    }
    this._styleAnnotations(layer);
  }

  // -- Difference ---------------------------------------------------------------

  /** A Difference layer's sources (two panes), scale and number boxes, in the editor. */
  _diffControls(layer, row) {
    const { config, pane } = layer;
    const others = this.panes.filter((p) => p !== pane && !this._isDiff(p));
    const selects = {};
    const pick = (key) => {
      const select = document.createElement('select');
      help(select, key === 'a'
        ? 'Pane whose mesh is measured and colored'
        : 'Pane measured against');
      for (const p of others) {
        select.append(new Option(`pane ${p.index + 1}`, p.index));
      }
      if (others.some((p) => p.index === config[key])) select.value = config[key];
      else if (others.length) config[key] = Number(select.value);
      select.addEventListener('change', () => {
        config[key] = Number(select.value);
        spread();
        this._touch(layer);
      });
      selects[key] = select;
      return select;
    };
    // A pane measured against itself is 0 everywhere: each side leaves the
    // other's choice out of its list while there is another to pick.
    const spread = () => {
      if (others.length < 2) return;
      for (const [key, other] of [['a', 'b'], ['b', 'a']]) {
        for (const option of selects[key].options) {
          option.disabled = Number(option.value) === config[other];
        }
      }
    };
    const a = pick('a');
    const b = pick('b');
    if (others.length > 1 && config.a === config.b) {
      config.b = others.find((p) => p.index !== config.a).index;
      selects.b.value = config.b;
    }
    spread();
    const sources = el('span', 'compare-param');
    sources.append(a, document.createTextNode(' − '), b);
    row('', sources);

    const scaleLabel = el('label', 'compare-param');
    help(scaleLabel, 'Color scale: full red/blue at ± this many µm. Blank = automatic (98th percentile).');
    const scale = document.createElement('input');
    scale.type = 'number';
    scale.min = 0.01; scale.step = 0.05;
    scale.placeholder = 'auto';
    if (config.scale != null) scale.value = config.scale;
    scale.addEventListener('change', () => {
      // Zero or less would divide by zero in the colors; blank is automatic.
      const v = Number(scale.value);
      config.scale = scale.value !== '' && Number.isFinite(v) && v > 0 ? v : null;
      scale.value = config.scale ?? '';
      if (layer.diff) this._paintDiff(layer, { keepCamera: true });
      this._remember();
    });
    scaleLabel.append(document.createTextNode('±µm '), scale);
    row('', scaleLabel);
  }

  _paintDiff(layer, { keepCamera = false } = {}) {
    const { pane, config } = layer;
    const diff = layer.diff;
    if (!diff || !layer.mesh) return;
    const scale = config.scale ?? diff.scale_um;
    const colors = divergingColors(diff.distance_um, scale);
    // A Difference pane shows no rings or error points of its own; any left
    // from when it was a technique pane would be drawn over the map.
    pane.renderer.removeDiscs(annotationKey(layer.id));
    pane.renderer.removePoints(layer.key);
    this._drawSurface(layer, colors, { keepCamera });

    const spacing = diff.sample_spacing_um;
    this._legendShow(layer);
    layer.legend.replaceChildren();
    layer.legendRefs = null;
    const bar = document.createElement('div');
    bar.className = 'diff-bar';
    const labels = document.createElement('div');
    labels.className = 'diff-labels';
    for (const text of [`−${scale.toFixed(2)}`, 'inside ← µm → outside', `+${scale.toFixed(2)}`]) {
      const span = document.createElement('span');
      span.textContent = text;
      labels.append(span);
    }
    const stats = document.createElement('div');
    stats.className = 'diff-stats';
    stats.textContent = `mean |d| ${diff.mean_abs_um.toFixed(3)} · RMS ${diff.rms_um.toFixed(3)}`
      + ` · p95 ${diff.p95_abs_um.toFixed(3)} · max ${diff.max_abs_um.toFixed(2)} µm`
      + ` (resolution ~${spacing.toFixed(3)} µm)`;
    layer.legend.append(bar, labels, stats);

    // Each source rendering held to the cell's own annotations — the discs
    // (and any traced outlines) are the closest thing to ground truth.
    if (diff.deviation_a || diff.deviation_b) {
      const s = layer.diffSources;
      const fmt = (d) => (d ? d.mean_um.toFixed(2) : 'n/a');
      const dev = document.createElement('div');
      dev.className = 'diff-stats';
      dev.textContent = `vs annotations: pane ${s.a} ${fmt(diff.deviation_a)}`
        + ` · pane ${s.b} ${fmt(diff.deviation_b)} µm mean |d|`;
      const detail = (name, d) => (d
        ? `Pane ${name}: mean ${d.mean_um.toFixed(3)} µm `
          + `(surface→annotation ${d.surface_um.toFixed(3)}, `
          + `annotation→surface ${d.annotation_um.toFixed(3)}), `
          + `p95 ${d.p95_um.toFixed(2)}, max ${d.max_um.toFixed(2)} µm; `
          + `unsupported volume ≈ ${Math.round(d.excess_volume_um3).toLocaleString()} µm³ `
          + `against ${d.n_discs} discs`
          + (d.n_curves ? ` + ${d.n_curves} outlines` : '') + '.'
        : '');
      help(dev, [
        detail(s.a, diff.deviation_a),
        detail(s.b, diff.deviation_b),
        'Annotations are treated as ground truth. All distances are absolute'
        + ' — an annotation poking outside the surface counts the same as'
        + ' surface ballooning past an annotation; errors never cancel.',
      ].filter(Boolean).join('\n'));
      layer.legend.append(dev);
    }
    this._renderState(pane);
  }

  // -- Position shift --------------------------------------------------------

  /** The panes whose box is ticked. */
  _shiftPanes() { return this.panes.filter((p) => p.shift); }

  /**
   * The compared cell is another cell, or another load of it: the shared settings
   * start from its own display (unless the user has changed them here), a new cell
   * starts a new slice, and every ticked pane draws the new copy's annotations.
   */
  _shiftRecordChanged(record) {
    const sh = this._shift;
    if (!sh.touched) sh.display = normalizeShiftDisplay({ ...record.display, showShift: true });
    if (sh.recordKey !== record.key) sh.slices = new SliceState();
    sh.recordKey = record.key;
    sh.copies.clear();
    for (const pane of this._shiftPanes()) this._applyShifts(pane);
    this._shiftStrip();
  }

  /** The layer for the compared cell in one copy of it (a registration; null: the tab's) under the
   * shared settings: built once per (cell, load, copy, settings). */
  _shiftLayerFor(record, registration = null) {
    const sh = this._shift;
    const tag = registrationTag(registration) ?? '';
    const sig = `${record.key}#${record.loadGen}@${tag}|${JSON.stringify(sh.display)}`;
    let entry = sh.copies.get(tag);
    if (entry?.sig !== sig) {
      entry = { sig, promise: null, layer: null, nodes: null };
      sh.copies.set(tag, entry);
      const mine = entry;
      entry.promise = this._copyFor(record, registration).then(({ tag: copy, summary }) => this._loadAnnotations(
        record, copy).then(({ nodes, outlines }) => {
        const layer = buildLayer({
          nodes, outlines, summary, display: sh.display,
          inverted: false, cellColor: record.color, hasTransforms: this._hasTransforms(record),
        });
        if (sh.copies.get(tag) === mine) { mine.layer = layer; mine.nodes = nodes; }
        return layer;
      }));
      // A failed fetch is not remembered: the next ask goes again.
      entry.promise.catch(() => { if (sh.copies.get(tag) === mine) sh.copies.delete(tag); });
    }
    return entry.promise;
  }

  /** The layer the strip's range, thresholds and slice keys go by: the first ticked pane's
   * (every copy has the same sections), with its annotations; nulls before one is drawn. */
  _shiftMain() {
    const pane = this._shiftPanes().find((p) => p.shiftLayer);
    if (!pane) return { layer: null, nodes: null };
    const entry = [...this._shift.copies.values()].find((e) => e.layer === pane.shiftLayer);
    return { layer: pane.shiftLayer, nodes: entry?.nodes ?? null };
  }

  /** Whether the compared cell's volume has its current section transforms read here. */
  _hasTransforms(record) {
    return !record || this.volumeInfo(record.source)?.has_transforms !== false;
  }

  /** The pane's legend for the layer it draws (or none). */
  _shiftLegend(pane, layer) {
    if (!layer) { pane.shiftLegend?.update([]); return; }
    pane.shiftLegend ??= new ShiftLegend(pane.viewport);
    pane.shiftLegend.update(legendBlocks([{ id: this.record?.id, layer, cellColor: this.record?.color }]));
  }

  /** The slice's center in the compared cell's volume (null until it has one). */
  _shiftCenter() {
    const { record } = this;
    return record && this._shift.slices.has(record.source)
      ? this._shift.slices.get(record.source) : null;
  }

  /**
   * Draw (or take away) the shared layer in one pane.  Never throws and is not
   * waited for by the pane's own work; the annotations come from the fetch the
   * annotations overlay shares.
   */
  async _applyShifts(pane) {
    if (!this.panes.includes(pane)) return;
    const { record } = this;
    if (!pane.shift || !record) {
      if (pane.shiftLayer !== null) pane.renderer.removeShifts(SHIFT_KEY);
      pane.shiftLayer = null;
      this._shiftLegend(pane, null);
      this._shiftStrip();
      return;
    }
    const registration = this._paneRegistration(pane);
    const tag = registrationTag(registration) ?? '';
    let layer;
    try {
      layer = await this._shiftLayerFor(record, registration);
    } catch (error) {
      if (!this.panes.includes(pane) || !pane.shift || this.record !== record) return;
      // Said on the status line, and the box un-ticked so it matches the picture.
      pane.shift = false;
      this._syncHead(pane);
      this.onStatus(`Pane ${pane.index + 1}: the annotations could not be loaded: `
        + `${error?.detail || error?.message || error}`, 'error');
      this._shiftStrip();
      return;
    }
    // Other settings, another cell or another pane count came meanwhile: that call draws.
    if (!this.panes.includes(pane) || !pane.shift || this.record !== record
        || this._shift.copies.get(tag)?.layer !== layer
        || (registrationTag(this._paneRegistration(pane)) ?? '') !== tag) return;
    const center = sliceCenters([{ source: record.source, layer }], this._shift.slices)
      .get(record.source);
    // A layer object is one cell, load and set of settings: the pane that already
    // draws it only follows the slice (its buffers are not built again).
    if (pane.shiftLayer === layer) syncSlice(pane.renderer, SHIFT_KEY, layer, center);
    else drawLayer(pane.renderer, SHIFT_KEY, layer, center);
    pane.shiftLayer = layer;
    this._shiftLegend(pane, layer);
    this._shiftStrip();
  }

  /** A pane's shift box was ticked or cleared. */
  _shiftToggled(pane) {
    this._applyShifts(pane);
    this._shiftStrip();
    this._remember();
  }

  /** Move every ticked pane's window and plane to the shared slice. */
  _shiftSync() {
    const { record } = this;
    if (record) {
      const center = this._shiftCenter();
      for (const pane of this._shiftPanes()) {
        const layer = pane.shiftLayer;
        if (layer && !layer.empty) syncSlice(pane.renderer, SHIFT_KEY, layer, center);
      }
    }
    this._shiftStrip();
  }

  /** The strip is shown while some pane draws the layer; its controls follow the shared settings. */
  _shiftStrip() {
    const host = this.shiftHost;
    if (!host) return;
    const on = this._shiftPanes().length > 0;
    host.hidden = !on;
    if (!on) return;
    if (!this._shift.strip) this._shift.strip = buildShiftStrip(host, this._shiftModel());
    else this._shift.strip.update();
  }

  /** What the strip acts through. */
  _shiftModel() {
    const sh = this._shift;
    const range = () => {
      const { layer } = this._shiftMain();
      return layer && !layer.empty
        ? { min: layer.sectionRange.min, max: layer.sectionRange.max, fallback: layer.defaultCenter() }
        : null;
    };
    return {
      display: () => sh.display,
      // A pair the thresholds in force would hide gets thresholds that show it.
      thresholdsFor: (pair) => {
        const { nodes } = this._shiftMain();
        return nodes ? thresholdsForPair(sh.thresholds, 'strip', nodes, pair, sh.display) : {};
      },
      layer: () => this._shiftMain().layer,
      center: () => this._shiftCenter(),
      pairs: () => pairsFor(this._hasTransforms(this.record)),
      set: (changes) => {
        sh.display = normalizeShiftDisplay({ ...sh.display, ...changes, showShift: true });
        sh.touched = true;
        for (const pane of this._shiftPanes()) this._applyShifts(pane);
        this._shiftStrip();
        this._remember();
      },
      setCenter: (section) => {
        const r = range();
        if (!r || !this.record) return;
        sh.slices.set(this.record.source, section, r);
        this._shiftSync();
      },
      step: (delta) => {
        const r = range();
        if (!r || !this.record) return;
        sh.slices.step(this.record.source, delta, r, r.fallback);
        this._shiftSync();
      },
    };
  }

  /** A slice key on any pane steps the shared slice, so every ticked pane follows. */
  _sliceKey(event, pane) {
    const { record } = this;
    const layer = pane.shiftLayer ?? this._shiftMain().layer;
    if (!record || !layer || layer.empty || !this._shiftPanes().length) return false;
    const moved = applySliceKey(event, [{ source: record.source, layer }], this._shift.slices,
      { selected: false, flipZ: pane.renderer.flipZ });
    if (!moved) return false;
    this._shiftSync();
    return true;
  }

  // -- failures ------------------------------------------------------------

  /** Show a failure on the layer's pane, as a banner that stays until dismissed.
   * The layer keeps its failed chip until it is dismissed, retried or rebuilt,
   * even after another layer's progress card has taken the banner's place. */
  _failLayer(layer, kind, error, { what = 'failed', note = '', retry = null } = {}) {
    const { pane } = layer;
    // What the banner says is kept, to put it back (see _reshowFailure); its "Pane 2 layer 3" is made again
    // each time, since the layer may have moved.
    layer.error = { kind, error, shown: { what, note, retry } };
    pane.bannerLayer = layer;
    pane.card.fail({
      title: `${this._where(layer)}: ${what}`,
      error,
      note,
      onRetry: retry || (() => this._retry(layer)),
      onDismiss: () => {
        layer.error = null;
        if (pane.bannerLayer === layer) pane.bannerLayer = null;
        // The refresh gives the banner to the pane's next failed layer, if it has one.
        this._refresh();
        // The status line named this failure: say how things stand now.
        if (!this.running) this._announce();
      },
    });
    this._refresh();
  }

  /**
   * A pane has nothing left to do and a layer of it is still failed with no banner on show: the progress
   * card of a layer that worked after it took the banner's place (showing a card clears the banner), or
   * the layer whose banner it was is gone or was dismissed.  The status line and the pane's chip both send
   * people to "the red banner", so the first failed layer's is put back, with its Retry and Dismiss; the
   * other failed layers say why in their chips, and each has its turn as the banner is dismissed.
   */
  _reshowFailure(pane) {
    if (pane.card.running || pane.card.failed) return;        // a card or a banner is up
    if (pane.layers.some((l) => l.task)) return;              // work is coming or going: the card has the place
    const layer = pane.layers.find((l) => l.error);
    if (layer) this._failLayer(layer, layer.error.kind, layer.error.error, layer.error.shown);
  }

  _retry(layer) {
    const record = this.record;
    if (!record) return;
    this._runKind = this._runKind || 'pane';
    const kind = layer.error?.kind;
    this._clearFailure(layer);
    if (layer.config.tech === 'diff') {
      this._scheduleDiff(layer, record);
    } else {
      if (kind === 'measure') {
        layer.config.error = true;
        this._syncEditor(layer.pane);
      }
      this._scheduleLayer(layer, record, { reason: 'retry' });
    }
  }

  /** A build failed: the layer shows the error and no surface, never the
   * previous build's mesh dressed as this one. */
  _buildFailed(layer, error, { what = null } = {}) {
    layer.pane.renderer.removeAll(layer.key);
    layer.mesh = null;
    layer.builtRequest = null;
    layer.builtOptions = null;
    layer.builtKey = null;
    layer.builtGen = null;
    layer.builtRegistration = null;
    layer.builtCopy = null;
    layer.builtSummary = null;
    layer.missed = '';
    layer.deviation = null;
    layer.diff = null;
    layer.colored = false;
    layer.painted = null;
    this._legendHide(layer);
    // The layer's rings are drawn once per cell load and copy.  With its surface gone, rings of an earlier
    // load (or of another cell) are yesterday's picture as much as the surface would be, and go; the rings
    // of this load are still true, and stay (its annotations box still switches them).
    const { pane } = layer;
    if (layer.annotationsDrawn !== null && !this._sameLoad(layer.annotationsDrawn, this.record)) {
      pane.renderer.removeDiscs(annotationKey(layer.id));
      layer.annotationsDrawn = null;
      layer.annotationsCopy = null;
    }
    this._failLayer(layer, 'build', error, { what: what ?? `${techniqueName(layer.config.options)} failed to build` });
  }

  // -- technique layers -------------------------------------------------------

  /** Build (if the surface is not current) and measure (if error is ticked)
   * one technique layer.  `reason`: 'compare', 'tick' / 'stale-tick' (the
   * error box was ticked), or 'retry'. */
  _scheduleLayer(layer, record, { reason = 'compare' } = {}) {
    const task = this._newTask(layer, 'pane', record);
    task.onlyForMeasure = reason === 'tick' || reason === 'stale-tick';
    return this._enqueue(task, async () => {
      if (!this._meshCurrent(layer)) {
        if (!(await this._buildStep(task, record, reason === 'stale-tick'))) return;
      }
      if (layer.config.error && layer.mesh && !layer.deviation) await this._measureStep(task, record);
    });
  }

  /** The mesh for these options, of the copy `copy` (a tag; null: the tab's): filed, or the
   * download under way, or a new job (see MeshCache). */
  _fetchMesh(record, options, task, { fresh = false, copy = null } = {}) {
    const key = meshKey(record, pickOptions(options), copy);
    const asked = copy ? { ...options, copy } : options;
    return this.meshes.fetch(key, ({ signal, onStatus }) => api.mesh(record.source, record.id, asked, {
      signal, alive: this._alive(record), onStatus,
    }), {
      signal: task.phaseController?.signal ?? task.controller.signal,
      onStatus: (job) => this._onJob(task.pane, job),
      fresh,
    });
  }

  async _buildStep(task, record, rebuild) {
    const { layer } = task;
    const { pane } = layer;
    let options = this._layerOptions(layer);
    // A Voxel size too fine for this cell is built at the finest that fits it, as
    // the 3D render does, and the status line says so.
    const fit = this.fitPixel && CURVE_METHODS.has(options.method)
      ? await this.fitPixel(record, options) : null;
    let fitted = '';
    if (fit) {
      if (!this._owns(layer) || task.controller.signal.aborted) return false;
      fitted = ` at ${fit.pixel} µm, not ${options.pixel_size_um}: the finest Outline detail that fits `
        + `c${record.id}${fit.why ? ` (${fit.why})` : ''}`;
      layer.config.options = paneOptions({ ...layer.config.options, pixel_size_um: fit.pixel });
      this._deriveTech(layer);
      options = this._layerOptions(layer);
      if (this._optionsLayer() === layer) this._syncOptions();
    }
    const label = techniqueName(options);
    // Another registration: its copy of the cell is loaded on the server first (once per load of
    // the cell and registration; the server keeps it beside the tab's own).
    const registration = normalizeRegistration(layer.config.registration);
    let copy = { tag: null, summary: record.summary };
    if (registration) {
      const under = this._regLabel(registration);
      this.onStatus(`${this._where(layer)}: loading c${record.id} under ${under}…`);
      this._phase(task, 'building', `Loading c${record.id} under ${under}`);
      try {
        copy = await this._copyFor(record, registration);
      } catch (error) {
        if (!this._owns(layer) || task.controller.signal.aborted) return false;
        this._buildFailed(layer, error, { what: `c${record.id} could not be loaded under ${under}` });
        return false;
      }
      if (!this._owns(layer) || task.controller.signal.aborted) return false;
    }
    this.onStatus(`${this._where(layer)}: building ${label}${fitted}…`);
    this._phase(task, 'building',
      rebuild ? `Settings changed, rebuilding this ${pane.layers.length > 1 ? 'layer' : 'pane'}`
        : `Building ${label}`);
    this._legendHide(layer);
    let mesh;
    try {
      mesh = await this._fetchMesh(record, options, task, { copy: copy.tag });
    } catch (error) {
      if (error?.aborted) {
        // Stopped: the layer keeps what it had (it is marked stopped, and
        // stale if its settings moved on).
        if (layer.mesh && layer.config.error && layer.deviation) this._repaintErrors();
        return false;
      }
      if (!this._owns(layer)) return false;
      this._buildFailed(layer, error);
      return false;
    }
    if (!this._owns(layer)) return false;
    if (!mesh?.n_faces) {
      // Cylinder and Tube draw discs: a cell traced only with closed curves has none, and
      // Closed curve or Hybrid is the way out.  Those two have no such way out to name.
      const outlines = CURVE_METHODS.has(options.method);
      this._buildFailed(layer, new Error(`The build produced an empty mesh: ${label} has nothing `
        + (outlines
          ? 'to draw for this cell. It has no annotations this technique can turn into a surface '
            + '(no outlines and no discs it can use): compare another cell, or pick another '
            + 'technique for this pane.'
          : 'to draw for this cell. A cell traced only with closed curves has no discs, so '
            + 'Cylinder and Tube cannot draw it: pick Closed curve or Hybrid for this pane.')));
      return false;
    }
    this._setMesh(layer, mesh, options, record, { registration, copy: copy.tag, summary: copy.summary });
    layer.missed = registration ? this._regMissed(registration, copy.summary) : '';
    if (layer.missed) this.onStatus(`${this._where(layer)}: ${layer.missed}`, 'error');
    this._renderChip(layer);
    pane.renderer.removePoints(layer.key);
    this._drawSurface(layer);
    layer.painted = null;
    await this._applyDisplay(pane);
    this._frame(pane);
    // Stop may have landed while the annotations were fetched (an await
    // nothing else stops): the measurement that follows must not start.
    return !task.controller.signal.aborted;
  }

  /** The error map of the surface the layer HOLDS: requested from its
   * snapshot (`builtOptions`), attached only when the result names its mesh. */
  async _measureStep(task, record) {
    const { layer } = task;
    const { pane } = layer;
    if (task.controller.signal.aborted) return false;
    const phase = new AbortController();
    const link = () => phase.abort();
    task.controller.signal.addEventListener('abort', link, { once: true });
    task.phaseController = phase;
    this.onStatus(`${this._where(layer)}: measuring against the annotations…`);
    this._phase(task, 'measuring', 'Measuring against the annotations', 'measuring');
    const call = () => api.deviationJob(record.source, record.id, layer.builtOptions, {
      signal: phase.signal, alive: this._alive(record), onStatus: (job) => this._onJob(pane, job),
      copy: layer.builtCopy ?? undefined,
    });
    try {
      let result = await call();
      if (!sameSurface(layer.mesh, result)) {
        // The server measured another copy of this surface than the one the
        // layer holds. Fetch the surface again, once, and measure that.
        pane.card.setTitle(this._taskTitle(task, 'The server’s surface changed, fetching it again'));
        const built = this._builtCopyOf(layer);
        const mesh = await this._fetchMesh(record, layer.builtRequest, task, { fresh: true, copy: built.copy });
        if (!this._owns(layer)) return false;
        this._setMesh(layer, mesh, layer.builtRequest, record, built);
        this._drawSurface(layer);
        layer.painted = null;
        await this._applyDisplay(pane);
        pane.card.setTitle(this._taskTitle(task, 'Measuring against the annotations'));
        result = await call();
        if (!sameSurface(layer.mesh, result)) {
          throw new Error('The server’s copy of this surface changed again while it was '
            + 'measured, so the error map would not belong to what is on screen. '
            + 'Press Compare to rebuild the pane.');
        }
      }
      if (!Array.isArray(result.vertex_um) || result.vertex_um.length !== layer.mesh.n_vertices) {
        throw new Error('The measurement came back without one distance per vertex.');
      }
      layer.deviation = result;
    } catch (error) {
      if (error?.aborted || !this._owns(layer)) return false;
      // The surface is fine and stays; only the map failed.  The box is
      // un-ticked so it matches what is drawn, and Retry on the banner puts
      // it back.
      layer.config.error = false;
      this._syncEditor(pane);
      this._syncErrorToggle();
      this._showPlain(layer);
      this._failLayer(layer, 'measure', error, {
        what: 'the error map could not be measured',
        note: 'The surface is unchanged.',
      });
      return false;
    } finally {
      task.controller.signal.removeEventListener('abort', link);
    }
    this._notes.push(`${this._where(layer)}: error map drawn.`);
    this.onStatus(this._notes.at(-1));
    // A new layer can raise the shared scale, so every error layer repaints.
    this._repaintErrors();
    return true;
  }

  // -- Difference panes ------------------------------------------------------

  _scheduleDiff(layer, record, { after = [] } = {}) {
    const task = this._newTask(layer, 'diff', record);
    return this._enqueue(task, () => this._diffStep(task, record), { after });
  }

  async _diffStep(task, record) {
    const { layer } = task;
    const { pane } = layer;
    // Already measured from the surfaces the two panes hold now.
    if (layer.diff && !layer.error && !this._diffStale(layer)) return true;
    const { a, b, problem } = this._diffSources(layer);
    const missing = problem ? null : [a, b].find((l) => !l.mesh);
    if (problem || missing) {
      this._diffFailed(layer, new Error(problem
        || `Pane ${missing.pane.index + 1} has no surface (it failed or has not been built), `
          + 'so there is nothing to compare.'));
      return false;
    }
    const names = `pane ${a.pane.index + 1} − pane ${b.pane.index + 1}`;
    this.onStatus(`Pane ${pane.index + 1}: measuring ${names}…`);
    this._phase(task, 'measuring', `Measuring ${names}`, 'measuring');
    const { signal } = task.controller;
    const body = () => ({ a: a.builtOptions, b: b.builtOptions });
    // Two layers on different copies (registrations): each surface is built from and held to its
    // own copy (the server's copy_b); a layer on the cell as loaded names the tab's copy.
    const tab = record.summary?.copy_tag ?? null;
    const copyA = a.builtCopy ?? tab;
    const copyB = b.builtCopy ?? tab;
    const copies = copyA && copyB && copyA !== copyB ? { copy: copyA, copyB } : { copy: a.builtCopy ?? undefined };
    const call = () => api.diffJob(record.source, record.id, body(), {
      signal, alive: this._alive(record), onStatus: (job) => this._onJob(pane, job), ...copies,
    });
    try {
      let mesh = a.mesh;
      let result = await call();
      if (!sameSurface(mesh, result)) {
        // The server's pane-A surface is not the one pane A holds: fetch it
        // again for this pane (pane A is left as it is), once.
        pane.card.setTitle('The server’s surface changed, fetching it again');
        mesh = await this._fetchMesh(record, a.builtRequest, task, { fresh: true, copy: a.builtCopy });
        pane.card.setTitle(`Measuring ${names}`);
        result = await call();
        if (!sameSurface(mesh, result)) {
          throw new Error('The server’s copy of pane '
            + `${a.pane.index + 1}’s surface changed again while it was measured, so the `
            + 'difference would not belong to what is on screen. Press Compare to rebuild.');
        }
      }
      if (!Array.isArray(result.distance_um) || result.distance_um.length !== mesh.n_vertices) {
        throw new Error('The measurement came back without one distance per vertex.');
      }
      if (!this._owns(layer)) return false;
      layer.mesh = mesh;
      layer.diff = result;
      layer.diffSources = { a: a.pane.index + 1, b: b.pane.index + 1 };
      layer.diffKey = this._diffKey(a, b);
    } catch (error) {
      if (error?.aborted || !this._owns(layer)) return false;
      this._diffFailed(layer, error);
      return false;
    }
    this._paintDiff(layer);
    this._frame(pane);
    return true;
  }

  /** A Difference that could not be measured: no map (yesterday's numbers
   * for other settings would mislead), and the banner says why. */
  _diffFailed(layer, error) {
    layer.pane.renderer.removeAll(layer.key);
    layer.mesh = null;
    layer.diff = null;
    layer.diffSources = null;
    layer.diffKey = null;
    layer.colored = false;
    this._legendHide(layer);
    this._failLayer(layer, 'diff', error, { what: 'the difference could not be measured' });
  }

  // -- Compare ---------------------------------------------------------------

  /** Build every layer that is not up to date for one cell, then measure the
   * layers that ask for it.  Each pane works through its layers in order, and up
   * to three panes at a time (the server's worker slots are shared with
   * everyone else); a Difference waits for the surfaces it measures.  Layers
   * already current (same settings, same load of the cell) are left as they are,
   * and a technique another layer or pane already downloaded is not fetched again. */
  async build(record) {
    // Compare pressed mid-build must never be silently ignored: remember the
    // latest request and run it when the current work finishes.
    if (this.running) {
      this._queued = record;
      this.onStatus('Still working — this Compare will run as soon as it finishes.');
      return;
    }
    const changed = !this.record || this.record.key !== record.key
      || this.record.loadGen !== record.loadGen;
    this.record = record;
    this._outdated = false;
    this._runKind = 'build';
    if (changed) {
      // The copies (registrations) loaded for another cell or load are not this one's.
      this._copies.clear();
      this._shiftRecordChanged(record);
      // A mesh filed for another cell or load can never be asked for again.
      this.meshes.clear();
    }
    const layers = this._allLayers();
    for (const layer of layers) {
      // The raster a curve technique will use on this cell, shown before it is built.
      if (layer.config.tech !== 'diff') this._seedForCell(layer, record);
      // A different cell or load makes a Difference's map wrong the moment
      // the build starts; it must never keep the OLD cell's map if its own
      // measurement later fails.
      if (changed && layer.config.tech === 'diff') this._clearContent(layer);
      // A new attempt answers the build and Difference failures of the last.
      if (layer.error && layer.error.kind !== 'measure') this._clearFailure(layer);
      layer.stopped = false;
    }
    const work = [];
    for (const layer of layers) {
      if (layer.config.tech === 'diff') continue;
      const wantsMap = layer.config.error && layer.mesh && !layer.deviation;
      if (!this._meshCurrent(layer) || wantsMap) work.push(this._scheduleLayer(layer, record));
    }
    // A Difference waits for every surface being built (this Compare's, and any still under way).
    const surfaces = [...this._inflight];
    for (const layer of layers) {
      if (layer.config.tech !== 'diff') continue;
      // A Difference whose two sources stay as they are, and which is already
      // measured from them, has nothing to do (and must not flash the Stop
      // all button for it).
      const measured = layer.diff && !layer.error && !this._diffStale(layer);
      if (work.length || !measured) work.push(this._scheduleDiff(layer, record, { after: surfaces }));
    }
    this._refresh();
    // The panel shows the raster just chosen for this cell, and what it costs.
    this._syncOptions();
    if (work.length) {
      await Promise.all(work);
    } else {
      // Every layer is current: nothing to rebuild, and the status says so
      // rather than leaving the last message up.
      this.onStatus(this.panes.some((p) => p.error)
        ? 'Nothing to rebuild; the panes that failed are marked.'
        : `Every pane is up to date for c${record.id} · ${record.source}. `
          + 'Change a setting, then press Compare to rebuild.',
      this.panes.some((p) => p.error) ? 'error' : undefined);
      this._runKind = null;
    }
    const next = this._queued;
    this._queued = null;
    if (next) await this.build(next);
  }

  // -- settings kept between visits (comparesettings.js) -------------------------

  /**
   * Every setting of the view, as kept between visits: the panes and each one's layers (what
   * each is set to, never what it built), the layer each pane edits, its Position shift box,
   * Worst spots list, By section strip and Z range, Sync cameras, the focused pane, the pinned
   * error scale, Hide within, and the Position shift strip's settings when they are the
   * person's own (else the strip starts from the cell's).
   */
  settings() {
    const sh = this._shift;
    return {
      v: SETTINGS_VERSION,
      panes: this.panes.map((pane) => ({
        layers: pane.layers.map((layer) => keptLayer(layer.config)),
        editing: pane.editing,
        shift: !!pane.shift,
        spots: !!pane.spots,
        bySection: !!pane.bySection,
        zRange: pane.zRange ? { ...pane.zRange } : null,
      })),
      sync: this.syncEnabled,
      focus: this.focus,
      errorScale: this.errorScale,
      errorThreshold: this.errorThreshold,
      shift: sh.touched ? { display: { ...sh.display } } : null,
    };
  }

  /**
   * Put kept settings back (`settings` of an earlier visit): the panes, their layers and every
   * toggle, made safe first (comparesettings.js `restoredSettings`).  Nothing is built: Compare
   * builds them.  False (and nothing changed) when there is nothing usable to put back.
   */
  applySettings(raw) {
    const saved = restoredSettings(raw);
    if (!saved) return false;
    this._restoring = true;
    try {
      this._closePop();
      if (this.maximized) this._maximize(null);
      this.setPaneCount(saved.panes.length);
      // A Difference's sources are technique panes, and its editor picks one of those for a pane it
      // does not find among them: the technique panes are put back first, so it finds its own.
      const order = saved.panes.map((kept, i) => i)
        .sort((i, j) => Number(saved.panes[i].layers[0].tech === 'diff') - Number(saved.panes[j].layers[0].tech === 'diff'));
      for (const i of order) {
        const kept = saved.panes[i];
        const pane = this.panes[i];
        pane.shift = kept.shift;
        pane.spots = kept.spots;
        pane.bySection = kept.bySection;
        pane.zRange = kept.zRange;
        this._resetPane(pane, kept.layers, { editing: kept.editing });
      }
      this._refreshDiffEditors();
      this.errorScale = saved.errorScale;
      this.errorThreshold = saved.errorThreshold;
      if (saved.shift) {
        this._shift.display = saved.shift.display;
        this._shift.touched = true;
      }
      this.setSync(saved.sync);
      this.focus = Math.min(saved.focus, this.panes.length - 1);
      this._shiftStrip();
      this._refresh();
      this._syncOptions();
      this._placeCube();
    } finally {
      this._restoring = false;
    }
    return true;
  }

  /** A setting changed: tell `onSettings` a moment later (one write for a burst of changes). */
  _remember() {
    if (!this.onSettings || this._restoring) return;
    clearTimeout(this._rememberTimer);
    this._rememberTimer = setTimeout(() => this.flushSettings(), 400);
  }

  /** Tell `onSettings` now, if anything changed since it was last told (the page is closing). */
  flushSettings() {
    clearTimeout(this._rememberTimer);
    this._rememberTimer = null;
    if (!this.onSettings || this._restoring) return;
    const settings = this.settings();
    const text = JSON.stringify(settings);
    if (text === this._rememberedText) return;
    this._rememberedText = text;
    this.onSettings(settings);
  }

  // -- the report --------------------------------------------------------------

  /**
   * What a report can hold (comparereport.js, reportdialog.js): the compared
   * cell, every technique layer of every pane as it was BUILT (`options` is its
   * snapshot, `builtOptions`, never its panel's settings; `stale` says the panel
   * changed since), the layers that cannot be measured and why, every pane with
   * its kind and, for a Difference, the two layers it measures (refs), and the
   * panes' camera for "This view".  Null before the first Compare.
   */
  reportSources() {
    const record = this.record;
    if (!record) return null;
    const renderings = [];
    const panes = [];
    const tab = record.summary?.copy_tag ?? null;
    const hasTransforms = this._hasTransforms(record);
    for (const pane of this.panes) {
      const number = pane.index + 1;
      if (this._isDiff(pane)) {
        const { a, b, problem } = this._diffSources(pane.layers[0]);
        panes.push({ number, kind: 'difference', layers: 1, a: problem ? null : a.key, b: problem ? null : b.key });
        continue;
      }
      panes.push({ number, kind: 'layers', layers: pane.layers.length });
      pane.layers.forEach((layer, k) => {
        const built = !!layer.mesh && !!layer.builtOptions && layer.builtGen === record.loadGen;
        renderings.push({
          ref: layer.key, pane: number, layer: k + 1, layers: pane.layers.length,
          label: techniqueName(built ? layer.builtOptions : layer.config.options),
          color: layer.config.color,
          options: built ? layer.builtOptions : null,
          faces: built ? layer.mesh.n_faces : 0,
          vertices: built ? layer.mesh.n_vertices : 0,
          // The copy it was built from: its tag on the server (the tab's, for the cell as loaded),
          // and that registration in words.
          copy: built ? (layer.builtCopy ?? tab) : null,
          registration: built ? copyLabel(layer.builtCopy ?? tab, { hasTransforms }) : '',
          built,
          stale: built && this._meshStale(layer),
          why: built ? '' : (layer.task ? 'still being built' : 'not built yet: press Compare'),
        });
      });
    }
    return { record, renderings, panes, camera: this.reportCamera() };
  }

  /** The panes' camera for a report's "This view": the first pane's (with Sync cameras on,
   * every pane's), from what is looked at toward the camera, its up, and Flip Z; or null. */
  reportCamera() {
    const renderer = this.panes[0]?.renderer;
    const state = renderer?.cameraState?.();
    if (!state) return null;
    const direction = state.position.map((v, i) => v - state.target[i]);
    if (!direction.some((v) => Math.abs(v) > 1e-12)) return null;
    return { direction, up: state.up, flip_z: !!renderer.flipZ };
  }

  /** Each pane as it is on screen, a JPEG data URL at most `maxWidth` wide, by pane number. */
  paneSnapshots({ maxWidth = 1200, quality = 0.9 } = {}) {
    const out = new Map();
    for (const pane of this.panes) {
      try {
        out.set(pane.index + 1, pane.renderer.snapshotURL({ type: 'image/jpeg', quality, maxWidth }));
      } catch (error) {
        // A pane the browser will not read back (a lost context) is left out of the report.
        console.warn('pane picture failed', error);
      }
    }
    return out;
  }

  /** Public stale marker, for settings that live outside this view (the
   * cell picker): with the picker's current key, what is shown is out of
   * date when that is another cell or another load of it. */
  markStale(pickedKey) {
    // The options panel's cost is for the cell the picker names.
    const shown = this._optionsLayer();
    if (shown && this.optionsPanel?.open) {
      this.optionsPanel.update({ options: this._layerOptions(shown), record: this._compareRecord() });
    }
    if (!this.record) return;
    if (pickedKey === undefined) {
      this._outdated = true;
    } else {
      this._outdated = pickedKey !== this.record.key
        || loadGeneration(pickedKey) !== this.record.loadGen;
    }
    this._refresh();
  }

}
