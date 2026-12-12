// The cell list's state (static/js/state.js): what a re-fetch of a listed cell
// leaves alone, and what a cell's cached numbers are keyed on.  No JS runner
// exists in this repo; run it with
//
//     node tests/js/test_state.mjs
//
// It prints one line per case and exits non-zero if any failed.  Dependency
// free, no DOM.  tests/unit/test_js.py runs it with the other suites.

import assert from 'node:assert/strict';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const jsDir = process.env.SBFSEM_JS_DIR
  || path.join(here, '..', '..', 'src', 'sbfsem_web', 'static', 'js');
const load = (name) => import(pathToFileURL(path.join(jsDir, name)).href);
const S = await load('state.js');
const { state } = S;

const cases = [];
const test = (name, fn) => cases.push([name, fn]);

/** A load answer for one cell. */
const detail = (id, summary = {}) => ({
  summary: {
    id, source: 'NeitzInferiorMonkey', label: `cell ${id}`, data_stamp: '2026-09-23T22:22:17.537Z',
    copy_tag: 'curvefit.1', ...summary,
  },
  synapse_counts: [],
});

function reset() {
  for (const key of [...state.neurons.keys()]) S.removeNeuron(key);
  state.selection = new Set();
  state.selected = null;
}

// -- upsertNeuron and the selection -------------------------------------------------
test('a new cell joins the selection and takes the focus', () => {
  reset();
  const record = S.upsertNeuron(detail(1));
  assert.ok(S.isSelected(record.key));
  assert.equal(state.selected, record.key);
});

test('a re-fetch with select: false leaves an unticked cell unticked (Update, Refresh all, Registration)', () => {
  reset();
  const a = S.upsertNeuron(detail(1));
  const b = S.upsertNeuron(detail(2));
  S.setSelected(a.key, false);
  assert.ok(!S.isSelected(a.key));
  const again = S.upsertNeuron(detail(1, { data_stamp: 'newer' }), { select: false });
  assert.ok(!S.isSelected(a.key), 'the cell the user unticked was ticked again');
  assert.ok(S.isSelected(b.key), 'another cell lost its tick');
  assert.equal(again.summary.data_stamp, 'newer', 'the new load is what the record holds');
  assert.equal(state.neurons.size, 2);
});

test('a cell drawn with other settings keeps them until its annotations change', () => {
  reset();
  const asked = { method: 'cylinder', pathway: 'original' };
  const used = { method: 'closedcurve', pathway: 'original', pixel_size_um: 0.25 };
  const first = S.upsertNeuron(detail(1, { n_nodes: 1 }));
  S.setRenderOptions(first.key, used);
  first.fallback = { asked: S.normalizeRender(asked), used, text: 'Closed curve volume' };
  // Loaded again as the same data (a Registration switch): the fallback holds.
  const same = S.upsertNeuron(detail(1, { n_nodes: 1 }), { select: false });
  assert.equal(same.render.method, 'closedcurve');
  assert.equal(same.fallback.text, 'Closed curve volume');
  // Annotations added in Viking: the cell is built as asked again.
  const grown = S.upsertNeuron(detail(1, { n_nodes: 153, data_stamp: '2026-10-21T17:22:28Z' }),
    { select: false });
  assert.equal(grown.render.method, 'cylinder');
  assert.equal(grown.render.pathway, 'original');
  assert.equal(grown.fallback, null);
  // A render handed in (a session restored, an undo) is that render, and no fallback.
  grown.fallback = { asked: S.normalizeRender(asked), used, text: 'x' };
  const restored = S.upsertNeuron(detail(1, { n_nodes: 153, data_stamp: '2026-10-21T17:22:28Z' }),
    { render: used, select: false });
  assert.equal(restored.render.method, 'closedcurve');
  assert.equal(restored.fallback, null);
});

