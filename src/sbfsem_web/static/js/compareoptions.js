// The render options of a Render compare layer, and the panel that edits them.
//
// A layer (one rendering of the cell in a pane) owns one complete, private set of
// the same options the 3D render panel edits: it is built from the render schema
// by the same form (renderform.js), so a control has the same label, help, range,
// step and default in both places.  Nothing here touches a cell's own render or
// the 3D render panel's controls except through a bridge the user presses.  (The
// functions keep the names they had when a pane held the options: `paneOptions`
// is the options of a layer.)
//
// The first half is pure -- option sets, the bridges' arithmetic, the cost
// chip -- and loads under node; the second half is the panel's DOM.

import { buildRenderForm } from './renderform.js';
import {
  FIELD_BY_KEY, TECH_KNOBS, RENDER_PRESETS, normalizeRender, matchPreset,
  fieldState, estimateBuildSeconds, techniqueDefaults, techKey, loadTechDefaults,
  storeTechDefaults, pick, MESH_OPTION_KEYS, CURVE_METHODS,
} from './renderoptions.js';
import {
  STEPS, STEP_KEYS, LEVEL_OF, LEVELS, clampLevel, levelPlan, moreText, mostAccurateButton,
} from './renderpanel.js';
import { estimateChip, interim, LONG_WAIT_S } from './renderestimate.js';
import { renderConflicts, buildsField, fieldNotes } from './renderconflicts.js';
import { ConflictPanel } from './conflictpanel.js';

// -- a pane's options --------------------------------------------------------

/**
 * Clip IPL, its side and Color by strata are applied to a mesh after it is
 * built, and a clipped mesh loses the id the measurements name it by, so a pane
 * never carries them: whatever a bridge or a preset brings in, they are reset
 * to their defaults.
 */
export const VIEW_FIELDS = Object.freeze({ clip_ipl: undefined, keep_above: true, color_by_strata: false });

/**
 * The options the panel offers, in the 3D render panel's order (its steps:
 * Technique, Detail and fit, Connection, Triangles and finishing; 2.59.0), all
 * but Clip IPL.  Method and Pathway are built and never shown, as there: the
 * technique picker in the pane's header sets them.
 */
export const PANE_KEYS = Object.freeze(
  Object.values(STEP_KEYS).flat().filter((key) => !Object.hasOwn(VIEW_FIELDS, key)));

/** The options a layer builds: complete, clamped to what the server accepts, view fields pinned. */
export const paneOptions = (options) => ({ ...normalizeRender(options), ...VIEW_FIELDS });

/** A named technique by its id, or null (`custom` and `diff` are not techniques). */
export const presetById = (id) => RENDER_PRESETS.find((p) => p.id === id) ?? null;

/** The geometry options of `options`, as a mesh request and a measurement carry them. */
export const geometryOf = (options) => pick(options, MESH_OPTION_KEYS);

const choiceLabel = (key, value) => (
  FIELD_BY_KEY[key].choices.find(([v]) => v === value)?.[1] ?? String(value));

/** What a layer is building, in words: the preset it is, or its method and pathway. */
export function techniqueName(options) {
  const match = matchPreset(options);
  if (match) return match.label;
  return `${choiceLabel('method', options.method)} / ${choiceLabel('pathway', options.pathway)}`;
}

// -- the bridges -------------------------------------------------------------

// The technique, not its tuning: a copy of tuning to another layer never changes
// which technique that layer is.
const NOT_TUNING = new Set(['meshlab']);

/**
 * The tuning knobs a layer building with `options` actually uses: the ones its
 * technique shows and does not gray out.  A knob it hides is only holding a
 * default nobody sees, and one it grays out is dead.
 */
export function tuningKeys(options) {
  const state = fieldState(options);
  return TECH_KNOBS.filter((k) => !NOT_TUNING.has(k) && !state[k].hidden && !state[k].inert);
}

/**
 * `destination` with `source`'s value for every knob BOTH use; `changed` names those
 * that moved.  A knob the source does not use holds only its hidden default, and
 * copying that would overwrite what the destination was tuned to.
 */
export function copyTuning(source, destination) {
  const next = { ...destination };
  const changed = [];
  const shared = new Set(tuningKeys(source));
  for (const key of tuningKeys(destination)) {
    if (shared.has(key) && next[key] !== source[key]) { next[key] = source[key]; changed.push(key); }
  }
  return { options: paneOptions(next), changed };
}

