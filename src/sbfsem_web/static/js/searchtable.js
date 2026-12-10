// The Find table: what a label search matched, as rows of ID, label and type.
// Plain functions, so node can run them (tests/js/test_searchtable.mjs); app.js
// draws the table and acts on the answers.
//
// Asked in #ai-requests (2026-12-10): "ON BP" in Temporal Monkey matched 583
// structures, and the reader wanted their IDs and types in a table and a .csv.
// Viking's match ignores case and finds the term anywhere in the label, so what
// lengthens the list is the labels that contain it (36 of them: "ON BP" 483,
// "ON BP S4/5" 15, "S-ON BP" 4, ...), not child structures (5 of the 583). The
// Label menu picks one of those labels.
//
// A row is the server's SearchResultDTO: { id, label, type_id, type_name, parent_id }.

/** Every label the matches carry, with how many: most common first, then A to Z. */
export function labelVariants(rows) {
  const counts = new Map();
  for (const r of rows) counts.set(r.label, (counts.get(r.label) ?? 0) + 1);
  return [...counts]
    .map(([label, count]) => ({ label, count }))
    .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
}

/** The rows with exactly `label`; every row when `label` is null. */
export function withLabel(rows, label) {
  return label === null || label === undefined ? rows : rows.filter((r) => r.label === label);
}

/**
 * What the Type cell says: the volume's name for the type, and for a child
 * structure (a synapse, say) the structure it belongs to: "Postsynapse in 3134".
 */
export function typeText(row) {
  const name = row.type_name || (row.type_id !== null && row.type_id !== undefined ? `Type ${row.type_id}` : '');
  return row.parent_id !== null && row.parent_id !== undefined ? `${name} in ${row.parent_id}`.trim() : name;
}

/** The table's columns: `key` sorts by `value`. */
export const COLUMNS = [
  { key: 'id', label: 'ID', numeric: true, value: (r) => r.id },
  { key: 'label', label: 'Label', value: (r) => r.label },
  { key: 'type', label: 'Type', value: (r) => typeText(r) },
];

/** The rows in `sort` order ({ key, dir: 1 | -1 }); equal values keep ID order. */
export function sortMatches(rows, sort = { key: 'id', dir: 1 }) {
  const column = COLUMNS.find((c) => c.key === sort.key) ?? COLUMNS[0];
  const dir = sort.dir < 0 ? -1 : 1;
  return [...rows].sort((a, b) => {
    const va = column.value(a);
    const vb = column.value(b);
    const cmp = column.numeric ? va - vb
      : String(va).localeCompare(String(vb), undefined, { numeric: true, sensitivity: 'base' });
    return cmp * dir || a.id - b.id;
  });
}

/** A click on a column heading: the same column reverses, another sorts ascending. */
export function nextSort(sort, key) {
  return sort.key === key ? { key, dir: -sort.dir } : { key, dir: 1 };
}

/**
 * The cells to load for `rows`: a child structure loads the cell it belongs to,
 * each cell once, in the rows' order.
 */
export function cellsToLoad(rows) {
  const ids = [];
  const seen = new Set();
  for (const r of rows) {
    const id = r.parent_id ?? r.id;
    if (!seen.has(id)) { seen.add(id); ids.push(id); }
  }
  return ids;
}

/**
 * One CSV field: quoted when it holds a comma, quote or line break, and a text
 * that a spreadsheet would read as a formula (=, +, -, @ first) led by a '.
 */
export function csvField(value) {
  let text = value === null || value === undefined ? '' : String(value);
  if (typeof value === 'string' && /^[=+\-@\t\r]/.test(text)) text = `'${text}`;
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export const CSV_HEADER = ['Volume', 'StructureID', 'Label', 'Type', 'TypeID', 'ParentID'];

/** The rows as CSV text, each ID with its volume (IDs are numbered per volume). */
export function matchesCsv(rows, volume) {
  const lines = [CSV_HEADER.join(',')];
  for (const r of rows) {
    lines.push([volume, r.id, r.label, r.type_name, r.type_id, r.parent_id].map(csvField).join(','));
  }
  return `${lines.join('\n')}\n`;
}

/** The .csv's name: the volume, the term searched and, when one is picked, the label. */
export function csvFilename(volume, term, label = null) {
  const slug = (text) => String(text).trim().replace(/[^A-Za-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'blank';
  const parts = [slug(volume), 'label', slug(term)];
  if (label !== null && label !== undefined) parts.push(slug(label));
  return `${parts.join('-')}.csv`;
}

/** The Label menu's entries: every label first, then each with its count. */
export function labelOptions(rows) {
  const variants = labelVariants(rows);
  const all = {
    value: '',
    text: `All ${variants.length} label${variants.length === 1 ? '' : 's'} (${rows.length})`,
  };
  return [all, ...variants.map((v) => ({ value: v.label, text: `${v.label || '(no label)'} (${v.count})` }))];
}
