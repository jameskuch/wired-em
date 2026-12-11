// The "Synapse distance" card on the Analyses tab: how far each synapse of the
// cell is from its soma, the first branch point of its arbor, or an annotation
// a person picks, grouped by synapse type and by the partner's label, as a box
// plot (Patterson et al. 2022, Fig. 2C), a top-down view, and a table.
// Asked for in the lab on 2026-12-10 (Inferior c21768 and c19235); a person's
// own groups, pasted from a spreadsheet, and a color for every group since
// 2.54.0 (the partner labels are too uneven to group a paper's cells by).
//
// The decisions are pure and exported, so node can test them; the card itself
// is `fillSynapseDistanceCard`.

/** The measures, as the server names them, with what the page calls them. */
export const MEASURES = [
  ['path', 'Along the skeleton',
    'From the point to each synapse along the traced skeleton (the straight links between linked '
    + 'annotations, in 3-D). Section-to-section jitter in X and Y adds length: on Inferior c21768 the '
    + 'axon measures 58 µm with the section correction and 98 µm without it.'],
  ['path_smoothed', 'Along the skeleton, smoothed',
    'The same path with each link measured after X and Y are averaged over 5 annotations on either '
    + 'side along unbranched runs (branch points, tips and Z kept). It takes out most of the jitter: '
    + 'with or without the section correction, a synapse\'s distance changes by about 0.3 µm, '
    + 'against 4 to 7 µm unsmoothed. Nothing is drawn at the smoothed positions.'],
  ['radial', 'Radial, in the section plane',
    'A straight line in X and Y from the point to the synapse, Z ignored: the "radial distance" of '
    + 'Patterson et al. 2022 (Fig. 2C, 3B-C). From a branch point at the foot of an axon that runs '
    + 'along Z, it is the sideways distance from that axon.'],
  ['straight', 'Straight line, 3-D',
    'A straight line in 3-D from the point to the synapse (MATLAB getSynapseSomaDistance).'],
];

export const GROUPINGS = [
  ['type', 'Synapse type'],
  ['type_partner_class', 'Synapse type and partner class'],
  ['type_partner', 'Synapse type and partner label'],
  ['partner_class', 'Partner class'],
  ['partner', 'Partner label'],
  ['group', 'My groups (pasted)'],
];

/** Where this browser keeps the pasted groups (per volume and cell) and the colors (per volume). */
export const GROUPS_KEY = 'sbfsem:synapse-groups';
export const COLORS_KEY = 'sbfsem:synapse-colors';
/** At most this many groups and IDs in all, as the server takes them; this many cells' pastes kept. */
export const MAX_GROUPS = 200;
export const MAX_GROUP_IDS = 20000;
const KEPT_PASTES = 50;

/** The three kinds of point, in the order the menu lists them. */
export const POINTS = [
  ['soma', 'Soma'],
  ['first_branch', 'First branch point'],
  ['location', 'Location ID…'],
];

/** The Location IDs typed in a box: digits, separated by anything else; at most ten. */
export function parseLocationIds(text) {
  const ids = [];
  for (const piece of String(text ?? '').split(/[^0-9]+/)) {
    if (!piece) continue;
    const id = Number(piece);
    if (Number.isSafeInteger(id) && id > 0 && !ids.includes(id)) ids.push(id);
  }
  return ids.slice(0, 10);
}

/**
 * The points every request names: always the soma and the first branch point,
 * so the table holds both, and the typed Location IDs after them.
 */
export function referenceParam(locationIds = []) {
  return ['soma', 'first_branch', ...locationIds].join(',');
}

/**
 * The point the figures and groups are for, as the server's `at` names it:
 * `soma`, `first_branch`, or the first typed Location ID.  A Location ID chosen
 * with none typed falls back to the first branch point.
 */
export function shownPoint(point, locationIds = []) {
  if (point === 'location') return locationIds.length ? String(locationIds[0]) : 'first_branch';
  return point === 'soma' ? 'soma' : 'first_branch';
}

