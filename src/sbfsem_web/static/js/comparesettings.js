// Render compare's settings, kept between visits (2.66.0).
//
// Everything a person sets in Render compare -- how many panes, every layer of
// every pane (its technique and every render option, color, opacity, show,
// surface, wire, error, annotations, registration; a Difference's two panes and
// scale), the layer each pane edits, its Position shift box, Worst spots list, By section strip and Z range, Sync
// cameras, the focused pane, the pinned error scale and the Position shift
// strip's settings -- is kept in this browser under the signed-in user's name
// (`readSettings`, `writeSettings`: one entry per user in SETTINGS_KEY), and put
// back the next time the page opens.  The Settings tab lists and resets it.  What a layer
// BUILT is never kept: a restored layer is unbuilt until Compare.  Nor are the
// camera, the pivot, a maximized pane or the compared cell: those are a view of
// one cell, not settings.
//
// Pure: no page, so tests/js/test_comparesettings.mjs runs it under node.  A
// saved copy can hold anything (another version's keys, a hand edit, a knob out
// of range: the 2026-08-31 "cells stopped rendering" was one restored from
// localStorage), so `restoredSettings` builds every value again from what it
// accepts and drops the rest; the options go through `paneOptions`, the clamp
// every layer's options go through, which also reads a retired technique as
// Voxel remesh (renderoptions.js `keptTechnique`).

import { DEFAULT_RENDER, pick } from './renderoptions.js';
import { paneOptions, VIEW_FIELDS } from './compareoptions.js';
import { normalizeRegistration } from './registrations.js';
import { normalizeShiftDisplay } from './shifts.js';
import {
  MAX_LAYERS, MAX_PANES, MIN_PANES, clampOpacity, newLayerStyle, normalizeHex, normalizeZRange,
} from './comparelayers.js';

/** The shape of what is kept; a copy of another version is not read. */
export const SETTINGS_VERSION = 1;
/** Where they are kept in localStorage: `{ [user]: settings }`, the most recently kept last. */
export const SETTINGS_KEY = 'sbfsem:compare-settings';
/** The users one browser keeps settings for: the ones kept longest ago go first. */
export const MAX_USERS = 20;

/** The name a user's settings are kept under ('' when nobody is signed in: a local server). */
const userName = (user) => (typeof user === 'string' ? user : '');

/** Every user's kept settings in `store` (localStorage), as an object; {} when none or unreadable. */
function readAll(store) {
  try {
    const all = JSON.parse(store?.getItem(SETTINGS_KEY) || 'null');
    return all !== null && typeof all === 'object' && !Array.isArray(all) ? all : {};
  } catch {
    return {};
  }
}

/** The settings kept for `user` in `store`, as kept (made safe by `restoredSettings`), or null. */
export function readSettings(store, user) {
  return readAll(store)[userName(user)] ?? null;
}

/** Keep `settings` for `user` in `store`; false when the browser refused (full, private window). */
export function writeSettings(store, user, settings) {
  const all = readAll(store);
  const name = userName(user);
  delete all[name];
  all[name] = settings;
  const names = Object.keys(all);
  for (const old of names.slice(0, Math.max(0, names.length - MAX_USERS))) delete all[old];
  try {
    store.setItem(SETTINGS_KEY, JSON.stringify(all));
    return true;
  } catch {
    return false;
  }
}

/** The option keys a layer carries: every render option, and the view fields (pinned again on the way in). */
const OPTION_KEYS = [...new Set([...Object.keys(DEFAULT_RENDER), ...Object.keys(VIEW_FIELDS)])];

/** A layer's settings as kept: what the person set, nothing it built. */
export function keptLayer(config) {
  return {
    tech: config.tech,
    options: { ...config.options },
    seededPixel: config.seededPixel ?? null,
    pixelChosen: !!config.pixelChosen,
    color: config.color,
    opacity: config.opacity,
    visible: !!config.visible,
    surface: !!config.surface,
    wire: !!config.wire,
    error: !!config.error,
    annotations: !!config.annotations,
    a: config.a,
    b: config.b,
    scale: config.scale ?? null,
    registration: normalizeRegistration(config.registration),
  };
}

