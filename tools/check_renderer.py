"""Scripted browser check of Renderer3D (static/js/render3d.js) and the Display panel.

    .venv/bin/python tools/check_renderer.py                       # the dev server on :8765
    .venv/bin/python tools/check_renderer.py --url http://127.0.0.1:8777 --cell 943 -v
    .venv/bin/python tools/check_renderer.py --only lifecycle,layers
    .venv/bin/python tools/check_renderer.py --only edgeon

It drives a headless Chrome for Testing over the DevTools protocol (the client and
the report are ``tools/check_dropdowns.py``'s), in a throwaway profile.  It is
outside the pytest gate: it needs a running server.  The pure half of the code it
exercises is covered by ``tests/js/test_layerbuffers.mjs`` and
``tests/js/test_display.mjs``, which the gate does run; what needs a WebGL context
is checked here, on synthetic meshes, so it needs no cell:

* ``lifecycle`` -- 20 changes of Render compare's pane count (panes come and go at the
  end; the ones that stay keep their renderers) leave the page with its own
  contexts only (when each change rebuilt every pane it created 105, tripped Chrome's
  limit of 16 live ones 89 times and lost the main viewport's for good); a disposed renderer holds no
  geometry or texture but the one sprite quad three.js shares, and no window
  listener; a flight in progress settles; renderers out of sight draw no frames.
* ``layers`` -- ``setVertexColors`` (in place, and orders of magnitude cheaper
  than a rebuild), ``setLayerOrder`` (a fixed draw order while the camera goes
  round), ``setLines``, per-ring colors in ``setDiscs``, framing a scene of
  rings alone, the points layer following a cell, a hidden cell's highlight.
* ``planes`` -- an orbit, a pan, a zoom and a view reset leave no vertex of a long scene cut
  away by the near or far plane, in perspective and in orthographic view (the orthographic
  camera's planes were overwritten with a perspective camera's by every view reset, so after
  an orbit or a pan the cells on the camera's side of the scene vanished, as if past an
  invisible boundary).
* ``edgeon`` -- an annotation ring and a traced outline in orthographic view, at four
  zooms and pixel ratios 1 and 2: edge-on lit across their width and one CSS pixel tall
  (the flat ribbon draws nothing), lit across it at the slant where a lift one way
  whatever the view would cancel the stroke, face-on the same pixels as the flat ribbon;
  a Depth's own height where that is more; the inverted viewport, One slice at a time's
  faded copies and a renderer of another size.  Any Depth (one section, 70 and 90 nm, and
  typed ones up to 500 nm) on the default's own triangles: as many as the one-pixel layer,
  three bytes a vertex more than the flat ribbon, and at 0, 10 and 45 degrees above the
  plane the ring's near and far sides as tall on the screen as a band of that depth
  (stroke times the sine plus depth times the cosine); edge-on, the ring fills its
  rectangle to the ends, as a band did.  Through the surface and of one
  color, the layer is drawn in one pass, to the pixel what two draw; painted or tested
  against depth it keeps two.
* ``skeleton`` -- a skeleton behind an opaque surface (2.58.0): hidden by it, and
  a click names the surface; with Through the surface on, drawn over it and a click
  names the skeleton, as lines and as tubes (front faces only), kept through an
  opacity change; off again, hidden again and tubes two-sided.
* ``undo`` -- needs ``--cell ID``: undo and redo put back a cell's Z range, a
  crop, Hold and a context sheet, and the gradient editor's preview never lands
  in the saved view.
"""

# ruff: noqa: UP031
# The JavaScript snippets below are filled with `%`: their braces would all need
# doubling in an f-string or `.format`, which buries the script they carry.

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_dropdowns import Chrome, Report, find_chrome  # noqa: E402

# Added to every document: every WebGL context the page makes, kept so a check can
# ask whether each is still alive.
TRACK = r"""
(() => {
  window.__ctx = [];
  const orig = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, ...rest) {
    const gl = orig.call(this, type, ...rest);
    if (gl && /webgl/.test(String(type))) window.__ctx.push(gl);
    return gl;
  };
})();
"""

HELPERS = r"""
window.__make = (w = 600, h = 400) => {
  const div = document.createElement('div');
  div.style.cssText = `position:fixed;left:0;top:0;width:${w}px;height:${h}px;z-index:99999`;
  document.body.append(div);
  const r = new (window.sbfsem.renderer.constructor)(div);
  r.__div = div;
  return r;
};
// A rippled sheet of 2 n^2 triangles over 40 um x 40 um, shifted by (dx, dy).
window.__sheet = (n, dx = 0, dy = 0) => {
  const vertices = new Float32Array((n + 1) * (n + 1) * 3); const faces = [];
  let v = 0;
  for (let i = 0; i <= n; i += 1) for (let j = 0; j <= n; j += 1) {
    const x = i / n * 40; const y = j / n * 40;
    vertices[v] = x + dx; vertices[v + 1] = y + dy; vertices[v + 2] = 3 * Math.sin(x / 5) * Math.cos(y / 5); v += 3;
  }
  for (let i = 0; i < n; i += 1) for (let j = 0; j < n; j += 1) {
    const a = i * (n + 1) + j; faces.push(a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1);
  }
  return { vertices, faces, n_faces: n * n * 2, n_vertices: (n + 1) * (n + 1) };
};
// A pane's worth of content: surface, wireframe, rings and a point cloud.
window.__fill = (r, key = 'S/1') => {
  r.setMesh(key, window.__sheet(150), { color: '#ffd400', opacity: 1 });
  r.setWireframe(key, true);
  const nodes = [];
  for (let k = 0; k < 400; k += 1) {
    nodes.push({ id: k, z_section: k, type_code: 1, radius_um: 1 + (k % 5) * 0.2,
                 xyz_um: [5 + (k % 30), 5 + ((k * 7) % 30), k * 0.07] });
  }
  r.setDiscs(key, nodes, { color: '#0019ff', through: true });
  const xyz = []; const col = [];
  for (let k = 0; k < 3000; k += 1) { xyz.push(k % 40, (k * 3) % 40, 0); col.push(1, 0, 0); }
  r.setPoints(key, xyz, col, { size: 3 });
  r.resetView();
};
"""


def js(c: Chrome, expression: str, wait: bool = False):
    return c.ev(expression, wait=wait)


def open_page(chrome: str, url: str, width: int = 1440, height: int = 900) -> Chrome:
    c = Chrome(chrome, width, height)
    c.emulate('mac', width, height)
    c.send('Page.addScriptToEvaluateOnNewDocument', source=TRACK)
    c.goto(url)
    js(c, HELPERS)
    return c


def load_cell(c: Chrome, cell: int, seconds: float = 240) -> str:
    before = js(c, 'window.sbfsem.state.neurons.size')
    js(c, """(() => { const i = document.getElementById('neuron-id'); i.value = '%d';
        document.getElementById('load-form').requestSubmit(); })()""" % cell)
    if not c.wait_for('window.sbfsem.state.neurons.size > %d' % before, 60):
        raise RuntimeError(f'c{cell} did not register')
    key = js(c, '[...window.sbfsem.state.neurons.keys()].at(-1)')
    if not c.wait_for('window.sbfsem.renderer.meshes.has(%s)' % json.dumps(key), seconds):
        raise RuntimeError(f'c{cell} has no mesh')
    time.sleep(0.5)
    return key


# -- lifecycle ---------------------------------------------------------------------

