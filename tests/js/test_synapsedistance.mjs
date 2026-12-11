// The Synapse distance card's decisions (static/js/synapsedistance.js): the
// typed Location IDs, the points every request names, the point shown, the
// query and the words.  There is no JS runner in this repo: run it with
//
//     node tests/js/test_synapsedistance.mjs
//
// It prints one line per case and exits non-zero if any failed.  Dependency free.

import assert from 'node:assert/strict';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const jsDir = process.env.SBFSEM_JS_DIR
  || path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..',
    'src', 'sbfsem_web', 'static', 'js');
const {
  MEASURES, GROUPINGS, POINTS, parseLocationIds, referenceParam, shownPoint, distanceQuery,
  referenceText, summaryRows, DEFAULT_SETTINGS, parseGroups, idsInCell, normalizeHex, describeParsed,
  loadGroupsText, storeGroupsText, loadColors, storeColors, distanceBody, matchLines, GROUPS_KEY, COLORS_KEY,
} = await import(pathToFileURL(path.join(jsDir, 'synapsedistance.js')).href);

const cases = [];
const test = (name, fn) => cases.push([name, fn]);

test('the menus name what the server takes', () => {
  assert.deepEqual(MEASURES.map((m) => m[0]), ['path', 'path_smoothed', 'radial', 'straight']);
  assert.deepEqual(GROUPINGS.map((g) => g[0]).sort(),
    ['group', 'partner', 'partner_class', 'type', 'type_partner', 'type_partner_class']);
  assert.deepEqual(POINTS.map((p) => p[0]), ['soma', 'first_branch', 'location']);
  for (const [, , help] of MEASURES) assert.ok(help.length > 40);
});

test('Location IDs are read from whatever separates them, once each, ten at most', () => {
  assert.deepEqual(parseLocationIds('899128, 1164296 899128;12'), [899128, 1164296, 12]);
  assert.deepEqual(parseLocationIds(''), []);
  assert.deepEqual(parseLocationIds('Location 0 and -5'), [5]);
  assert.equal(parseLocationIds(Array.from({ length: 20 }, (_, i) => i + 1).join(' ')).length, 10);
});

test('every request names the soma and the first branch point, then the typed IDs', () => {
  assert.equal(referenceParam([]), 'soma,first_branch');
  assert.equal(referenceParam([899128]), 'soma,first_branch,899128');
});

test('the point shown follows the menu, a missing ID falling back to the branch point', () => {
  assert.equal(shownPoint('soma'), 'soma');
  assert.equal(shownPoint('first_branch'), 'first_branch');
  assert.equal(shownPoint('location', [42, 7]), '42');
  assert.equal(shownPoint('location', []), 'first_branch');
});

test('the query is the server\'s names, segment placement, at the point shown', () => {
  const q = distanceQuery({
    point: 'location', locationIds: [1164296], metric: 'radial', groupBy: 'type_partner',
    downstreamOnly: false, minBranchUm: 2.5,
  });
  assert.deepEqual(q, {
    reference: 'soma,first_branch,1164296', placement: 'segment', metric: 'radial',
    group_by: 'type_partner', at: '1164296', downstream_only: 'false', min_branch_um: 2.5,
  });
  assert.equal(distanceQuery({ point: 'soma', locationIds: [], metric: 'path', groupBy: 'type',
    downstreamOnly: true, minBranchUm: 5 }, '899128').at, '899128');
});

test('the card opens on the smoothed path from the first branch point', () => {
  // 2.53.1: the raw path counts section-to-section jitter as length.
  assert.equal(DEFAULT_SETTINGS.metric, 'path_smoothed');
  assert.equal(DEFAULT_SETTINGS.point, 'first_branch');
  const q = distanceQuery({ ...DEFAULT_SETTINGS, locationIds: [] });
  assert.equal(q.metric, 'path_smoothed');
  assert.equal(q.at, 'first_branch');
  assert.ok(MEASURES.some((m) => m[0] === DEFAULT_SETTINGS.metric));
});

test('a reference names its volume with its Location ID', () => {
  const branch = {
    kind: 'first_branch', name: 'First branch point', location_id: 899128, section: 912,
    path_from_soma_um: 58.28, children: [{ location_id: 1, cable_um: 174.7, synapses: 72 },
      { location_id: 2, cable_um: 103.3, synapses: 36 }],
  };
  assert.equal(referenceText(branch, 'Inferior Monkey'),
    'First branch point: Inferior Monkey Location 899128, section 912, 58.3 µm along the skeleton '
    + 'from the soma; its branches 174.7 µm (72 synapses), 103.3 µm (36 synapses).');
  const soma = { kind: 'soma', name: 'Soma', location_id: 1504090, section: 1330, path_from_soma_um: 0 };
  assert.equal(referenceText(soma, 'Inferior Monkey'), 'Soma: Inferior Monkey Location 1504090, section 1330.');
  const picked = { kind: 'location', name: 'Location 7', location_id: 7, section: 3, path_from_soma_um: null };
  assert.equal(referenceText(picked, 'RC2'), 'Picked point: RC2 Location 7, section 3.');
});

