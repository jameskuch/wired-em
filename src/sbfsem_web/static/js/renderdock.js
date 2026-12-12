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
// (helphover.js).  It closes when the page goes.  It was about:blank until 2.56.3: a
// window built inside the blank page it opens with never loads a document of its own,
// so it laid out in quirks mode and kept 100 % zoom whatever the site's zoom was, and
// the pointer was reported off the controls in it.

import { bindHelp, hideHelp } from './helphover.js';

export const DOCK_KEY = 'sbfsem:render-panel';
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
 * Where a page starts the options from what it kept: open beside the cell list, or put
 * away.  Put away unless kept open, as Display & context starts; 2.56.0 to 2.60.0 kept
 * 'docked' for the options under the cell list, which start put away too.
 */
export function storedState(value) {
  return value === 'open' ? 'open' : 'closed';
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

const IN_WINDOW = 'Open the render options in a window of their own';

export class RenderDock {
  /**
   * `panel` the render options, `home` what they open in (the 3D view's tool panels),
   * `toggle` the toolbar's Render options, `windowButton` its ⧉, `popButton` and
   * `closeButton` the panel's own; `onShow()` as they open in the page,
   * `onChange(dock)` after every move, `onBlocked()` when the browser refuses the
   * window.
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
    // Taken out of the window while its page is still there: when a window's document
    // shuts down, Chrome takes the listeners off every node still in it (measured: a
    // panel brought back after the close answered no input).
    this.onWindowHide = () => {
      if (this.panel.ownerDocument === document) return;
      this.home.prepend(this.panel);
      this.apply();
      setTimeout(() => this.check(), 0);
    };
    // Open or put away as last left; a window does not reopen by itself after a
    // reload (the browser would block it), so options left in one come back open here.
    this.state = storedState(read(DOCK_KEY));
    toggle.addEventListener('click', () => this.toggleOpen());
    windowButton.addEventListener('click', () => this.popOut());
    popButton.addEventListener('click', () => (this.popped ? this.dock() : this.popOut()));
    closeButton.addEventListener('click', () => this.close());
    window.addEventListener('pagehide', () => { if (this.win && !this.win.closed) this.win.close(); });
    this.apply();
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
    // A reload closes the window; the options come back open in the page.
    write(DOCK_KEY, 'open');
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
    win.focus();
    return true;
  }

  /** The window closed, or its page loaded or reloaded: put away, or move the panel in. */
  check() {
    const win = this.win;
    if (!win) return;
    if (win.closed) { this.windowClosed(); return; }
    if (this.panel.ownerDocument === win.document || !pageReady(win)) return;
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
