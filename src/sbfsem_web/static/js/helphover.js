// The hover help: explanations shown only on a deliberate hover, with a drawing
// (helpfigures.js) or a movie of real renders (helpmovies.js) above the words.
// Moved out of app.js in 2.56.0 so the render options' own window
// (renderdock.js) shows the same help, movies included: each window that loads
// this module binds its own document.
//
// The text used to sit permanently under each control, which is accurate and in
// the way.  Anything carrying `data-help` gets a panel after a pause long enough
// that skimming across the toolbar never triggers one.

import { helpLayouts, pickHelpLayout } from './appcore.js';
import { buildFigure } from './helpfigures.js';
import {
  MOVIE_SHRINK, buildMovie, loadMovies, movieFor, movieManifest, setMovieWidth,
} from './helpmovies.js';

const HELP_DELAY_MS = 900;

/**
 * An explanation on a control of a cell's panel: the same hover help
 * everywhere in it -- after two seconds, beside the sidebar over the render
 * -- instead of a native tooltip here, a standing note there and two timings.
 */
const PANEL_HELP_DELAY_MS = 2000;
export function setHelp(el, text, figure = null) {
  el.dataset.help = text;
  el.dataset.helpDelay = String(PANEL_HELP_DELAY_MS);
  el.dataset.helpSide = 'right';
  // A drawing above the words (helpfigures.js), by name.
  if (figure) el.dataset.helpFigure = figure;
  else delete el.dataset.helpFigure;
  return el;
}

// One hover per window that shows help: the page, and the render options'
// own window while it is open (renderdock.js).  Each keeps its timer and panel.
const hovers = new Set();

/** Put away every help shown or waiting, in every window. */
export function hideHelp() {
  for (const hover of hovers) hover.hide();
}

// What a help is placed beside: a cell's panel or the render options, whose
// edge is the place to stand off from, not the control's own (a switch whose words
// wrap ends mid-panel, and its help would cover the panel).
const SIDE_PANELS = '.cell-panel, .render-panel';

class Hover {
  constructor(win) {
    this.win = win;
    this.doc = win.document;
    this.timer = null;
    this.el = null;
    this.stopMovie = null;
  }

  hide() {
    clearTimeout(this.timer);
    this.timer = null;
    if (this.stopMovie) { this.stopMovie(); this.stopMovie = null; }
    if (this.el) { this.el.remove(); this.el = null; }
  }

