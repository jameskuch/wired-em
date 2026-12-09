// The Settings tab's rules (static/js/settings.js): what the browser holds and
// what a reset removes, which build the page is, the server card's rows, where a
// restart stands, and the Volumes card's rows.  Run it with
//
//     node tests/js/test_settings.mjs
//
// It prints one line per case and exits non-zero if any failed.  Dependency free.

import assert from 'node:assert/strict';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const jsDir = process.env.SBFSEM_JS_DIR
  || path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..',
    'src', 'sbfsem_web', 'static', 'js');
const load = (name) => import(pathToFileURL(path.join(jsDir, name)).href);
const {
  STORAGE_GROUPS, groupOf, inventory, resetGroups, pageAssets, buildCheck,
  formatBytes, formatDuration, restartPhase, serverRows, RESTART_WAIT_S,
  RATIO_KEY, RATIO_LIMITS, parseRatio, formatRatio, correctionLogView,
  savedRatio, pullTitle, cellPullsView, PULLS_HELP,
  OUTLINE_RULE, OUTLINE_CAUSES, OUTLINE_IDS_SHOWN, outlineTitle, outlineRuleText, outlinesHelp,
  EXPERT_RENDER_KEY, EXPERT_RENDER_HELP, expertRender, setExpertRender,
  STALE_RELOAD_KEY, fromBrowserCache, staleStart,
  IPL_METHOD_KEY, IPL_METHOD_CHOICES, IPL_METHOD_DEFAULT, IPL_METHOD_HELP, iplMethod, setIplMethod,
  VOLUME_COLUMNS, volumeRows, organizationCell, damagedCell, iplCell, VOLUME_EDITS, settingText, changedTitle, historyRows,
} = await load('settings.js');

const cases = [];
const test = (name, fn) => cases.push([name, fn]);

/** A Storage the way the browser's behaves, over a Map. */
class FakeStorage {
  constructor(entries = {}) { this.map = new Map(Object.entries(entries)); }
  get length() { return this.map.size; }
  key(i) { return [...this.map.keys()][i] ?? null; }
  getItem(k) { return this.map.has(k) ? this.map.get(k) : null; }
  setItem(k, v) { this.map.set(k, String(v)); }
  removeItem(k) { this.map.delete(k); }
}

class BlockedStorage {
  get length() { throw new Error('SecurityError'); }
  key() { throw new Error('SecurityError'); }
  getItem() { throw new Error('SecurityError'); }
  removeItem() { throw new Error('SecurityError'); }
}

const browser = () => ({
  local: new FakeStorage({
    'sbfsem.session.v1': '{"schema":1}',
    'sbfsem.session.v1.tab.k1-abc': '{"schema":1,"neurons":[]}',
    'sbfsem:technique-defaults': '{}',
    'sbfsem:swatches': '["#ff0000"]',
    'someone.else': 'x',
  }),
  session: new FakeStorage({ 'sbfsem.tab': 'k1-abc', 'sbfsem.vikingChoice': 'viking' }),
});

test('every key is put in its group, a tab slot by its prefix, an unknown one under Other', () => {
  assert.equal(groupOf('sbfsem.session.v1.tab.zz-9').id, 'session');
  assert.equal(groupOf('sbfsem.session.v1').id, 'session');
  assert.equal(groupOf('sbfsem:sidebar-width').id, 'layout');
  assert.equal(groupOf('sbfsem.vikingClients').id, 'viking');
  assert.equal(groupOf('mystery').id, 'other');
  const ids = STORAGE_GROUPS.map((g) => g.id);
  assert.equal(new Set(ids).size, ids.length, 'group ids are unique');
});

test('the inventory groups both stores, sizes them as the browser counts, in the list order', () => {
  const rows = inventory(browser());
  assert.deepEqual(rows.map((r) => r.id), ['session', 'render', 'swatches', 'viking', 'tab', 'other']);
  const session = rows.find((r) => r.id === 'session');
  assert.equal(session.items.length, 2);
  const key = 'sbfsem.session.v1';
  assert.equal(session.items.find((i) => i.key === key).bytes, 2 * (key.length + '{"schema":1}'.length));
  assert.equal(rows.find((r) => r.id === 'tab').keep, true);
  assert.deepEqual(rows.find((r) => r.id === 'viking').items.map((i) => i.area), ['session']);
});

test('blocked or absent storage lists nothing and throws nothing', () => {
  assert.deepEqual(inventory({ local: new BlockedStorage(), session: null }), []);
  assert.deepEqual(inventory(), []);
});

test('a reset removes the chosen groups from their own store and never a kept one', () => {
  const stores = browser();
  const rows = inventory(stores);
  const removed = resetGroups(rows, new Set(['session', 'tab', 'other']), stores);
  assert.equal(removed, 3, 'two session items and the unknown one; the tab id is kept');
  assert.equal(stores.local.getItem('sbfsem.session.v1'), null);
  assert.equal(stores.local.getItem('sbfsem.session.v1.tab.k1-abc'), null);
  assert.equal(stores.local.getItem('someone.else'), null);
  assert.equal(stores.session.getItem('sbfsem.tab'), 'k1-abc');
  assert.equal(stores.local.getItem('sbfsem:swatches'), '["#ff0000"]', 'what was not ticked stays');
});