test('a saved fallback comes back while the annotations are the ones it drew (2.59.0+)', () => {
  const asked = S.normalizeRender({ method: 'cylinder', pathway: 'original' });
  const used = S.normalizeRender({ method: 'closedcurve', pathway: 'original', pixel_size_um: 0.25 });
  const summary = detail(1, { n_nodes: 40 }).summary;
  const fallback = {
    asked, used, text: 'Closed curve volume', detail: '', failure: { kind: 'empty', detail: '' },
    data: S.annotationsMark(summary),
  };
  // The same annotations: the settings drawn, and the fallback with them.
  const same = S.savedFallback({ render: used, fallback }, summary);
  assert.equal(same.render, used);
  assert.equal(same.fallback, fallback);
  // A save from before the render was kept separately (no render field) still draws.
  assert.equal(S.savedFallback({ fallback }, summary).render, used);
  // Annotations changed since the save: what the cell asked for, to be built again.
  const grown = S.savedFallback({ render: used, fallback }, detail(1, { n_nodes: 41 }).summary);
  assert.equal(grown.render, asked);
  assert.equal(grown.fallback, null);
  const edited = S.savedFallback({ render: used, fallback },
    detail(1, { n_nodes: 40, data_stamp: '2026-12-12T09:00:00Z' }).summary);
  assert.equal(edited.render, asked);
  // A session saved before 2.59.0, or a cell drawn as asked: its render, no fallback.
  assert.deepEqual(S.savedFallback({ render: used }, summary), { render: used, fallback: null });
  assert.deepEqual(S.savedFallback({ render: used, fallback: { text: 'x' } }, summary),
    { render: used, fallback: null }, 'a damaged fallback is let go of');
  assert.deepEqual(S.savedFallback(undefined, summary), { render: undefined, fallback: null });
  // The mark upsertNeuron keeps a fallback by is the same one.
  assert.equal(S.annotationsMark(summary), S.annotationsMark({ ...summary, label: 'renamed' }));
  assert.notEqual(S.annotationsMark(summary), S.annotationsMark({ ...summary, n_nodes: 39 }));
});

test('a re-fetch with select: false keeps a ticked cell ticked', () => {
  reset();
  const a = S.upsertNeuron(detail(1));
  S.upsertNeuron(detail(1), { select: false });
  assert.ok(S.isSelected(a.key));
});

test('loading a listed cell on purpose still selects it (the default)', () => {
  reset();
  const a = S.upsertNeuron(detail(1));
  S.setSelected(a.key, false);
  S.upsertNeuron(detail(1));
  assert.ok(S.isSelected(a.key));
});

test('a re-fetch keeps the cell\'s color, visibility, opacity, render and display', () => {
  reset();
  const a = S.upsertNeuron(detail(1), { render: { smooth_iterations: 4 } });
  a.color = '#123456';
  a.visible = false;
  a.opacity = 0.3;
  a.corrections = 'neighbor';
  a.registration = false;
  const again = S.upsertNeuron(detail(1), { select: false });
  assert.equal(again.color, '#123456');
  assert.equal(again.visible, false);
  assert.equal(again.opacity, 0.3);
  assert.equal(again.render.smooth_iterations, 4);
  assert.equal(again.corrections, 'neighbor');
  assert.equal(again.registration, false);
  assert.ok(again.loadGen > a.loadGen, 'every upsert is a newer load');
});

// -- dataKey ------------------------------------------------------------------------
test('copies of one cell share a stamp but not a dataKey', () => {
  const stamp = '2026-09-23T22:22:17.537Z';
  const keys = ['off.0', 'off.1', 'curvefit.1'].map(
    (copy_tag) => S.dataKey({ summary: { data_stamp: stamp, copy_tag } }));
  assert.equal(new Set(keys).size, 3, keys.join(' / '));
});

test('one copy loaded uncorrected, then corrected, is two dataKeys (2.6.5)', () => {
  // The service down: curvefit.1 asked for, nothing applied.  Loaded again once it answers.
  const stamp = '2026-09-23T22:22:17.537Z';
  const asked = S.dataKey({ summary: { data_stamp: stamp, copy_tag: 'curvefit.1', positions: null } });
  const done = S.dataKey({
    summary: { data_stamp: stamp, copy_tag: 'curvefit.1', positions: 'section-correction:4f1c0d6a2b9e8c77' },
  });
  assert.notEqual(asked, done);
});