  show(target) {
    const text = target.dataset.help;
    if (!text) return;
    hideHelp();
    const { doc, win } = this;
    const el = doc.createElement('div');
    this.el = el;
    el.className = 'help-pop';
    el.setAttribute('role', 'tooltip');
    // `data-help-figure` names a drawing (helpfigures.js, built from constants) that
    // goes above the words and across all their columns.
    const figure = target.dataset.helpFigure ? buildFigure(target.dataset.helpFigure, doc) : null;
    // A render option's movie (helpmovies.js): real renders of a cell at a sweep of the
    // option's values, above the words like a figure.
    const spec = target.dataset.helpMovie
      ? movieFor(movieManifest(), target.dataset.helpMovie, target.dataset.helpTechnique) : null;
    const movie = spec ? buildMovie(spec, {
      current: target.dataset.helpValue,
      technique: target.dataset.helpTechnique || null,
      doc,
      reducedMotion: win.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false,
    }) : null;
    if (movie) this.stopMovie = movie.stop;
    if (figure || movie) {
      el.classList.add('has-figure');
      el.append(...[movie?.el, figure].filter(Boolean), doc.createTextNode(text));
    } else {
      el.textContent = text;
    }
    doc.body.append(el);

    // A long help (the Pathway one is nearly 3,000 characters) is taller than the
    // window in the ordinary column, and its last paragraphs were cut off: lay it
    // out in more columns until it fits.  Only a window too small even for that
    // gets a panel that scrolls, which then has to take the pointer.
    const limit = win.innerHeight - 16;
    const fit = () => pickHelpLayout(helpLayouts(win.innerWidth), limit, ({ columns, width }) => {
      el.style.width = columns > 1 ? `${width}px` : '';
      el.style.maxWidth = `${width}px`;
      el.style.columnCount = columns > 1 ? String(columns) : '';
      return el.getBoundingClientRect().height;
    });
    let layout = fit();
    // A window too small for the movie and the words (the render options' own
    // window): the movie drawn smaller, then the words alone, before a panel that
    // scrolls, which has to take the pointer and then covers the controls under it.
    if (!layout.fits && movie) {
      for (const share of MOVIE_SHRINK) {
        setMovieWidth(movie.el, share);
        layout = fit();
        if (layout.fits) break;
      }
    }
    if (!layout.fits && movie) {
      movie.stop();
      movie.el.remove();
      this.stopMovie = null;
      if (!figure) el.classList.remove('has-figure');
      layout = fit();
    }
    el.classList.toggle('scroll', !layout.fits);
    el.style.maxHeight = layout.fits ? '' : `${limit}px`;

    // Positioned after insertion so the measured size is real, and clamped so a
    // control at the right edge of a full toolbar still shows its panel.
    const anchor = target.getBoundingClientRect();
    const pop = el.getBoundingClientRect();
    let left = Math.max(8, Math.min(anchor.left, win.innerWidth - pop.width - 8));
    // Above the control: these live in the bottom toolbar, so below is off screen.
    let top = anchor.top - pop.height - 8;
    if (top < 8) top = anchor.bottom + 8;
    // And never past the bottom edge, whichever side it landed on.
    top = Math.max(8, Math.min(top, win.innerHeight - pop.height - 8));
    // `data-help-side="right"` (on the control or a panel holding it): beside the
    // panel, over the render, for help on a panel whose own controls sit right above
    // and below it.  "left" for a panel on the right of the window (Render compare's
    // layer options, 2.68.0); either takes the other side when its own has no room.
    const side = target.dataset.helpSide ?? target.closest('[data-help-side]')?.dataset.helpSide;
    const panel = target.closest(SIDE_PANELS)?.getBoundingClientRect();
    const right = Math.max(anchor.right, panel?.right ?? anchor.right);
    const leftEdge = Math.min(anchor.left, panel?.left ?? anchor.left);
    const fitsRight = right + 12 + pop.width <= win.innerWidth - 8;
    const fitsLeft = leftEdge - 12 - pop.width >= 8;
    const beside = side === 'right' ? (fitsRight ? 'right' : fitsLeft ? 'left' : null)
      : side === 'left' ? (fitsLeft ? 'left' : fitsRight ? 'right' : null) : null;
    if (beside) {
      left = beside === 'right' ? right + 12 : leftEdge - 12 - pop.width;
      top = Math.max(8, Math.min(anchor.top, win.innerHeight - pop.height - 8));
    }
    el.style.left = `${left}px`;
    el.style.top = `${top}px`;
  }

  bind() {
    const { doc, win } = this;
    const arm = (event) => {
      const target = event.target.closest?.('[data-help]');
      if (!target) return;
      clearTimeout(this.timer);
      // `data-help-delay`: a control that wants a longer, deliberate hover.
      const delay = Number(target.dataset.helpDelay) || HELP_DELAY_MS;
      this.timer = setTimeout(() => this.show(target), delay);
    };
    doc.addEventListener('pointerover', arm);
    doc.addEventListener('pointerout', (event) => {
      // A panel that scrolls is reached by moving onto it, and left by moving off.
      if (this.el?.contains(event.relatedTarget)) return;
      if (event.target.closest?.('[data-help]') || this.el?.contains(event.target)) this.hide();
    });
    // A pointer that leaves the window, a click, or a scroll all mean the
    // hover is over -- except on the panel itself, when it scrolls.
    doc.addEventListener('pointerdown', (event) => {
      if (!this.el?.contains(event.target)) this.hide();
    });
    win.addEventListener('blur', () => this.hide());
    win.addEventListener('scroll', (event) => {
      if (!this.el?.contains(event.target)) this.hide();
    }, true);
    doc.addEventListener('keydown', (e) => { if (e.key === 'Escape') this.hide(); });
    // A window that closes takes its hover with it.
    win.addEventListener('pagehide', () => { this.hide(); hovers.delete(this); });
  }
}

let moviesAsked = false;

/** Arm the hover help in `win` (the page by default; once per window). */
export function bindHelp(win = window) {
  for (const hover of hovers) if (hover.win === win) return;
  const hover = new Hover(win);
  hovers.add(hover);
  hover.bind();
  // The movies' manifest is small; the movies themselves load when a help shows one.
  if (!moviesAsked) {
    moviesAsked = true;
    setTimeout(() => { loadMovies(); }, 2500);
  }
}
