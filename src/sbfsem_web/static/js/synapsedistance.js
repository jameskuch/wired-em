// The "Synapse distance" card on the Analyses tab: how far each synapse of the
// cell is from its soma, the first branch point of its arbor, or an annotation
// a person picks, grouped by synapse type and by the partner's label, as a box
// plot (Patterson et al. 2022, Fig. 2C), a top-down view, and a table.
// Asked for in the lab on 2026-12-10 (Inferior c21768 and c19235).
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
];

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
  downstreamOnly: true, minBranchUm: 5,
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

/**
 * Fill `card` (an element whose first child is its heading) for `record`.
 * `chosenLocation()` gives the Location ID of the annotation chosen in the 3D
 * view on this cell, or null.
 */
export async function fillSynapseDistanceCard(card, record, { api, volumeName, chosenLocation = null }) {
  const heading = card.firstElementChild;
  card.replaceChildren(heading);
  const settings = settingsFor(record.key);
  const volume = volumeName(record.source);
  const again = () => fillSynapseDistanceCard(card, record, { api, volumeName, chosenLocation });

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
    + 'from the label\'s words; a label naming none, or several, is unclassified.');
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

  // -- the answer -----------------------------------------------------------
  const note = el('p', 'muted', 'Measuring, and asking Viking for every partner and label…');
  card.append(note);
  let report;
  try {
    report = await api.synapseDistances(record.source, record.id, distanceQuery(settings));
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

  // -- the numbers ----------------------------------------------------------
  const table = el('table', 'metrics');
  const head = el('tr');
  for (const label of ['Group', 'n', 'Median (µm)', 'Quartiles', 'Range']) head.append(el('th', '', label));
  table.append(el('thead'));
  table.tHead.append(head);
  const body = el('tbody');
  for (const values of summaryRows(report.groups)) {
    const tr = el('tr');
    for (const value of values) tr.append(el('td', '', value));
    body.append(tr);
  }
  table.append(body);
  const scroll = el('div', 'report-scroll');
  scroll.append(table);
  card.append(scroll);
  const measure = MEASURES.find((m) => m[0] === report.metric);
  card.append(el('p', 'muted', `${measure?.[1] ?? report.metric}, from ${shown ? shown.name.toLowerCase() : 'the point'}`
    + (report.downstream_only && shown?.kind !== 'soma' ? ', synapses past it only' : '')
    + `. ${measure?.[2] ?? ''}`));

  // -- downloads ------------------------------------------------------------
  const downloads = el('div', 'actions');
  const query = distanceQuery(settings, String(report.reference_location_id));
  const files = [
    ['csv', 'Table .csv', 'Every synapse, partner and point, with all four distances'],
    ['xlsx', 'Table .xlsx', 'The same table, a summary sheet per point, and an About sheet: how each point was '
      + 'found, the positions, every column defined'],
    ['box.png', 'Box plot .png'], ['box.pdf', '.pdf'], ['box.svg', '.svg'],
    ['topdown.png', 'Top-down .png'], ['topdown.pdf', '.pdf'], ['topdown.svg', '.svg'],
  ];
  for (const [fmt, label, help] of files) {
    const link = el('a', 'muted', label);
    link.href = api.synapseDistancesUrl(record.source, record.id, fmt, query);
    const ext = fmt.split('.').pop();
    const stem = fmt.includes('.') ? `synapse-distances-${fmt.split('.')[0]}` : 'synapse-distances';
    link.download = `c${record.id}-${record.source}-${stem}.${ext}`;
    link.title = `${help ? `${help}. ` : ''}${volume} c${record.id}`;
    downloads.append(link);
  }
  card.append(downloads);
}
