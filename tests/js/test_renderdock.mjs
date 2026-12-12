// Where the render options are (static/js/renderdock.js, 2.61.0): open beside the
// cell list from the toolbar's Render options, put away, or in a window of their own,
// and one of them or Display & context open at a time.  The window itself (a real
// window.open, the panel moved into its document and back) is
// tools/check_renderdock.py's, in a browser.
//
//     node tests/js/test_renderdock.mjs
//
// Dependency free: the elements, the page and its storage are stand-ins.
// tests/unit/test_js.py runs it with the other suites.

import assert from 'node:assert/strict';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const jsDir = process.env.SBFSEM_JS_DIR
  || path.join(here, '..', '..', 'src', 'sbfsem_web', 'static', 'js');

// The page the module sees: its own document, no window to open unless a test gives one.
const page = { opened: null, listeners: {} };
globalThis.document = { title: 'page' };
globalThis.window = {
  addEventListener: (type, fn) => { page.listeners[type] = fn; },
  open: () => page.opened,
  screen: { availHeight: 900 }, outerHeight: 900, screenX: 0, screenY: 0,
};
const data = new Map();
globalThis.localStorage = {
  getItem: (k) => (data.has(k) ? data.get(k) : null),
  setItem: (k, v) => data.set(k, String(v)),
  removeItem: (k) => data.delete(k),
};

const dock = await import(pathToFileURL(path.join(jsDir, 'renderdock.js')).href);

/** An element as far as the dock touches one. */
function element({ caret = false } = {}) {
  const attrs = new Map();
  const classes = new Set();
  const listeners = {};
  const el = {
    hidden: false, title: '', textContent: '', ownerDocument: globalThis.document,
    caret: caret ? { textContent: '▸' } : null,
    children: [],
    setAttribute: (k, v) => attrs.set(k, String(v)),
    getAttribute: (k) => (attrs.has(k) ? attrs.get(k) : null),
    classList: {
      toggle: (name, on) => { if (on) classes.add(name); else classes.delete(name); },
      contains: (name) => classes.has(name),
    },
    querySelector: (selector) => (selector === '.caret' ? el.caret : null),
    addEventListener: (type, fn) => { listeners[type] = fn; },
    click: () => listeners.click?.(),
    prepend: (child) => { el.children.unshift(child); child.ownerDocument = globalThis.document; },
    getBoundingClientRect: () => ({ width: 300 }),
  };
  return el;
}

function setup(stored) {
  data.clear();
  if (stored !== undefined) data.set(dock.DOCK_KEY, stored);
  const parts = {
    panel: element(), home: element(), toggle: element({ caret: true }), windowButton: element(),
    popButton: element(), closeButton: element(),
  };
  const calls = { shown: 0, changed: 0, blocked: 0 };
  const d = new dock.RenderDock({
    ...parts,
    onShow: () => { calls.shown += 1; },
    onChange: () => { calls.changed += 1; },
    onBlocked: () => { calls.blocked += 1; },
  });
  return { d, calls, ...parts };
}

/** What Render options shows: its dot, aria-expanded and whether it is lit. */
const look = (button) => [button.caret.textContent, button.getAttribute('aria-expanded'),
  button.classList.contains('open')];
const SHUT = ['▸', 'false', false];
const OPEN = ['▾', 'true', true];

const cases = [];
const test = (name, fn) => cases.push([name, fn]);

test('a first visit, and the first after 2.60.0, start with the options put away', () => {
  assert.equal(dock.storedState(null), 'closed');
  assert.equal(dock.storedState('closed'), 'closed');
  // 2.56.0 to 2.60.0 kept 'docked' for the options under the cell list.
  assert.equal(dock.storedState('docked'), 'closed');
  assert.equal(dock.storedState('open'), 'open');
  const { d, panel, toggle } = setup();
  assert.equal(d.state, 'closed');
  assert.equal(panel.hidden, true);
  assert.deepEqual(look(toggle), SHUT);
});

test('open is kept, and a page loads with them open beside the list', () => {
  const { d, panel, toggle, calls } = setup('open');
  assert.equal(d.shown, true);
  assert.equal(panel.hidden, false);
  assert.deepEqual(look(toggle), OPEN);
  // Loading open puts nothing else away: Display & context starts closed anyway.
  assert.equal(calls.shown, 0);
});

