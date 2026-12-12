// Where the render options are (2.56.0): open beside the cell list, put away, or in a
// window of their own.  The panel is one set of elements wherever it is: popped out,
// they move into the new window's document and back, so its listeners, ids and values
// go with it and nothing has to be kept in step between two copies.  app.js finds the
// moved elements through `doc()`.
//
// In the page they open as Display & context does (2.61.0, the user's request), from
// the 3D view's toolbar over the view, just right of the cell list, and only one of
// the two is open at a time (app.js, `onShow` and `hide`).  The toolbar's Render
// options is Display & context's button, its ▸ turning ▾ while they are open there;
// ⧉ beside it opens their window, or brings it to the front.  They were docked under
// the cell list from 2.56.0 to 2.60.0, with a bar to share the column.
//
// The window opens on a page of this site, static/render-window.html, takes the
// page's style sheets once that has loaded, and shows the hover help in itself
// (helphover.js).  It was about:blank until 2.56.3: a window built inside the blank
// page it opens with never loads a document of its own, so it laid out in quirks mode
// and kept 100 % zoom whatever the site's zoom was, and the pointer was reported off
// the controls in it.
//
// Options left in their window come back in it (2.69.0, the user's request): a reload
// of the page, the server's reload banner included, leaves the window where it is and
// the page that loads takes it back by its name, which a browser allows without a
// click (measured in Chrome with its pop-up blocker on).  Its place and size are kept
// in the browser, so a window opened again (⧉, or after the browser restarted) opens
// where the last one was; a window nobody clicked for is refused unless the site may
// open pop-ups, and the options then open beside the cell list.  The window's own page
// closes it once this tab has gone, or once no page took it back within 30 s.  Until
// 2.68.0 a reload closed the window and the options came back open in the page.

import { bindHelp, hideHelp } from './helphover.js';

export const DOCK_KEY = 'sbfsem:render-panel';
/** The window's last place and size: `windowGeometry`, as JSON. */
export const WINDOW_KEY = 'sbfsem:render-window';
/**
 * When the window's own page last said it holds the options (every second): a second
 * tab of the site leaves them in that tab's window rather than open one of its own.
 */
export const ALIVE_KEY = 'sbfsem:render-window-alive';
/** In this tab's session: the options are in its window (kept across its reloads). */
export const HERE_KEY = 'sbfsem:render-window-here';
const ALIVE_MS = 3000;
const WINDOW_NAME = 'sbfsem-render-options';
/** The page the window opens on. */
export const WINDOW_PAGE = '/static/render-window.html';
/** How long the window's page may take to load before the options open in the page again. */
const PAGE_WAIT_MS = 15000;

/** Whether `win` shows the window's page, loaded, so the panel can move in. */
export function pageReady(win) {
  try {
    return win.location.pathname === WINDOW_PAGE && win.document.readyState !== 'loading'
      && !!win.document.body;
  } catch {
    return false;    // another site's page (a sign-in): not ours to touch
  }
}

/**
 * Where a page starts the options from what it kept: open beside the cell list, in
 * their window (2.69.0), or put away.  Put away unless kept otherwise, as Display &
 * context starts; 2.56.0 to 2.60.0 kept 'docked' for the options under the cell list,
 * which start put away too.
 */
export function storedState(value) {
  return value === 'open' || value === 'popped' ? value : 'closed';
}

const whole = (v) => (Number.isFinite(v) ? Math.round(v) : null);

/**
 * Where window `win` is and how big: its place on the screen and outer size, as
 * `moveTo` and `resizeTo` take them, and the size of the page in it, as `window.open`
 * takes it.  Null when the window gives no size (closed, or not laid out).
 */
export function windowGeometry(win) {
  const g = {
    left: whole(win?.screenX), top: whole(win?.screenY),
    width: whole(win?.outerWidth), height: whole(win?.outerHeight),
    innerWidth: whole(win?.innerWidth), innerHeight: whole(win?.innerHeight),
  };
  const sized = g.width > 0 && g.height > 0 && g.innerWidth > 0 && g.innerHeight > 0;
  return Object.values(g).every((v) => v !== null) && sized ? g : null;
}

