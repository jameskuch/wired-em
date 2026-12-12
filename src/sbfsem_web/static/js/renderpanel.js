// The render options panel's decisions (2.56.0): which controls show at a
// level, what the panel's title and notes say, whether a cell's render is one of
// its own, the renders remembered for cells in this browser, and the technique
// pickers' groups.  Pure: no DOM, so node tests it (tests/js/test_renderpanel.mjs).
//
// The panel shows the 3D render's options by step (Technique, Detail and fit,
// Connection, Triangles and finishing, View) and level (Simple, Standard,
// Advanced, Expert), both declared with the options in render_schema.py
// (PANEL_LAYOUT).  It docks under the cell list or opens in a window of its own
// (renderdock.js, renderwindow.js).

import {
  RENDER_FIELDS, RENDER_LEVELS, RENDER_STEPS, RENDER_LAYOUT, RENDER_FAMILIES, RENDER_PRESETS,
} from './render-schema.js';
import { FIELD_BY_KEY, DEFAULT_RENDER, fieldState, normalizeRender } from './renderoptions.js';

export const LEVELS = RENDER_LEVELS;
export const STEPS = RENDER_STEPS;

/** Each step's options in order: the panel's slots for renderform.js. */
export const STEP_KEYS = Object.freeze(Object.fromEntries(
  Object.entries(RENDER_LAYOUT).map(([step, rows]) => [step, rows.map(([key]) => key)])));

/** The level that shows each option. */
export const LEVEL_OF = Object.freeze(Object.fromEntries(
  Object.values(RENDER_LAYOUT).flat().map(([key, level]) => [key, level])));

// -- the level -----------------------------------------------------------------
export const LEVEL_KEY = 'sbfsem:render-level';
/** A first visit starts at Simple: every cell renders without a setting touched. */
export const DEFAULT_LEVEL = 0;

/** `n` as a level: a whole number from Simple to Expert (Simple for anything else). */
export function clampLevel(n) {
  const v = Math.round(Number(n));
  if (n === null || n === '' || !Number.isFinite(v)) return DEFAULT_LEVEL;
  return Math.min(LEVELS.length - 1, Math.max(0, v));
}

/** The level kept in `storage` (localStorage), or the default. */
export function loadLevel(storage) {
  try {
    const raw = storage?.getItem(LEVEL_KEY);
    return raw === null || raw === undefined ? DEFAULT_LEVEL : clampLevel(raw);
  } catch {
    return DEFAULT_LEVEL;
  }
}

/** Keep `level` in `storage`; false when the browser will not keep it. */
export function storeLevel(storage, level) {
  try {
    storage.setItem(LEVEL_KEY, String(clampLevel(level)));
    return true;
  } catch {
    return false;
  }
}

// -- what shows ----------------------------------------------------------------
/** The level from which an option the build ignores shows, grayed: Advanced. */
export const GRAYED_FROM = 2;

/** Two option values as the same setting: numbers to a part in a billion, blank and none alike. */
export function sameValue(a, b) {
  const blank = (v) => v === undefined || v === null || v === '';
  if (blank(a) || blank(b)) return blank(a) && blank(b);
  if (typeof a === 'number' && typeof b === 'number') {
    return Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
  }
  return String(a) === String(b);
}

/**
 * What the panel shows at `level` for `options`: per option `{ shown, raised,
 * level }`, per step whether it shows anything, and how many more options each
 * higher level would add (`more`, { level: count }).
 *
 * An option shows when the options do not hide it (the schema's `show`) and its
 * level is at most `level`.  One set away from `defaults` (the technique's own,
 * `techniqueDefaults`) while the build reads it is `raised`: it shows at any
 * level, so a setting a level hides is never out of sight.  One the build
 * ignores (the schema's `inert`: grayed, with the reason in its help) shows only
 * from Advanced up, so Simple and Standard list what the technique reads.
 *
 * `offered` (optional) is the options a panel builds: the others are left out of
 * every answer, `more` included.  Render compare's panel offers all but Clip IPL.
 */
export function levelPlan(options, level, defaults = DEFAULT_RENDER, ctx = {}, offered = null) {
  const o = normalizeRender(options);
  const d = normalizeRender(defaults);
  const state = fieldState(o, ctx);
  const fields = {};
  const steps = {};
  const more = {};
  for (const [step, rows] of Object.entries(RENDER_LAYOUT)) {
    steps[step] = false;
    for (const [key, at] of rows) {
      if (offered && !offered.has(key)) continue;
      // Method and Pathway: the technique picker sets them, and they never show (2.57.0).
      if (FIELD_BY_KEY[key].carried) {
        fields[key] = { shown: false, raised: false, level: at };
        continue;
      }
      const s = state[key];
      const raised = !s.hidden && at > level && !s.inert && !sameValue(o[key], d[key]);
      const shown = !s.hidden && (at <= level || raised) && (!s.inert || level >= GRAYED_FROM);
      fields[key] = { shown, raised, level: at };
      if (shown) steps[step] = true;
      // What a higher level would add: options the build reads there, not already shown.
      if (!shown && !s.hidden && !s.inert) more[at] = (more[at] || 0) + 1;
    }
  }
  return { fields, steps, more };
}

/** "3 more at Standard, 9 at Advanced": what the levels above would add, or ''. */
export function moreText(more, level) {
  const parts = Object.keys(more).map(Number).filter((l) => l > level).sort((a, b) => a - b)
    .map((l, i) => `${more[l]}${i === 0 ? ' more' : ''} at ${LEVELS[l]}`);
  return parts.join(', ');
}