test('markToggle is Display & context\'s look: ▾ and lit while open, ▸ otherwise', () => {
  const button = element({ caret: true });
  dock.markToggle(button, true);
  assert.deepEqual(look(button), OPEN);
  dock.markToggle(button, false);
  assert.deepEqual(look(button), SHUT);
  // A button with no dot is marked all the same.
  const plain = element();
  dock.markToggle(plain, true);
  assert.equal(plain.getAttribute('aria-expanded'), 'true');
});

test('Render options opens them beside the list and puts Display & context away; a second click puts them away', () => {
  const { panel, toggle, calls } = setup();
  toggle.click();
  assert.equal(panel.hidden, false);
  assert.deepEqual(look(toggle), OPEN);
  assert.equal(calls.shown, 1);
  assert.equal(data.get(dock.DOCK_KEY), 'open');
  toggle.click();
  assert.equal(panel.hidden, true);
  assert.deepEqual(look(toggle), SHUT);
  assert.equal(calls.shown, 1);
  assert.equal(data.get(dock.DOCK_KEY), 'closed');
});

test('Display & context opening puts them away (hide), and hide leaves them shut when they are', () => {
  const { d, panel, toggle } = setup('open');
  d.hide();
  assert.equal(panel.hidden, true);
  assert.deepEqual(look(toggle), SHUT);
  assert.equal(data.get(dock.DOCK_KEY), 'closed');
  d.hide();
  assert.equal(d.state, 'closed');
});

test('✕ puts them away', () => {
  const { panel, toggle, closeButton } = setup('open');
  closeButton.click();
  assert.equal(panel.hidden, true);
  assert.deepEqual(look(toggle), SHUT);
});

test('a window the browser refuses changes nothing but the note', () => {
  page.opened = null;
  const { d, panel, toggle, windowButton, calls } = setup('open');
  windowButton.click();
  assert.equal(calls.blocked, 1);
  assert.equal(d.state, 'open');
  assert.equal(panel.hidden, false);
  assert.deepEqual(look(toggle), OPEN);
  assert.equal(windowButton.classList.contains('open'), false);
});

test('in their window: ⧉ lit, Render options ▸ and brings them back open, Display & context leaves the window be', () => {
  let closed = false;
  const win = {
    closed: false, focus() {}, close() { closed = true; this.closed = true; },
    location: { pathname: '/static/other' }, document: { readyState: 'loading' },
  };
  page.opened = win;
  const timers = [];
  const realSet = globalThis.setInterval;
  globalThis.setInterval = (fn) => { timers.push(fn); return timers.length; };
  try {
    const { d, panel, toggle, windowButton, calls } = setup('open');
    windowButton.click();
    assert.equal(d.popped, true);
    // The window's page has not loaded: the panel waits, hidden, in the page.
    assert.equal(panel.hidden, true);
    assert.equal(windowButton.classList.contains('open'), true);
    assert.equal(windowButton.getAttribute('aria-pressed'), 'true');
    assert.deepEqual(look(toggle), SHUT);
    // A reload closes the window; the options come back open in the page.
    assert.equal(data.get(dock.DOCK_KEY), 'open');
    // Display & context opening leaves the window as it is.
    d.hide();
    assert.equal(d.popped, true);
    assert.equal(closed, false);
    // Render options brings them back, open beside the list, and closes the window.
    toggle.click();
    assert.equal(d.shown, true);
    assert.equal(closed, true);
    assert.equal(panel.hidden, false);
    assert.deepEqual(look(toggle), OPEN);
    assert.equal(windowButton.classList.contains('open'), false);
    assert.equal(calls.shown, 1);
  } finally {
    globalThis.setInterval = realSet;
    page.opened = null;
  }
});

test('the window closed by the person puts them away', () => {
  const win = {
    closed: false, focus() {}, close() { this.closed = true; },
    location: { pathname: '/static/other' }, document: { readyState: 'loading' },
  };
  page.opened = win;
  const realSet = globalThis.setInterval;
  globalThis.setInterval = () => 0;
  try {
    const { d, panel, toggle, windowButton, calls } = setup();
    windowButton.click();
    assert.equal(d.popped, true);
    win.closed = true;
    d.check();
    assert.equal(d.state, 'closed');
    assert.equal(panel.hidden, true);
    assert.deepEqual(look(toggle), SHUT);
    assert.equal(data.get(dock.DOCK_KEY), 'closed');
    assert.equal(calls.shown, 0);
  } finally {
    globalThis.setInterval = realSet;
    page.opened = null;
  }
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
console.log(`${cases.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