def lifecycle(c: Chrome, r: Report, cycles: int = 20):
    r.start(f'lifecycle: {cycles} pane-count changes')
    js(c, "document.querySelector('.tab[data-view=\"compare\"]').click()")
    time.sleep(1.0)
    start = js(c, 'window.__ctx.filter((g) => !g.isContextLost()).length')
    js(c, 'window.__old = [];')
    for cycle in range(cycles):
        n = 6 if cycle % 2 == 0 else 4
        js(c, """(() => { const cmp = window.sbfsem.compare;
            for (const p of cmp.panes) {
              window.__fill(p.renderer);
              // Drawn once, so the GPU counters below are what a pane that was looked at holds.
              p.renderer.webgl.render(p.renderer.scene, p.renderer.camera);
            }
            // Panes are added and taken away at the end: only those a lowered count
            // takes away are disposed; the ones that stay keep their renderers.
            window.__old.push(...cmp.panes.slice(%d).map((p) => p.renderer));
            cmp.setPaneCount(%d); })()""" % (n, n))
        time.sleep(0.1)
    time.sleep(1.0)
    final = js(c, """(() => ({
        created: window.__ctx.length,
        alive: window.__ctx.filter((g) => !g.isContextLost()).length,
        mainLost: window.sbfsem.renderer.webgl.getContext().isContextLost(),
        panes: window.sbfsem.compare.panes.length }))()""")
    r.check('the main viewport keeps its context', not final['mainLost'], final)
    r.check('only the page\'s own contexts are alive afterwards',
            final['alive'] == start - 4 + final['panes'] or final['alive'] == 1 + final['panes'], (start, final))
    old = js(c, """(() => { let geo = 0, tex = 0, prog = 0, lost = 0, held = 0;
        for (const x of window.__old) { const m = x.webgl.info.memory;
          geo += m.geometries; tex += m.textures; prog += x.webgl.info.programs.length;
          if (x.webgl.getContext().isContextLost()) lost += 1;
          held += x.meshes.size + x.discs.size + x.points.size; }
        return { renderers: window.__old.length, geo, tex, prog, lost, held }; })()""")
    r.check('every disposed renderer lost its context', old['lost'] == old['renderers'], old)
    r.check('no disposed renderer holds a mesh, ring or point layer', old['held'] == 0, old)
    r.check('no disposed renderer holds a texture or program', old['tex'] == 0 and old['prog'] == 0, old)
    r.check('a disposed renderer holds at most the one sprite quad three.js shares',
            old['geo'] <= old['renderers'], old)
    warnings = sum('Too many active WebGL' in json.dumps(e) for e in c.events
                   if e.get('method') in ('Log.entryAdded', 'Runtime.consoleAPICalled'))
    r.check('Chrome never warned of too many contexts', warnings == 0, warnings)

    base = c.send('Runtime.evaluate', expression='window')['result']['objectId']

    def window_listeners() -> dict:
        found: dict = {}
        for item in c.send('DOMDebugger.getEventListeners', objectId=base)['listeners']:
            found[item['type']] = found.get(item['type'], 0) + 1
        return found

    before = window_listeners()
    js(c, 'window.__keep = window.__make(); 1')
    alive = window_listeners()
    js(c, 'window.__keep.dispose(); window.__keep.__div.remove(); 1')
    after = window_listeners()
    pointer = ('pointermove', 'pointerup', 'pointercancel')
    r.check('a renderer adds window listeners while it lives', any(alive.get(k, 0) > before.get(k, 0) for k in pointer))
    r.check('dispose takes every one off',
            all(after.get(k, 0) == before.get(k, 0) for k in pointer), (before, alive, after))

    flight = js(c, """(async () => {
        const x = window.__make(); x.setMesh('M', window.__sheet(10), { color: '#ffd400' }); x.resetView();
        const p = x.flyTo([20, 20, 0], { duration: 5000 });
        x.dispose();
        const settled = await Promise.race([p.then(() => 'resolved'),
          new Promise((resolve) => setTimeout(() => resolve('pending'), 500))]);
        x.__div.remove();
        let again = true; try { x.dispose(); } catch (e) { again = String(e); }
        return { settled, again }; })()""", wait=True)
    r.check('a flight in progress settles when the renderer is disposed', flight['settled'] == 'resolved', flight)
    r.check('dispose twice is harmless', flight['again'] is True, flight)

    frames = js(c, """(async () => {
        const x = window.__make(); let n = 0; const render = x.webgl.render.bind(x.webgl);
        x.webgl.render = (...a) => { n += 1; return render(...a); };
        x.setMesh('M', window.__sheet(20), { color: '#ffd400' }); x.resetView();
        const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
        const fps = async () => { n = 0; await wait(600); return n; };
        const out = { running: await fps() };
        x.setPaused(true); await wait(100); out.paused = await fps();
        x.setPaused(false); await wait(100); out.resumed = await fps();
        x.__div.style.display = 'none'; await wait(200); out.hidden = await fps();
        x.__div.style.display = 'block'; await wait(300); out.shown = await fps();
        x.dispose(); x.__div.remove(); return out; })()""", wait=True)
    r.check('a renderer draws frames while it is shown', frames['running'] > 10, frames)
    r.check('a paused renderer draws none, and carries on when told', frames['paused'] == 0 and frames['resumed'] > 10, frames)
    r.check('a renderer whose container has no size draws none, and carries on when it has',
            frames['hidden'] == 0 and frames['shown'] > 10, frames)

    count = js(c, """(async () => {
        const cmp = window.sbfsem.compare; const seen = {};
        const hook = (name, x) => { seen[name] = 0; const render = x.webgl.render.bind(x.webgl);
          x.webgl.render = (...a) => { seen[name] += 1; return render(...a); }; };
        hook('main', window.sbfsem.renderer); cmp.panes.forEach((p, i) => hook('pane' + (i + 1), p.renderer));
        const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
        document.querySelector('.tab[data-view="render"]').click(); await wait(600);
        for (const k of Object.keys(seen)) seen[k] = 0;
        await wait(1000);
        return seen; })()""", wait=True)
    r.check('with the Render tab open only the main viewport draws',
            count['main'] > 20 and all(v == 0 for k, v in count.items() if k != 'main'), count)


# -- layers --------------------------------------------------------------------------