test('dataKey follows the stamp, and falls back to last_modified', () => {
  const k = (summary) => S.dataKey({ summary });
  assert.notEqual(k({ data_stamp: 'a', copy_tag: 'x' }), k({ data_stamp: 'b', copy_tag: 'x' }));
  assert.equal(k({ last_modified: 'a', copy_tag: 'x' }), k({ data_stamp: 'a', copy_tag: 'x' }));
});

test('dataKey is the same for the same load and tolerates a missing summary', () => {
  const summary = { data_stamp: 's', copy_tag: 'curvefit.1' };
  assert.equal(S.dataKey({ summary }), S.dataKey({ summary: { ...summary } }));
  assert.equal(typeof S.dataKey({}), 'string');
  assert.equal(typeof S.dataKey(undefined), 'string');
  // a record with no copy tag (an older server) is not confused with one that has
  assert.notEqual(S.dataKey({ summary: { data_stamp: 's' } }), S.dataKey({ summary }));
});

test('a synapse added or retagged, or a link made, in Viking is another dataKey (2026-11-20)', () => {
  // The stamp is the newest of the cell's own annotations: none of these moves it.
  const k = (viking_token) => S.dataKey({ summary: { data_stamp: 's', copy_tag: 'neighbor.1', viking_token } });
  assert.notEqual(k('3f1c0a9b2d11'), k('77aa01c2e9f0'), 'what an Update fetched is named');
  assert.equal(k('3f1c0a9b2d11'), k('3f1c0a9b2d11'));
});

// -- annotation depth ----------------------------------------------------------------
test('a display saved before "flat" was its own setting, Depth 0, takes the least height (2026-10-27)', () => {
  // Every display saved before then has discDepth 0 and no discFlat: 0 was the default.
  const saved = { showDiscs: true, discStroke: 0.1, discDepth: 0 };
  const d = S.normalizeDisplay(saved);
  assert.equal(d.discDepth, 0);
  assert.equal(d.discFlat, false, 'not the flat ribbon: the one-pixel least height');
  assert.equal(S.normalizeDisplay({}).discFlat, false, 'the default is the least height too');
});

test('turning "flat" on or off rebuilds the rings; nothing else about it is fetched', () => {
  const before = S.normalizeDisplay({ showDiscs: true });
  assert.equal(S.displayNeedsRefetch(before, { ...before, discFlat: true }), true);
  assert.equal(S.displayNeedsRefetch({ ...before, discFlat: true }, before), true);
  assert.equal(S.displayNeedsRefetch(before, { ...before, discDepth: 0.07 }), true);
  assert.equal(S.displayNeedsRefetch(before, { ...before }), false);
});

test("the skeleton's Through the surface starts off and is a material change, nothing fetched", () => {
  // Off: an opaque surface hides the skeleton inside it, as it always has (2.58.0).
  assert.equal(S.normalizeDisplay({}).skeletonThrough, false);
  assert.equal(S.normalizeDisplay({ showSkeleton: true }).skeletonThrough, false, 'a display saved before 2.58.0');
  const before = S.normalizeDisplay({ showSkeleton: true });
  assert.equal(S.displayNeedsRefetch(before, { ...before, skeletonThrough: true }), false);
  assert.equal(S.displayNeedsRefetch({ ...before, skeletonThrough: true }, before), false);
});

// -- run -------------------------------------------------------------------------
let failed = 0;
for (const [name, fn] of cases) {
  try {
    await fn();
    console.log(`ok   ${name}`);
  } catch (error) {
    failed += 1;
    console.log(`FAIL ${name}\n${error.stack || error}`);
  }
}
console.log(failed ? `${failed} of ${cases.length} failed` : `${cases.length} passed`);
process.exit(failed ? 1 : 0);