/**
 * The technique's own defaults -- the user's saved tuning, else the recommended
 * values -- with the pane's technique kept, MeshLab mode included.
 */
export function resetOptions(options) {
  return paneOptions({ ...techniqueDefaults(options.method, options.pathway), meshlab: options.meshlab });
}

/** Remember a layer's tuning as the user's defaults for its technique (the 3D render's store). */
export function saveTuning(options) {
  const all = loadTechDefaults();
  all[techKey(options.method, options.pathway)] = Object.fromEntries(
    TECH_KNOBS.map((k) => [k, options[k]]));
  storeTechDefaults(all);
}

// -- what a build costs --------------------------------------------------------

/** "about 40 s", or "40 s" when `bare` (a chip that already says ≈). */
export function humanSeconds(s, { bare = false } = {}) {
  const about = bare ? '' : 'about ';
  if (s < 1) return bare ? 'under 1 s' : 'under a second';
  if (s < 60) return `${about}${Math.round(s)} s`;
  const m = Math.floor(s / 60);
  const r = Math.round(s - m * 60);
  return r ? `${about}${m} min ${r} s` : `${about}${m} min`;
}

// What makes each pathway slow, said when a build is long (the 3D render's chip says the same).
const COST_HINTS = {
  voxel2: 'Voxel remesh contours the whole cell as one field at dendrite resolution. A coarser '
    + 'Detail µm (0.1 µm) cuts it 4–5×.',
};

/**
 * The cost chip for building `options` on `record`: `{ text, warn, help }`, or
 * null when there is nothing to estimate (no cell, or one without a summary).
 */
export function costChip(record, options) {
  if (!record?.summary) return null;
  const seconds = estimateBuildSeconds(record, options);
  const heavy = seconds > LONG_WAIT_S;
  let help = `Building c${record.id} · ${record.source} with this technique takes `
    + `${humanSeconds(seconds)} on the server.`;
  if (heavy) {
    if (COST_HINTS[options.pathway] && options.method === 'cylinder') {
      help += ` ${COST_HINTS[options.pathway]}`;
    } else if (options.method === 'closedcurve') {
      help += ' Halving Outline detail multiplies the grid about eightfold; 0.10 µm is four '
        + 'times lighter than 0.05 µm.';
    } else if (options.method === 'poisson') {
      help += ' A coarser Detail µm, or a lower Face cap (which coarsens the automatic '
        + 'detail), builds faster: halving the detail draws about four times the triangles.';
    }
    if (seconds > 120) help += ' The pane waits the whole time.';
  }
  return { text: `${heavy ? '⚠' : '≈'} ${humanSeconds(seconds, { bare: true })}`, warn: heavy, help };
}

// -- the panel -----------------------------------------------------------------

/** The bridges, in the order the menu lists them: [id, label, what it does]. */
export const BRIDGES = [
  ['main', 'Use 3D render settings',
    'Replace this layer\'s settings with what the 3D render panel shows now. The panel itself is '
    + 'not touched. Clip IPL is left out: only the 3D render applies it.'],
  ['cell', 'Use this cell\'s settings',
    'Replace this layer\'s settings with the render the compared cell was last built with in '
    + 'the 3D render tab (Clip IPL left out).'],
  ['send', 'Send to 3D render',
    'Put this layer\'s settings into the 3D render panel. Nothing is applied or rebuilt there: '
    + 'press Apply to selected in that panel to use them.'],
  ['copy', 'Copy tuning to other layers',
    'Copy this layer\'s tuning (every knob except the technique, the MeshLab mode and Clip IPL) '
    + 'to each other technique layer, in this pane and the others, only the knobs both layers\' '
    + 'techniques use: a knob either one hides or grays out is left as it is. The layers go out '
    + 'of date; press Compare to rebuild them.'],
  ['reset', 'Reset to technique defaults',
    'Put this technique\'s knobs back to your saved defaults for it, or the recommended values. '
    + 'The technique itself, MeshLab mode included, is kept.'],
  ['save', 'Save as my technique defaults',
    'Remember this layer\'s tuning as YOUR defaults for its technique, in this browser. The 3D '
    + 'render\'s technique picker and Defaults buttons use the same ones.'],
];