/** The kept place and size, or null when nothing (or nothing whole) was kept. */
export function storedGeometry(text) {
  let g = null;
  try { g = JSON.parse(text); } catch { return null; }
  if (!g || typeof g !== 'object') return null;
  const sizes = ['width', 'height', 'innerWidth', 'innerHeight'];
  if (![...sizes, 'left', 'top'].every((k) => Number.isFinite(g[k]))) return null;
  if (!sizes.every((k) => g[k] >= 200 && g[k] <= 20000)) return null;
  return Object.fromEntries([...sizes, 'left', 'top'].map((k) => [k, Math.round(g[k])]));
}

/** `window.open`'s features: where the last window was, else `first` (left, top, width, height). */
export function windowFeatures(kept, first) {
  const at = kept
    ? { left: kept.left, top: kept.top, width: kept.innerWidth, height: kept.innerHeight }
    : first;
  return `popup,width=${at.width},height=${at.height},left=${at.left},top=${at.top}`;
}

/**
 * Whether a page that loads with the options kept in their window takes one back:
 * yes in the tab that had it (`here`), and in any tab when no window has said it holds
 * them in the last few seconds (`alive`, ms since the epoch).
 */
export function takesWindow(here, alive, now) {
  if (here) return true;
  const last = Number(alive);
  return !(Number.isFinite(last) && last > 0 && now - last < ALIVE_MS);
}

/** A toolbar button that opens a panel over the view: ▾ and lit while it is open, ▸ otherwise. */
export function markToggle(button, open) {
  button.setAttribute('aria-expanded', String(open));
  button.classList.toggle('open', open);
  const caret = button.querySelector('.caret');
  if (caret) caret.textContent = open ? '▾' : '▸';
}

const read = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const write = (key, value) => {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch { /* a private window: kept for this page only */ }
};
const readHere = () => { try { return globalThis.sessionStorage?.getItem(HERE_KEY) === '1'; } catch { return false; } };
const writeHere = (on) => {
  try {
    if (on) globalThis.sessionStorage?.setItem(HERE_KEY, '1');
    else globalThis.sessionStorage?.removeItem(HERE_KEY);
  } catch { /* storage refused */ }
};

const IN_WINDOW = 'Open the render options in a window of their own';

export class RenderDock {
  /**
   * `panel` the render options, `home` what they open in (the 3D view's tool panels),
   * `toggle` the toolbar's Render options, `windowButton` its ⧉, `popButton` and
   * `closeButton` the panel's own; `onShow()` as they open in the page,
   * `onChange(dock)` after every move, `onBlocked(why)` when the browser refuses the
   * window: 'click' for ⧉, 'restore' for one the page reopened as it loaded.
   */
  constructor({ panel, home, toggle, windowButton, popButton, closeButton, onShow, onChange, onBlocked }) {
    Object.assign(this, { panel, home, toggle, windowButton, popButton, closeButton });
    this.onShow = onShow ?? (() => {});
    this.onChange = onChange ?? (() => {});
    this.onBlocked = onBlocked ?? (() => {});
    this.win = null;
    this.poll = null;
    this.waiting = null;
    this.title = '';
    this.geometry = '';
    // Taken out of the window while its page is still there: when a window's document
    // shuts down, Chrome takes the listeners off every node still in it (measured: a
    // panel brought back after the close answered no input).
    this.onWindowHide = () => {
      if (this.panel.ownerDocument === document) return;
      this.home.prepend(this.panel);
      this.apply();
      setTimeout(() => this.check(), 0);
    };
    // Open, put away or in their window, as last left.
    const kept = storedState(read(DOCK_KEY));
    this.state = kept === 'popped' ? 'closed' : kept;
    toggle.addEventListener('click', () => this.toggleOpen());
    windowButton.addEventListener('click', () => this.popOut());
    popButton.addEventListener('click', () => (this.popped ? this.dock() : this.popOut()));
    closeButton.addEventListener('click', () => this.close());
    // A reload, the server's reload banner or the tab closing: the window is left as it
    // is, for the page that loads next to take back.  Its own page closes it when this
    // tab has gone or no page took it back (static/render-window.html).
    window.addEventListener('pagehide', () => {
      if (!this.popped || !this.win || this.win.closed) return;
      this.keepGeometry();
      try { this.win.rpOrphaned?.(); } catch { /* not our page in it */ }
    });
    this.apply();
    if (kept === 'popped') this.restore();
  }

