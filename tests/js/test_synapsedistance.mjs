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
  referenceText, summaryRows, DEFAULT_SETTINGS,
} = await import(pathToFileURL(path.join(jsDir, 'synapsedistance.js')).href);

const cases = [];
const test = (name, fn) => cases.push([name, fn]);

test('the menus name what the server takes', () => {
  assert.deepEqual(MEASURES.map((m) => m[0]), ['path', 'path_smoothed', 'radial', 'straight']);
  assert.deepEqual(GROUPINGS.map((g) => g[0]).sort(),
    ['partner', 'partner_class', 'type', 'type_partner', 'type_partner_class']);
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
