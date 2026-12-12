"""Scripted browser check of the render options panel (2.56.0): open beside the cell list
as Display & context opens, one of the two at a time (2.61.0; docked under the list from
2.56.0 to 2.60.0), put away, and popped out into a window of its own, which a reload
leaves where it is and takes back (2.69.0).

    .venv/bin/python tools/check_renderdock.py                        # the dev server on :8765
    .venv/bin/python tools/check_renderdock.py --cell 943 --source NeitzInferiorMonkey
    .venv/bin/python tools/check_renderdock.py --shots /tmp/renderdock -v

It drives a headless Chrome for Testing over the DevTools protocol (the class in
check_dropdowns.py), in a throwaway profile.  The app's own browser pane refuses
``window.open``, so the window of its own is checked here: the panel's elements
move into it and back (static/js/renderdock.js), so the check reads both
documents, and drives the window through its own DevTools page.  The pure half
(levels, the title, a render of a cell's own, the remembered renders) is
``tests/js/test_renderpanel.mjs``, which the gate runs.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from check_dropdowns import Chrome, Report, find_chrome
from websockets.sync.client import connect

WINDOW = "window.open('', 'sbfsem-render-options')"
PAGE = '/static/render-window.html'     # the page the window opens on (renderdock.js)
STATE = 'window.sbfsem.state'
CLEAR = "try { localStorage.clear(); sessionStorage.clear(); } catch (e) {}"


def js(c: Chrome, expression: str, wait: bool = False):
    return c.ev(expression, wait=wait)


def shown_keys(c: Chrome, doc: str = 'document') -> list[str]:
    return js(c, f"""[...{doc}.querySelectorAll('#rp-body .field[data-key]')]
        .filter((l) => !l.hidden && !l.closest('.rp-step').hidden).map((l) => l.dataset.key)""")


def load(c: Chrome, cell: int, source: str) -> str:
    js(c, f"""(() => {{ const v = document.getElementById('volume'); v.value = {json.dumps(source)};
        v.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()""")
    time.sleep(0.5)
    js(c, f"""(() => {{ document.getElementById('neuron-id').value = '{int(cell)}';
        document.getElementById('load-form').requestSubmit(); }})()""")
    if not c.wait_for(f'{STATE}.neurons.size > 0', 90):
        raise RuntimeError(f'c{cell} was not listed')
    key = js(c, f'[...{STATE}.neurons.keys()].at(-1)')
    if not c.wait_for(f'window.sbfsem.renderer.meshes.has({json.dumps(key)})', 240):
        raise RuntimeError(f'c{cell} has no mesh')
    c.settle(3)
    return key


class Popup:
    """The render options' window, through its own DevTools page."""

    def __init__(self, c: Chrome, emulate: bool = True):
        port = next(a.split('=')[1] for a in c.proc.args if a.startswith('--remote-debugging-port='))
        target = None
        for _ in range(50):
            targets = json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json'))
            target = next((t for t in targets if t['type'] == 'page'
                           and t['url'].endswith(PAGE) and t.get('title', '').startswith('Render')), None)
            if target:
                break
            time.sleep(0.1)
        if not target:
            raise RuntimeError('the window of its own has no DevTools page')
        self._connection = connect(target['webSocketDebuggerUrl'], max_size=2 ** 27)
        self.ws = self._connection.__enter__()
        self._id = 0
        # Headless Chrome gives every window 800 x 477 whatever size is asked for: the size
        # renderdock.js asks for on a laptop screen, and the screen it fits on.
        if emulate:
            self.send('Emulation.setDeviceMetricsOverride', width=400, height=820, deviceScaleFactor=1,
                      mobile=False, screenWidth=1440, screenHeight=900)

    def send(self, method: str, **params):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({'id': mid, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv(timeout=60))
            if msg.get('id') == mid:
                if 'error' in msg:
                    raise RuntimeError(f'{method}: {msg["error"]}')
                return msg.get('result', {})

    def ev(self, expression: str):
        done = self.send('Runtime.evaluate', expression=expression, returnByValue=True, userGesture=True)
        if 'exceptionDetails' in done:
            raise RuntimeError(json.dumps(done['exceptionDetails'])[:600])
        return done['result'].get('value')

    def click(self, selector: str):
        x, y = self.ev(f"""(() => {{ const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect();
            return [r.left + r.width / 2, r.top + r.height / 2]; }})()""")
        self.send('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)
        self.send('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', buttons=1, clickCount=1)
        self.send('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y, button='left', buttons=0, clickCount=1)
        time.sleep(0.3)

    def hover(self, selector: str):
        x, y = self.ev(f"""(() => {{ const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect();
            return [r.left + 20, r.top + r.height / 2]; }})()""")
        self.send('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)

    def shot(self) -> bytes:
        import base64
        return base64.b64decode(self.send('Page.captureScreenshot', format='png')['data'])

    def detach(self):
        with contextlib.suppress(Exception):
            self._connection.__exit__(None, None, None)


TOGGLES = """(() => { const t = (id) => { const b = document.getElementById(id);
    return [b.querySelector('.caret')?.textContent, b.getAttribute('aria-expanded'), b.classList.contains('open')]; };
  return { render: !document.getElementById('panel-render')?.hidden, display: !document.getElementById('panel-display').hidden,
           renderButton: t('toggle-render'), displayButton: t('toggle-display'),
           window: document.getElementById('pop-render').classList.contains('open') }; })()"""
SHUT = ['▸', 'false', False]
OPEN = ['▾', 'true', True]


def beside(c: Chrome, r: Report, ctx) -> None:
    r.start('beside the cell list, one panel at a time')
    first = js(c, TOGGLES)
    r.check('a first visit has the options put away, Render options with Display & context\'s ▸',
            not first['render'] and first['renderButton'] == SHUT and first['displayButton'] == SHUT, first)
    look = js(c, """(() => { const s = (id) => { const c = getComputedStyle(document.getElementById(id));
        return [c.fontSize, c.paddingTop, c.paddingLeft, c.lineHeight, c.height, c.borderTopWidth]; };
        return [s('toggle-render'), s('toggle-display'), document.getElementById('toggle-render').textContent.trim()]; })()""")
    r.check('Render options is Display & context\'s button: its size, padding and dot',
            look[0] == look[1] and look[2] == '▸ Render options', look)
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    c.settle(1)
    place = js(c, """(() => { const box = document.getElementById('panel-render').getBoundingClientRect();
        const list = document.querySelector('.sidebar').getBoundingClientRect();
        const bar = document.getElementById('toggle-render').closest('.viewport-tools').getBoundingClientRect();
        const view = document.getElementById('viewport').getBoundingClientRect();
        return { left: box.left, listRight: list.right, bottom: box.bottom, bar: bar.top, top: box.top,
                 viewTop: view.top, height: box.height,
                 inList: !!document.getElementById('panel-render').closest('.sidebar') }; })()""")
    r.check('Render options opens them just right of the cell list, rising from the toolbar',
            not place['inList'] and 0 <= place['left'] - place['listRight'] <= 8
            and abs(place['bottom'] - place['bar']) <= 2 and place['height'] > 160, place)
    r.check('no higher than the top of the view', place['top'] >= place['viewTop'] - 1, place)
    state = js(c, TOGGLES)
    r.check('Render options shows ▾ and is lit while they are open', state['renderButton'] == OPEN, state)
    title = js(c, "document.getElementById('rp-title').textContent")
    r.check(f'the title names the cell with its volume ({title})', title.startswith(f'Render · c{ctx.cell}'), title)
    r.check('a first visit shows Simple',
            js(c, "document.querySelector('[data-level-pick=\"0\"]').getAttribute('aria-checked')") == 'true')
    counts = []
    for level in range(4):
        js(c, f"document.querySelector('[data-level-pick=\"{level}\"]').click()")
        c.settle(1)
        counts.append(len(shown_keys(c)))
    r.check(f'each level shows more options ({counts})', counts == sorted(counts) and counts[0] < counts[-1], counts)
    js(c, "document.querySelector('[data-level-pick=\"1\"]').click()")
    r.check('the level is kept in the browser',
            js(c, "localStorage.getItem('sbfsem:render-level')") == '1')
    # A setting a level hides shows anyway when it is away from the default.
    js(c, "document.querySelector('[data-level-pick=\"0\"]').click()")
    js(c, """(() => { const b = document.getElementById('tie-um'); b.value = '7';
        b.dispatchEvent(new Event('input', { bubbles: true })); b.dispatchEvent(new Event('change', { bubbles: true })); })()""")
    c.settle(1)
    raised = js(c, "(() => { const l = document.querySelector('#rp-body [data-key=\"tie_um\"]'); "
                   "return l && !l.hidden && l.classList.contains('raised'); })()")
    method = js(c, "document.getElementById('render-method').value")
    if method in ('closedcurve', 'poisson'):
        r.skip('a changed Standard option shows at Simple, tagged', f'{method} reads no Tie gaps')
    else:
        r.check('a changed Standard option shows at Simple, tagged', raised)
    js(c, "document.getElementById('rp-reset').click()")
    c.wait_for("document.querySelector('.status').textContent.startsWith('Rebuilt') "
               "|| document.querySelector('.status').textContent.includes('already')", 120)
    # One panel at a time, both ways.
    x, y, *_ = c.center('#toggle-display')
    c.click(x, y)
    state = js(c, TOGGLES)
    r.check('Display & context opening puts the render options away',
            state['display'] and not state['render'] and state['displayButton'] == OPEN
            and state['renderButton'] == SHUT, state)
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    state = js(c, TOGGLES)
    r.check('… and Render options opening puts Display & context away',
            state['render'] and not state['display'] and state['renderButton'] == OPEN
            and state['displayButton'] == SHUT, state)
    r.check('open is kept in the browser', js(c, "localStorage.getItem('sbfsem:render-panel')") == 'open')
    # Put away and back.
    x, y, *_ = c.center('#rp-close')
    c.click(x, y)
    state = js(c, TOGGLES)
    r.check('✕ puts it away, and Render options shows ▸ again', not state['render'] and state['renderButton'] == SHUT,
            state)
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    r.check('Render options brings it back', js(c, "!document.getElementById('panel-render').hidden"))
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    r.check('and a second click puts it away', js(c, "document.getElementById('panel-render').hidden"))
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    # The More menu opens inside the window.
    x, y, *_ = c.center('#defaults-menu-btn')
    c.click(x, y)
    box = js(c, """(() => { const m = document.getElementById('defaults-menu');
        const b = m.getBoundingClientRect();
        return [b.left, b.top, b.right, b.bottom, innerWidth, innerHeight, m.hidden]; })()""")
    r.check('More opens inside the window',
            not box[6] and box[0] >= 0 and box[1] >= 0 and box[2] <= box[4] and box[3] <= box[5]
            and box[3] > box[1], box)
    c.key('Escape')
    x, y, *_ = c.center('#rp-title')
    c.click(x, y)
    r.check('a click elsewhere closes More', js(c, "document.getElementById('defaults-menu').hidden"))
    if ctx.shots:
        (ctx.shots / 'beside.png').write_bytes(c.shot())


def popped(c: Chrome, r: Report, ctx) -> None:
    r.start('in a window of its own')
    # The toolbar's ⧉, beside Render options, with the options put away.
    if js(c, "!document.getElementById('panel-render').hidden"):
        js(c, "document.getElementById('rp-close').click()")
    x, y, *_ = c.center('#pop-render')
    c.click(x, y)
    # The window's page loads before the panel moves in.
    r.check('⧉ in the toolbar moves the panel out of the page',
            c.wait_for("document.getElementById('panel-render') === null", 10))
    inside = js(c, f"(() => {{ const w = {WINDOW}; return !!w.document.getElementById('panel-render'); }})()")
    r.check('… into the window', inside)
    if not inside:
        return
    win = Popup(c)
    try:
        # A page of this site with a doctype, not about:blank: laid out in standards
        # mode, as the page is (2.56.3).
        r.check('the window is a page of this site, in standards mode',
                win.ev('location.pathname') == PAGE and win.ev('document.compatMode') == 'CSS1Compat',
                [win.ev('location.href'), win.ev('document.compatMode')])
        r.check('the window has the page\'s style sheets',
                win.ev("getComputedStyle(document.getElementById('panel-render')).display") == 'flex')
        r.check('the window is titled with the cell',
                win.ev('document.title').startswith(f'Render · c{ctx.cell}'), win.ev('document.title'))
        state = js(c, TOGGLES)
        r.check('the toolbar\'s ⧉ is lit and says the options are in their own window; Render options shows ▸',
                state['window'] and 'own window' in js(c, "document.getElementById('pop-render').title")
                and state['renderButton'] == SHUT, state)
        # Display & context opens in the page, and the window stays.
        x, y, *_ = c.center('#toggle-display')
        c.click(x, y)
        r.check('Display & context opens with the window open, and the window keeps the options',
                js(c, "!document.getElementById('panel-display').hidden")
                and win.ev("!!document.getElementById('panel-render')"))
        x, y, *_ = c.center('#toggle-display')
        c.click(x, y)
        # The window's level buttons are the panel's.
        win.click('[data-level-pick="2"]')
        r.check('a level picked in the window is the panel\'s',
                js(c, "localStorage.getItem('sbfsem:render-level')") == '2'
                and win.ev("!document.querySelector('#rp-body [data-key=\"voxel2_blend_um\"]').hidden"))
        # The page's technique picker writes the window's controls, and the window's the page's.
        js(c, """(() => { const q = document.getElementById('quick-technique'); q.value = 'voxel2';
            q.dispatchEvent(new Event('change', { bubbles: true })); })()""")
        time.sleep(0.5)
        r.check('the toolbar picker writes the window\'s controls',
                win.ev("document.getElementById('render-method').value") == 'cylinder'
                and win.ev("document.getElementById('pathway').value") == 'voxel2')
        c.wait_for("!document.querySelector('.status').textContent.startsWith('Rebuilding')", 180)
        win.ev("""(() => { const s = document.getElementById('rp-technique'); s.value = 'closedcurve';
            s.dispatchEvent(new Event('change', { bubbles: true })); })()""")
        time.sleep(0.4)
        r.check('the window\'s picker sets the page\'s toolbar',
                js(c, "document.getElementById('quick-technique').value") == 'closedcurve')
        r.check('the scope note in the window says the cell differs',
                'differ' in win.ev("document.getElementById('render-scope').textContent"))
        # Help in the window.
        win.hover('#rp-body [data-key="pixel_size_um"]')
        time.sleep(1.6)
        size = win.ev('[innerWidth, innerHeight]')
        r.check(f'hover help shows in the window ({size[0]}×{size[1]} px), whole',
                win.ev("(() => { const h = document.querySelector('.help-pop'); "
                       "return !!h && !h.classList.contains('scroll'); })()"), size)
        # A person moves to the next control: the help goes.
        win.hover('#rp-title')
        time.sleep(0.2)
        # More, in the window.
        win.click('#defaults-menu-btn')
        box = win.ev("""(() => { const m = document.getElementById('defaults-menu');
            const b = m.getBoundingClientRect();
            return [b.left, b.top, b.right, b.bottom, innerWidth, innerHeight, m.hidden]; })()""")
        r.check('More opens inside the window',
                not box[6] and box[0] >= 0 and box[1] >= 0 and box[2] <= box[4] + 1 and box[3] > box[1], box)
        win.click('#rp-title')
        r.check('a click in the window closes More', win.ev("document.getElementById('defaults-menu').hidden"))
        # Apply from the window.
        win.click('#apply-selected')
        r.check('Apply in the window rebuilds the cell',
                c.wait_for("document.querySelector('.status').textContent.startsWith('Rebuilt')", 240),
                js(c, "document.querySelector('.status').textContent"))
        if ctx.shots:
            (ctx.shots / 'window.png').write_bytes(win.shot())
        # Back in the page by its own button, with Display & context open: one at a time.
        js(c, "document.getElementById('toggle-display').click()")
        win.click('#rp-pop')
    finally:
        win.detach()
    time.sleep(0.6)
    state = js(c, TOGGLES)
    r.check('⇤ puts it back beside the cell list, closes the window and puts Display & context away',
            state['render'] and not state['display'] and state['renderButton'] == OPEN and not state['window']
            and js(c, "document.getElementById('panel-render').parentElement.classList.contains('tool-panels')"),
            state)
    # Render options brings them back from the window too.
    x, y, *_ = c.center('#rp-pop')
    c.click(x, y)
    if c.wait_for("document.getElementById('panel-render') === null", 10):
        x, y, *_ = c.center('#toggle-render')
        c.click(x, y)
        time.sleep(0.4)
        state = js(c, TOGGLES)
        r.check('Render options brings them back from the window, open beside the list',
                state['render'] and state['renderButton'] == OPEN and not state['window']
                and js(c, "document.getElementById('panel-render').ownerDocument === document"), state)
    else:
        r.check('Render options brings them back from the window, open beside the list', False)
    # Closed by the person: put away.
    x, y, *_ = c.center('#rp-pop')
    c.click(x, y)
    c.wait_for("document.getElementById('panel-render') === null", 10)
    js(c, f'{WINDOW}.close()')
    r.check('closing the window puts the options away',
            c.wait_for("!!document.getElementById('panel-render') && "
                       "document.getElementById('panel-render').hidden", 4)
            and js(c, TOGGLES)['renderButton'] == SHUT, js(c, TOGGLES))
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    r.check('…Render options opens them again, and the controls still work there',
            js(c, """(() => { const b = document.getElementById('rp-technique'); b.value = 'poisson';
                b.dispatchEvent(new Event('change', { bubbles: true }));
                return document.getElementById('render-method').value; })()""") == 'poisson')
    c.settle(2)
    errors = [e['params']['exceptionDetails'].get('exception', {}).get('description', '')[:300]
              for e in c.events if e.get('method') == 'Runtime.exceptionThrown']
    r.check('no exception in the page', not errors, errors)


def _targets(c: Chrome) -> list[dict]:
    port = next(a.split('=')[1] for a in c.proc.args if a.startswith('--remote-debugging-port='))
    return [t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json')) if t['type'] == 'page']


def _windows(c: Chrome) -> list[str]:
    """The ids of the render options' windows open in `c`."""
    return [t['id'] for t in _targets(c) if t['url'].endswith(PAGE)]


def _quiet(c: Chrome, expression: str):
    """Evaluate in `c`'s page as no click would: `Chrome.ev` lends the page a click's
    activation, which lets a window open that a person's reload could not."""
    done = c.send('Runtime.evaluate', expression=expression, returnByValue=True, userGesture=False)
    return done.get('result', {}).get('value')


def _quiet_wait(c: Chrome, expression: str, seconds: float) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if _quiet(c, expression):
            return True
        time.sleep(0.1)
    return False


def _boot(c: Chrome) -> bool:
    """Wait, clicking nothing, for a page loaded or reloaded in `c` to have started."""
    return (_quiet_wait(c, "document.readyState === 'complete'", 30)
            and _quiet_wait(c, "!!document.querySelector('#volume') && "
                               "document.querySelector('#volume').options.length > 0", 30))


def _open_quietly(c: Chrome, url: str, script: str) -> bool:
    """Load `url` in `c` with `script` run first in each of its documents, clicking nothing."""
    c.emulate('mac')
    c.send('Page.addScriptToEvaluateOnNewDocument', source=script)
    c.send('Page.navigate', url=url)
    return _boot(c)


def reloaded(c: Chrome, r: Report, ctx) -> None:
    """Options left in their window come back in it (2.69.0): a reload keeps the same
    window, where it is, and the page takes it back; a browser started again opens one
    only where the site may open pop-ups, else the options open beside the list; a tab
    closing takes its window with it.  Each in a Chrome of its own, pop-ups blocked as
    a person's Chrome blocks them unless said, and no cell loaded: the shared Chrome's
    page clears the storage at every load, which is what a reload must keep."""
    r.start('the window kept across a reload')
    k = Chrome(find_chrome(ctx.chrome))
    try:
        k.emulate('mac')
        k.goto(ctx.url.rstrip('/') + '/')
        x, y, *_ = k.center('#pop-render')
        k.click(x, y)
        if not k.wait_for("document.getElementById('panel-render') === null", 10):
            r.check('the options move into their window', False)
            return
        first = _windows(k)
        win = Popup(k)
        try:
            win.ev("window.__kept = 'the same page'")
        finally:
            win.detach()
        time.sleep(1.0)
        kept = js(k, """[localStorage.getItem('sbfsem:render-panel'),
            JSON.parse(localStorage.getItem('sbfsem:render-window') || 'null')]""")
        r.check('kept as in their window, with where the window is', kept[0] == 'popped'
                and bool(kept[1]) and kept[1]['width'] > 0 and kept[1]['innerHeight'] > 0, kept)
        # The browser's reload: no click.  The window is told to wait as the page goes.
        win = Popup(k)
        try:
            # Whether the window dims, seen however briefly the reload takes.
            win.ev("""window.__waited = false; new MutationObserver(() => {
                if (document.body.classList.contains('rp-waiting')) window.__waited = true;
            }).observe(document.body, { attributes: true })""")
            k.send('Page.reload')
            booted = _boot(k)
            back = booted and _quiet_wait(k, "document.getElementById('panel-render') === null", 15)
            dimmed = win.ev('window.__waited')
            r.check('while the page reloads, the window waits, dimmed', dimmed)
            r.check('the reloaded page takes the options back into their window', back)
            r.check('…the same window, its page not reloaded',
                    _windows(k) == first and win.ev('window.__kept') == 'the same page',
                    [first, _windows(k), win.ev('window.__kept')])
            r.check('…no longer dimmed, and the controls answer',
                    not win.ev("document.body.classList.contains('rp-waiting')")
                    and win.ev("!!document.getElementById('panel-render')"))
            win.click('[data-level-pick="2"]')
            r.check('a level picked in the window after the reload is the page\'s',
                    js(k, "localStorage.getItem('sbfsem:render-level')") == '2')
            state = js(k, TOGGLES)
            r.check('⧉ is lit and Render options shows ▸', state['window'] and state['renderButton'] == SHUT, state)
            r.check('no pop-up note in the status line',
                    'pop-up' not in js(k, "document.querySelector('.status').textContent"),
                    js(k, "document.querySelector('.status').textContent"))
            r.check('the window\'s page says it holds the options',
                    time.time() * 1000 - float(js(k, "localStorage.getItem('sbfsem:render-window-alive')") or 0) < 3000)
        finally:
            win.detach()
        # The tab closes: its window goes with it.  Another tab keeps the browser running.
        main = next(t['id'] for t in _targets(k) if not t['url'].endswith(PAGE))
        port = next(a.split('=')[1] for a in k.proc.args if a.startswith('--remote-debugging-port='))
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/json/new?about:blank', method='PUT'))
        urllib.request.urlopen(f'http://127.0.0.1:{port}/json/close/{main}')
        end = time.time() + 5
        while time.time() < end and _windows(k):
            time.sleep(0.2)
        r.check('closing the tab closes its window', not _windows(k), _windows(k))
    finally:
        k.close()

    r.start('the browser started again, the options kept in their window')
    seed = ("try { if (location.pathname === '/') { localStorage.setItem('sbfsem:render-panel', 'popped'); "
            "localStorage.setItem('sbfsem:render-window', JSON.stringify({ left: 200, top: 100, "
            "width: 430, height: 1100, innerWidth: 420, innerHeight: 1000 })); } } catch (e) {}")
    b = Chrome(find_chrome(ctx.chrome))
    try:
        if not _open_quietly(b, ctx.url.rstrip('/') + '/', seed):
            r.check('the app starts', False)
            return
        time.sleep(1.5)
        state = js(b, TOGGLES)
        r.check('pop-ups blocked: no window, and the options open beside the cell list',
                not _windows(b) and state['render'] and state['renderButton'] == OPEN
                and js(b, "document.getElementById('panel-render').ownerDocument === document"), state)
        note = js(b, "document.querySelector('.status').textContent")
        r.check('…the status line says why, and how to have the window back', 'pop-ups' in note and '⧉' in note, note)
        r.check('…and the next page still tries the window',
                js(b, "localStorage.getItem('sbfsem:render-panel')") == 'popped')
    finally:
        b.close()
    a = Chrome(find_chrome(ctx.chrome),
               preferences={'profile': {'default_content_setting_values': {'popups': 1}}})
    try:
        _open_quietly(a, ctx.url.rstrip('/') + '/', seed)
        r.check('pop-ups allowed for the site: the options open in their window, nobody clicking',
                _quiet_wait(a, "document.getElementById('panel-render') === null", 15)
                and len(_windows(a)) == 1, _windows(a))
    finally:
        a.close()


def zoomed(c: Chrome, r: Report, ctx) -> None:
    """The window takes the site's zoom, as the page does: about:blank kept 100 % whatever
    the site was zoomed to (2.56.3).  Its own Chrome, with the zoom in its profile."""
    r.start('the site zoomed to 80 %')
    level = math.log(0.8) / math.log(1.2)
    host = urllib.parse.urlparse(ctx.url).hostname
    z = Chrome(find_chrome(ctx.chrome), preferences={'partition': {'per_host_zoom_levels': {'x': {
        host: {'zoom_level': level, 'last_modified': '13380000000000000'}}}}})
    try:
        z.emulate('mac')
        z.goto(ctx.url.rstrip('/') + '/', extra_script=CLEAR)
        load(z, ctx.cell, ctx.source)
        page = js(z, 'devicePixelRatio')
        x, y, *_ = z.center('#pop-render')
        z.click(x, y)
        if not z.wait_for("document.getElementById('panel-render') === null", 10):
            r.check('the options move into their window', False)
            return
        win = Popup(z, emulate=False)
        try:
            shown = win.ev('devicePixelRatio')
            r.check(f'the window is drawn at the page\'s zoom ({page:.2f})', abs(shown - page) < 0.01,
                    [page, shown])
            # Where the window says the pointer is, over a control it draws.
            win.ev("""window.__at = null; document.addEventListener('mousemove', (e) => {
                window.__at = [e.clientX, e.clientY, e.target.id]; }, true)""")
            x, y = win.ev("""(() => { const r = document.getElementById('rp-technique').getBoundingClientRect();
                return [r.left + r.width / 2, r.top + r.height / 2]; })()""")
            win.send('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y)
            time.sleep(0.2)
            at = win.ev('window.__at')
            r.check('the pointer lands on the control under it', bool(at) and at[2] == 'rp-technique', at)
        finally:
            win.detach()
    finally:
        z.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--url', default='http://127.0.0.1:8765', help='the dev server')
    parser.add_argument('--chrome', help="Chrome for Testing, if not in Playwright's cache")
    parser.add_argument('--cell', type=int, default=943)
    parser.add_argument('--source', default='NeitzInferiorMonkey')
    parser.add_argument('--only', help='beside,popped,reload,zoom')
    parser.add_argument('--shots', type=Path, help='save screenshots here')
    parser.add_argument('-v', '--verbose', action='store_true')
    ctx = parser.parse_args()
    if ctx.shots:
        ctx.shots.mkdir(parents=True, exist_ok=True)
    r = Report(ctx.verbose)
    c = Chrome(find_chrome(ctx.chrome))
    try:
        c.emulate('mac')
        c.goto(ctx.url.rstrip('/') + '/', extra_script=CLEAR)
        load(c, ctx.cell, ctx.source)
        sections = {'beside': beside, 'popped': popped, 'reload': reloaded, 'zoom': zoomed}
        wanted = ctx.only.split(',') if ctx.only else list(sections)
        for name in wanted:
            sections[name](c, r, ctx)
    finally:
        c.close()
    return r.summary()


if __name__ == '__main__':
    sys.exit(main())