/** The query every request of the card sends (the server's names). */
export function distanceQuery(settings, at = shownPoint(settings.point, settings.locationIds)) {
  return {
    reference: referenceParam(settings.locationIds),
    placement: 'segment',
    metric: settings.metric,
    group_by: settings.groupBy,
    at,
    downstream_only: settings.downstreamOnly ? 'true' : 'false',
    min_branch_um: settings.minBranchUm,
  };
}

const num = (v, digits = 1) => (v == null || Number.isNaN(v) ? '—' : Number(v).toFixed(digits));

const HEX = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i;

/** A color typed as `#abc`, `abc`, `#aabbcc` or `aabbcc`, as `#aabbcc`; null when it is not one. */
export function normalizeHex(text) {
  const match = HEX.exec(String(text ?? '').trim());
  if (!match) return null;
  const digits = match[1].length === 3 ? [...match[1]].map((c) => c + c).join('') : match[1];
  return `#${digits.toLowerCase()}`;
}

/**
 * The Structure IDs in one spreadsheet cell, or null when it holds anything
 * else.  Several IDs may share a cell (spaces, semicolons, or a comma and a
 * space between them); `19,235` is one number with Excel's thousands comma;
 * a leading `c` (c19235) is allowed.
 */
export function idsInCell(cell) {
  const text = String(cell ?? '').trim();
  if (!text) return null;
  if (/^\d{1,3}(,\d{3})+$/.test(text)) return [Number(text.replace(/,/g, ''))];
  const pieces = text.split(/[\s;]+|,\s*/).filter(Boolean);
  if (!pieces.length || !pieces.every((p) => /^[cC]?\d{1,12}$/.test(p))) return null;
  return pieces.map((p) => Number(p.replace(/^[cC]/, '')));
}

const cellKind = (cell) => {
  if (!cell) return 'empty';
  if (/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(cell)) return 'color';
  return idsInCell(cell) ? 'ids' : 'text';
};

/**
 * Groups pasted from a spreadsheet (cells separated by tabs) or typed, in
 * either layout, told apart by what the cells hold:
 *
 * - **one column per group**: the names across the first row, the IDs below
 *   each (a `#rrggbb` cell in a column is its color);
 * - **one row per ID** (or per group): the name, then one or more IDs, then
 *   optionally a `#rrggbb` color; a first row with no IDs is a header.
 *   `Name: 1, 2, 3` lines are rows too.
 *
 * A name given twice is one group; each ID is kept once per group.  Returns
 * `{ groups: [{ name, ids, color }], layout: 'columns' | 'rows' | '', problems }`.
 */
