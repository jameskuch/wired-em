// Where the render options are (2.56.0): docked under the cell list, put away,
// or in a window of their own.  The panel is one set of elements wherever it
// is: popped out, they move into the new window's document and back, so its
// listeners, ids and values go with it and nothing has to be kept in step
// between two copies.  app.js finds the moved elements through `doc()`.
//
// The window opens on a page of this site, static/render-window.html, takes the
// page's style sheets once that has loaded, and shows the hover help in itself
// (helphover.js).  It closes when the page goes, and the panel docks again when it
// is closed.  It was about:blank until 2.56.3: a window built inside the blank page
// it opens with never loads a document of its own, so it laid out in quirks mode
// and kept 100 % zoom whatever the site's zoom was, and the pointer was reported
// off the controls in it.

import { bindHelp, hideHelp } from './helphover.js';

export const DOCK_KEY = 'sbfsem:render-panel';
export const DOCK_HEIGHT_KEY = 'sbfsem:render-dock-height';
const WINDOW_NAME = 'sbfsem-render-options';
/** The page the window opens on. */
export const WINDOW_PAGE = '/static/render-window.html';
/** How long the window's page may take to load before the options dock again. */
const PAGE_WAIT_MS = 15000;
const MIN_PANEL_PX = 170;
const MIN_LIST_PX = 140;

/** Whether `win` shows the window's page, loaded, so the panel can move in. */
export function pageReady(win) {
  try {
    return win.location.pathname === WINDOW_PAGE && win.document.readyState !== 'loading'
      && !!win.document.body;
  } catch {
    return false;    // another site's page (a sign-in): not ours to touch
  }
}

const read = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const write = (key, value) => {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch { /* a private window: kept for this page only */ }
};

export class RenderDock {
  /**
   * `panel` the render options, `splitter` the handle above them, `sidebar` the
   * column they dock in, `toggle` the toolbar's Options button, `popButton` and
   * `closeButton` the panel's own; `onChange(dock)` after every move;
   * `onBlocked()` when the browser refuses the window.
   */
  constructor({ panel, splitter, sidebar, toggle, popButton, closeButton, onChange, onBlocked }) {
    Object.assign(this, { panel, splitter, sidebar, toggle, popButton, closeButton });
    this.onChange = onChange ?? (() => {});
    this.onBlocked = onBlocked ?? (() => {});
    this.win = null;
    this.poll = null;
    this.waiting = null;
    this.title = '';
    // Taken out of the window while its page is still there: when a window's document
    // shuts down, Chrome takes the listeners off every node still in it (measured: a
    // panel brought back after the close answered no input).
    this.onWindowHide = () => {
      if (this.panel.ownerDocument === document) return;
      this.splitter.after(this.panel);
      this.apply();
      setTimeout(() => this.check(), 0);
    };
    // Put away or docked as last left; a window does not reopen by itself after a
    // reload (the browser would block it), so the options come back docked.
    this.state = read(DOCK_KEY) === 'closed' ? 'closed' : 'docked';
    const height = Number(read(DOCK_HEIGHT_KEY));
    if (height > 0) this.setHeight(height, { keep: false });
    toggle.addEventListener('click', () => this.toggleOpen());
    popButton.addEventListener('click', () => (this.popped ? this.dock() : this.popOut()));
    closeButton.addEventListener('click', () => this.close());
    this.bindSplitter();
    window.addEventListener('pagehide', () => { if (this.win && !this.win.closed) this.win.close(); });
    this.apply();
  }

  /** Whether the options can be seen: docked, or in their window. */
  get open() { return this.state !== 'closed'; }

  get popped() { return this.state === 'popped'; }

  /** The document the panel is in now. */
  doc() { return this.panel.ownerDocument; }

  toggleOpen() {
    if (this.popped) { this.win?.focus(); return; }
    this.state = this.open ? 'closed' : 'docked';
    write(DOCK_KEY, this.state);
    this.apply();
  }

  close() {
    if (this.popped) this.leaveWindow();
    this.state = 'closed';
    write(DOCK_KEY, 'closed');
    this.apply();
  }

  /** Back under the cell list. */
  dock() {
    if (this.popped) this.leaveWindow();
    this.state = 'docked';
    write(DOCK_KEY, 'docked');
    this.apply();
  }

