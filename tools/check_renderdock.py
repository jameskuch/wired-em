"""Scripted browser check of the render options panel (2.56.0): docked under the cell
list, put away, and popped out into a window of its own.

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


def docked(c: Chrome, r: Report, ctx) -> None:
    r.start('docked under the cell list')
    r.check('the panel is open on a first visit, under the list, with its splitter',
            js(c, """(() => { const p = document.getElementById('panel-render');
              const list = document.getElementById('sidebar-top').getBoundingClientRect();
              const box = p.getBoundingClientRect();
              return !p.hidden && !document.getElementById('dock-splitter').hidden
                && p.closest('.sidebar') !== null && box.top >= list.bottom - 1 && box.height > 160; })()"""))
    r.check('Options in the toolbar says it is open',
            js(c, "document.getElementById('toggle-render').getAttribute('aria-expanded')") == 'true')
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
    # Put away and back.
    x, y, *_ = c.center('#rp-close')
    c.click(x, y)
    r.check('✕ puts it away and the list takes the column',
            js(c, "document.getElementById('panel-render').hidden && document.getElementById('dock-splitter').hidden"))
    x, y, *_ = c.center('#toggle-render')
    c.click(x, y)
    r.check('Options brings it back', js(c, "!document.getElementById('panel-render').hidden"))
    # The splitter.
    before = js(c, "document.getElementById('panel-render').getBoundingClientRect().height")
    x, y, *_ = c.center('#dock-splitter')
    c.press(x, y)
    c.move(x, y - 80, buttons=1)
    c.release(x, y - 80)
    after = js(c, "document.getElementById('panel-render').getBoundingClientRect().height")
    r.check(f'dragging the splitter gives it more of the column ({before:.0f} → {after:.0f} px)', after > before + 40)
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
        clip = js(c, """(() => { const b = document.querySelector('.sidebar').getBoundingClientRect();
            return { x: b.left, y: b.top, width: b.width, height: b.height }; })()""")
        (ctx.shots / 'docked.png').write_bytes(c.shot(clip))


def popped(c: Chrome, r: Report, ctx) -> None:
    r.start('in a window of its own')
    x, y, *_ = c.center('#rp-pop')
    c.click(x, y)
    # The window's page loads before the panel moves in.
    r.check('⧉ moves the panel out of the page',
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
        r.check('the toolbar says the options are open elsewhere',
                'own window' in js(c, "document.getElementById('toggle-render').title"))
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
        # Docked again by its own button.
        win.click('#rp-pop')
    finally:
        win.detach()
    time.sleep(0.6)
    r.check('⇤ docks it again and closes the window',
            js(c, "!!document.getElementById('panel-render') && !document.getElementById('panel-render').hidden")
            and js(c, "document.getElementById('panel-render').parentElement.classList.contains('sidebar')"))
    # Closed by the person: docked again.
    x, y, *_ = c.center('#rp-pop')
    c.click(x, y)
    time.sleep(0.6)
    js(c, f'{WINDOW}.close()')
    r.check('closing the window docks the options again',
            c.wait_for("!!document.getElementById('panel-render') && "
                       "!document.getElementById('panel-render').hidden", 4))
    r.check('…and the controls still work there',
            js(c, """(() => { const b = document.getElementById('rp-technique'); b.value = 'poisson';
                b.dispatchEvent(new Event('change', { bubbles: true }));
                return document.getElementById('render-method').value; })()""") == 'poisson')
    c.settle(2)
    errors = [e['params']['exceptionDetails'].get('exception', {}).get('description', '')[:300]
              for e in c.events if e.get('method') == 'Runtime.exceptionThrown']
    r.check('no exception in the page', not errors, errors)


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
        x, y, *_ = z.center('#rp-pop')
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
    parser.add_argument('--only', help='docked,popped,zoom')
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
        sections = {'docked': docked, 'popped': popped, 'zoom': zoomed}
        wanted = ctx.only.split(',') if ctx.only else list(sections)
        for name in wanted:
            sections[name](c, r, ctx)
    finally:
        c.close()
    return r.summary()


if __name__ == '__main__':
    sys.exit(main())