export function parseGroups(text) {
  const lines = String(text ?? '').replace(/\r\n?/g, '\n').split('\n');
  let rows;
  if (lines.some((line) => line.includes('\t'))) {
    rows = lines.map((line) => line.split('\t').map((c) => c.trim()));
  } else if (lines.some((line) => line.includes(':'))) {
    rows = lines.map((line) => {
      const k = line.indexOf(':');
      return k < 0 ? [line.trim()] : [line.slice(0, k).trim(), line.slice(k + 1).trim()];
    });
  } else {
    rows = lines.map((line) => [line.trim()]);
  }
  const numbered = rows.map((cells, k) => ({ cells, line: k + 1 }))
    .filter(({ cells }) => cells.some(Boolean));
  const problems = [];
  if (!numbered.length) return { groups: [], layout: '', problems };
  const kinds = numbered.map(({ cells }) => cells.map(cellKind));
  if (!kinds.some((row) => row.includes('text'))) {
    return { groups: [], layout: '', problems: ['No group names: put each group\'s name above its IDs, or before them on its row.'] };
  }
  const byName = new Map();
  const add = (name, ids, color) => {
    if (!byName.has(name)) byName.set(name, { name, ids: [], color: null });
    const group = byName.get(name);
    for (const id of ids) if (!group.ids.includes(id)) group.ids.push(id);
    if (color) group.color = color;
  };
  const head = kinds[0];
  const columns = !head.includes('ids') && kinds.length > 1
    && kinds.slice(1).every((row) => !row.includes('text'));
  if (columns) {
    const names = numbered[0].cells;
    numbered.slice(1).forEach(({ cells, line }) => cells.forEach((cell, j) => {
      if (!cell) return;
      if (!names[j]) { problems.push(`Line ${line}: "${cell}" is under no name.`); return; }
      const ids = idsInCell(cell);
      add(names[j], ids ?? [], ids ? null : normalizeHex(cell));
    }));
    names.forEach((name) => { if (name) add(name, [], null); });
  } else {
    numbered.forEach(({ cells, line }, k) => {
      const kind = kinds[k];
      if (k === 0 && !kind.includes('ids')) return;   // a header
      const name = kind[0] === 'text' ? cells[0] : '';
      const ids = cells.flatMap((cell, j) => (kind[j] === 'ids' ? idsInCell(cell) : []));
      const color = cells.find((cell, j) => kind[j] === 'color');
      if (!name) { problems.push(`Line ${line}: no group name before the IDs.`); return; }
      if (!ids.length) { problems.push(`Line ${line}: no IDs after "${name}".`); return; }
      add(name, ids, color ? normalizeHex(color) : null);
    });
  }
  const groups = [...byName.values()];
  const count = groups.reduce((n, g) => n + g.ids.length, 0);
  if (groups.length > MAX_GROUPS) problems.push(`${groups.length} groups: at most ${MAX_GROUPS}.`);
  if (count > MAX_GROUP_IDS) problems.push(`${count} IDs: at most ${MAX_GROUP_IDS} in all.`);
  return { groups, layout: columns ? 'columns' : 'rows', problems };
}

/** What a paste was read as, in a line. */
export function describeParsed(parsed) {
  const { groups, layout } = parsed;
  if (!groups.length) return 'No groups yet.';
  const ids = groups.reduce((n, g) => n + g.ids.length, 0);
  const how = layout === 'columns' ? 'one column per group' : 'one row per ID or group';
  return `${groups.length} group${groups.length === 1 ? '' : 's'}, ${ids} ID${ids === 1 ? '' : 's'} `
    + `(read as ${how}): ${groups.map((g) => `${g.name} (${g.ids.length})`).join(', ')}.`;
}

function readStore(storage, key) {
  try {
    const value = JSON.parse(storage?.getItem(key) ?? 'null');
    return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
  } catch { return {}; }
}

function writeStore(storage, key, value) {
  if (!storage) return false;
  try { storage.setItem(key, JSON.stringify(value)); return true; } catch { return false; }
}

/** The text pasted for a cell in this browser, or ''. */
export function loadGroupsText(storage, source, id) {
  const text = readStore(storage, GROUPS_KEY)[`${source}:${id}`];
  return typeof text === 'string' ? text : '';
}

/** Keep (or, empty, forget) a cell's pasted text; the last 50 cells are kept. */
export function storeGroupsText(storage, source, id, text) {
  const all = readStore(storage, GROUPS_KEY);
  const key = `${source}:${id}`;
  delete all[key];
  if (String(text ?? '').trim()) all[key] = String(text);
  const keys = Object.keys(all);
  for (const old of keys.slice(0, Math.max(0, keys.length - KEPT_PASTES))) delete all[old];
  return writeStore(storage, GROUPS_KEY, all);
}

/** The colors chosen on a volume, group name -> `#rrggbb`. */
export function loadColors(storage, source) {
  const mine = readStore(storage, COLORS_KEY)[source];
  if (!mine || typeof mine !== 'object') return {};
  return Object.fromEntries(Object.entries(mine)
    .map(([name, hex]) => [name, normalizeHex(hex)]).filter(([, hex]) => hex));
}