test('summary rows: median, quartiles and range to 0.1 µm, a dash for nothing', () => {
  assert.deepEqual(summaryRows([
    { group: 'Ribbon output', n: 65, median: 71.43, q25: 35.8, q75: 78.1, min: 4.3, max: 89 },
    { group: 'Unknown', n: 0, median: null, q25: null, q75: null, min: null, max: null },
  ]), [
    ['Ribbon output', '65', '71.4', '35.8–78.1', '4.3–89.0'],
    ['Unknown', '0', '—', '—–—', '—–—'],
  ]);
});

/** A stand-in for localStorage. */
function memoryStore() {
  const data = new Map();
  return {
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => data.set(k, String(v)),
    removeItem: (k) => data.delete(k),
    data,
  };
}

test('a cell of IDs: several per cell, Excel\'s thousands comma, a leading c; anything else is not IDs', () => {
  assert.deepEqual(idsInCell('19236'), [19236]);
  assert.deepEqual(idsInCell(' 19236 19238; 19240, 19242 '), [19236, 19238, 19240, 19242]);
  assert.deepEqual(idsInCell('19,235'), [19235]);
  assert.deepEqual(idsInCell('1,234,567'), [1234567]);
  assert.deepEqual(idsInCell('c19235'), [19235]);
  for (const text of ['SAC', 'SAC 1', '', '#ff0000', '12.5', '-3']) assert.equal(idsInCell(text), null, text);
});

test('colors are #rrggbb, three digits doubled, the # optional', () => {
  assert.equal(normalizeHex('#ABC'), '#aabbcc');
  assert.equal(normalizeHex('1f77b4'), '#1f77b4');
  assert.equal(normalizeHex(' #1F77B4 '), '#1f77b4');
  for (const text of ['red', '#12345', '#ggg', '', null]) assert.equal(normalizeHex(text), null);
});

test('a paste with one row per ID: a header skipped, names merged, a color cell kept', () => {
  const parsed = parseGroups('Group\tSynapse ID\nSAC\t19236\nwf AC\t19240\t#123\nSAC\t19238\nSAC\t19236\n');
  assert.equal(parsed.layout, 'rows');
  assert.deepEqual(parsed.problems, []);
  assert.deepEqual(parsed.groups, [
    { name: 'SAC', ids: [19236, 19238], color: null },
    { name: 'wf AC', ids: [19240], color: '#112233' },
  ]);
  assert.match(describeParsed(parsed), /^2 groups, 3 IDs \(read as one row per ID or group\): SAC \(2\), wf AC \(1\)\.$/);
  // Windows line ends, and "Name: IDs" lines typed by hand.
  assert.deepEqual(parseGroups('SAC\t1\r\nAII\t2 3\r\n').groups.map((g) => g.ids), [[1], [2, 3]]);
  assert.deepEqual(parseGroups('SAC: 1, 2, 3\nAII: 4').groups,
    [{ name: 'SAC', ids: [1, 2, 3], color: null }, { name: 'AII', ids: [4], color: null }]);
});

test('a paste with one column per group: names on top, IDs below, a color under a name', () => {
  const parsed = parseGroups('SAC\twf AC\tAII\n#d62728\t\t\n19236\t19240\t\n19238\t\t\n');
  assert.equal(parsed.layout, 'columns');
  assert.deepEqual(parsed.groups, [
    { name: 'SAC', ids: [19236, 19238], color: '#d62728' },
    { name: 'wf AC', ids: [19240], color: null },
    { name: 'AII', ids: [], color: null },   // a name with nothing under it is still a group
  ]);
  // One column, no tabs: the name, then an ID a line.
  assert.deepEqual(parseGroups('SAC\n1\n2\n').groups, [{ name: 'SAC', ids: [1, 2], color: null }]);
});