test('the page knows its build from its own module address', () => {
  assert.equal(pageAssets('https://sbfsem-tools.com/static/js/app.js?v=2.7.1-7d6b91d78be2'), '2.7.1-7d6b91d78be2');
  assert.equal(pageAssets('http://127.0.0.1:8765/static/js/app.js'), '');
  assert.equal(pageAssets('not a url'), '');
});

test('the build check says same, differs (what to do) or unknown', () => {
  const server = { version: '2.7.1', assets: '2.7.1-7d6b91d78be2', instance: 'a' };
  assert.equal(buildCheck('2.7.1-7d6b91d78be2', server).state, 'same');
  const stale = buildCheck('2.7.0-0000aaaa', server);
  assert.equal(stale.state, 'differs');
  assert.match(stale.text, /2\.7\.0-0000aaaa.*2\.7\.1-7d6b91d78be2/);
  assert.match(stale.text, /clear cached files/);
  assert.equal(buildCheck('x', null).state, 'unknown');
  assert.equal(buildCheck('', server).state, 'unknown');
});

test('a page shown from the browser\'s copy, of a build the server no longer serves, reloads once', () => {
  // 2026-10-22: a restored tab ran 2.27's code the day after 2.28.0 shipped, and never offered a reload.
  const server = { version: '2.30.0', assets: '2.30.0-e7fabe41297f', instance: 'b' };
  const old = '2.27.0-1234abcd5678';
  assert.equal(staleStart({ page: old, server, fromCache: true }), 'reload');
  assert.equal(staleStart({ page: old, server, fromCache: true, tried: '2.29.0-71214eb7b968' }), 'reload',
    'reloaded for an earlier build: this one is new');
  assert.equal(staleStart({ page: old, server, fromCache: true, tried: server.assets }), 'banner',
    'the reload came back old too: say so, never reload again');
  assert.equal(staleStart({ page: old, server, fromCache: false }), null,
    'a page the server just sent (a dev server whose files changed, a deploy installing)');
  assert.equal(staleStart({ page: server.assets, server, fromCache: true }), null);
  assert.equal(staleStart({ page: '', server, fromCache: true }), null);
  assert.equal(staleStart({ page: old, server: null, fromCache: true }), null);
  assert.equal(fromBrowserCache({ type: 'navigate', transferSize: 0 }), true, 'a restored tab: no bytes came');
  assert.equal(fromBrowserCache({ type: 'back_forward', transferSize: 812 }), true);
  assert.equal(fromBrowserCache({ type: 'navigate', transferSize: 31544 }), false);
  assert.equal(fromBrowserCache({ type: 'reload', transferSize: 31544 }), false);
  assert.equal(fromBrowserCache(undefined), false);
  assert.equal(STALE_RELOAD_KEY, 'sbfsem:stale-reload');
});

test('sizes and durations read in the units people use', () => {
  assert.equal(formatBytes(512), '512 B');
  assert.equal(formatBytes(1536), '1.5 kB');
  assert.equal(formatBytes(4.7 * 1024 ** 3), '4.7 GB');
  assert.equal(formatBytes(65536 * 1024 ** 2), '64.0 GB');
  assert.equal(formatBytes(null), '—');
  assert.equal(formatDuration(42), '42 s');
  assert.equal(formatDuration(3 * 3600 + 120), '3 h 2 min');
  assert.equal(formatDuration(2 * 86400 + 5 * 3600), '2 d 5 h');
  assert.equal(formatDuration(undefined), '—');
});

test('a restart is back only on a new instance, and gives up after its wait', () => {
  assert.equal(restartPhase('old', { instance: 'old' }, 1), 'stopping');
  assert.equal(restartPhase('old', null, 4), 'down');
  assert.equal(restartPhase('old', { instance: 'new' }, 9), 'back');
  assert.equal(restartPhase('old', null, RESTART_WAIT_S), 'timeout');
  assert.equal(restartPhase('old', { instance: 'new' }, RESTART_WAIT_S + 5), 'back', 'back wins over late');
});