const el = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

/** The steps the panel shows, in the 3D render panel's order: those with options it offers. */
const PANE_STEPS = Object.freeze(STEPS.filter(([step]) => STEP_KEYS[step]?.some((k) => PANE_KEYS.includes(k))));

/** What a click on may not close the panel for: the hover help and the popups its controls open. */
const POPUPS_OF_THE_PANEL = ['.help-pop', '.color-pop', '.sel-pop', '.menu-pop'];

/**
 * A layer's render options (2.68.0, the user's request): a window over everything
 * in the page that looks like the 3D render's Render options panel -- its header,
 * its levels, its steps and its foot -- for one layer, opened beside what opened
 * it (the layer editor's All options…, or the pane's arrow).  The controls are the
 * 3D render panel's, in its order and at its level (Simple to Expert), built from
 * the render schema by the same form; the cost chip, the panel's row for settings
 * that will not build as set (conflictpanel.js), and a More menu with the bridges.
 * Every edit goes into the layer as it is made, so there is nothing to save: OK,
 * Esc and a click anywhere else close it, and the layer keeps what it was given
 * (Compare builds it).  It was a strip over Render compare's toolbar from 2.4.0
 * to 2.67.0.  One panel serves every layer; `bind()` points it at one.
 *
 * `onInput(key, event)` hears every edit of a control, `onTechnique(id)` a
 * technique picked from its Technique step, `onBridge(id)` a press of a bridge,
 * `onPick(set)` a press of one of the row's fixes (the options it changes),
 * `onClose()` OK, Esc or a click away.  `level` is the 3D render panel's level,
 * `{ get(), set(n) }`: one setting for both panels.  Without it the panel keeps
 * a level of its own.
 */