  /** Into a window of their own; false when the browser refused one. */
  popOut() {
    if (this.popped && this.win && !this.win.closed) { this.win.focus(); return true; }
    // Tall enough for a help with its movie to sit beside the hovered option without
    // scrolling (a help that has to scroll takes the pointer and covers the buttons).
    const room = window.screen?.availHeight || window.outerHeight;
    const height = Math.round(Math.min(room - 40, Math.max(760, window.outerHeight * 0.85)));
    const width = Math.max(380, Math.round(this.panel.getBoundingClientRect().width) + 40);
    const left = Math.round(window.screenX + 40);
    const top = Math.round(window.screenY + 60);
    const win = window.open(WINDOW_PAGE, WINDOW_NAME,
      `popup,width=${width},height=${height},left=${left},top=${top}`);
    if (!win) { this.onBlocked(); return false; }
    this.win = win;
    this.state = 'popped';
    // The panel moves in once the page has loaded: looked for often until then, and
    // every so often after, for a window closed or reloaded with nothing fired here.
    const started = Date.now();
    this.waiting = setInterval(() => {
      if (this.win !== win || this.panel.ownerDocument !== document) {
        clearInterval(this.waiting);
        this.waiting = null;
      } else if (Date.now() - started > PAGE_WAIT_MS && !pageReady(win)) {
        // Never loaded (offline, or signed out and sent to sign in): docked again.
        this.leaveWindow();
        this.state = 'docked';
        write(DOCK_KEY, 'docked');
        this.apply();
        this.onBlocked();
      } else {
        this.check();
      }
    }, 50);
    this.poll = setInterval(() => this.check(), 800);
    this.apply();
    win.focus();
    return true;
  }

  /** The window closed, or its page loaded or reloaded: dock, or move the panel in. */
  check() {
    const win = this.win;
    if (!win) return;
    if (win.closed) { this.windowClosed(); return; }
    if (this.panel.ownerDocument === win.document || !pageReady(win)) return;
    try {
      this.mountInto(win);
    } catch {
      this.leaveWindow();
      this.state = 'docked';
      write(DOCK_KEY, 'docked');
      this.apply();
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
  }

  /** The window was closed by the person: the options dock again. */
  windowClosed() {
    this.leaveWindow();
    this.state = 'docked';
    write(DOCK_KEY, 'docked');
    this.apply();
  }

  leaveWindow() {
    clearInterval(this.poll);
    clearInterval(this.waiting);
    this.poll = null;
    this.waiting = null;
    const win = this.win;
    this.win = null;
    hideHelp();
    this.splitter.after(this.panel);
    if (win && !win.closed) win.close();
  }

  /** The window's title follows the panel's. */
  setTitle(text) {
    this.title = text;
    if (this.win && !this.win.closed) this.win.document.title = text;
  }

  /** The panel's share of the column, in pixels; `keep` stores it. */
  setHeight(px, { keep = true } = {}) {
    const column = this.sidebar.getBoundingClientRect().height || window.innerHeight;
    const h = Math.round(Math.max(MIN_PANEL_PX, Math.min(px, column - MIN_LIST_PX)));
    this.panel.style.setProperty('--dock-h', `${h}px`);
    if (keep) write(DOCK_HEIGHT_KEY, String(h));
    return h;
  }

  bindSplitter() {
    const handle = this.splitter;
    handle.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      handle.classList.add('dragging');
      handle.setPointerCapture(event.pointerId);
      const bottom = this.sidebar.getBoundingClientRect().bottom;
      const move = (ev) => { this.setHeight(bottom - ev.clientY - handle.offsetHeight / 2); };
      const stop = () => {
        handle.classList.remove('dragging');
        handle.removeEventListener('pointermove', move);
        handle.removeEventListener('pointerup', stop);
        handle.removeEventListener('pointercancel', stop);
      };
      handle.addEventListener('pointermove', move);
      handle.addEventListener('pointerup', stop);
      handle.addEventListener('pointercancel', stop);
    });
    handle.addEventListener('dblclick', () => {
      this.panel.style.removeProperty('--dock-h');
      write(DOCK_HEIGHT_KEY, null);
    });
  }

  /** Show, hide and label everything for the state. */
  apply() {
    const docked = this.state === 'docked';
    // Popped but still in this page: its window's page has not loaded yet, or is
    // loading again.
    this.panel.hidden = this.state === 'closed'
      || (this.popped && this.panel.ownerDocument === document);
    this.splitter.hidden = !docked;
    const open = this.open;
    this.toggle.setAttribute('aria-expanded', String(open));
    this.toggle.classList.toggle('open', open);
    this.toggle.title = this.popped
      ? 'The render options are in their own window: bring it to the front'
      : (open ? 'Hide the render options' : 'Show the render options under the cell list');
    this.popButton.textContent = this.popped ? '⇤' : '⧉';
    this.popButton.title = this.popped
      ? 'Dock the render options under the cell list again'
      : 'Open the render options in a window of their own';
    this.popButton.setAttribute('aria-label', this.popButton.title);
    this.closeButton.title = this.popped
      ? 'Close the window and hide the render options (Options in the toolbar brings them back)'
      : 'Hide the render options (Options in the toolbar brings them back)';
    this.onChange(this);
  }
}