test('the server card reads the status the server sends', () => {
  const rows = new Map(serverRows({
    version: '2.7.2', assets: '2.7.2-abc', instance: 'i1', uptime_s: 7260, pid: 42, supervised: true,
    service_memory_bytes: 1553 * 1024 ** 2,
    memory: { neurons_loaded: 342, copies_held: 350, annotations_held: 1234567, meshes_cached: 12,
      mesh_cache_limit: 12, mesh_bytes: 300 * 1024 ** 2 },
    disk_cache: { files: 4012, bytes: 21 * 1024 ** 3, budget_bytes: 64 * 1024 ** 3 },
    pool: { build_processes: 4, pool_running: true, pool_recycles: 1 },
    builds: { running: 1, queued: 2, gate_waits: 3, gate_wait_max_s: 30.2 },
  }));
  assert.match(rows.get('Instance'), /up 2 h 1 min · pid 42 · run by systemd/);
  assert.match(rows.get('Memory'), /1\.5 GB for the service and its build processes/);
  assert.match(rows.get('Cells'), /342 loaded · 350 copies · 1,234,567 annotations/);
  assert.match(rows.get('Surfaces on disk'), /4,012 files · 21\.0 GB of 64\.0 GB/);
  assert.match(rows.get('Build processes'), /4 · running · replaced 1 time for memory/);
  assert.match(rows.get('Builds'), /1 running · 2 queued · 3 waits for memory \(longest 30\.2 s\)/);
  const local = new Map(serverRows({ version: 'v', assets: 'a', instance: 'i', uptime_s: 5, pid: 1,
    supervised: false, service_memory_bytes: null, memory: { process_rss_bytes: 1024 ** 3 },
    disk_cache: null, pool: { build_processes: 0 }, builds: null }));
  assert.match(local.get('Memory'), /1\.0 GB for this process/);
  assert.equal(local.get('Surfaces on disk'), 'no disk cache');
  assert.match(local.get('Build processes'), /none: builds run in the server process/);
  assert.match(local.get('Instance'), /not run by systemd/);
});

// -- the Correction log ------------------------------------------------------

test('the ratio box takes a number within the limits, and refuses what is not one', () => {
  assert.equal(parseRatio('4'), 4);
  assert.equal(parseRatio(' 2.5 '), 2.5);
  assert.equal(parseRatio('6×'), 6);
  assert.equal(parseRatio('0.2'), RATIO_LIMITS.min);
  assert.equal(parseRatio('500'), RATIO_LIMITS.max);
  assert.equal(parseRatio('3', { min: 1, max: 2 }), 2);
  for (const bad of ['', '  ', 'four', null, undefined, 'NaN']) assert.equal(parseRatio(bad), null, String(bad));
  assert.equal(RATIO_LIMITS.fallback, 4);
  assert.equal(groupOf(RATIO_KEY).id, 'correction-log', 'the saved ratio has a group');
});

test('expert render mode is off unless this browser keeps it on, and is listed with what is kept', () => {
  const store = new FakeStorage();
  assert.equal(expertRender(store), false);
  assert.equal(expertRender(null), false);
  assert.equal(expertRender(new BlockedStorage()), false);
  assert.equal(setExpertRender(store, true), true);
  assert.equal(store.getItem(EXPERT_RENDER_KEY), '1');
  assert.equal(expertRender(store), true);
  assert.equal(setExpertRender(store, false), true);
  assert.equal(store.getItem(EXPERT_RENDER_KEY), null, 'off is no entry at all');
  assert.equal(setExpertRender(new BlockedStorage(), true), false);
  assert.equal(groupOf(EXPERT_RENDER_KEY).id, 'expert-render');
  // The hover says both settings.
  assert.match(EXPERT_RENDER_HELP, /^On: render settings are applied verbatim/);
  assert.match(EXPERT_RENDER_HELP, /Off \(the default\)/);
});

test('IPL depth is measured along the normals unless this browser keeps the column', () => {
  // The schema's choices and the app's default (render_schema.py ipl_method, 2026-10-22).
  assert.deepEqual(IPL_METHOD_CHOICES.map(([value]) => value), ['normal', 'column']);
  assert.equal(IPL_METHOD_DEFAULT, 'normal');
  const store = new FakeStorage();
  assert.equal(iplMethod(store), 'normal');
  assert.equal(iplMethod(null), 'normal');
  assert.equal(iplMethod(new BlockedStorage()), 'normal');
  assert.equal(setIplMethod(store, 'column'), true);
  assert.equal(store.getItem(IPL_METHOD_KEY), 'column');
  assert.equal(iplMethod(store), 'column');
  assert.equal(setIplMethod(store, 'normal'), true);
  assert.equal(store.getItem(IPL_METHOD_KEY), null, 'the default is no entry at all');
  // A value an older or newer page left is read as the default, never sent on.
  assert.equal(iplMethod(new FakeStorage({ [IPL_METHOD_KEY]: 'vertical' })), 'normal');
  assert.equal(setIplMethod(new BlockedStorage(), 'column'), false);
  assert.equal(groupOf(IPL_METHOD_KEY).id, 'ipl-method');
  assert.match(IPL_METHOD_HELP, /Along the layers’ normals \(the default\)/);
  assert.match(IPL_METHOD_HELP, /Straight along Z \(MATLAB’s column\)/);
});

test('a ratio is written as the log shows it', () => {
  assert.equal(formatRatio(13.42), '13×');
  assert.equal(formatRatio(4.35), '4.3×');
  assert.equal(formatRatio(4), '4×');
  assert.equal(formatRatio(null), '∞');
});