/** Set colors on a volume: group name -> a color, or null to go back to the default. */
export function storeColors(storage, source, changes) {
  const all = readStore(storage, COLORS_KEY);
  const mine = { ...(all[source] && typeof all[source] === 'object' ? all[source] : {}) };
  for (const [name, value] of Object.entries(changes)) {
    const hex = value == null ? null : normalizeHex(value);
    if (hex) mine[name] = hex; else delete mine[name];
  }
  all[source] = mine;
  return writeStore(storage, COLORS_KEY, all);
}

/**
 * The POST body of every request the card makes: the query's settings, typed,
 * the pasted groups when grouping by them, and the volume's chosen colors.
 */
export function distanceBody(settings, { at, groups = [], colors = {}, figures = true } = {}) {
  const query = distanceQuery(settings, at);
  return {
    reference: query.reference,
    placement: query.placement,
    metric: settings.metric,
    group_by: settings.groupBy,
    at: query.at,
    downstream_only: Boolean(settings.downstreamOnly),
    min_branch_um: settings.minBranchUm,
    figures,
    groups: settings.groupBy === 'group' ? groups.map(({ name, ids }) => ({ name, ids })) : [],
    colors,
    show_ungrouped: Boolean(settings.showUngrouped),
  };
}

/** What the pasted groups matched on the cell, as lines for the card (none without groups). */
export function matchLines(report) {
  const named = report.named_groups ?? [];
  if (!named.length) return [];
  const cell = `c${report.neuron_id}`;
  const ids = named.reduce((n, g) => n + g.ids, 0);
  const synapses = named.reduce((n, g) => n + g.synapse_ids, 0);
  const partners = named.reduce((n, g) => n + g.partner_ids, 0);
  const lines = [`Your groups hold ${ids} ID${ids === 1 ? '' : 's'}: ${synapses} synapse${synapses === 1 ? '' : 's'} of ${cell}`
    + ` and ${partners} partner cell${partners === 1 ? '' : 's'}`
    + (partners ? ` (a partner cell brings in every synapse of ${cell} linked to it)` : '') + '.'];
  const lost = report.ids_not_found ?? [];
  if (lost.length) {
    lines.push(`Not found on ${cell}: ${lost.slice(0, 20).join(', ')}${lost.length > 20 ? `, and ${lost.length - 20} more` : ''}.`
      + ' Each ID should be a synapse\'s own ID or a partner cell\'s, in this volume.');
  }
  if (report.n_before_point) {
    lines.push(`${report.n_before_point} synapse${report.n_before_point === 1 ? ' is' : 's are'} in your groups but before the point, so left out ("Only synapses past the point").`);
  }
  if (report.n_in_several) {
    lines.push(`${report.n_in_several} synapse${report.n_in_several === 1 ? ' is' : 's are'} in more than one group and counted in each.`);
  }
  if (report.n_ungrouped) {
    lines.push(`${report.n_ungrouped} synapse${report.n_ungrouped === 1 ? ' is' : 's are'} in none of your groups`
      + (report.show_ungrouped ? ', shown as a gray box.' : '.'));
  }
  return lines;
}

/** A reference in one line, its volume named with its ID (ground rule 11). */
export function referenceText(ref, volume) {
  const where = `${volume} Location ${ref.location_id}, section ${ref.section}`;
  const name = ref.kind === 'location' ? 'Picked point' : ref.name;
  const along = ref.kind === 'soma' || ref.path_from_soma_um == null
    ? '' : `, ${num(ref.path_from_soma_um)} µm along the skeleton from the soma`;
  const kids = (ref.children ?? []).map((c) => `${num(c.cable_um)} µm (${c.synapses} synapses)`);
  return `${name}: ${where}${along}${kids.length ? `; its branches ${kids.join(', ')}` : ''}.`;
}