test('a paste that cannot be read says which line', () => {
  assert.match(parseGroups('1\n2').problems[0], /No group names/);
  const rows = parseGroups('Group\tID\nSAC\t1\n\t2\nAII\tnotes\n');
  assert.deepEqual(rows.groups, [{ name: 'SAC', ids: [1], color: null }]);
  assert.deepEqual(rows.problems, ['Line 3: no group name before the IDs.', 'Line 4: no IDs after "AII".']);
  assert.deepEqual(parseGroups('').groups, []);
  assert.equal(describeParsed(parseGroups('')), 'No groups yet.');
  const many = Array.from({ length: 201 }, (_, k) => `g${k}\t${k + 1}`).join('\n');
  assert.match(parseGroups(many).problems.at(-1), /201 groups: at most 200/);
});

test('the pastes are kept per cell, the last 50; the colors per volume', () => {
  const store = memoryStore();
  assert.equal(loadGroupsText(store, 'i', 21768), '');
  storeGroupsText(store, 'i', 21768, 'SAC\t1');
  assert.equal(loadGroupsText(store, 'i', 21768), 'SAC\t1');
  assert.equal(loadGroupsText(store, 'i', 19235), '');
  storeGroupsText(store, 'i', 21768, '  ');   // emptied: forgotten
  assert.equal(JSON.parse(store.getItem(GROUPS_KEY))['i:21768'], undefined);
  for (let k = 0; k < 55; k += 1) storeGroupsText(store, 'i', k, `g\t${k + 1}`);
  const kept = Object.keys(JSON.parse(store.getItem(GROUPS_KEY)));
  assert.equal(kept.length, 50);
  assert.equal(kept[0], 'i:5');

  storeColors(store, 'i', { SAC: '#ABC', 'wf AC': '1f77b4' });
  storeColors(store, 'r', { SAC: '#000000' });
  assert.deepEqual(loadColors(store, 'i'), { SAC: '#aabbcc', 'wf AC': '#1f77b4' });
  storeColors(store, 'i', { SAC: null, bad: 'red' });
  assert.deepEqual(loadColors(store, 'i'), { 'wf AC': '#1f77b4' });
  assert.deepEqual(loadColors(store, 'r'), { SAC: '#000000' });
  // A broken store reads as empty, and no storage at all is no error.
  store.setItem(COLORS_KEY, '{oops');
  assert.deepEqual(loadColors(store, 'i'), {});
  assert.deepEqual(loadColors(null, 'i'), {});
  assert.equal(storeColors(null, 'i', { SAC: '#000' }), false);
});

test('the body: typed settings, the groups only when grouping by them, the colors', () => {
  const groups = [{ name: 'SAC', ids: [1, 2], color: '#ff0000' }];
  const settings = { ...DEFAULT_SETTINGS, locationIds: [], groupBy: 'group', showUngrouped: true };
  const body = distanceBody(settings, { groups, colors: { SAC: '#ff0000' } });
  assert.deepEqual(body, {
    reference: 'soma,first_branch', placement: 'segment', metric: 'path_smoothed', group_by: 'group',
    at: 'first_branch', downstream_only: true, min_branch_um: 5, figures: true,
    groups: [{ name: 'SAC', ids: [1, 2] }], colors: { SAC: '#ff0000' }, show_ungrouped: true,
  });
  const byType = distanceBody({ ...settings, groupBy: 'type' }, { at: '899128', groups, figures: false });
  assert.deepEqual([byType.groups, byType.at, byType.figures], [[], '899128', false]);
});

test('what the groups matched, in words', () => {
  assert.deepEqual(matchLines({ named_groups: [] }), []);
  const lines = matchLines({
    neuron_id: 21768, show_ungrouped: false, n_before_point: 1, n_in_several: 3, n_ungrouped: 12,
    ids_not_found: [5, 6],
    named_groups: [{ ids: 10, synapse_ids: 8, partner_ids: 1 }, { ids: 4, synapse_ids: 4, partner_ids: 0 }],
  });
  assert.equal(lines[0], 'Your groups hold 14 IDs: 12 synapses of c21768 and 1 partner cell '
    + '(a partner cell brings in every synapse of c21768 linked to it).');
  assert.match(lines[1], /^Not found on c21768: 5, 6\./);
  assert.match(lines[2], /^1 synapse is in your groups but before the point/);
  assert.match(lines[3], /^3 synapses are in more than one group/);
  assert.equal(lines[4], '12 synapses are in none of your groups.');
});

let failed = 0;
for (const [name, fn] of cases) {
  try {
    await fn();
    console.log(`ok   ${name}`);
  } catch (error) {
    failed += 1;
    console.log(`FAIL ${name}\n     ${error.message.split('\n').join('\n     ')}`);
  }
}
if (failed) {
  console.log(`${failed} of ${cases.length} failed`);
  process.exit(1);
}
console.log(`${cases.length} passed`);