const LOG = {
  ratio: 4, default_ratio: 4, min_ratio: 1, max_ratio: 50, ratio_sent_to_viking: false,
  cells: [
    { source: 'NeitzInferiorMonkey', neuron_id: 1178, copy_tag: 'curvefit.1', mode: 'curvefit', checked: true,
      note: '', service_version: '1.2.0', stos_group: 'Grid16', n_annotations: 2436, n_moved: 2179,
      n_next_to_wider: 12, pulls: [
        { location_id: 1328721, z: 1160, r_um: 0.737, dx_um: -10.6, dy_um: 0.5, move_um: 10.645,
          neighbor_id: 1557441, neighbor_r_um: 9.887, ratio: 13.42, distance_um: 21.5, frac: 0.495, cos: 1.0,
          moved_with: [1328723] },
      ] },
    { source: 'RC1', neuron_id: 476, copy_tag: 'all.1', mode: 'all', checked: true, note: '',
      service_version: null, n_annotations: 10, n_moved: 9, n_next_to_wider: 1, pulls: [] },
    { source: 'RC1', neuron_id: 943, copy_tag: 'neighbor.1', mode: 'neighbor', checked: false,
      note: 'Not checked: this mode has no curve fit', n_annotations: 0, n_moved: 0, n_next_to_wider: 0, pulls: [] },
  ],
};

test('the log view names each cell with its volume and mode, and keeps the unchecked apart', () => {
  const view = correctionLogView(LOG, { volumeName: (s) => ({ NeitzInferiorMonkey: 'Inferior Monkey' })[s] || s });
  assert.equal(view.ratio, 4);
  assert.equal(view.checked.length, 2);
  const [c1178, c476] = view.checked;
  assert.deepEqual([c1178.volume, c1178.cellId, c1178.mode, c1178.service, c1178.copy],
    ['Inferior Monkey', 1178, 'Curve fit (retired)', '1.2.0', 'curvefit.1']);
  assert.match(c1178.summary, /^1 of the 12 moved annotations next to one 4× as wide or wider was pulled toward it$/);
  const [row] = c1178.rows;
  assert.deepEqual([row.locationId, row.z, row.r, row.move, row.neighborId, row.neighborR, row.ratio, row.frac],
    [1328721, '1160', '0.74', '10.64', 1557441, '9.89', '13×', '0.49']);
  assert.deepEqual(row.movedWith, [1328723]);
  assert.match(row.title, /0\.49 of the way there/);
  assert.equal(c476.mode, 'Field + fit (retired)');
  assert.equal(c476.service, '');
  assert.equal(c476.rows.length, 0);
  assert.match(c476.summary, /^None pulled: 1 moved annotation next to one 4× as wide or wider/);
  assert.deepEqual(view.unchecked.map((c) => [c.cellId, c.mode, c.note]),
    [[943, 'Residual field', 'Not checked: this mode has no curve fit']]);
});

test('an empty or missing log is drawn as nothing to show', () => {
  assert.deepEqual(correctionLogView({ ratio: 6, cells: [] }), { ratio: 6, checked: [], unchecked: [] });
  assert.deepEqual(correctionLogView(null), { ratio: 4, checked: [], unchecked: [] });
});

test('the saved ratio is the box value, or the default when there is none, it is not a number or the store refuses', () => {
  assert.equal(savedRatio(new FakeStorage({ [RATIO_KEY]: '6' })), 6);
  assert.equal(savedRatio(new FakeStorage({ [RATIO_KEY]: '500' })), RATIO_LIMITS.max);
  assert.equal(savedRatio(new FakeStorage({ [RATIO_KEY]: 'four' })), 4);
  assert.equal(savedRatio(new FakeStorage()), 4);
  assert.equal(savedRatio(null), 4);
  assert.equal(savedRatio({ getItem() { throw new Error('SecurityError'); } }), 4);
});

test('a pull in words names what moved with it', () => {
  const [pull] = LOG.cells[0].pulls;
  assert.equal(pullTitle(pull), 'Location 1328721 (r 0.74 µm, section 1160) moved 10.64 µm, cos 1.00 toward '
    + '1557441 (r 9.89 µm, 21.50 µm away): 0.49 of the way there; 1328723 moved with it');
  assert.equal(pullTitle({ ...pull, moved_with: [] }).endsWith('0.49 of the way there'), true);
});

test('a cell panel shows its pulls with a count, and nothing without a checked pull', () => {
  const answer = { ...LOG.cells[0], ratio: 4, ratio_sent_to_viking: false };
  const view = cellPullsView(answer);
  assert.equal(view.count, '1 pulled');
  assert.equal(view.line, 'Curve fit pulled 1 annotation toward one 4× as wide or wider:');
  assert.deepEqual(view.ids.map((i) => i.locationId), [1328721]);
  assert.equal(view.ids[0].title, pullTitle(answer.pulls[0]));
  const two = cellPullsView({ ...answer, ratio: 13.42, pulls: [answer.pulls[0], { ...answer.pulls[0], location_id: 7 }] });
  assert.equal(two.line, 'Curve fit pulled 2 annotations toward one 13× as wide or wider:');
  assert.equal(two.count, '2 pulled');
  assert.equal(cellPullsView({ ...LOG.cells[1], ratio: 4 }), null, 'none pulled');
  assert.equal(cellPullsView({ ...LOG.cells[2], ratio: 4 }), null, 'not checked');
  assert.equal(cellPullsView({ ...answer, checked: false }), null, 'pulls of an unchecked copy are not shown');
  assert.equal(cellPullsView(null), null);
  assert.match(PULLS_HELP, /halfway when its neighbors are a section either side/);
});