/** The summary table's rows: group, n, median, quartiles, range. */
export function summaryRows(groups) {
  return groups.map((g) => [
    g.group, String(g.n), num(g.median), `${num(g.q25)}–${num(g.q75)}`, `${num(g.min)}–${num(g.max)}`,
  ]);
}

/**
 * A card's choices when it first opens for a cell.  The measure is the smoothed
 * path: the raw one counts section-to-section jitter as length (2.53.1, the
 * user's choice).  The library and the bare API keep MATLAB's raw path.
 */
export const DEFAULT_SETTINGS = Object.freeze({
  point: 'first_branch', locationIds: Object.freeze([]), metric: 'path_smoothed', groupBy: 'type',
  downstreamOnly: true, minBranchUm: 5, showUngrouped: false,
});

/** Every card's choices, kept per cell while the page is open. */
const remembered = new Map();

function settingsFor(key) {
  if (!remembered.has(key)) remembered.set(key, { ...DEFAULT_SETTINGS, locationIds: [] });
  return remembered.get(key);
}

const el = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
};

function select(entries, value, title) {
  const node = el('select');
  for (const [key, label, help] of entries) {
    const option = el('option', '', label);
    option.value = key;
    if (help) option.title = help;
    node.append(option);
  }
  node.value = value;
  if (title) node.title = title;
  return node;
}

/** This browser's localStorage, or null where it is not to be had. */
function browserStorage() {
  try { return globalThis.localStorage ?? null; } catch { return null; }
}

/**
 * Fill `card` (an element whose first child is its heading) for `record`.
 * `chosenLocation()` gives the Location ID of the annotation chosen in the 3D
 * view on this cell, or null.
 */
