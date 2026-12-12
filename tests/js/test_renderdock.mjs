// Where the render options are (static/js/renderdock.js, 2.61.0): open beside the
// cell list from the toolbar's Render options, put away, or in a window of their own,
// and one of them or Display & context open at a time; since 2.69.0 a window they were
// left in comes back after a reload, where it was.  The window itself (a real
// window.open, the panel moved into its document and back, a real reload) is
// tools/check_renderdock.py's, in a browser.
//
//     node tests/js/test_renderdock.mjs
//
// Dependency free: the elements, the page and its storage are stand-ins.
// tests/unit/test_js.py runs it with the other suites.

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const jsDir = process.env.SBFSEM_JS_DIR
  || path.join(here, '..', '..', 'src', 'sbfsem_web', 'static', 'js');

// The page the module sees: its own document, no window to open unless a test gives one.
const page = { opened: null, listeners: {}, asked: [] };
globalThis.document = { title: 'page' };
globalThis.window = {
  addEventListener: (type, fn) => { page.listeners[type] = fn; },
  open: (...args) => { page.asked.push(args); return page.opened; },
  screen: { availHeight: 900 }, outerHeight: 900, screenX: 0, screenY: 0,
};
const storage = (map) => ({
  getItem: (k) => (map.has(k) ? map.get(k) : null),
  setItem: (k, v) => map.set(k, String(v)),
  removeItem: (k) => map.delete(k),
});
const data = new Map();
const session = new Map();
globalThis.localStorage = storage(data);
globalThis.sessionStorage = storage(session);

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

function setup(stored, { kept = {}, here = false } = {}) {
  data.clear();
  session.clear();
  page.asked = [];
  if (stored !== undefined) data.set(dock.DOCK_KEY, stored);
  for (const [k, v] of Object.entries(kept)) data.set(k, v);
  if (here) session.set(dock.HERE_KEY, '1');
  const parts = {
    panel: element(), home: element(), toggle: element({ caret: true }), windowButton: element(),
    popButton: element(), closeButton: element(),
  };
  const calls = { shown: 0, changed: 0, blocked: 0, why: [] };
  const d = new dock.RenderDock({
    ...parts,
    onShow: () => { calls.shown += 1; },
    onChange: () => { calls.changed += 1; },
    onBlocked: (why) => { calls.blocked += 1; calls.why.push(why); },
  });
  return { d, calls, ...parts };
}

/** A window as far as the dock touches one; `page` is the address it shows. */
function fakeWindow(pathname = 'blank', geometry = {}) {
  const w = {
    closed: false, focused: 0, closedBy: 0, replaced: null, resized: null, moved: null, orphaned: 0,
    screenX: 120, screenY: 80, outerWidth: 430, outerHeight: 1260, innerWidth: 391, innerHeight: 1160,
    ...geometry,
    location: { pathname, replace(url) { w.replaced = url; } },
    document: { readyState: 'loading' },
    focus() { w.focused += 1; },
    close() { w.closedBy += 1; w.closed = true; },
    resizeTo(x, y) { w.resized = [x, y]; },
    moveTo(x, y) { w.moved = [x, y]; },
    rpOrphaned() { w.orphaned += 1; },
  };
  return w;
}

/** Run `fn` with the dock's timers held, not run. */
function heldTimers(fn) {
  const realSet = globalThis.setInterval;
  globalThis.setInterval = () => 0;
  try { return fn(); } finally { globalThis.setInterval = realSet; page.opened = null; }
}
const KEPT = { left: 1600, top: 40, width: 430, height: 1260, innerWidth: 391, innerHeight: 1160 };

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
  assert.equal(dock.storedState('popped'), 'popped');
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
    location: { pathname: '/static/other', replace(url) { win.replaced = url; } },
    document: { readyState: 'loading' },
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
    // Kept as in their window, for a reload to take it back (2.69.0).
    assert.equal(data.get(dock.DOCK_KEY), 'popped');
    assert.equal(session.get(dock.HERE_KEY), '1');
    // Opened by name with no address, then sent to the window's page.
    assert.equal(page.asked[0][0], '');
    assert.equal(win.replaced, dock.WINDOW_PAGE);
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
    assert.equal(data.get(dock.DOCK_KEY), 'open');
    assert.equal(session.has(dock.HERE_KEY), false);
  } finally {
    globalThis.setInterval = realSet;
    page.opened = null;
  }
});

test('the window closed by the person puts them away', () => {
  const win = fakeWindow();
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
    assert.equal(session.has(dock.HERE_KEY), false);
    assert.equal(calls.shown, 0);
  } finally {
    globalThis.setInterval = realSet;
    page.opened = null;
  }
});

test('where a window is: its place and outer size, and the size of the page in it', () => {
  assert.deepEqual(dock.windowGeometry(fakeWindow('x', { screenX: 1600.4, screenY: 40 })),
    { left: 1600, top: 40, width: 430, height: 1260, innerWidth: 391, innerHeight: 1160 });
  assert.equal(dock.windowGeometry(fakeWindow('x', { outerWidth: 0 })), null);
  assert.equal(dock.windowGeometry(fakeWindow('x', { screenX: undefined })), null);
  assert.equal(dock.windowGeometry(null), null);
  // A second screen to the left has negative places.
  assert.equal(dock.windowGeometry(fakeWindow('x', { screenX: -1200 })).left, -1200);
});

test('a kept place is read back only whole', () => {
  assert.deepEqual(dock.storedGeometry(JSON.stringify(KEPT)), KEPT);
  assert.equal(dock.storedGeometry(null), null);
  assert.equal(dock.storedGeometry('not json'), null);
  assert.equal(dock.storedGeometry(JSON.stringify({ ...KEPT, innerHeight: 'tall' })), null);
  assert.equal(dock.storedGeometry(JSON.stringify({ ...KEPT, width: 50 })), null);
  assert.equal(dock.storedGeometry(JSON.stringify({ ...KEPT, top: -300 })).top, -300);
});