// InferiorMonkey c16137's 1337465 under Field + fit, 2026-10-22 (tests/fixtures/correction_outlines_c16137.json.gz).
const OUTLINE = {
  location_id: 1337465, z: 547, r_um: 4.729, dx_um: 0.387, dy_um: -0.43, move_um: 0.5786, n_linked: 2,
  overlap_traced: 0.975, overlap_moved: 0.9522, off_share: 0.2931, neighbor_id: 1337464, neighbor_z: 546,
  neighbor_r_um: 5.107, cos: 0.9987, step_um: 1.1623, overlap_neighbor: 0.9704, overlap_slid: 0.9001, cause: 'shape',
};

test('an outline moved off in words says how far off, toward what, and why', () => {
  assert.equal(outlineTitle(OUTLINE), 'Location 1337465 (r 4.73 µm, section 547) moved 0.58 µm off the 2 outlines '
    + 'linked to it: overlap 0.975 where Viking draws it, 0.952 moved, 0.29 of the way off; toward 1337464 (section 546), '
    + 'whose centroid sits 1.16 µm away though the two overlap 0.970 (0.900 slid by that step): a change of shape, not of place');
  assert.match(outlineTitle({ ...OUTLINE, cause: 'slide', overlap_slid: 0.99 }),
    /toward 1337464 \(section 546, 1\.16 µm away\), which it would overlap 0\.990 slid by that step \(0\.970 as drawn\)$/);
  assert.match(outlineTitle({ ...OUTLINE, cause: 'other', cos: 0.31, n_linked: 1 }),
    /off the outline linked to it: .*toward no linked outline’s centroid \(the nearest in direction, 1337464, is 1\.16 µm away at cos 0\.31\): carried along with the process$/);
  assert.deepEqual(Object.keys(OUTLINE_CAUSES), ['shape', 'slide', 'other']);
});

test('the log lists a cell’s outlines moved off apart from its pulls, with a summary', () => {
  const cell = { ...LOG.cells[0], n_outlines: 180, n_outlines_moved: 50, outline_moves: [OUTLINE] };
  const view = correctionLogView({ ...LOG, cells: [cell, LOG.cells[1]] });
  const [c1178, c476] = view.checked;
  assert.equal(c1178.rows.length, 1, 'the pulls are as before');
  const [row] = c1178.outlines.rows;
  assert.deepEqual([row.locationId, row.z, row.r, row.move, row.overlap, row.off, row.neighborId, row.step, row.cause],
    [1337465, '547', '4.73', '0.58', '0.975 → 0.952', '0.29', 1337464, '1.16', 'shape']);
  assert.equal(row.title, outlineTitle(OUTLINE));
  assert.match(row.causeHelp, /takes in a lobe or the base of a branch/);
  assert.equal(c1178.outlines.summary, '1 of the 50 traced outlines moved by the rule’s distance or more was moved off '
    + 'the outlines linked to it (180 linked in all)');
  // A cell without traced outlines has no outline block at all; one whose outlines all stayed says so.
  assert.deepEqual(c476.outlines, { summary: '', rows: [] });
  const kept = correctionLogView({ ...LOG, cells: [{ ...cell, outline_moves: [] }] }).checked[0].outlines;
  assert.match(kept.summary, /^None moved off: 50 of the 180 linked traced outlines moved/);
});

test('the rule is said with the server’s numbers', () => {
  assert.deepEqual({ ...OUTLINE_RULE }, { min_move_um: 0.25, min_overlap: 0.8, min_off_share: 0.2 });
  assert.match(outlineRuleText(), /0\.25 µm or more, .* at least 80 % of it .* at least 0\.2 of the way off/);
  assert.match(outlineRuleText({ min_move_um: 0.5, min_overlap: 0.9, min_off_share: 0.3 }), /0\.5 µm .* 90 % .* 0\.3 of/);
  assert.match(outlinesHelp(), /Click an ID to select it in the 3D view/);
});

test('a cell panel shows its outlines moved off after its pulls, the first few, and how many more', () => {
  const answer = { ...LOG.cells[0], ratio: 4, outline_moves: [OUTLINE], outline_rule: OUTLINE_RULE };
  const view = cellPullsView(answer);
  assert.equal(view.count, '1 pulled, 1 off');
  assert.equal(view.outlines.line, 'Curve fit moved 1 traced outline off the outlines linked to it:');
  assert.deepEqual(view.outlines.ids, [{ locationId: 1337465, title: outlineTitle(OUTLINE) }]);
  assert.equal(view.outlines.more, 0);
  const many = Array.from({ length: OUTLINE_IDS_SHOWN + 3 }, (_, i) => ({ ...OUTLINE, location_id: 100 + i }));
  const only = cellPullsView({ ...LOG.cells[1], ratio: 4, outline_moves: many });
  assert.equal(only.count, `${many.length} off`);
  assert.equal(only.line, '', 'no pulls: no pulls line');
  assert.deepEqual(only.ids, []);
  assert.equal(only.outlines.line, `Curve fit moved ${many.length} traced outlines off the outlines linked to them:`);
  assert.equal(only.outlines.ids.length, OUTLINE_IDS_SHOWN);
  assert.equal(only.outlines.more, 3);
  assert.equal(cellPullsView({ ...answer, checked: false }), null, 'nothing from an unchecked copy');
});