export class OptionsPanel {
  constructor(host, {
    caps = () => ({}), onInput, onTechnique, onBridge, onPick, onClose, onAccurate, estimates = null, level = null,
  }) {
    this.host = host;
    this.caps = caps;
    this._ownLevel = 0;
    this.level = level || { get: () => this._ownLevel, set: (n) => { this._ownLevel = clampLevel(n); } };
    // The server's estimates (renderestimate.js), for the chip of an outline method
    // and the settings that will not build as set.
    this.estimates = estimates;
    this._shown = null;
    this.anchor = null;
    host.classList?.add?.('render-panel', 'compare-options-window');
    host.setAttribute('role', 'dialog');

    // The header: the layer's color and whose options these are.  It is also where
    // the window is dragged from.
    this.head = el('header', 'rp-head compare-opts-head');
    this.dot = el('span', 'compare-opts-dot');
    this.dot.setAttribute('aria-hidden', 'true');
    this.title = el('h2', 'rp-title compare-opts-title');
    this.title.dataset.help = 'The render options of this layer only: the same controls as the 3D '
      + 'render panel. Every change goes into the layer as you make it, and nothing is rebuilt: '
      + 'the layer is marked out of date, and Compare rebuilds the layers that are. OK, Esc or a '
      + 'click anywhere else closes this. Drag its header to move it.';
    this.head.append(this.dot, this.title);

    // The level, as the 3D render panel's buttons say it (their help too, where the page has them).
    this.levels = el('div', 'rp-levels compare-levels');
    this.levels.setAttribute('role', 'radiogroup');
    this.levels.setAttribute('aria-label', 'How many options to show');
    LEVELS.forEach((name, i) => {
      const button = el('button', '', name);
      button.type = 'button';
      button.setAttribute('role', 'radio');
      button.dataset.levelPick = String(i);
      const own = globalThis.document?.querySelector?.(`#rp-levels [data-level-pick="${i}"]`)?.dataset?.help;
      button.dataset.help = `${own ? `${own} ` : ''}The 3D render panel shows the same level: `
        + 'changing it here changes it there. A setting away from its technique\'s default shows '
        + 'at any level, tagged with the level that holds it.';
      button.addEventListener('click', () => {
        this.level.set(i);
        this.levelChanged();
      });
      this.levels.append(button);
    });

    // The steps, as the 3D render panel's: the technique's picker first, then the options
    // of each step in its order.  A step with nothing to show at the level folds away.
    this.body = el('div', 'rp-body');
    this.body.dataset.helpSide = 'right';
    this.steps = new Map();
    const mounts = {};
    for (const [step, name] of PANE_STEPS) {
      const section = el('section', 'rp-step');
      section.dataset.step = step;
      section.append(el('h3', '', name));
      if (step === 'technique') {
        this.techLabel = el('label', 'field rp-technique');
        const main = globalThis.document?.querySelector?.('#rp-technique')?.closest?.('.field');
        this.techLabel.dataset.help = main?.dataset?.help || 'The way this layer\'s surface is made. '
          + 'Picking one fills the layer\'s options with that technique at your saved defaults for it.';
        if (main?.dataset?.helpMovie) this.techLabel.dataset.helpMovie = main.dataset.helpMovie;
        this.techSelect = el('select');
        this.techSelect.setAttribute('aria-label', 'Technique');
        this.techSelect.addEventListener('change', () => onTechnique?.(this.techSelect.value));
        this.techLabel.append(this.techSelect);
        section.append(this.techLabel);
      }
      const fields = el('div', 'rp-fields');
      fields.dataset.mount = step;
      section.append(fields);
      mounts[step] = { parent: fields };
      this.steps.set(step, section);
      this.body.append(section);
    }
    // What the levels above would add, as the 3D render panel's foot says it.
    this.moreNote = el('p', 'rp-more muted compare-opts-more');
    this.moreNote.hidden = true;
    this.body.append(this.moreNote);

    // The foot: the settings that will not build as set, the cost, OK and the bridges.
    const foot = el('footer', 'rp-foot');
    const conflicts = el('div', 'rp-conflicts');
    this.chip = el('span', 'cost-chip');
    this.chip.hidden = true;
    // Its reasoning opens on a deliberate hover, as the 3D render's chip's does.
    this.chip.dataset.helpDelay = '2000';
    const chipRow = el('div', 'rp-row');
    chipRow.append(this.chip);
    this.ok = el('button', 'primary compare-opts-ok', 'OK');
    this.ok.type = 'button';
    this.ok.dataset.help = 'Close this. The layer keeps these settings (they went into it as you '
      + 'made them), and the next Compare builds it with them. Esc, or a click anywhere else, '
      + 'does the same.';
    this.ok.addEventListener('click', () => onClose?.());
    this.menuButton = el('button', '', 'More ▾');
    this.menuButton.type = 'button';
    this.menuButton.setAttribute('aria-haspopup', 'true');
    this.menuButton.setAttribute('aria-expanded', 'false');
    this.menu = el('div', 'menu-pop');
    this.menu.hidden = true;
    const rule = () => el('hr');
    const buttons = new Map();
    BRIDGES.forEach(([id, label, text], i) => {
      if (i === 3) this.menu.append(rule());
      const button = el('button', '', label);
      button.type = 'button';
      button.dataset.help = text;
      button.dataset.bridge = id;
      button.addEventListener('click', () => onBridge(id));
      buttons.set(id, button);
      this.menu.append(button);
    });
    this.bridges = buttons;
    const menuWrap = el('span', 'menu');
    menuWrap.append(this.menuButton, this.menu);
    // Expert's Most accurate, as at the foot of the 3D render panel (2.68.0), for this layer.
    this.accurate = el('button', 'compare-opts-accurate', 'Most accurate');
    this.accurate.type = 'button';
    this.accurate.addEventListener('click', () => onAccurate?.());
    this.accurateRow = el('div', 'rp-row');
    this.accurateRow.hidden = true;
    this.accurateRow.append(this.accurate);
    const actions = el('div', 'rp-row');
    actions.append(this.ok, menuWrap);
    foot.append(conflicts, chipRow, this.accurateRow, actions);
    host.append(this.head, this.levels, this.body, foot);

    this.form = buildRenderForm({
      mounts,
      slots: Object.fromEntries(PANE_STEPS.map(([step]) => [
        step, STEP_KEYS[step].filter((key) => PANE_KEYS.includes(key))])),
      ids: 'none',
      onInput: (key, event) => onInput(key, event),
    });
    // Each option's level, named on its tag when it shows below it, as in the 3D render panel.
    for (const [key, at] of Object.entries(LEVEL_OF)) {
      const node = this.form.el(key);
      if (node) node.dataset.levelName = LEVELS[at];
    }
    // Settings that will not build as set for the cell: their controls black with red
    // text, and a row at the foot of the panel with the fixes, best first.
    this.conflicts = new ConflictPanel({
      form: this.form, mount: conflicts, id: null, technique: this.techLabel ?? null,
      onPick: (set) => onPick?.(set),
    });

    // Esc closes the panel, as it closes the More menu (which has the first Esc when open).
    host.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && this.menu.hidden) {
        event.stopPropagation?.();
        onClose?.();
      }
    });

    this.menuButton.addEventListener('click', (event) => {
      event.stopPropagation?.();
      this._menuOpen(this.menu.hidden);
    });
    // Only a chosen action closes it, as in the 3D render panel: typing into a
    // field in the menu must not slam it shut.
    this.menu.addEventListener('click', (event) => {
      if (event.target.closest?.('button')) this._menuOpen(false);
    });
    document.addEventListener?.('click', (event) => {
      if (!this.menu.hidden && !this.menu.contains(event.target)) this._menuOpen(false);
    });
    document.addEventListener?.('keydown', (event) => {
      if (event.key === 'Escape' && !this.menu.hidden) {
        this._menuOpen(false);
        this.menuButton.focus?.();
      }
    });
    // A press anywhere else closes it (OK's job, for a click away): before the press does
    // what it does, so a click on another layer's chip both closes it and opens that chip.
    // The control that opened it toggles it itself, and the hover help and the popups of
    // its own controls (a select's in-page list, the More menu) are part of it.
    document.addEventListener?.('pointerdown', (event) => {
      if (!this.open) return;
      const target = event.target;
      if (!target || this.host.contains(target) || this.anchor?.contains?.(target)) return;
      if (POPUPS_OF_THE_PANEL.some((selector) => target.closest?.(selector))) return;
      onClose?.({ away: true });
    }, true);
    this._drag();
  }

  /** Drag the window by its header (not by a button in it), kept inside the window. */
  _drag() {
    let grab = null;
    this.head.addEventListener('pointerdown', (event) => {
      if (event.button !== 0 || event.target.closest?.('button')) return;
      const box = this.host.getBoundingClientRect?.();
      if (!box) return;
      grab = { dx: event.clientX - box.left, dy: event.clientY - box.top, id: event.pointerId };
      this.head.setPointerCapture?.(event.pointerId);
      event.preventDefault?.();
    });
    this.head.addEventListener('pointermove', (event) => {
      if (!grab || event.pointerId !== grab.id) return;
      this._moveTo(event.clientX - grab.dx, event.clientY - grab.dy);
    });
    const drop = (event) => {
      if (!grab || event.pointerId !== grab.id) return;
      grab = null;
      this.head.releasePointerCapture?.(event.pointerId);
    };
    this.head.addEventListener('pointerup', drop);
    this.head.addEventListener('pointercancel', drop);
  }

  /** Put the window's top left corner at (`left`, `top`), pulled back inside the page's window. */
  _moveTo(left, top) {
    if (typeof window === 'undefined') return;
    const box = this.host.getBoundingClientRect?.();
    const width = box?.width || 300;
    const height = box?.height || 0;
    const x = Math.max(8, Math.min(left, window.innerWidth - width - 8));
    const y = Math.max(8, Math.min(top, window.innerHeight - height - 8));
    this.host.style.left = `${Math.round(x)}px`;
    this.host.style.top = `${Math.round(y)}px`;
    // Help beside the window on the side that has room (helphover.js).
    this.body.dataset.helpSide = x + width / 2 > window.innerWidth / 2 ? 'left' : 'right';
  }

  /**
   * Place the window by `anchor`, what opened it: under it, its left edges lined up,
   * and pulled up and in where that would run off the page's window.  No taller than
   * the window; its steps scroll between the header and the foot.
   */
  place(anchor) {
    this.anchor = anchor ?? null;
    if (typeof window === 'undefined' || !this.host.getBoundingClientRect) return;
    this.host.style.maxHeight = `${Math.max(200, window.innerHeight - 16)}px`;
    const a = anchor?.getBoundingClientRect?.();
    const box = this.host.getBoundingClientRect();
    if (!a || (!a.width && !a.height)) {
      this._moveTo((window.innerWidth - (box.width || 300)) / 2, 48);
      return;
    }
    this._moveTo(a.left, a.bottom + 4);
  }

  /**
   * Commit what is being typed: a box commits on Enter or when it is left, and the
   * window may close before that (a click away, Esc), so the box is left first.
   */
  commit() {
    const active = globalThis.document?.activeElement;
    if (active && active !== this.host && this.host.contains(active)) active.blur?.();
  }

  /** Open or close the More menu, beside its button (fixed: the window's steps scroll). */
  _menuOpen(open) {
    this.menu.hidden = !open;
    this.menuButton.setAttribute('aria-expanded', String(open));
    if (!open || typeof window === 'undefined') return;
    const anchor = this.menuButton.getBoundingClientRect?.();
    if (!anchor) return;
    // Above its button, where the window's foot leaves room; else below it.
    const height = this.menu.getBoundingClientRect?.().height || 0;
    this.menu.style.left = `${Math.max(8, Math.min(anchor.left, window.innerWidth - 220))}px`;
    this.menu.style.right = 'auto';
    if (anchor.top - height - 4 >= 8) {
      this.menu.style.top = 'auto';
      this.menu.style.bottom = `${window.innerHeight - anchor.top + 4}px`;
    } else {
      this.menu.style.bottom = 'auto';
      this.menu.style.top = `${anchor.bottom + 4}px`;
    }
  }

  get open() { return !this.host.hidden; }

  /** Move keyboard focus to the panel's first control: its technique, as in the 3D render panel. */
  focusFirst() {
    if (this.techSelect) { this.techSelect.focus?.(); return; }
    const key = PANE_KEYS.find((k) => this.form.el(k) && !this.form.el(k).hidden);
    if (key) this.form.control(key)?.focus?.();
  }

  /**
   * Show the options of the level and below, and any set away from the
   * technique's default whatever its level (tagged with the level that holds
   * it); say what the levels above would add.  The 3D render panel's rule
   * (renderpanel.js levelPlan), on what the form already shows.
   */
  _applyLevel(options) {
    const level = clampLevel(this.level.get());
    // The sizes a list names from a level up (Outline detail's 0.0125 µm at Expert).
    this.form.setLevel(level);
    const plan = levelPlan(options, level, techniqueDefaults(options.method, options.pathway),
      this.caps(), new Set(PANE_KEYS));
    for (const [key, field] of Object.entries(plan.fields)) {
      const node = this.form.el(key);
      if (!node) continue;
      node.hidden = !field.shown;
      node.classList.toggle('raised', field.raised);
    }
    // A step with nothing to show folds away; the technique's own picker is always there.
    for (const [step, section] of this.steps) {
      if (step in plan.steps && step !== 'technique') section.hidden = !plan.steps[step];
    }
    const more = moreText(plan.more, level);
    this.moreNote.hidden = !more;
    this.moreNote.textContent = more ? `${more}.` : '';
    for (const button of this.levels.children) {
      button.setAttribute('aria-checked', String(Number(button.dataset.levelPick) === level));
    }
    const accurate = mostAccurateButton(level, this.caps(), options);
    this.accurateRow.hidden = accurate.hidden;
    this.accurate.disabled = accurate.disabled;
    this.accurate.textContent = accurate.label;
    // A pane has no Clip IPL, and Compare, not Apply, builds it.
    this.accurate.dataset.help = accurate.help
      .replace(' Clip IPL is left as it is. Apply builds it.', ' Compare builds it, this layer only.')
      .replace('The panel is set to it now.', 'This layer is set to it now.');
  }

  /** The level changed (here or in the 3D render panel): show what it shows. */
  levelChanged() {
    if (this._shown) this._applyLevel(this._shown.options);
    this._keepInside();
  }

  /** Grown past the page's window (a higher level, a technique with more options): pulled back in. */
  _keepInside() {
    if (!this.open || typeof window === 'undefined') return;
    const box = this.host.getBoundingClientRect?.();
    if (!box?.height) return;
    if (box.bottom > window.innerHeight - 8 || box.right > window.innerWidth - 8) this._moveTo(box.left, box.top);
  }

  /** Show the window (placed by `anchor`, what opened it, when given) or take it away. */
  show(open, { anchor } = {}) {
    const was = this.open;
    this.host.hidden = !open;
    if (!open) {
      this._menuOpen(false);
      this.anchor = null;
    } else if (!was || anchor) {
      this.place(anchor ?? this.anchor);
    }
  }

  /** The options the controls say (completed, clamped). */
  read() { return this.form.read(); }

  /**
   * Point the panel at a layer: `{ title, options, record, tech, color }`, its
   * technique (a preset id or 'custom') shown in the Technique step and its color
   * on the header's dot.
   */
  bind({ title, options, record, tech, color }) {
    this.title.textContent = title;
    this.host.setAttribute('aria-label', `Render options, ${title}`);
    this.form.write(options);
    this.update({ options, record, tech, color });
  }

  /**
   * What follows from the options without touching what is typed: which controls
   * show, the cost, and the settings that will not build as set.
   */
  update({ options, record, title, tech, color }) {
    if (title !== undefined) this.title.textContent = title;
    if (color !== undefined) this.dot.style.background = color;
    if (tech !== undefined && this.techSelect) {
      this.techSelect.value = tech;
      // The technique's hover movie marks this one (helpmovies.js), as the 3D render panel's does.
      this.techLabel.dataset.helpValue = tech === 'custom' ? '' : tech;
      this.techLabel.dataset.helpTechnique = tech === 'custom' ? '' : tech;
    }
    this.form.refresh(options, this.caps());
    this._applyLevel(options);
    this._shown = { options, record };
    const held = this._estimate(record, options);
    const notes = this._conflicts(record, options, held);
    const cost = this._cost(record, options, held);
    this.chip.hidden = !cost;
    if (cost) {
      this.chip.textContent = cost.text;
      this.chip.classList.toggle('warn', cost.warn);
      this.chip.classList.toggle('over', !!cost.over);
      // An automatic Fine voxel the Face cap holds coarser is said on hover, as in the 3D render.
      this.chip.dataset.help = notes.length ? `${cost.help}\n\n${notes.join('\n')}` : cost.help;
    }
    this._keepInside();
  }

  /**
   * The server's estimate of building this layer on the cell, for a method it
   * speaks for (Closed curve and Hybrid; a whole-cell field): asked for once
   * typing stops, and drawn when it comes, if the panel still shows the same
   * options.  Undefined while it is out, null when there is none to ask for or
   * the server could not say.
   */
  _estimate(record, options) {
    if (!this.estimates || !record?.summary) return null;
    if (!CURVE_METHODS.has(options.method) && !buildsField(options)) return null;
    const held = this.estimates.peek(record, options);
    const redraw = () => {
      const now = this._shown;
      if (now && now.record === record && JSON.stringify(now.options) === JSON.stringify(options)) {
        this.update(now);
      }
    };
    // An interim answer is held a moment and asked again: look again once it has gone.
    if (interim(held)) {
      clearTimeout(this._retry);
      this._retry = setTimeout(redraw, this.estimates.interimMs + 100);
    }
    if (held === undefined) this.estimates.soon('compare-pane', [record], options, redraw);
    return held;
  }

  /**
   * Mark the settings that will not build as set for the cell and list the fixes
   * (renderconflicts.js), or clear them; the field notes for the chip's hover.
   */
  _conflicts(record, options, held) {
    const entries = held ? [{ name: `c${record.id} · ${record.source}`, estimate: held }] : [];
    this.conflicts.show(entries.length ? renderConflicts(entries, options) : null);
    return entries.length ? fieldNotes(entries, options) : [];
  }

  /**
   * The chip: for Closed curve and Hybrid the server's estimate of the cell
   * (`held`, from `_estimate`), otherwise the rough one.
   */
  _cost(record, options, held) {
    if (this.estimates && record?.summary && CURVE_METHODS.has(options.method)) {
      if (held === undefined || held?.pending) {
        return { text: '≈ …', warn: false, over: false,
          help: 'Asking the server what building this layer at this Outline detail would cost.' };
      }
      const shown = estimateChip([{ name: `c${record.id} · ${record.source}`, estimate: held }]);
      if (shown) {
        return { text: shown.text, warn: shown.level === 'warn', over: shown.level === 'over',
          help: shown.help };
      }
    }
    return costChip(record, options);
  }

  /** The server's capabilities changed (the build info arrived): re-gate the controls. */
  refreshCaps(options) {
    this.form.refresh(options, this.caps());
    this._applyLevel(options);
  }

  /** Write the normalized values back into the boxes (after a change). */
  write(options) { this.form.write(options); }
}