export async function fillSynapseDistanceCard(card, record, {
  api, volumeName, chosenLocation = null, storage = browserStorage(),
}) {
  const heading = card.firstElementChild;
  card.replaceChildren(heading);
  const settings = settingsFor(record.key);
  const volume = volumeName(record.source);
  const again = () => fillSynapseDistanceCard(card, record, { api, volumeName, chosenLocation, storage });

  // -- the controls ---------------------------------------------------------
  const tools = el('div', 'card-tools');
  const pointField = el('label', 'field', 'From ');
  const pointSelect = select(POINTS, settings.point,
    'The point each distance is measured from. The first branch point is found from the soma along the '
    + 'arbor that holds the most synapses: the first annotation outside the soma with two branches '
    + 'that each lead to at least the length below.');
  pointField.append(pointSelect);
  const ids = el('input');
  ids.type = 'text';
  ids.size = 12;
  ids.placeholder = 'Location ID';
  ids.value = settings.locationIds.join(', ');
  ids.title = `Location IDs of annotations of c${record.id} in ${volume} (the 3D view's readout shows `
    + 'the one under the pointer); the first is the one drawn, every one is in the table';
  ids.hidden = settings.point !== 'location';
  const useChosen = el('button', '', 'Use chosen');
  useChosen.type = 'button';
  useChosen.title = 'The Location ID of the annotation chosen in the 3D view on this cell (click it there first)';
  useChosen.hidden = settings.point !== 'location';
  pointField.append(ids, useChosen);
  tools.append(pointField);

  const measureField = el('label', 'field', 'Measure ');
  const measureSelect = select(MEASURES, settings.metric, MEASURES.find((m) => m[0] === settings.metric)?.[2]);
  measureField.append(measureSelect);
  tools.append(measureField);

  const groupField = el('label', 'field', 'Group by ');
  const groupSelect = select(GROUPINGS, settings.groupBy,
    'Synapse type counts each synapse once. The partner groupings count a synapse once per partner it '
    + 'is linked to (a ribbon dyad is in both partners\' groups). Partner class is GC, AC or BC read '
    + 'from the label\'s words; a label naming none, or several, is unclassified. My groups are the '
    + 'groups you paste: a name and synapse or partner cell IDs in each.');
  groupField.append(groupSelect);
  tools.append(groupField);

  const past = el('label', 'check');
  const pastBox = el('input');
  pastBox.type = 'checkbox';
  pastBox.checked = settings.downstreamOnly;
  past.append(pastBox, document.createTextNode(' Only synapses past the point'));
  past.title = 'Leave out synapses between the point and the soma (and on other branches of the soma): '
    + '"after axon branching". The table keeps every synapse, with a Downstream column.';
  tools.append(past);

  const branchField = el('label', 'field', 'Branch ≥ ');
  const branchInput = el('input');
  branchInput.type = 'number';
  branchInput.min = '0';
  branchInput.max = '1000';
  branchInput.step = '0.5';
  branchInput.style.width = '5em';
  branchInput.value = String(settings.minBranchUm);
  branchField.title = 'A side branch shorter than this (cable, µm) is passed over when finding the '
    + 'first branch point: a spur is not a branch.';
  branchField.append(branchInput, document.createTextNode(' µm'));
  tools.append(branchField);
  card.append(tools);

  const commit = () => {
    settings.point = pointSelect.value;
    settings.locationIds = parseLocationIds(ids.value);
    settings.metric = measureSelect.value;
    settings.groupBy = groupSelect.value;
    settings.downstreamOnly = pastBox.checked;
    const branch = Number(branchInput.value);
    settings.minBranchUm = Number.isFinite(branch) && branch >= 0 ? Math.min(branch, 1000) : 5;
    again();
  };
  pointSelect.addEventListener('change', () => {
    if (pointSelect.value === 'location' && !parseLocationIds(ids.value).length) {
      // Nothing to measure from yet: show the box and wait for an ID.
      settings.point = 'location';
      ids.hidden = false;
      useChosen.hidden = false;
      ids.focus();
      return;
    }
    commit();
  });
  for (const control of [measureSelect, groupSelect, pastBox, branchInput]) {
    control.addEventListener('change', commit);
  }
  ids.addEventListener('change', commit);
  useChosen.addEventListener('click', () => {
    const id = chosenLocation ? chosenLocation() : null;
    if (!id) {
      useChosen.title = 'No annotation of this cell is chosen in the 3D view: click one there, then come back';
      useChosen.classList.add('error');
      return;
    }
    ids.value = String(id);
    commit();
  });

  // -- my groups: pasted from a spreadsheet -----------------------------------
  const pasted = loadGroupsText(storage, record.source, record.id);
  const parsed = parseGroups(pasted);
  if (settings.groupBy === 'group') {
    const panel = el('div', 'distance-groups');
    const label = el('label', 'field', 'Paste your groups');
    label.title = 'Copy the cells from your spreadsheet and paste them here. Either one column per group, '
      + 'its name in the first row and the IDs below it; or one row per ID, the group\'s name and then '
      + 'the ID (a header row is skipped). A #rrggbb cell sets a group\'s color. Each ID is a Structure '
      + `ID in ${volume}: a synapse of c${record.id} (that synapse), or a partner cell (every synapse of `
      + `c${record.id} linked to it). Copy the name column and one ID column only.`;
    const box = el('textarea');
    box.rows = 6;
    box.spellcheck = false;
    box.placeholder = 'SAC\t19236\nSAC\t19238\nwf AC\t19240\n\n(or one column per group, its name on top)';
    box.value = pasted;
    label.append(box);
    const read = el('p', 'muted', describeParsed(parsed));
    for (const problem of parsed.problems) read.append(el('span', 'error', ` ${problem}`));
    box.addEventListener('input', () => {
      const now = parseGroups(box.value);
      read.replaceChildren(document.createTextNode(describeParsed(now)));
      for (const problem of now.problems) read.append(el('span', 'error', ` ${problem}`));
    });
    const row = el('div', 'actions');
    const apply = el('button', 'primary', 'Apply');
    apply.type = 'button';
    apply.title = 'Measure with these groups; they are kept in this browser for this cell';
    apply.addEventListener('click', () => {
      const now = parseGroups(box.value);
      storeGroupsText(storage, record.source, record.id, box.value);
      const given = Object.fromEntries(now.groups.filter((g) => g.color).map((g) => [g.name, g.color]));
      if (Object.keys(given).length) storeColors(storage, record.source, given);
      again();
    });
    const clear = el('button', '', 'Clear');
    clear.type = 'button';
    clear.addEventListener('click', () => {
      storeGroupsText(storage, record.source, record.id, '');
      again();
    });
    const restLabel = el('label', 'check');
    const restBox = el('input');
    restBox.type = 'checkbox';
    restBox.checked = settings.showUngrouped;
    restLabel.append(restBox, document.createTextNode(' Show synapses in no group'));
    restLabel.title = 'Add a gray box for the synapses past the point that are in none of your groups';
    restBox.addEventListener('change', () => { settings.showUngrouped = restBox.checked; again(); });
    row.append(apply, clear, restLabel);
    panel.append(label, read, row);
    card.append(panel);
    if (!parsed.groups.length || parsed.problems.length) {
      card.append(el('p', 'muted', parsed.groups.length
        ? 'Fix the lines above, then Apply.' : 'Paste your groups, then Apply.'));
      return;
    }
  }

  // -- the answer -----------------------------------------------------------
  const colors = loadColors(storage, record.source);
  const body = (at, figures = true) => distanceBody(settings, { at, groups: parsed.groups, colors, figures });
  const note = el('p', 'muted', 'Measuring, and asking Viking for every partner and label…');
  card.append(note);
  let report;
  try {
    report = await api.synapseDistances(record.source, record.id, body(undefined));
  } catch (error) {
    note.textContent = error?.detail || error?.message || String(error);
    note.classList.add('error');
    return;
  }
  note.remove();
  const shown = report.references.find((r) => r.location_id === report.reference_location_id);

  if (report.answered_from) {
    card.append(el('p', 'error', 'Viking could not be reached: the partners and labels are an older answer.'));
  }
  if (report.labels_missing) card.append(el('p', 'error', 'The partners\' labels could not be had from Viking.'));
  for (const warning of report.warnings ?? []) card.append(el('p', 'error', warning));

  const facts = el('div', 'muted');
  for (const ref of report.references) {
    const line = el('p', '', referenceText(ref, volume));
    if (ref.location_id === report.reference_location_id) line.style.fontWeight = '600';
    if (ref.note) line.title = ref.note;
    facts.append(line);
  }
  const counted = `${report.n_synapses} synapses, ${report.n_linked} linked to a partner in Viking`
    + (report.n_unreachable ? `; ${report.n_unreachable} on a piece of the cell not linked to `
      + 'the rest (no path; see the Skeleton check)' : '') + '.';
  facts.append(el('p', '', counted));
  for (const line of matchLines(report)) {
    facts.append(el('p', /^Not found/.test(line) ? 'error' : '', line));
  }
  const positions = el('p', '', `Positions: ${report.positions || 'as stored'}. Distances in µm.`);
  positions.title = 'The distances are between the annotations where this tab draws them: its Registration '
    + 'setting decides. The section correction changes the paths along the skeleton most.';
  facts.append(positions);
  card.append(facts);

  // -- figures --------------------------------------------------------------
  const figures = el('div', 'distance-figures');
  for (const [png, alt] of [[report.box_png, 'Box plot of the distances'],
    [report.topdown_png, `c${record.id} seen from +Z with its synapses`]]) {
    if (!png) continue;
    const img = el('img');
    img.src = `data:image/png;base64,${png}`;
    img.alt = alt;
    figures.append(img);
  }
  card.append(figures);

  // -- the numbers, each group with its color -------------------------------
  const setColor = (group, value) => {
    storeColors(storage, record.source, { [group]: value });
    again();
  };
  const table = el('table', 'metrics');
  const head = el('tr');
  for (const label of ['Color', 'Group', 'n', 'Median (µm)', 'Quartiles', 'Range']) head.append(el('th', '', label));
  table.append(el('thead'));
  table.tHead.append(head);
  const tbody = el('tbody');
  summaryRows(report.groups).forEach((values, k) => {
    const group = report.groups[k];
    const tr = el('tr');
    const swatchCell = el('td', 'distance-color');
    const swatch = el('input');
    swatch.type = 'color';
    swatch.value = normalizeHex(group.color) ?? '#7f7f7f';
    swatch.title = `The color of ${group.group} in the figures (kept in this browser for ${volume})`;
    swatch.setAttribute('aria-label', `Color of ${group.group}`);
    swatch.addEventListener('change', () => setColor(group.group, swatch.value));
    const hex = el('input');
    hex.type = 'text';
    hex.size = 7;
    hex.value = swatch.value;
    hex.spellcheck = false;
    hex.title = 'The color as #rrggbb: type or paste one';
    hex.setAttribute('aria-label', `Color of ${group.group} as #rrggbb`);
    hex.addEventListener('change', () => {
      const value = normalizeHex(hex.value);
      if (!value) { hex.classList.add('error'); return; }
      setColor(group.group, value);
    });
    swatchCell.append(swatch, hex);
    tr.append(swatchCell);
    for (const value of values) tr.append(el('td', '', value));
    tbody.append(tr);
  });
  table.append(tbody);
  const scroll = el('div', 'report-scroll');
  scroll.append(table);
  card.append(scroll);
  const measure = MEASURES.find((m) => m[0] === report.metric);
  card.append(el('p', 'muted', `${measure?.[1] ?? report.metric}, from ${shown ? shown.name.toLowerCase() : 'the point'}`
    + (report.downstream_only && shown?.kind !== 'soma' ? ', synapses past it only' : '')
    + `. ${measure?.[2] ?? ''}`));

  // -- downloads ------------------------------------------------------------
  const downloads = el('div', 'actions');
  const reset = el('button', '', 'Default colors');
  reset.type = 'button';
  reset.title = 'Forget the colors chosen for the groups shown, here and on every cell of this volume';
  reset.disabled = !report.groups.some((g) => g.group in colors);
  reset.addEventListener('click', () => {
    storeColors(storage, record.source, Object.fromEntries(report.groups.map((g) => [g.group, null])));
    again();
  });
  downloads.append(reset);
  const failed = el('p', 'error');
  failed.hidden = true;
  const files = [
    ['csv', 'Table .csv', 'Every synapse, partner and point, with all four distances'],
    ['xlsx', 'Table .xlsx', 'The same table, a summary sheet per point, the groups and their colors, and an '
      + 'About sheet: how each point was found, the positions, every column defined'],
    ['box.png', 'Box plot .png'], ['box.pdf', '.pdf'], ['box.svg', '.svg'],
    ['topdown.png', 'Top-down .png'], ['topdown.pdf', '.pdf'], ['topdown.svg', '.svg'],
  ];
  for (const [fmt, label, help] of files) {
    const link = el('a', 'muted', label);
    link.href = '#';
    const ext = fmt.split('.').pop();
    const stem = fmt.includes('.') ? `synapse-distances-${fmt.split('.')[0]}` : 'synapse-distances';
    const filename = `c${record.id}-${record.source}-${stem}.${ext}`;
    link.title = `${help ? `${help}. ` : ''}${volume} c${record.id}`;
    link.addEventListener('click', async (event) => {
      event.preventDefault();
      failed.hidden = true;
      try {
        await api.synapseDistancesFile(record.source, record.id, fmt,
          body(String(report.reference_location_id), false), filename);
      } catch (error) {
        failed.textContent = `${label}: ${error?.detail || error?.message || String(error)}`;
        failed.hidden = false;
      }
    });
    downloads.append(link);
  }
  card.append(downloads, failed);
}