// -- the Volumes card ----------------------------------------------------------

/** /api/volumes rows as the server answers them (2026-10-30), Inferior, Nasal, RC1 and the demo. */
const VOLUMES = [
  { name: 'NeitzInferiorMonkey', display_name: 'Inferior Monkey', viking_name: 'InferiorMonkey', abbrev: 'i',
    lab: 'Neitz', animal: 'monkey', is_odata: true, has_boundary: true, has_cones: true, has_custom_transform: true,
    n_sections: 1893, volume_scale: [7.5, 7.5, 90], service_root: 'https://websvc.codepharm.net/NeitzInferiorMonkey/OData/',
    has_transforms: true, default_correction: 'neighbor', default_registration: true },
  { name: 'NeitzNasalMonkey', display_name: 'Nasal Monkey', viking_name: 'NM', abbrev: 'n', lab: 'Neitz', animal: 'monkey',
    is_odata: true, has_boundary: true, has_cones: false, has_custom_transform: true, n_sections: 2354,
    volume_scale: [5, 5, 50], has_transforms: false, default_correction: 'neighbor', default_registration: true },
  { name: 'RC1', display_name: 'RC1', viking_name: 'RC1', abbrev: 'r', lab: 'Marc', animal: 'rabbit', is_odata: true,
    has_boundary: false, has_cones: false, has_custom_transform: false, n_sections: null, volume_scale: [2.176, 2.176, 70],
    has_transforms: false, default_correction: 'off', default_registration: true },
  { name: 'DemoVolume', display_name: 'Demo Volume', viking_name: null, is_odata: false, volume_scale: [7.5, 7.5, 90] },
];
const INFERIOR_FACTS = {
  name: 'NeitzInferiorMonkey', scale_nm: [7.5, 7.5, 90], scale_from: 'viking', volume_name: 'InferiorMonkey',
  stos_group: 'SliceToVolume1', built_utc: '2026-10-28T02:13:52.298591Z', damaged_listed: true,
  damaged_z: [396, ...Array.from({ length: 21 }, (_, i) => 915 + i)], damaged_note: '',
};

test('the Volumes card has a row per volume the page can open, a cell per column', () => {
  const rows = volumeRows(VOLUMES);
  assert.deepEqual(rows.map((r) => r.name), ['NeitzInferiorMonkey', 'NeitzNasalMonkey', 'RC1'], 'the demo is not offered');
  for (const row of rows) assert.equal(row.cells.length, VOLUME_COLUMNS.length);
  const col = (name) => VOLUME_COLUMNS.findIndex(([n]) => n === name);
  const [inf, nasal, rc1] = rows.map((r) => Object.fromEntries(VOLUME_COLUMNS.map(([n], i) => [n, r.cells[i]])));
  assert.ok(col('Damaged sections') > 0 && col('IPL') > 0);
  assert.equal(inf.Volume.text, 'Inferior Monkey');
  assert.match(inf.Volume.title, /^NeitzInferiorMonkey in the API and saved files; “i” is its MATLAB short name\nhttps:/);
  assert.equal(nasal.Viking.text, 'NM');
  assert.equal(rc1.Organization.text, 'Marc · rabbit');
  // Before Viking answers, the stored scale, and the title says so.
  assert.deepEqual([inf['Pixel nm'].text, inf['Section nm'].text], ['7.5', '90']);
  assert.equal(rc1['Pixel nm'].text, '2.176');
  assert.match(inf['Pixel nm'].title, /stored scale, while Viking is asked/);
  assert.equal(inf.Sections.text, '1,893');
  assert.equal(rc1.Sections.text, '—');
  assert.deepEqual([inf.Transforms.text, nasal.Transforms.text], ['Read, on', 'Not read']);
  assert.deepEqual([inf.Correction.text, rc1.Correction.text], ['Residual field', 'None']);
  assert.deepEqual([inf['Damaged sections'].text, inf.IPL.text, rc1.IPL.text], ['…', 'Measure', 'No markers']);
  assert.ok(inf.IPL.measure && !rc1.IPL.measure);
  assert.deepEqual([inf.Cones.text, nasal.Cones.text, nasal['Custom XY'].text, rc1['Custom XY'].text], ['Yes', '—', 'Yes', '—']);
});