const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const bool = (value, otherwise) => (typeof value === 'boolean' ? value : otherwise);
const positive = (value) => {
  const v = typeof value === 'number' ? value : Number.NaN;
  return Number.isFinite(v) && v > 0 ? v : null;
};
const index = (value, below) => (Number.isInteger(value) && value >= 0 && value < below ? value : null);

/**
 * A kept layer made safe, as a layer config (`slot`: its place in the pane, for the
 * color and opacity a layer there starts with), or null for one that is not a layer.
 * `tech` is only 'diff' or a placeholder here: the view derives a technique layer's
 * name from its options (`_deriveTech`), as after every edit.
 */
export function restoredLayer(raw, slot = 0) {
  if (!isObject(raw)) return null;
  const diff = raw.tech === 'diff';
  const options = isObject(raw.options) ? pick(raw.options, OPTION_KEYS) : {};
  for (const key of Object.keys(options)) if (options[key] === undefined) delete options[key];
  const seeded = positive(raw.seededPixel);
  const start = newLayerStyle(slot);
  return {
    tech: diff ? 'diff' : 'custom',
    options: paneOptions(options),
    seededPixel: diff ? null : seeded,
    pixelChosen: !diff && bool(raw.pixelChosen, false),
    color: normalizeHex(raw.color) ?? start.color,
    opacity: raw.opacity === undefined ? start.opacity : clampOpacity(raw.opacity),
    visible: bool(raw.visible, true),
    surface: bool(raw.surface, true),
    wire: bool(raw.wire, false),
    error: !diff && bool(raw.error, false),
    annotations: !diff && bool(raw.annotations, false),
    a: index(raw.a, MAX_PANES) ?? 0,
    b: index(raw.b, MAX_PANES) ?? 1,
    scale: positive(raw.scale),
    registration: diff ? null : normalizeRegistration(raw.registration),
  };
}

/**
 * Kept settings made safe, or null when there are none to put back (nothing kept,
 * another version, no pane that holds a layer):
 * `{ panes: [{ layers, editing, shift, zRange }], sync, focus, errorScale, errorThreshold, shift }`,
 * where `shift` is `{ display }` when the Position shift strip's settings were the
 * person's own, else null (the strip then starts from the compared cell's).  A
 * Difference is a pane's only layer, so a pane whose first layer is one keeps no
 * other, and one found after a technique layer is dropped.
 */
export function restoredSettings(raw) {
  if (!isObject(raw) || raw.v !== SETTINGS_VERSION || !Array.isArray(raw.panes)) return null;
  const panes = [];
  for (const rawPane of raw.panes.slice(0, MAX_PANES)) {
    if (!isObject(rawPane) || !Array.isArray(rawPane.layers)) continue;
    const layers = [];
    for (const rawLayer of rawPane.layers) {
      if (layers.length >= MAX_LAYERS) break;
      const layer = restoredLayer(rawLayer, layers.length);
      if (!layer) continue;
      if (layer.tech === 'diff' && layers.length) continue;
      layers.push(layer);
      if (layer.tech === 'diff') break;
    }
    if (!layers.length) continue;
    const zRange = isObject(rawPane.zRange) ? normalizeZRange(rawPane.zRange.min, rawPane.zRange.max) : null;
    panes.push({
      layers,
      editing: index(rawPane.editing, layers.length) ?? 0,
      shift: bool(rawPane.shift, false),
      spots: bool(rawPane.spots, false),
      bySection: bool(rawPane.bySection, false),
      zRange,
    });
  }
  if (panes.length < MIN_PANES) return null;
  const shift = isObject(raw.shift) && isObject(raw.shift.display)
    ? { display: normalizeShiftDisplay({ ...raw.shift.display, showShift: true }) } : null;
  return {
    panes,
    sync: bool(raw.sync, true),
    focus: index(raw.focus, panes.length) ?? 0,
    errorScale: positive(raw.errorScale),
    errorThreshold: positive(raw.errorThreshold) ?? 0,
    shift,
  };
}