// -- what the panel says -------------------------------------------------------
/**
 * The panel's title: whose settings it shows.  `focused` is `{ id, volume }`
 * (the volume's name as shown: an ID travels with its volume, CLAUDE.md rule
 * 11), or null when no cell is in focus and the settings seed the next load.
 */
export function panelTitle(focused) {
  if (!focused) return 'Render · next load';
  return `Render · c${focused.id}${focused.volume ? ` · ${focused.volume}` : ''}`;
}

// The methods that draw a traced outline as an outline: those Smooth outlines
// applies under (the schema's own rule for it), Closed curve, Hybrid and
// Screened Poisson.  Every other method reads an outline as a disc.
const OUTLINE_METHODS = new Set(FIELD_BY_KEY.curve_avg_paths.show.method);

const count = (n, one) => `${n.toLocaleString('en-US')} ${one}${n === 1 ? '' : 's'}`;

/**
 * What a cell was annotated with, and what the technique makes of it:
 * `{ text, warn }`.  `warn` is said when the cell has traced outlines and the
 * technique draws them as discs (the render audit, 2026-12-11: Voxel remesh
 * reads every outline as a disc of its stored radius).
 */
export function annotationNote(summary, options, techniqueName = '') {
  const discs = Number(summary?.n_disc_annotations) || 0;
  const curves = Number(summary?.n_curve_annotations) || 0;
  if (!discs && !curves) return { text: '', warn: '' };
  const parts = [];
  if (discs) parts.push(count(discs, 'disc'));
  if (curves) parts.push(count(curves, 'traced outline'));
  const method = normalizeRender(options).method;
  const warn = curves && !OUTLINE_METHODS.has(method)
    ? `${techniqueName || 'This technique'} draws each traced outline as a disc of its stored `
      + 'radius. Closed curve, Hybrid and Screened Poisson draw them as outlines.'
    : '';
  return { text: parts.join(' and '), warn };
}

// -- a render of the cell's own ---------------------------------------------------
/**
 * Whether `render` is a cell's own: something other than `base`, what loading
 * the cell starts it with (its attached render, else the startup default seeded
 * for its annotations).  `changes` names what differs, in the panel's words; an
 * option the build ignores under either render counts as its default, as Apply
 * counts it (effectiveSignature).
 */
export function customRender(render, base) {
  const read = (options) => {
    const full = normalizeRender(options);
    const state = fieldState(full);
    return (key) => (state[key].hidden || state[key].inert ? DEFAULT_RENDER[key] : full[key]);
  };
  const a = read(render);
  const b = read(base);
  const changes = [];
  for (const f of RENDER_FIELDS) {
    if (!f.ui || sameValue(a(f.key), b(f.key))) continue;
    const name = f.key === 'method' || f.key === 'pathway' ? 'Technique' : f.label;
    if (!changes.includes(name)) changes.push(name);
  }
  return { custom: changes.length > 0, changes };
}

/** What a cell's mark says on hover. */
export function customText({ changes }, remembered) {
  const what = changes.length ? `: ${changes.join(', ')}` : '';
  const kept = remembered
    ? ' Remembered for this cell in this browser: it loads with these settings.'
    : ' For this session: Remember keeps it for the next time the cell is loaded.';
  return `Its own render${what}.${kept}`;
}

// -- renders remembered for cells, in this browser ----------------------------------
export const REMEMBER_KEY = 'sbfsem:cell-renders';

/** A cell's key in the store: its volume and its ID together (CLAUDE.md rule 11). */
export const cellKey = (source, id) => `${source}:${id}`;

// What a remembered render keeps: the panel's options (geometry and view), not the
// cell's own display (its depth coloring is its panel's).
const KEPT = RENDER_FIELDS.filter((f) => f.ui || f.key === 'keep_above').map((f) => f.key);

function readStore(storage) {
  try {
    const all = JSON.parse(storage?.getItem(REMEMBER_KEY) ?? '{}');
    return all && typeof all === 'object' && !Array.isArray(all) ? all : {};
  } catch {
    return {};
  }
}

function writeStore(storage, all) {
  try {
    storage.setItem(REMEMBER_KEY, JSON.stringify(all));
    return true;
  } catch {
    return false;
  }
}

/**
 * The render remembered for a cell, completed and clamped, or null.  `raw`: as it
 * was kept, so a load can say what it named that the app no longer offers.
 */
export function rememberedFor(storage, source, id, { raw = false } = {}) {
  const kept = readStore(storage)[cellKey(source, id)];
  if (!kept || typeof kept !== 'object') return null;
  return raw ? kept : normalizeRender(kept);
}

/** Remember `options` for a cell; false when the browser will not keep it. */
export function remember(storage, source, id, options) {
  const all = readStore(storage);
  const full = normalizeRender(options);
  all[cellKey(source, id)] = Object.fromEntries(
    KEPT.filter((k) => full[k] !== undefined).map((k) => [k, full[k]]));
  return writeStore(storage, all);
}

/** Forget a cell's remembered render; true when there was one and it is gone. */
export function forget(storage, source, id) {
  const all = readStore(storage);
  const key = cellKey(source, id);
  if (!(key in all)) return false;
  delete all[key];
  return writeStore(storage, all);
}

// -- the technique pickers ---------------------------------------------------------
/** The presets by family, in the families' order: `[[label, [preset, ...]], ...]`. */
export function techniqueGroups() {
  return RENDER_FAMILIES
    .map(([id, label]) => [label, RENDER_PRESETS.filter((p) => p.family === id)])
    .filter(([, presets]) => presets.length);
}