test('the Organization is Viking\'s where the server has it, the volume table\'s where not', () => {
  const answer = VOLUMES.map((v) => (v.name === 'RC1'
    ? { ...v, organization: 'Jones Lab', organization_from: 'viking' }
    : { ...v, organization: v.lab ?? null, organization_from: v.lab ? 'table' : null }));
  const col = VOLUME_COLUMNS.findIndex(([n]) => n === 'Organization');
  const [inf, , rc1] = volumeRows(answer).map((r) => r.cells[col]);
  assert.equal(rc1.text, 'Jones Lab · rabbit');
  assert.equal(rc1.title, 'From Viking’s Identity Server: the organizational unit of its volume tree that holds RC1'
    + '\nThis server’s volume table says Marc');
  assert.equal(inf.text, 'Neitz · monkey');
  assert.match(inf.title, /^From this server’s volume table: no Viking volume tree read here has listed/);
  const same = organizationCell({ ...answer[0], organization: 'Neitz', organization_from: 'viking' });
  assert.doesNotMatch(same.title, /volume table says/, 'no second name when the two agree');
  assert.deepEqual(organizationCell({ name: 'DemoVolume', animal: null }), { text: '—' });
});

test('a volume\'s facts give its scale, where it came from, and its damaged sections', () => {
  const facts = {
    NeitzInferiorMonkey: INFERIOR_FACTS,
    NeitzNasalMonkey: { scale_nm: [5, 5, 50], scale_from: 'stored', damaged_listed: false, damaged_note: 'x' },
    RC1: { scale_nm: [2.2, 2.176, 70], scale_from: 'fallback', damaged_listed: false,
      damaged_note: 'No damaged sections listed for RC1' },
  };
  const [inf, nasal, rc1] = volumeRows(VOLUMES, { facts });
  assert.equal(inf.cells[3].title, 'Viking’s Scale, as a load reads it');
  assert.match(nasal.cells[3].title, /not asked of Viking/);
  assert.deepEqual([rc1.cells[3].text, rc1.cells[3].class], ['2.2 × 2.176', 'num muted'], 'a fallback is muted');
  assert.match(rc1.cells[3].title, /did not answer/);
  assert.deepEqual(inf.cells[8], {
    text: '22 · 396, 915–935', class: 'settings-damaged',
    title: '22 damaged sections: 396, 915–935\nFrom Viking’s correction set SliceToVolume1 for InferiorMonkey, '
      + 'built 2026-10-28 02:13 UTC',
  });
  assert.deepEqual(rc1.cells[8], { text: '—', title: 'No damaged sections listed for RC1' });
  // A server that did not answer: the stored scale, muted, and why.
  const [failed] = volumeRows(VOLUMES, { facts: { NeitzInferiorMonkey: { error: 'HTTP 502' } } });
  assert.equal(failed.cells[3].text, '7.5');
  assert.equal(failed.cells[3].class, 'num muted');
  assert.deepEqual(failed.cells[8], { text: '—', title: 'No answer: HTTP 502' });
});

test('a long damaged list is cut between runs, the whole of it in the title', () => {
  const zs = Array.from({ length: 40 }, (_, i) => 10 + i * 7);
  const cell = damagedCell({ damaged_listed: true, damaged_z: zs, stos_group: null });
  assert.ok(cell.text.startsWith('40 · 10, 17, 24, '));
  assert.ok(cell.text.endsWith(', …'));
  assert.ok(cell.text.length <= '40 · '.length + 30 + 3);
  assert.equal(cell.title, `40 damaged sections: ${zs.join(', ')}`);
  assert.deepEqual(damagedCell(null), { text: '…', title: 'Asking Viking' });
});

test('the IPL cell: a button to measure it, then its median along the normals', () => {
  const inf = VOLUMES[0];
  assert.deepEqual(iplCell(inf, { asking: true }), { text: '…', title: 'Measuring' });
  const failed = iplCell(inf, { error: new Error('HTTP 500') });
  assert.deepEqual([failed.text, failed.measure, failed.title], ['Try again', true, 'Not measured: HTTP 500']);
  const answer = { normal_um: { median: 33.04, p5: 28.1, p95: 37.66 }, column_over_normal: { median: 1.0412, max: 1.2 } };
  assert.deepEqual(iplCell(inf, { answer }), {
    text: '33.0 µm', class: 'num',
    title: '33.0 µm along the layers’ normals (median); 28.1 to 37.7 µm for 90 % of it; '
      + 'along Z it reads 4.1 % thicker at the median',
  });
  assert.equal(iplCell(inf, { answer: { normal_um: { median: null } } }).text, '—');
});

test('the Volumes card says which volumes start with Flip Z on', () => {
  const rc2 = { name: 'RC2', display_name: 'RC2', viking_name: 'RC2', lab: 'Marc', animal: 'rabbit', is_odata: true,
    has_boundary: true, volume_scale: [2.176, 2.176, 70], has_transforms: false, default_correction: 'neighbor',
    default_registration: true, display_defaults: { flip_z: true } };
  const inferior = { ...VOLUMES[0], display_defaults: { flip_z: false } };
  const col = VOLUME_COLUMNS.findIndex(([n]) => n === 'Flip Z');
  assert.ok(col > 0, 'a Flip Z column');
  assert.match(VOLUME_COLUMNS[col][1], /kept per volume/);
  const [inf, r2, old] = volumeRows([inferior, rc2, VOLUMES[2]]).map((r) => r.cells[col]);
  assert.equal(r2.text, 'On');
  assert.match(r2.title, /starts this volume with Flip Z on, until you set it by hand/);
  assert.equal(inf.text, '—');
  assert.equal(old.text, '—', 'a server that lists no defaults: off');
  for (const row of volumeRows([inferior, rc2])) assert.equal(row.cells.length, VOLUME_COLUMNS.length);
});