test('a window opens where the last one was, else beside the page', () => {
  assert.equal(dock.windowFeatures(KEPT, null), 'popup,width=391,height=1160,left=1600,top=40');
  assert.equal(dock.windowFeatures(null, { width: 380, height: 760, left: 40, top: 60 }),
    'popup,width=380,height=760,left=40,top=60');
});

test('a tab takes the window back unless another tab\'s window holds the options', () => {
  const now = 1_000_000;
  assert.equal(dock.takesWindow(true, String(now - 500), now), true, 'this tab had it');
  assert.equal(dock.takesWindow(false, null, now), true, 'nobody has one');
  assert.equal(dock.takesWindow(false, String(now - 10_000), now), true, 'a window long gone');
  assert.equal(dock.takesWindow(false, String(now - 500), now), false, 'another tab holds one');
});

test('a reload takes back the window it left, where it is, without bringing it forward', () => {
  const win = fakeWindow(dock.WINDOW_PAGE);
  page.opened = win;
  heldTimers(() => {
    const { d, panel, toggle, windowButton, calls } = setup('popped', {
      here: true, kept: { [dock.WINDOW_KEY]: JSON.stringify(KEPT), [dock.ALIVE_KEY]: String(Date.now()) },
    });
    assert.equal(page.asked.length, 1);
    assert.equal(page.asked[0][0], '', 'by name, no address: nothing reloads in it');
    assert.equal(page.asked[0][1], 'sbfsem-render-options');
    assert.equal(d.popped, true);
    assert.equal(win.replaced, null);
    assert.equal(win.resized, null, 'left where it is');
    assert.equal(win.moved, null);
    assert.equal(win.focused, 0);
    assert.equal(panel.hidden, true, 'waits hidden until it is in the window');
    assert.deepEqual(look(toggle), SHUT);
    assert.equal(windowButton.classList.contains('open'), true);
    assert.equal(calls.blocked, 0);
    assert.equal(calls.shown, 0);
  });
});

test('a window the browser makes again is put where the last one was', () => {
  const win = fakeWindow('blank');
  page.opened = win;
  heldTimers(() => {
    const { d } = setup('popped', { kept: { [dock.WINDOW_KEY]: JSON.stringify(KEPT) } });
    assert.equal(page.asked[0][2], 'popup,width=391,height=1160,left=1600,top=40');
    assert.deepEqual(win.resized, [430, 1260]);
    assert.deepEqual(win.moved, [1600, 40]);
    assert.equal(win.replaced, dock.WINDOW_PAGE);
    assert.equal(d.popped, true);
    assert.equal(win.focused, 0);
  });
});

test('⧉ opens the window where the last one was, and brings it forward', () => {
  const win = fakeWindow('blank');
  page.opened = win;
  heldTimers(() => {
    const { windowButton } = setup('closed', { kept: { [dock.WINDOW_KEY]: JSON.stringify(KEPT) } });
    windowButton.click();
    assert.equal(page.asked[0][2], 'popup,width=391,height=1160,left=1600,top=40');
    assert.deepEqual(win.moved, [1600, 40]);
    assert.equal(win.focused, 1);
  });
});

test('a refused reopening opens them beside the list and keeps them as in a window', () => {
  page.opened = null;
  heldTimers(() => {
    const { d, panel, toggle, calls } = setup('popped', { here: true });
    assert.equal(page.asked.length, 1);
    assert.equal(d.shown, true);
    assert.equal(panel.hidden, false);
    assert.deepEqual(look(toggle), OPEN);
    assert.deepEqual(calls.why, ['restore']);
    assert.equal(data.get(dock.DOCK_KEY), 'popped', 'the next page tries the window again');
  });
});

test('a second tab leaves the options in another tab\'s window', () => {
  page.opened = fakeWindow(dock.WINDOW_PAGE);
  heldTimers(() => {
    const { d, panel, calls } = setup('popped', { kept: { [dock.ALIVE_KEY]: String(Date.now() - 400) } });
    assert.equal(page.asked.length, 0, 'no window asked for');
    assert.equal(d.state, 'closed');
    assert.equal(panel.hidden, true);
    assert.equal(calls.blocked, 0);
    assert.equal(data.get(dock.DOCK_KEY), 'popped');
  });
});

test('leaving the page leaves the window open, waiting, and keeps where it is', () => {
  const win = fakeWindow(dock.WINDOW_PAGE, { screenX: 1700 });
  page.opened = win;
  heldTimers(() => {
    const { d, panel } = setup('closed');
    d.popOut();
    // In the window: its place is kept as it moves.
    panel.ownerDocument = win.document;
    d.check();
    assert.equal(JSON.parse(data.get(dock.WINDOW_KEY)).left, 1700);
    win.screenX = 1720;
    page.listeners.pagehide();
    assert.equal(win.closedBy, 0, 'not closed');
    assert.equal(win.orphaned, 1, 'told to wait for the next page');
    assert.equal(JSON.parse(data.get(dock.WINDOW_KEY)).left, 1720);
    assert.equal(data.get(dock.DOCK_KEY), 'popped');
  });
});

test('the window\'s page closes itself, waits dimmed, and says it holds the options', () => {
  const html = fs.readFileSync(path.join(jsDir, '..', 'render-window.html'), 'utf-8');
  for (const word of ['rpOrphaned', 'rpAdopted', 'window.opener.closed', 'window.close()', dock.ALIVE_KEY]) {
    assert.ok(html.includes(word), word);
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