  /**
   * The options were in their window when this tab last left them: take it back, or
   * open one where it was.  A second tab leaves them put away while another tab's
   * window holds them; a window the browser refuses (nobody clicked) opens them beside
   * the list instead, and they are still kept as in a window for the next page.
   */
  restore() {
    if (!takesWindow(readHere(), read(ALIVE_KEY), Date.now())) return;
    if (this.popOut({ restoring: true })) return;
    this.state = 'open';
    this.apply();
    this.onBlocked('restore');
  }

  /** Whether the options are open in the page, beside the cell list. */
  get shown() { return this.state === 'open'; }

  get popped() { return this.state === 'popped'; }

  /** The document the panel is in now. */
  doc() { return this.panel.ownerDocument; }

  /** Render options in the toolbar: open beside the list (back from the window), or put away. */
  toggleOpen() {
    if (this.shown) this.close();
    else this.dock();
  }

  close() {
    if (this.popped) this.leaveWindow();
    this.state = 'closed';
    write(DOCK_KEY, 'closed');
    this.apply();
  }

  /** Put away because Display & context opened; a window is left as it is. */
  hide() {
    if (this.shown) this.close();
  }

  /** Open beside the cell list, back from the window if they are in one. */
  dock() {
    if (this.popped) this.leaveWindow();
    this.state = 'open';
    write(DOCK_KEY, 'open');
    this.onShow();
    this.apply();
  }

  /** Where a first window opens: beside the page's top left, as tall as a help with its movie. */
  firstPlace() {
    // Tall enough for a help with its movie to sit beside the hovered option without
    // scrolling (a help that has to scroll takes the pointer and covers the buttons).
    const room = window.screen?.availHeight || window.outerHeight;
    return {
      width: Math.max(380, Math.round(this.panel.getBoundingClientRect().width) + 40),
      height: Math.round(Math.min(room - 40, Math.max(760, window.outerHeight * 0.85))),
      left: Math.round(window.screenX + 40),
      top: Math.round(window.screenY + 60),
    };
  }

  /**
   * Into a window of their own; false when the browser refused one.  `restoring`: the
   * page is loading, nobody clicked, and the window is not brought to the front.
   */
  popOut({ restoring = false } = {}) {
    if (this.popped && this.win && !this.win.closed) { this.win.focus(); return true; }
    const kept = storedGeometry(read(WINDOW_KEY));
    // By name, with no address: a window this tab left open (a reload) comes back as it
    // is, where it is; otherwise the browser makes one, blank, which is then put where
    // the last one was and sent to the window's page.
    const win = window.open('', WINDOW_NAME, windowFeatures(kept, this.firstPlace()));
    if (!win) { if (!restoring) this.onBlocked('click'); return false; }
    let ours = false;
    try { ours = win.location.pathname === WINDOW_PAGE; } catch { /* another site's page */ }
    if (!ours) {
      // The features give the size of the page in it, which the site's zoom scales:
      // the outer size and place are set again as they were read.
      if (kept) {
        try { win.resizeTo(kept.width, kept.height); win.moveTo(kept.left, kept.top); } catch { /* refused */ }
      }
      win.location.replace(WINDOW_PAGE);
    }
    this.win = win;
    this.state = 'popped';
    write(DOCK_KEY, 'popped');
    writeHere(true);
    // The panel moves in once the page has loaded: looked for often until then, and
    // every so often after, for a window closed or reloaded with nothing fired here.
    const started = Date.now();
    this.waiting = setInterval(() => {
      if (this.win !== win || this.panel.ownerDocument !== document) {
        clearInterval(this.waiting);
        this.waiting = null;
      } else if (Date.now() - started > PAGE_WAIT_MS && !pageReady(win)) {
        // Never loaded (offline, or signed out and sent to sign in): open in the page.
        this.dock();
        this.onBlocked();
      } else {
        this.check();
      }
    }, 50);
    this.poll = setInterval(() => this.check(), 800);
    this.apply();
    if (!restoring) win.focus();
    return true;
  }