const SETTINGS = {
  volumes: {
    NeitzInferiorMonkey: {
      values: { flip_z: false, default_correction: 'off', default_registration: true, note: 'Cut 2019' },
      builtin: { flip_z: false, default_correction: 'neighbor', default_registration: true, note: '' },
      changed: {
        default_correction: { value: 'off', by: 'reviewer', at: '2026-12-08T19:04:05Z' },
        note: { value: 'Cut 2019', by: 'jkuchen', at: '2026-12-08T19:05:00Z' },
      },
      editable: true, right: 'Review', inert: {},
    },
    NeitzNasalMonkey: {
      values: { flip_z: false, default_correction: 'neighbor', default_registration: true, note: '' },
      builtin: { flip_z: false, default_correction: 'neighbor', default_registration: true, note: '' },
      changed: {}, editable: true, right: 'site admin',
      inert: { default_registration: 'Its section transforms are not read here' },
    },
    RC1: { values: {}, builtin: {}, changed: {}, editable: false, right: null, inert: {} },
  },
  history: [
    { at: '2026-12-08T19:05:00Z', user: 'jkuchen', right: 'site admin', volume: 'NeitzInferiorMonkey',
      key: 'note', old: '', new: 'Cut 2019' },
    { at: '2026-12-08T19:04:05Z', user: 'reviewer', right: 'Review', volume: 'NeitzInferiorMonkey',
      key: 'default_correction', old: 'neighbor', new: 'off' },
  ],
};

test('every changeable column is a column, and a note has its own', () => {
  const names = VOLUME_COLUMNS.map(([n]) => n);
  for (const name of Object.keys(VOLUME_EDITS)) assert.ok(names.includes(name), name);
  assert.deepEqual(Object.values(VOLUME_EDITS).map((e) => e.key).sort(),
    ['default_correction', 'default_registration', 'flip_z', 'note']);
  const col = names.indexOf('Note');
  const [inf, nasal] = volumeRows([{ ...VOLUMES[0], note: 'Cut 2019' }, VOLUMES[1]]);
  assert.deepEqual(inf.cells[col], { text: 'Cut 2019', class: 'settings-volume-note', title: 'Cut 2019' });
  assert.deepEqual(nasal.cells[col], { text: '—' });
});

test('a changed default is marked with who set it and what is built in', () => {
  const inferior = { ...VOLUMES[0], default_correction: 'off', note: 'Cut 2019' };
  const [inf, nasal, rc1] = volumeRows([inferior, VOLUMES[1], VOLUMES[2]], { settings: SETTINGS });
  const at = (row, name) => row.cells[VOLUME_COLUMNS.findIndex(([n]) => n === name)];
  const correction = at(inf, 'Correction');
  assert.equal(correction.text, 'None');
  assert.equal(correction.class, 'settings-changed');
  assert.match(correction.title, /\nSet by reviewer on 2026-12-08 19:04 UTC for everyone; built in: Residual field$/);
  assert.equal(at(inf, 'Note').class, 'settings-volume-note settings-changed');
  assert.ok(!at(inf, 'Flip Z').class, 'what was not changed is not marked');
  // A Reviewer's rows say what each changeable column sets; a reader's do not.
  assert.deepEqual([inf.editable, nasal.editable, rc1.editable], [true, true, false]);
  assert.deepEqual({ ...correction.edit, choices: undefined }, {
    ...VOLUME_EDITS.Correction, choices: undefined, value: 'off', changed: true, builtin: 'neighbor', inert: '' });
  assert.equal(at(nasal, 'Transforms').edit.inert, 'Its section transforms are not read here');
  assert.equal(at(nasal, 'Flip Z').edit.changed, false);
  assert.ok(rc1.cells.every((c) => !c.edit));
  // An older server sends no settings: the card is as it was.
  assert.ok(volumeRows(VOLUMES).every((row) => !row.editable && row.cells.every((c) => !c.edit)));
});

test('a setting and the change history read in words', () => {
  assert.deepEqual(
    [settingText('flip_z', true), settingText('default_registration', false), settingText('default_correction', 'off'),
      settingText('default_correction', 'neighbor'), settingText('note', ''), settingText('note', 'x')],
    ['On', 'Off', 'None', 'Residual field', '(none)', '“x”']);
  assert.equal(changedTitle('flip_z', null, false), '');
  assert.deepEqual(historyRows(SETTINGS.history, { volumeName: (s) => (s === 'NeitzInferiorMonkey' ? 'Inferior Monkey' : s) }), [
    { when: '2026-12-08 19:05 UTC', who: 'jkuchen', right: 'site admin', volume: 'Inferior Monkey', setting: 'Note',
      from: '(none)', to: '“Cut 2019”' },
    { when: '2026-12-08 19:04 UTC', who: 'reviewer', right: 'Review', volume: 'Inferior Monkey', setting: 'Correction',
      from: 'Residual field', to: 'None' },
  ]);
  assert.deepEqual(historyRows(undefined), []);
});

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