def layers(c: Chrome, r: Report):
    r.start('layers')

    out = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      const mesh = window.__sheet(450);
      x.setMesh('X/1', mesh, { color: '#ffd400', opacity: 1 }); x.setWireframe('X/1', true); x.resetView();
      const gl = x.webgl.getContext(); const px = new Uint8Array(4);
      const sync = () => { x.webgl.render(x.scene, x.camera); gl.readPixels(300, 200, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
      sync();
      const cam = () => JSON.stringify([x.camera.position.toArray(), x.controls.target.toArray(), x.camera.up.toArray()]);
      const cam0 = cam();
      const solid = x._meshPart('X/1', 'surface'); const wire = x._meshPart('X/1', 'wireframe');
      const flat = { vc: solid.material.vertexColors, color: solid.material.color.getHexString(),
                     wvc: wire.material.vertexColors, wcolor: wire.material.color.getHexString() };
      const rgb = new Float32Array(mesh.n_vertices * 3);
      const recolor = []; const rebuild = [];
      for (let k = 0; k < 6; k += 1) {
        for (let i = 0; i < rgb.length; i += 1) rgb[i] = ((i + k) % 11) / 11;
        let t = performance.now(); x.setVertexColors('X/1', rgb); sync(); recolor.push(performance.now() - t);
        t = performance.now(); x.setMesh('X/1', mesh, { vertexColors: rgb, opacity: 1 }); sync(); rebuild.push(performance.now() - t);
      }
      x.setMesh('X/1', mesh, { color: '#ffd400', opacity: 1 }); x.setWireframe('X/1', true);
      const solid2 = x._meshPart('X/1', 'surface'); const wire2 = x._meshPart('X/1', 'wireframe');
      x.setVertexColors('X/1', rgb);
      const on = { vc: solid2.material.vertexColors, color: solid2.material.color.getHexString(), wvc: wire2.material.vertexColors };
      const wrong = x.setVertexColors('X/1', new Float32Array(9));
      x.setVertexColors('X/1', null);
      const off = { vc: solid2.material.vertexColors, color: solid2.material.color.getHexString(),
                    wvc: wire2.material.vertexColors, wcolor: wire2.material.color.getHexString() };
      const med = (a) => [...a].sort((p, q) => p - q)[Math.floor(a.length / 2)];
      const result = { faces: mesh.n_faces, recolorMs: +med(recolor.slice(1)).toFixed(1), rebuildMs: +med(rebuild.slice(1)).toFixed(1),
        flat, on, off, wrong, cameraKept: cam() === cam0 };
      x.dispose(); x.__div.remove(); return result;
    })()""")
    r.check('setVertexColors turns vertex colors on in place and the wireframe follows',
            out['on']['vc'] and out['on']['wvc'] and out['on']['color'] == 'ffffff', out)
    r.check('setVertexColors(null) gives the flat color back, surface and wireframe',
            not out['off']['vc'] and not out['off']['wvc']
            and out['off']['color'] == out['flat']['color'] and out['off']['wcolor'] == out['flat']['wcolor'], out)
    r.check('a color array of the wrong length changes nothing and answers false', out['wrong'] is False, out)
    r.check('a recolor does not move the camera', out['cameraKept'], out)
    r.check(f"a recolor is much cheaper than a rebuild at {out['faces']:,} faces",
            out['recolorMs'] * 5 < out['rebuildMs'], f"{out['recolorMs']} ms against {out['rebuildMs']} ms")

    # A finished render arrives as typed arrays (api.js decodeMeshReply): Float32Array
    # vertices (2.75.0; Float64Array before), Float64Array vertex_data, Uint32Array faces.  three.js's setIndex takes only an
    # Array or an attribute; a bare Uint32Array left the normals at zero and broke the
    # draw and every pick.  The same sheet both ways must draw and pick the same.
    typed = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      const sheet = window.__sheet(40);
      const plain = { ...sheet, vertices: Array.from(sheet.vertices),
        vertex_data: Array.from({ length: sheet.n_vertices }, (_, i) => (i % 17) / 17) };
      const typed = { ...plain, vertices: Float32Array.from(plain.vertices), faces: Uint32Array.from(plain.faces),
        vertex_data: Float64Array.from(plain.vertex_data) };
      const out = {};
      for (const [key, mesh] of [['A/1', plain], ['T/1', typed]]) {
        x.setMesh(key, mesh, { color: '#2f6fed', opacity: 1 });
        const g = x._meshPart(key, 'surface').geometry;
        out[key] = { shared: g.getAttribute('position').array === mesh.vertices,
          index: Array.from(g.index.array).join(), count: g.index.count,
          normals: Array.from(g.getAttribute('normal').array).join(),
          colors: Array.from(g.getAttribute('color')?.array || []).join() };
      }
      x.resetView(); x.webgl.render(x.scene, x.camera);
      const rect = x.webgl.domElement.getBoundingClientRect();
      for (const key of ['A/1', 'T/1']) {
        x.setStyle(key === 'A/1' ? 'T/1' : 'A/1', { visible: false });
        x.setStyle(key, { visible: true });
        const part = x._meshPart(key, 'surface');
        x.raycaster.setFromCamera({ x: 0.1, y: -0.05 }, x.camera);
        const hit = x.raycaster.intersectObject(part, false)[0];
        const near = x._nearTriangle(part, key, rect.width * 0.55, rect.height * 0.52, rect);
        out[key].ray = hit ? [hit.faceIndex, ...hit.point.toArray().map((v) => +v.toFixed(6))] : null;
        out[key].near = near ? near.world.map((v) => +v.toFixed(6)) : null;
      }
      const a = out['A/1']; const t = out['T/1'];
      const result = {
        faces: plain.n_faces, sameIndex: a.index === t.index && a.count === t.count && t.count === plain.faces.length,
        sameNormals: a.normals === t.normals && /[1-9]/.test(t.normals), sameColors: a.colors === t.colors && t.colors.length > 0,
        ray: [a.ray, t.ray], near: [a.near, t.near], shared: [a.shared, t.shared],
      };
      x.dispose(); x.__div.remove(); return result;
    })()""")
    r.check('typed-array faces build the same index as an Array', typed['sameIndex'], typed)
    r.check('a Float32Array mesh is drawn from its own array, an Array mesh from a copy',
            typed['shared'] == [False, True], typed['shared'])
    r.check('typed-array mesh: the same normals, not zero', typed['sameNormals'], typed)
    r.check('typed-array vertex_data colors the surface as an Array does', typed['sameColors'], typed)
    r.check('typed-array mesh: a ray and the pixel pick land where they do on the Array mesh',
            typed['ray'][0] is not None and typed['ray'][0] == typed['ray'][1]
            and typed['near'][0] is not None and typed['near'][0] == typed['near'][1], typed)

    order = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      const mk = (key, dx, dy) => x.setMesh(key, window.__sheet(30, dx, dy),
        { color: key === 'L1' ? '#ffd400' : '#56B4E9', opacity: 0.45 });
      mk('L1', 0, 0); mk('L2', 8, 0); mk('L3', 0, 8); x.resetView();
      const keys = ['L1', 'L2', 'L3'];
      const around = () => {
        const seen = new Set(); let frame = [];
        for (const k of keys) x._meshPart(k, 'surface').onBeforeRender = () => frame.push(k);
        for (let a = 0; a < 360; a += 15) {
          x.camera.position.set(20 + 60 * Math.cos(a * Math.PI / 180), 20 + 60 * Math.sin(a * Math.PI / 180), 25);
          x.controls.target.set(20, 20, 0); x.camera.lookAt(20, 20, 0); x.camera.updateMatrixWorld();
          frame = []; x.webgl.render(x.scene, x.camera); seen.add(frame.join(','));
        }
        return [...seen];
      };
      const without = around();
      keys.forEach((k, i) => x.setLayerOrder(k, i));
      const withOrder = around();
      const orders = keys.map((k) => x.meshes.get(k).renderOrder);
      const offsets = keys.map((k) => x._meshPart(k, 'surface').material.polygonOffsetFactor);
      x.setMesh('L2', window.__sheet(30), { color: '#56B4E9', opacity: 0.45 });
      const kept = x.meshes.get('L2').renderOrder;
      x.setLayerOrder('L2', null);
      const result = { without, withOrder, orders, kept, forgotten: x.meshes.get('L2').renderOrder,
                       unknown: x.setLayerOrder('nope', 1), offsets };
      x.dispose(); x.__div.remove(); return result;
    })()""")
    r.check('without setLayerOrder three translucent layers swap places as the camera goes round',
            len(order['without']) > 1, order)
    r.check('with it the draw order is the list order from every side', order['withOrder'] == ['L1,L2,L3'], order)
    r.check('layer groups render at index - 100 and later layers are offset in depth',
            order['orders'] == [-100, -99, -98] and order['offsets'] == [0, 1, 2], order)
    r.check('a rebuild keeps the place, null forgets it, an unknown key answers false',
            order['kept'] == -99 and order['forgotten'] == 0 and order['unknown'] is False, order)

    lines = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      const seg = [0, 0, 0, 10, 0, 0, 10, 0, 0, 10, 10, 0, NaN, 0, 0, 1, 1, 1, 0, 10, 0, 0, 0, 5];
      const cols = [1, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0.5, 0.5, 0.5, 1, 1, 1];
      const o = x.setLines('K/1', seg, { colors: cols, opacity: 0.8 });
      const out = { segments: o.geometry.getAttribute('position').count / 2, painted: o.material.vertexColors,
        through: o.material.depthTest === false, order: o.renderOrder, name: o.name, bounded: !x.bounds.isEmpty() };
      x.setLineStyle('K/1', { through: false }); out.depthAfter = o.material.depthTest;
      x.setZHide('K/1', { min: 1, max: 4 }); out.clip = o.material.clippingPlanes.length;
      x.setStyle('K/1', { visible: false }); out.hidden = !o.visible;
      x.setVolumeOffset('K', [5, 0, 0]); out.offset = o.position.x;
      out.none = x.setLines('K/2', [NaN, 0, 0, 0, 0, 0]);
      x.removeAll('K/1'); out.removed = !x.lines.has('K/1') && x.bounds.isEmpty();
      x.dispose(); x.__div.remove(); return out;
    })()""")
    r.check('setLines drops a non-finite segment and colors the rest per end',
            lines['segments'] == 3 and lines['painted'], lines)
    r.check('lines go through the surface at the point cloud\'s order, and back with through: false',
            lines['through'] and lines['order'] == 4 and lines['depthAfter'] is True, lines)
    r.check('lines follow the cell: Z range, visibility, volume offset, removal',
            lines['clip'] == 2 and lines['hidden'] and lines['offset'] == 5 and lines['removed'], lines)
    r.check('lines with nothing drawable are not a layer', lines['none'] is None, lines)

    rings = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      const nodes = [
        { id: 1, z_section: 1, type_code: 1, radius_um: 1, xyz_um: [0, 0, 0] },
        { id: 2, z_section: 2, type_code: 6, radius_um: 2, xyz_um: [5, 0, 0] },
        { id: 3, z_section: 3, type_code: 1, radius_um: 1, xyz_um: [10, 0, 0] },
        { id: 4, z_section: 4, type_code: 1, radius_um: 0, xyz_um: [15, 0, 0] },
        { id: 5, z_section: 5, type_code: 1, radius_um: 1, xyz_um: [20, 0, 0] }];
      const outlines = [{ location_id: 99, z_section: 2, z_um: 0.2, outline_um: [[0, 5], [4, 5], [4, 9], [0, 9]], cutouts_um: [] }];
      x.setDiscs('A', nodes, { outlines, color: '#ffffff', ringColors: [[1, 0, 0], null, [0, 0, 1], [9, 9, 9], 'lime'], outlineColors: [[0, 1, 0]] });
      const o = x.discs.get('A'); const a = o.geometry.getAttribute('color'); const SEG = 24;
      const at = (v) => Array.from(a.array.slice(v * 3, v * 3 + 3)).map((n) => +n.toFixed(3));
      const out = { vertices: a.count, matches: a.count === o.geometry.getAttribute('position').count,
        first: at(0), second: at(2 * SEG), third: at(2 * 2 * SEG), band: at(3 * 2 * SEG), name: o.name };
      x.setDiscs('B', nodes, { color: '#0019ff', ringColors: new Map([[3, [0, 1, 0]]]) });
      const b = x.discs.get('B').geometry.getAttribute('color');
      out.byId = [Array.from(b.array.slice(2 * SEG * 2 * 0 + 2 * SEG * 3, 2 * SEG * 3 + 3)).map((n) => +n.toFixed(3))];
      x.setDiscs('C', nodes, { color: '#0019ff' });
      out.plain = !x.discs.get('C').geometry.getAttribute('color');
      x.setDiscStyle('A', { color: '#ff00ff' }); out.ignored = x.discs.get('A').material.color.getHexString();
      x.setDiscStyle('C', { color: '#ff00ff' }); out.applied = x.discs.get('C').material.color.getHexString();
      out.ringIds = x.discs.get('A').userData.rings.map((n) => n.id);
      x.dispose(); x.__div.remove(); return out;
    })()""")
    r.check('per-ring colors follow the rings, indexed by the caller\'s own list (a closed curve and a '
            'ring with no radius take none of the buffer)',
            rings['first'] == [1, 0, 0] and rings['second'] == [0, 0, 1] and rings['third'] == [0, 1, 0], rings)
    r.check('an outline takes its own color after the rings and the buffer matches the positions',
            rings['band'] == [0, 1, 0] and rings['matches'], rings)
    r.check('a Map of colors by Location ID reaches the ring with that ID', rings['byId'] == [[0, 1, 0]], rings)
    r.check('an annotation with no color takes the layer color, and the layer ignores a later style color',
            rings['ignored'] == 'ffffff' and rings['applied'] == 'ff00ff' and rings['plain'], rings)
    r.check('selection still sees the rings it always did', rings['ringIds'] == [1, 3, 5], rings)

    bare = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      const nodes = [{ id: 1, z_section: 1, type_code: 1, radius_um: 2, xyz_um: [10, 20, 3] },
                     { id: 2, z_section: 2, type_code: 1, radius_um: 2, xyz_um: [30, 20, 6] }];
      const out = { empty: x.bounds.isEmpty() };
      const cam0 = x.camera.position.toArray();
      x.setDiscs('A', nodes, { color: '#0019ff' });
      out.rings = { empty: x.bounds.isEmpty(), max: x.bounds.max.toArray().map((n) => +n.toFixed(1)) };
      x.resetView(); out.moved = x.camera.position.toArray().some((v, i) => Math.abs(v - cam0[i]) > 1e-6);
      x.setLines('L', [0, 0, 0, 100, 100, 100]); out.lines = x.bounds.max.toArray();
      x.removeLines('L'); out.afterLines = x.bounds.max.toArray().map((n) => +n.toFixed(1));
      x.setPoints('P', [0, 0, 0, 50, 50, 50], [1, 0, 0, 1, 0, 0]); out.points = x.bounds.max.toArray();
      x.removePoints('P'); x.removeDiscs('A'); out.gone = x.bounds.isEmpty();
      x.setMesh('M', window.__sheet(10), { color: '#ffd400' });
      const box = () => [x.bounds.min.toArray(), x.bounds.max.toArray()].map((v) => v.map((n) => +n.toFixed(1)));
      const withMesh = JSON.stringify(box());
      x.setDiscs('M', [{ id: 1, z_section: 1, type_code: 1, radius_um: 500, xyz_um: [0, 0, 0] }]);
      out.meshWins = JSON.stringify(box()) === withMesh;
      // A cell with no surface of its own beside one: its rings count, and alone once the surface is hidden or gone.
      x.setDiscs('A2', [{ id: 1, z_section: 1, type_code: 1, radius_um: 5, xyz_um: [1000, 1000, 0] }]);
      const rings = new (x.bounds.constructor)().setFromObject(x.discs.get('A2'));
      out.ringBox = [rings.min.toArray(), rings.max.toArray()].map((v) => v.map((n) => +n.toFixed(1)));
      out.beside = box();
      x.setStyle('M', { visible: false }); out.hidden = box();
      x.setStyle('M', { visible: true }); x.removeDiscs('A2'); out.back = JSON.stringify(box()) === withMesh;
      x.setDiscs('A2', [{ id: 1, z_section: 1, type_code: 1, radius_um: 5, xyz_um: [1000, 1000, 0] }]);
      // Its surface removed, M is drawn by its own rings alone, and they count with A2's.
      x.removeMesh('M'); out.meshGone = box();
      const both = new (x.bounds.constructor)().setFromObject(x.discs.get('M'))
        .union(new (x.bounds.constructor)().setFromObject(x.discs.get('A2')));
      out.bothRings = [both.min.toArray(), both.max.toArray()].map((v) => v.map((n) => +n.toFixed(1)));
      x.dispose(); x.__div.remove(); return out;
    })()""")
    r.check('a scene of rings alone has bounds and Reset view frames it',
            bare['empty'] and not bare['rings']['empty'] and bare['moved'], bare)
    r.check('lines and points widen those bounds while there is no surface, and shrink them again',
            bare['lines'] == [100, 100, 100] and bare['afterLines'] == bare['rings']['max']
            and bare['points'] == [50, 50, 50] and bare['gone'], bare)
    r.check('a cell\'s own rings do not move the bounds its surface set', bare['meshWins'], bare)
    r.check('a cell with no surface of its own counts by its rings beside another cell\'s surface, '
            'and leaves the bounds when they go (2.30.3)',
            bare['beside'][0][:2] == [0.0, 0.0] and bare['beside'][1][:2] == bare['ringBox'][1][:2] and bare['back'], bare)
    r.check('with the surface hidden, the bounds are those rings alone; with it removed, they are those and '
            'the cell\'s own rings', bare['hidden'] == bare['ringBox'] and bare['meshGone'] == bare['bothRings'], bare)

    follow = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      x.setMesh('S/1', window.__sheet(10), { color: '#2f6fed' });
      x.setDiscs('S/1', [{ id: 7, z_section: 1, type_code: 1, radius_um: 2, xyz_um: [10, 20, 3] }], { color: '#0019ff' });
      x.setPoints('S/1', [1, 2, 3], [1, 0, 0]);
      x.select({ kind: 'annotation', key: 'S/1', locationId: 7, section: 1, zUm: 3, point: [10, 20, 3], px: 0, depth: 1, through: true });
      const shown = () => x.highlightGroup.children.map((o) => o.visible);
      const out = { shown: shown() };
      x.setStyle('S/1', { visible: false }); out.hiddenCell = shown(); out.pointsHidden = !x.points.get('S/1').visible;
      x.setStyle('S/1', { visible: true }); out.shownAgain = shown();
      x.setVolumeOffset('S', [1, 2, 3]); out.pointsOffset = x.points.get('S/1').position.toArray();
      x.setZHide('S/1', { min: 0, max: 2 }); out.pointsClipped = x.points.get('S/1').material.clippingPlanes.length;
      out.names = [x.discs.get('S/1').name, x.points.get('S/1').name];
      const m = window.__sheet(10); m.vertex_data = new Array(m.n_vertices).fill(0.3);
      x.setMesh('D/1', m, { color: '#2f6fed' }); out.scalars = x._scalars.has('D/1');
      const m2 = window.__sheet(10); x.setMesh('D/1', m2, { vertexColors: new Float32Array(m2.n_vertices * 3).fill(0.9) });
      x.setColormap({ map: 'Jet' });
      out.scalarsAfter = x._scalars.has('D/1');
      out.painted = x._meshPart('D/1', 'surface').geometry.getAttribute('color').array[0];
      x.dispose(); x.__div.remove(); return out;
    })()""")
    r.check('a hidden cell hides its selection highlight and shows it again', follow['shown'] == [True]
            and follow['hiddenCell'] == [False] and follow['shownAgain'] == [True], follow)
    r.check('the points layer follows the cell: visibility, volume offset, Z range',
            follow['pointsHidden'] and follow['pointsOffset'] == [1, 2, 3] and follow['pointsClipped'] == 2, follow)
    r.check('every layer object is named for its cell', follow['names'] == ['S/1', 'S/1'], follow)
    r.check('a rebuild with colors of its own is not repainted by a colormap change',
            follow['scalars'] and not follow['scalarsAfter'] and abs(follow['painted'] - 0.9) < 1e-6, follow)


# -- glow ------------------------------------------------------------------------------

def glow(c: Chrome, r: Report):
    r.start('glow')
    probe = """(() => {
      const x = window.__make(); x.setPaused(true);
      x.setMesh('S/1', window.__sheet(10), { color: '#2f6fed' });
      x.setDiscs('S/1', [{ id: 7, z_section: 1, type_code: 1, radius_um: 2, xyz_um: [10, 20, 3] },
                         { id: 8, z_section: 2, type_code: 1, radius_um: 2, xyz_um: [10, 20, 3.2] },
                         { id: 9, z_section: 3, type_code: 1, radius_um: 2, xyz_um: [10, 20, 3.4] }], { color: '#0019ff' });
      const ring = (id, z) => ({ kind: 'annotation', key: 'S/1', locationId: id, section: id - 6, zUm: z,
                                 point: [10, 20, z], px: 0, depth: 1, through: true });
      // A ring lies in a plane of constant Z: half its tube's extent in Z is the tube's radius.
      const tubes = (slot = 'primary') => {
        const group = x.highlightGroup.children.find((o) => o.userData.slot === slot);
        return group ? group.children.map((m) => {
          m.geometry.computeBoundingBox();
          const b = m.geometry.boundingBox;
          return { radius: (b.max.z - b.min.z) / 2, opacity: m.material.opacity };
        }) : null;
      };
      const settling = (slot = 'primary') => {
        const group = x.highlightGroup.children.find((o) => o.userData.slot === slot);
        return !!(group && group.userData.settle);
      };
      const later = (ms, slot = 'primary') => {
        const group = x.highlightGroup.children.find((o) => o.userData.slot === slot);
        if (group && group.userData.settle) group.userData.settle.t0 -= ms;
        x._settleHighlights();
      };
      const out = {};
      x.select(ring(7, 3));
      out.chosen = tubes(); out.chosenSettling = settling();
      later(200); out.held = tubes();
      later(450); out.midway = tubes(); out.midSettling = settling();
      later(5000); out.settled = tubes(); out.settledSettling = settling();
      x.preview(ring(8, 3.2)); out.previewed = tubes(); out.previewSettling = settling();
      x.preview(null);
      x._drawHighlight(x.selection); out.redrawn = tubes(); out.redrawnSettling = settling();
      x.setMarker('below', ring(8, 3.2)); out.second = tubes('below'); out.secondSettling = settling('below');
      later(5000, 'below'); out.secondSettled = tubes('below');
      x.setMarker('above', ring(9, 3.4)); out.above = tubes('above'); out.aboveSettling = settling('above');
      later(5000, 'above'); out.aboveSettled = !settling('above');
      x.pulse('above'); out.replayed = settling('above');
      out.colors = ['primary', 'above', 'below'].map((s) => x.markerColor(s));
      x.select(null);
      x.select({ kind: 'nodes', key: 'S/1', label: 'check', point: [10, 20, 3],
                 nodes: [{ xyz_um: [10, 20, 3], radius_um: 2 }], links: [] });
      out.nodes = tubes(); out.nodesSettling = settling();
      x.dispose(); x.__div.remove();
      return out;
    })()"""
    out = js(c, probe)
    chosen, settled = out['chosen'], out['settled']
    core0, glow0 = chosen[0]['radius'], chosen[1]['radius']
    r.check('a ring just chosen is drawn as it always was: a glow three times the tube, at 30 %',
            abs(glow0 / core0 - 3) < 0.01 and abs(chosen[1]['opacity'] - 0.3) < 1e-6 and out['chosenSettling'], chosen)
    r.check('and held there for a moment', out['held'][0]['radius'] == core0 and out['held'][1]['radius'] == glow0
            and out['held'][1]['opacity'] == chosen[1]['opacity'], out['held'])
    mid = out['midway']
    r.check('then it settles: between the two on the way',
            settled[0]['radius'] < mid[0]['radius'] < core0 and settled[1]['radius'] < mid[1]['radius'] < glow0
            and settled[1]['opacity'] < mid[1]['opacity'] < chosen[1]['opacity'] and out['midSettling'], out['midway'])
    r.check('the tube ends four fifths as thick, the glow two thirds as wide and as bright, and it stops',
            abs(settled[0]['radius'] / core0 - 0.8) < 0.01 and abs(settled[1]['radius'] / glow0 - 2 / 3) < 0.01
            and abs(settled[1]['opacity'] - 0.2) < 1e-6 and not out['settledSettling'], settled)
    shown, again = out['previewed'], out['redrawn']
    r.check('a ring that is only redrawn, or previewed from a menu row, is drawn settled at once',
            all(abs(a['radius'] - b['radius']) < 1e-6 and abs(a['opacity'] - b['opacity']) < 1e-6
                for a, b in zip(again, settled, strict=True))
            and abs(shown[1]['radius'] / shown[0]['radius'] - 2.5) < 0.01 and abs(shown[1]['opacity'] - 0.2) < 1e-6
            and not out['previewSettling'] and not out['redrawnSettling'], (shown, again))
    second, second_done = out['second'], out['secondSettled']
    r.check('the blue marker is chosen strong and settles the same way',
            out['secondSettling'] and abs(second[1]['radius'] / second[0]['radius'] - 3) < 0.01
            and abs(second_done[1]['radius'] / second[1]['radius'] - 2 / 3) < 0.01, (second, second_done))
    r.check('so is the red one, and a click on its row replays the emphasis',
            out['aboveSettling'] and out['aboveSettled'] and out['replayed']
            and abs(out['above'][1]['radius'] / out['above'][0]['radius'] - 3) < 0.01, out['above'])
    r.check('yellow, red and blue are three colors', len(set(out['colors'])) == 3, out['colors'])
    r.check('the skeleton check\'s rings, dozens at a time, are not pulsed and keep their faint glow',
            not out['nodesSettling'] and abs(out['nodes'][1]['opacity'] - 0.08) < 1e-6, out['nodes'])

    # A system that asks for less motion: every ring is settled at once.
    c.send('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'reduce'}])
    still = js(c, probe)
    c.send('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'no-preference'}])
    r.check('with reduced motion asked for, a chosen ring is settled at once',
            not still['chosenSettling'] and abs(still['chosen'][1]['opacity'] - 0.2) < 1e-6
            and abs(still['chosen'][0]['radius'] / core0 - 0.8) < 0.01, still['chosen'])


# -- undo ------------------------------------------------------------------------------

def planes(c: Chrome, r: Report):
    r.start('planes')
    out = js(c, """(() => {
      const result = {};
      for (const ortho of [false, true]) {
        const x = window.__make(); x.setPaused(true);
        // Two sheets 500 um apart: a scene several times longer than the camera's distance.
        x.setMesh('A/1', window.__sheet(40), { color: '#ffd400', opacity: 1 });
        x.setMesh('B/2', window.__sheet(40, 420, 280), { color: '#00d4ff', opacity: 1 });
        x.setOrthographic(ortho);
        x.resetView();
        const clipped = () => {
          x._syncPlanes(); x.camera.updateMatrixWorld(true); x.camera.updateProjectionMatrix();
          let bad = 0; let seen = 0;
          const v = x.camera.position.clone();
          for (const key of ['A/1', 'B/2']) {
            const obj = x._meshPart(key, 'surface'); obj.updateMatrixWorld(true);
            const pos = obj.geometry.attributes.position;
            for (let i = 0; i < pos.count; i += 7) {
              v.set(pos.getX(i), pos.getY(i), pos.getZ(i)).applyMatrix4(obj.matrixWorld);
              const p = v.clone().project(x.camera);
              // In front of the camera, and on the screen: the plane is what would cut it.
              const front = x.camera.isOrthographicCamera || v.clone().sub(x.camera.position).dot(x.camera.getWorldDirection(v.clone())) > 0;
              if (front && Math.abs(p.x) <= 1 && Math.abs(p.y) <= 1) { seen += 1; if (p.z < -1 || p.z > 1) bad += 1; }
            }
          }
          return [bad, seen];
        };
        const steps = [];
        const t = x.controls.target; const cam = x.camera; const d0 = cam.position.distanceTo(t);
        const orbit = (az, el) => {
          cam.position.set(t.x + d0 * Math.cos(el) * Math.cos(az), t.y + d0 * Math.cos(el) * Math.sin(az), t.z + d0 * Math.sin(el));
          cam.lookAt(t); x.controls.update();
        };
        steps.push(['reset', ...clipped()]);
        for (const [az, el] of [[0.3, 0.2], [1.6, 0.5], [3.0, 1.0], [4.4, -0.3], [5.5, -0.9]]) {
          orbit(az, el); steps.push([`orbit ${az}/${el}`, ...clipped()]);
        }
        // A pan, then an orbit about the moved target: the camera sweeps a sphere that goes
        // through the scene, so cells end up on either side of the camera's own plane.
        const box = x.sceneBounds(); const mid = box.min.map((lo, i) => (lo + box.max[i]) / 2);
        t.set(mid[0] - 300, mid[1] + 250, mid[2] - 100);
        const d1 = 420;
        for (let az = 0; az < 6.3; az += 0.6) {
          for (const el of [-0.8, 0.1, 0.9]) {
            cam.position.set(t.x + d1 * Math.cos(el) * Math.cos(az), t.y + d1 * Math.cos(el) * Math.sin(az), t.z + d1 * Math.sin(el));
            cam.lookAt(t); x.controls.update();
            steps.push([`pan and orbit ${az.toFixed(1)}/${el}`, ...clipped()]);
          }
        }
        x.resetView(); steps.push(['reset again', ...clipped()]);
        result[ortho ? 'orthographic' : 'perspective'] = { near: cam.near, far: cam.far, steps };
        x.dispose(); x.__div.remove();
      }
      return result;
    })()""")
    for kind, data in out.items():
        bad = [(name, bad, seen) for name, bad, seen in data['steps'] if bad]
        r.check(f'{kind}: no vertex in front of the camera and on screen is cut by a near or far plane',
                not bad, f"{bad[:3]} (near {data['near']:.3g}, far {data['far']:.4g})")
        r.check(f'{kind}: the checks looked at vertices', sum(seen for _n, _b, seen in data['steps']) > 1000, data['steps'][:4])


# One annotation drawn alone in a fresh renderer, in orthographic view, looked at from
# `elev` degrees above its section plane (0 is edge-on, along -Y; 90 is along -Z), with
# `umpp` microns a CSS pixel.  The ring's radius and the outline's size follow the zoom,
# so either spans 300 CSS pixels; the stroke stays 0.1 um, so it is 20 pixels wide
# at the closest zoom and a fifth of a pixel at the farthest.  What comes back is read
# from the drawn pixels, column by column over the middle 80 % of the annotation's
# width: how many columns are lit, how many show two runs (the near and far halves,
# when the view is open enough to part them), and the tallest run, in device pixels.
EDGE_ON = r"""
window.__edge = ({ size = [600, 400], kind = 'ring', opts = {}, elev = 0, umpp = 0.02,
                   inverted = false, fade = false, color = '#ff0000' } = {}) => {
  const x = window.__make(size[0], size[1]); x.setPaused(true);
  try {
    x.setAxesVisible(false);   // the tripod's red X axis would read as the ring
    if (inverted) x.setInverted(true);
    x.setOrthographic(true);
    const r = 150 * umpp; const z = 0.7;
    if (kind === 'ring') {
      x.setDiscs('E/1', [{ id: 1, z_section: 10, type_code: 1, radius_um: r, xyz_um: [0, 0, z] }],
        { color, opacity: 1, stroke: 0.1, through: true, ...opts });
    } else {
      x.setDiscs('E/1', [], { color, opacity: 1, stroke: 0.1, through: true, ...opts,
        outlines: [{ location_id: 9, z_section: 10, z_um: z,
          outline_um: [[-r, -r], [r, -r], [r, r], [-r, r]], cutouts_um: [] }] });
    }
    // The faded copies One slice at a time draws outside the slice (sliceGhosts).
    if (fade) x.setSliceFade('E/1', { lo: 5, hi: 6, outside: 0.6, above: [1, 0, 0], below: [1, 0, 0] });
    const e = elev * Math.PI / 180;
    const t = x.controls.target; t.set(0, 0, z);
    x.camera.up.set(0, 0, 1);
    if (elev >= 90) x.camera.up.set(0, 1, 0);
    x.camera.position.set(0, -500 * Math.cos(e), z + 500 * Math.sin(e));
    x.camera.lookAt(t); x.controls.update();
    x.setOrthoUmPerPixel(umpp); x._syncPlanes();
    x.webgl.render(x.scene, x.camera);
    const gl = x.webgl.getContext(); const W = gl.drawingBufferWidth; const H = gl.drawingBufferHeight;
    const px = new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
    const bg = Array.from(px.slice(0, 3));
    const lit = (i) => Math.abs(px[i * 4] - bg[0]) + Math.abs(px[i * 4 + 1] - bg[1]) + Math.abs(px[i * 4 + 2] - bg[2]) > 60;
    const ratio = x.webgl.getPixelRatio();
    const half = (r / umpp) * ratio;   // the annotation's half width on the screen, device pixels
    const from = Math.round(W / 2 - 0.8 * half); const to = Math.round(W / 2 + 0.8 * half);
    let columns = 0; let litColumns = 0; let twoRuns = 0; let tallest = 0; let pixels = 0;
    for (let col = Math.max(0, from); col < Math.min(W, to); col += 1) {
      columns += 1;
      let runs = 0; let run = 0; let any = false;
      for (let row = 0; row < H; row += 1) {
        if (lit(row * W + col)) { run += 1; pixels += 1; any = true; if (run === 1) runs += 1; tallest = Math.max(tallest, run); }
        else run = 0;
      }
      if (any) litColumns += 1;
      if (runs >= 2) twoRuns += 1;
    }
    // Rows lit anywhere: a full picture, to compare one mode with another.
    let hash = 0;
    for (let i = 0; i < W * H; i += 1) if (lit(i)) hash = (hash * 31 + i) % 2147483647;
    // The runs lit in the middle column, top to bottom: the ring's far and near sides.
    const mid = Math.round(W / 2); const runs = []; let at = 0;
    for (let row = 0; row < H; row += 1) {
      if (lit(row * W + mid)) at += 1; else if (at) { runs.push(at); at = 0; }
    }
    if (at) runs.push(at);
    // How much of the box round everything lit is lit: 1 for a ring seen edge-on as a band would be.
    let x0 = W; let x1 = -1; let y0 = H; let y1 = -1; let all = 0;
    for (let i = 0; i < W * H; i += 1) {
      if (!lit(i)) continue;
      const cx = i % W; const cy = Math.floor(i / W); all += 1;
      x0 = Math.min(x0, cx); x1 = Math.max(x1, cx); y0 = Math.min(y0, cy); y1 = Math.max(y1, cy);
    }
    const fill = all ? all / ((x1 - x0 + 1) * (y1 - y0 + 1)) : 0;
    const layer = x.discs.get('E/1');
    const ghosts = []; layer.traverse((o) => { if (o.userData.sliceGhost) ghosts.push(o.material.forceSinglePass); });
    return { columns, lit: litColumns, twoRuns, tallest, pixels, hash, ratio, runs, fill: +fill.toFixed(4),
             gap: 2 * (r / umpp) * Math.sin(e) * ratio, lifted: !!layer?.userData.lift,
             indices: layer.geometry.index.count, edgeSize: layer.geometry.getAttribute('ringEdge')?.itemSize ?? 0,
             single: layer.material.forceSinglePass, ghosts };
  } finally { x.dispose(); x.__div.remove(); }
};
"""


# Overlapping rings drawn with the layer in two passes (three.js's way for a transparent
# two-sided mesh) and in one, compared pixel by pixel; and the pass count the layer chose.
EDGE_PASSES = r"""
window.__passes = ({ through = true, painted = false, depth = 0.07, elev = 30 } = {}) => {
  const x = window.__make(600, 400); x.setPaused(true);
  try {
    x.setAxesVisible(false); x.setOrthographic(true);
    const nodes = [];
    for (let k = 0; k < 12; k += 1) {
      nodes.push({ id: k, z_section: 10 + (k % 3), type_code: 1, radius_um: 0.6 + 0.1 * (k % 4),
                   xyz_um: [0.3 * (k % 4), 0.25 * Math.floor(k / 4), 4.7 + 0.07 * (k % 3)] });
    }
    // Traced outlines overlapping in pairs, the nearer traced one way round and the farther
    // the other, in both orders: three.js's two passes draw a pair in the order of their
    // facing, one pass in the order of the buffer, so one of the pairs differs where its
    // order shows (colors of their own, or a depth written).
    const square = (cx, cy, h, turn) => {
      const pts = [[cx - h, cy - h], [cx + h, cy - h], [cx + h, cy + h], [cx - h, cy + h]];
      return turn ? pts : pts.reverse();
    };
    const outlines = [];
    [[-0.9, true], [1.8, false]].forEach(([cx, turn], k) => {
      outlines.push({ location_id: 100 + 2 * k, z_section: 12, z_um: 4.84, cutouts_um: [], outline_um: square(cx, 0.2, 0.5, turn) });
      outlines.push({ location_id: 101 + 2 * k, z_section: 11, z_um: 4.77, cutouts_um: [], outline_um: square(cx + 0.05, 0.25, 0.5, !turn) });
    });
    const palette = ['#ff0000', '#00ff00', '#0000ff'];
    const colors = painted ? { ringColors: (n, i) => palette[i % 3], outlineColors: (o, i) => palette[i % 3] } : {};
    x.setDiscs('P/1', nodes, { color: '#ffd400', opacity: 0.6, stroke: 0.1, through, depth, outlines, ...colors });
    // A surface under them (the sheet rises to 3 um), as a cell's would be.
    x.setMesh('S/1', window.__sheet(20, -20, -20), { color: '#3050ff', opacity: 1 });
    const e = elev * Math.PI / 180; const t = x.controls.target; t.set(0.45, 0.25, 4.77);
    x.camera.up.set(0, 0, 1);
    x.camera.position.set(t.x, t.y - 500 * Math.cos(e), t.z + 500 * Math.sin(e));
    x.camera.lookAt(t); x.controls.update(); x.setOrthoUmPerPixel(0.006); x._syncPlanes();
    const gl = x.webgl.getContext(); const W = gl.drawingBufferWidth; const H = gl.drawingBufferHeight;
    const m = x.discs.get('P/1').material; const chosen = m.forceSinglePass;
    const grab = (one) => { m.forceSinglePass = one; x.webgl.render(x.scene, x.camera);
      const px = new Uint8Array(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
      return [px, x.webgl.info.render.triangles]; };
    const [two, trianglesTwo] = grab(false); const [one, trianglesOne] = grab(true);
    m.forceSinglePass = chosen;
    let differ = 0;
    for (let i = 0; i < W * H * 4; i += 4) {
      if (two[i] !== one[i] || two[i + 1] !== one[i + 1] || two[i + 2] !== one[i + 2]) differ += 1;
    }
    return { chosen, differ, trianglesTwo, trianglesOne, layer: x.discs.get('P/1').geometry.index.count / 3 };
  } finally { x.dispose(); x.__div.remove(); }
};
"""

def edgeon(c: Chrome, r: Report):
    """Annotations stay in view edge-on, at any zoom, by a pixel and no more (2026-10-27)."""
    r.start('annotations edge-on: at least a pixel tall')
    js(c, EDGE_ON)
    js(c, EDGE_PASSES)
    zooms = [0.005, 0.02, 0.1, 0.5]
    for ratio in (1, 2):
        c.send('Emulation.setDeviceMetricsOverride', width=c.width, height=c.height,
               deviceScaleFactor=ratio, mobile=False, screenWidth=2560, screenHeight=1600)
        for kind in ('ring', 'outline'):
            for umpp in zooms:
                # The slant where a lift one way whatever the view cancelled the stroke.
                cancel = round(math.degrees(math.atan(umpp / 0.1)), 2)
                tag = f'{kind}, {umpp} um/px, pixel ratio {ratio}'
                edge = js(c, 'window.__edge(%s)' % json.dumps({'kind': kind, 'umpp': umpp}))
                flat = js(c, 'window.__edge(%s)' % json.dumps({'kind': kind, 'umpp': umpp, 'opts': {'flat': True}}))
                r.check(f'{tag}: edge-on, lit across its width and one CSS pixel tall (flat: nothing)',
                        edge['lifted'] and edge['lit'] == edge['columns'] > 0
                        and ratio <= edge['tallest'] <= ratio + 1 and flat['pixels'] == 0,
                        {'least': edge, 'flat': flat})
                # A stroke under a device pixel breaks up face-on too: there the least
                # height promises no less than the flat ribbon, not both halves whole.
                wide = 0.1 / umpp * ratio >= 1
                for elev in (0.5, cancel, 2 * cancel, 20):
                    seen = js(c, 'window.__edge(%s)' % json.dumps({'kind': kind, 'umpp': umpp, 'elev': elev}))
                    plain = js(c, 'window.__edge(%s)' % json.dumps(
                        {'kind': kind, 'umpp': umpp, 'elev': elev, 'opts': {'flat': True}}))
                    # Both halves apart on the screen: both must be there.
                    parted = seen['gap'] >= 4 * ratio
                    both = not parted or seen['twoRuns'] >= (0.95 * seen['columns'] if wide else plain['twoRuns'])
                    r.check(f'{tag}: {elev} deg above the plane, lit across its width'
                            + (', both halves' if parted and wide else ', no less than flat' if parted else ''),
                            seen['lit'] == seen['columns'] > 0 and both and seen['pixels'] >= plain['pixels'],
                            {'least': seen, 'flat': plain})
                face = js(c, 'window.__edge(%s)' % json.dumps({'kind': kind, 'umpp': umpp, 'elev': 90}))
                face_flat = js(c, 'window.__edge(%s)' % json.dumps(
                    {'kind': kind, 'umpp': umpp, 'elev': 90, 'opts': {'flat': True}}))
                r.check(f'{tag}: face-on, the same pixels as the flat ribbon',
                        face['pixels'] == face_flat['pixels'] and face['hash'] == face_flat['hash']
                        and (face['pixels'] > 0 or not wide), {'least': face, 'flat': face_flat})
        # A Depth keeps its own height where that is more than a pixel, and takes the pixel where it is less.
        deep = js(c, 'window.__edge(%s)' % json.dumps({'umpp': 0.002, 'opts': {'depth': 0.07}}))
        thin = js(c, 'window.__edge(%s)' % json.dumps({'umpp': 0.5, 'opts': {'depth': 0.07}}))
        r.check(f'pixel ratio {ratio}: a 70 nm Depth is 35 CSS pixels tall at 0.002 um/px and one at 0.5',
                abs(deep['tallest'] - 35 * ratio) <= ratio + 1 and thin['lit'] == thin['columns']
                and ratio <= thin['tallest'] <= ratio + 1, {'0.002': deep, '0.5': thin})
        # Any Depth is drawn on the default's own triangles (2026-10-27): "one section" (70 nm
        # on RC1/RC2/RPC1, 90 nm on Inferior Monkey) and typed ones.  0.005 um a pixel: the
        # stroke is 20 CSS pixels and 70 nm is 14.
        base = js(c, 'window.__edge(%s)' % json.dumps({'umpp': 0.005}))
        plain = js(c, 'window.__edge(%s)' % json.dumps({'umpp': 0.005, 'opts': {'flat': True}}))
        r.check(f'pixel ratio {ratio}: the one-pixel layer is the flat ribbon\'s triangles, three bytes a vertex more',
                base['indices'] == plain['indices'] and base['edgeSize'] == 3 and plain['edgeSize'] == 0,
                {'pixel': base['indices'], 'flat': plain['indices']})
        # Seen edge-on, a ring with a Depth is the rectangle a band was, to its ends: where the
        # ring runs along the view its strip's inner edge is on its outer one.  Without that each
        # end lost a notch half the stroke deep (a fill of 0.985 here).
        for depth in (0.07, 0.2):
            end = js(c, 'window.__edge(%s)' % json.dumps({'umpp': 0.005, 'opts': {'depth': depth}}))
            r.check(f'pixel ratio {ratio}: a ring {round(depth * 1000)} nm deep edge-on fills its rectangle to the ends',
                    end['fill'] >= 0.995, {'fill': end['fill'], 'runs': end['runs']})
        for depth in (0.05, 0.07, 0.09, 0.2, 0.5):
            for elev in (0, 10, 45):
                seen = js(c, 'window.__edge(%s)' % json.dumps({'umpp': 0.005, 'elev': elev, 'opts': {'depth': depth}}))
                e = math.radians(elev)
                # A band's near (and far) side on the screen: its top and its wall, device pixels.
                side = (0.1 * math.sin(e) + depth * math.cos(e)) / 0.005 * ratio
                parted = elev > 0 and seen['gap'] > side + 2 * ratio
                runs = seen['runs']
                tall = (len(runs) == 2 and all(abs(n - side) <= ratio + 1 for n in runs)) if parted else (
                    len(runs) == 1 and abs(runs[0] - (side if elev == 0 else side + seen['gap'])) <= ratio + 1)
                r.check(f'pixel ratio {ratio}: Depth {round(depth * 1000)} nm, {elev} deg above the plane: '
                        f'the default\'s triangles, lit across its width, '
                        + ('each side' if parted else 'the ring') + f' {side / ratio:.1f} CSS pixels tall as a band',
                        seen['lifted'] and seen['indices'] == base['indices'] and seen['lit'] == seen['columns'] > 0
                        and tall, {'runs': runs, 'band': round(side, 1), 'gap': round(seen['gap'], 1),
                                   'indices': seen['indices'], 'default': base['indices']})
        # One pass where it draws the same pixels as two, two where it would not.
        for spec, want in (({}, True), ({'depth': 0}, True), ({'elev': 80}, True),
                           ({'painted': True}, False), ({'through': False}, False)):
            got = js(c, 'window.__passes(%s)' % json.dumps(spec))
            what = ', '.join(f'{k} {v}' for k, v in spec.items()) or 'Depth 70 nm'
            if want:
                r.check(f'pixel ratio {ratio}: through the surface, one color ({what}): one pass, '
                        'to the pixel what two draw, half the triangles',
                        got['chosen'] is True and got['differ'] == 0
                        and got['trianglesTwo'] - got['trianglesOne'] == got['layer'] > 0, got)
            else:
                r.check(f'pixel ratio {ratio}: {what}: two passes kept (one would change the overlaps)',
                        got['chosen'] is False and got['differ'] > 0, got)
        light = js(c, 'window.__edge(%s)' % json.dumps({'inverted': True, 'color': '#10254f'}))
        r.check(f'pixel ratio {ratio}: on the inverted (white) viewport, a dark ring edge-on is drawn',
                light['lit'] == light['columns'] > 0 and ratio <= light['tallest'] <= ratio + 1, light)
        fade = js(c, 'window.__edge(%s)' % json.dumps({'fade': True}))
        r.check(f'pixel ratio {ratio}: outside One slice at a time, the faded copy is a pixel tall edge-on too, '
                'in one pass', fade['lit'] == fade['columns'] > 0 and ratio <= fade['tallest'] <= ratio + 1
                and len(fade['ghosts']) > 0 and all(fade['ghosts']), fade)
        fade = js(c, 'window.__edge(%s)' % json.dumps({'fade': True, 'umpp': 0.002, 'opts': {'depth': 0.07}}))
        r.check(f'pixel ratio {ratio}: the faded copy of a 70 nm Depth is 35 CSS pixels tall at 0.002 um/px',
                fade['lit'] == fade['columns'] > 0 and abs(fade['tallest'] - 35 * ratio) <= ratio + 1, fade)
        small = js(c, 'window.__edge(%s)' % json.dumps({'size': [300, 200], 'umpp': 0.01}))
        r.check(f'pixel ratio {ratio}: a renderer of another size (a Render compare pane) reads its own viewport',
                small['lit'] == small['columns'] > 0 and ratio <= small['tallest'] <= ratio + 1, small)
    c.send('Emulation.setDeviceMetricsOverride', width=c.width, height=c.height,
           deviceScaleFactor=1, mobile=False, screenWidth=2560, screenHeight=1600)


def skeleton(c: Chrome, r: Report):
    """A skeleton behind an opaque surface, drawn through it or not (2.58.0)."""
    r.start('skeleton')
    out = js(c, """(() => {
      const x = window.__make(); x.setPaused(true);
      x.setMesh('X/1', window.__sheet(60), { color: '#ffd400', opacity: 1 });
      x.resetView(); x.group.updateMatrixWorld(true);
      const V = x.camera.position.constructor;
      // A line across the middle of the view, 15 um behind the sheet's middle as the camera sees it.
      const forward = x.camera.getWorldDirection(new V());
      const right = new V().crossVectors(forward, x.camera.up).normalize();
      const mid = new V(20, 20, 0).addScaledVector(forward, 15);
      const ends = [mid.clone().addScaledVector(right, -8), mid.clone().addScaledVector(right, 8)];
      const points = (n) => Array.from({ length: n + 1 }, (_, i) =>
        x.toVolume(ends[0].clone().lerp(ends[1], i / n), 'X'));
      const skel = { segments: [{ points_um: points(8) }] };
      const gl = x.webgl.getContext(); const rect = x.webgl.domElement.getBoundingClientRect();
      // The pixels around the line's middle (a 7 x 7 block): how many are the skeleton's red, or a
      // hairline's antialiased blend of it with the sheet (241, 96, 17 against the sheet's 228, 191, 32).
      const at = mid.clone().addScaledVector(right, 1.3).project(x.camera);
      const look = () => {
        x._syncPlanes(); x.webgl.render(x.scene, x.camera);
        const bx = Math.round((at.x + 1) / 2 * gl.drawingBufferWidth) - 3;
        const by = Math.round((at.y + 1) / 2 * gl.drawingBufferHeight) - 3;
        const px = new Uint8Array(7 * 7 * 4); gl.readPixels(bx, by, 7, 7, gl.RGBA, gl.UNSIGNED_BYTE, px);
        let red = 0;
        for (let i = 0; i < px.length; i += 4) if (px[i] > 150 && px[i] - px[i + 1] > 90) red += 1;
        return red;
      };
      const cx = rect.left + (at.x + 1) / 2 * rect.width; const cy = rect.top + (1 - at.y) / 2 * rect.height;
      const top = () => x.pickAt(cx, cy)?.kind ?? null;   // what a click names (_pick)
      const mats = () => { const o = x.skeletons.get('X/1'); const m = [];
        o.traverse((c) => { if (c.material && !c.userData.sliceGhost) m.push(c); });
        return { depthTest: m.every((c) => c.material.depthTest), noDepth: m.every((c) => !c.material.depthTest && !c.material.depthWrite),
                 order: [...new Set(m.map((c) => c.renderOrder))], sides: [...new Set(m.filter((c) => c.isMesh).map((c) => c.material.side))],
                 transparent: m.every((c) => c.material.transparent), through: o.userData.skeletonStyle.through }; };
      const res = {};
      x.setSkeleton('X/1', skel, { color: '#ff0000', width: 0, opacity: 1 });
      res.off = { red: look(), top: top(), ...mats() };
      x.setSkeletonStyle('X/1', { through: true });
      res.on = { red: look(), top: top(), ...mats() };
      x.setSkeletonStyle('X/1', { opacity: 1 });
      res.opacity = { red: look(), ...mats() };
      x.setSkeleton('X/1', skel, { color: '#ff0000', width: 0.6, opacity: 1, through: true });
      res.tubes = { red: look(), top: top(), ...mats() };
      x.setSkeletonStyle('X/1', { through: false });
      res.tubesOff = { red: look(), top: top(), ...mats() };
      res.sides = { front: 0, double: 2 };
      x.dispose(); x.__div.remove(); return res;
    })()""")
    off, on, opa, tubes, back = out['off'], out['on'], out['opacity'], out['tubes'], out['tubesOff']
    r.check('by default an opaque surface in front hides the skeleton, depth tested, and a click names the surface',
            off['red'] == 0 and off['depthTest'] and off['order'] == [0] and off['through'] is False
            and off['top'] == 'surface', off)
    r.check('Through the surface draws it over the surface, last, testing no depth, and a click names it',
            on['red'] > 0 and on['noDepth'] and on['order'] == [3] and on['transparent'] and on['top'] == 'skeleton', on)
    r.check('an opacity of 1.00 keeps it through the surface (in the pass after the surfaces)',
            opa['red'] > 0 and opa['noDepth'] and opa['transparent'], opa)
    r.check('tubes are drawn through it too, their front faces only, and picked',
            tubes['red'] > 0 and tubes['noDepth'] and tubes['sides'] == [out['sides']['front']]
            and tubes['top'] == 'skeleton', tubes)
    r.check('off again: hidden, depth tested, tubes two-sided, a click names the surface',
            back['red'] == 0 and back['depthTest'] and back['order'] == [0]
            and back['sides'] == [out['sides']['double']] and back['top'] == 'surface', back)


def undo(c: Chrome, r: Report, cell: int):
    r.start(f'undo and the gradient editor (c{cell})')
    key = load_cell(c, cell)
    js(c, "window.__S = null; import('/static/js/state.js').then((m) => { window.__S = m; })")
    if not c.wait_for('window.__S', 20):
        raise RuntimeError('state.js did not load')
    time.sleep(1.0)

    def zhide():
        return js(c, 'JSON.stringify(window.sbfsem.renderer.zHide.get(%s) || null)' % json.dumps(key))

    def step(button: str):
        js(c, f"document.getElementById('{button}').click()")
        time.sleep(1.2)

    box = js(c, 'window.sbfsem.renderer.sceneBounds()')
    mid = (box['min'][2] + box['max'][2]) / 2
    js(c, 'window.__S.setDisplay(%s, { zMax: %r })' % (json.dumps(key), mid))
    time.sleep(1.0)
    r.check('a Z range hides part of the cell', zhide() != 'null')
    step('undo-btn')
    r.check('undo puts the Z range back', zhide() == 'null', zhide())
    step('redo-btn')
    r.check('redo applies it again', zhide() != 'null', zhide())

    js(c, "document.getElementById('toggle-display').click()")
    time.sleep(0.5)
    js(c, """(() => { const b = document.getElementById('lim-hold'); b.checked = true;
        b.dispatchEvent(new Event('change')); document.getElementById('lim-apply').click(); })()""")
    time.sleep(1.0)
    r.check('Crop and Hold took', js(c, "!!window.sbfsem.renderer.clipBox && document.getElementById('lim-hold').checked"))
    step('undo-btn')
    r.check('undo takes the crop and Hold off',
            js(c, "!window.sbfsem.renderer.clipBox && !document.getElementById('lim-hold').checked"))
    step('redo-btn')
    r.check('redo puts them back',
            js(c, "!!window.sbfsem.renderer.clipBox && document.getElementById('lim-hold').checked"))

    js(c, """(() => { const b = document.getElementById('ctx-inl'); b.checked = true;
        b.dispatchEvent(new Event('change')); })()""")
    if c.wait_for('window.sbfsem.renderer.context && window.sbfsem.renderer.context.size > 0', 40):
        step('undo-btn')
        r.check('undo unticks a boundary sheet and hides it',
                js(c, "!document.getElementById('ctx-inl').checked && "
                      "[...window.sbfsem.renderer.context.values()].every((o) => !o.visible)"))
    else:
        r.skip('boundary sheet', 'this volume has no INL boundary to load')

    stored = ("(() => { let found = null; for (const k of Object.keys(localStorage)) { if (!k.startsWith('sbfsem.session')) "
              "continue; try { const m = JSON.parse(localStorage.getItem(k))?.ui?.display?.colormap?.map; if (m) found = m; } "
              "catch (e) {} } return found; })()")
    js(c, """(() => { const m = document.getElementById('opt-colormap'); m.value = 'StepSeq';
        m.dispatchEvent(new Event('change')); })()""")
    time.sleep(0.4)
    js(c, "(() => { const d = document.getElementById('grad-editor'); d.open = true; d.dispatchEvent(new Event('toggle')); })()")
    time.sleep(0.5)
    r.check('opening the gradient editor leaves the cells\' map alone',
            js(c, 'window.sbfsem.renderer.colormap.map') == 'StepSeq', js(c, 'window.sbfsem.renderer.colormap.map'))
    js(c, "document.getElementById('grad-reverse').click()")
    time.sleep(0.8)
    r.check('the first edit previews', js(c, 'window.sbfsem.renderer.colormap.map') == '__preview')
    r.check('a view saved mid-preview names the menu\'s map, not the preview', js(c, stored) == 'StepSeq', js(c, stored))
    js(c, "(() => { const d = document.getElementById('grad-editor'); d.open = false; d.dispatchEvent(new Event('toggle')); })()")
    time.sleep(0.5)
    r.check('closing the editor ends the preview', js(c, 'window.sbfsem.renderer.colormap.map') == 'StepSeq')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--url', default='http://127.0.0.1:8765', help='the dev server')
    parser.add_argument('--chrome', help='Chrome for Testing, if not in Playwright\'s cache')
    parser.add_argument('--cell', type=int, help='load this cell for the undo checks')
    parser.add_argument('--only', help='comma list of: lifecycle, layers, planes, glow, edgeon, skeleton, undo')
    parser.add_argument('--cycles', type=int, default=20, help='Render compare pane rebuilds')
    parser.add_argument('-v', '--verbose', action='store_true')
    args = parser.parse_args()
    wanted = set((args.only or 'lifecycle,layers,planes,glow,edgeon,skeleton,undo').split(','))
    report = Report(args.verbose)
    chrome = find_chrome(args.chrome)
    page = open_page(chrome, args.url)

    def run(name: str, section, *section_args):
        """One section, whose script error is a failed check and not the end of the run.

        A page script that throws (a renamed method, a layer a change dropped) used
        to end the whole run with a traceback, no FAIL line and the sections after
        it never run.
        """
        try:
            section(page, report, *section_args)
        except Exception as error:  # noqa: BLE001 - any error here is the finding
            report.check(f'the {name} section ran to its end', False,
                         f'{type(error).__name__}: {str(error)[:400]}')

    try:
        if 'layers' in wanted:
            run('layers', layers)
        if 'planes' in wanted:
            run('planes', planes)
        if 'glow' in wanted:
            run('glow', glow)
        if 'edgeon' in wanted:
            run('edgeon', edgeon)
        if 'skeleton' in wanted:
            run('skeleton', skeleton)
        if 'lifecycle' in wanted:
            run('lifecycle', lifecycle, args.cycles)
        if 'undo' in wanted:
            if args.cell:
                run('undo', undo, args.cell)
            else:
                report.start('undo')
                report.skip('undo, crop, Hold and the gradient editor', 'needs --cell ID')
        report.start('the page')
        thrown = [e['params']['exceptionDetails'].get('text', '') for e in page.events
                  if e.get('method') == 'Runtime.exceptionThrown']
        failed = [e['params']['entry']['text'] for e in page.events
                  if e.get('method') == 'Log.entryAdded' and e['params']['entry']['level'] == 'error'
                  and 'favicon' not in e['params']['entry'].get('url', '')]
        report.check('nothing was thrown and nothing logged an error', not thrown and not failed,
                     (thrown + failed)[:3])
    finally:
        page.close()
    return report.summary()


if __name__ == '__main__':
    sys.exit(main())