  /** Keep where the window is and how big, when that changed. */
  keepGeometry() {
    if (!this.win || this.win.closed) return;
    const g = windowGeometry(this.win);
    if (!g) return;
    const text = JSON.stringify(g);
    if (text === this.geometry) return;
    this.geometry = text;
    write(WINDOW_KEY, text);
  }

  /** The window closed, or its page loaded or reloaded: put away, or move the panel in. */
  check() {
    const win = this.win;
    if (!win) return;
    if (win.closed) { this.windowClosed(); return; }
    if (this.panel.ownerDocument === win.document) { this.keepGeometry(); return; }
    if (!pageReady(win)) return;
    try {
      this.mountInto(win);
    } catch {
      this.dock();
      this.onBlocked();
      return;
    }
    this.apply();
  }

  /** Give `win` the page's style sheets and move the panel into it. */
  mountInto(win) {
    const doc = win.document;
    hideHelp();
    // A window of this name left from before is started clean.
    doc.head.replaceChildren();
    doc.body.replaceChildren();
    doc.documentElement.lang = document.documentElement.lang || 'en';
    doc.documentElement.className = document.documentElement.className;
    doc.documentElement.style.cssText = document.documentElement.style.cssText;
    const meta = doc.createElement('meta');
    meta.setAttribute('charset', 'utf-8');
    doc.head.append(meta);
    for (const sheet of document.querySelectorAll('link[rel="stylesheet"]')) {
      const link = doc.createElement('link');
      link.rel = 'stylesheet';
      link.href = sheet.href;
      doc.head.append(link);
    }
    for (const style of document.querySelectorAll('style')) doc.head.append(doc.importNode(style, true));
    doc.title = this.title || 'Render options';
    doc.body.className = 'rp-window';
    doc.body.append(this.panel);
    bindHelp(win);
    win.removeEventListener('pagehide', this.onWindowHide);
    win.addEventListener('pagehide', this.onWindowHide);
    // A window taken back after a reload waits no longer (render-window.html).
    try { win.rpAdopted?.(); } catch { /* its page is older than 2.69.0 */ }
  }

  /**
   * The window was closed by the person: the options are put away, and Render options
   * in the toolbar opens them beside the list again.  (Docked again until 2.61.0, when
   * the dock was the column's foot; opening over the view, they would cover it, and
   * close Display & context, at a window closed to be rid of them.)
   */
  windowClosed() {
    this.leaveWindow();
    this.state = 'closed';
    write(DOCK_KEY, 'closed');
    this.apply();
  }

  leaveWindow() {
    writeHere(false);
    clearInterval(this.poll);
    clearInterval(this.waiting);
    this.poll = null;
    this.waiting = null;
    const win = this.win;
    this.win = null;
    hideHelp();
    this.home.prepend(this.panel);
    if (win && !win.closed) win.close();
  }

  /** The window's title follows the panel's. */
  setTitle(text) {
    this.title = text;
    if (this.win && !this.win.closed) this.win.document.title = text;
  }

  /** Show, hide and label everything for the state. */
  apply() {
    // Popped but still in this page: its window's page has not loaded yet, or is
    // loading again.
    this.panel.hidden = this.state === 'closed'
      || (this.popped && this.panel.ownerDocument === document);
    markToggle(this.toggle, this.shown);
    this.toggle.title = this.shown ? 'Hide the render options'
      : (this.popped ? 'Bring the render options back from their window, beside the cell list'
        : 'Show the render options beside the cell list');
    // ⧉ is lit while the window is open.
    this.windowButton.classList.toggle('open', this.popped);
    this.windowButton.setAttribute('aria-pressed', String(this.popped));
    this.windowButton.title = this.popped
      ? 'The render options are in their own window: bring it to the front' : IN_WINDOW;
    this.windowButton.setAttribute('aria-label', this.windowButton.title);
    this.popButton.textContent = this.popped ? '⇤' : '⧉';
    this.popButton.title = this.popped
      ? 'Put the render options back in the page, beside the cell list' : IN_WINDOW;
    this.popButton.setAttribute('aria-label', this.popButton.title);
    this.closeButton.title = this.popped
      ? 'Close the window and hide the render options (Render options in the toolbar brings them back)'
      : 'Hide the render options (Render options in the toolbar brings them back)';
    this.onChange(this);
  }
}
