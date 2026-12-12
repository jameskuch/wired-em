"""The page's Stop ends a build the server has already started.

On 2026-12-12 Screened Poisson builds the page had let go of ran for 20 minutes
and kept the server's four cores busy: a cancel reached only queued jobs.  A
running one now stops at its next step (``progress.check_stop``), in its build
process too, its MeshLab child killed; nothing of it is cached; a build another
request still waits on keeps going.
"""

from __future__ import annotations

import glob
import os
import sys
import tempfile
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from sbfsem import progress
from sbfsem.geometry import meshlab
from sbfsem.geometry.mesh import Mesh
from sbfsem_web.jobs import MeshJobStore


def _until(test, seconds: float = 5.0) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if test():
            return True
        time.sleep(0.01)
    return test()


def _steps(n: int = 500, result="built"):
    """A build of ``n`` steps of 10 ms, stoppable between them."""
    def build():
        for _ in range(n):
            progress.check_stop()
            time.sleep(0.01)
        return result
    return build


# -- the job store ------------------------------------------------------------------

@pytest.mark.parametrize("kind", ["mesh", "grid", "deviation", "diff"])
def test_a_running_build_stops_when_its_last_request_lets_go(kind):
    store = MeshJobStore(workers=1, memory_mb=1000)
    try:
        job = store.submit(("c8232",), _steps(), kind=kind)
        joined = store.submit(("c8232",), _steps(), kind=kind)
        assert joined is job and job.waiters == 2
        assert _until(lambda: job.status == "running")
        # One of two tabs letting go stops nothing.
        assert store.cancel(job.id) is False
        time.sleep(0.1)
        assert job.status == "running" and not job.stop_asked
        # The last one does, at the build's next step.
        assert store.cancel(job.id) is True
        assert _until(lambda: job.status == "cancelled", 2.0)
        assert job.result is None
    finally:
        store.close()


def test_a_build_with_no_steps_left_to_stop_at_runs_to_its_end():
    store = MeshJobStore(workers=1, memory_mb=1000)
    release = threading.Event()
    try:
        job = store.submit(("numpy",), lambda: release.wait(5) and "built")
        assert _until(lambda: job.status == "running")
        assert store.cancel(job.id) is True
        release.set()
        assert _until(lambda: job.status == "done") and job.result == "built"
    finally:
        store.close()


def test_the_same_render_asked_for_after_a_stop_is_a_new_job():
    """Stop, then the same settings again: not joined to the build that is stopping,
    which would hand the new request a cancelled job."""
    store = MeshJobStore(workers=2, memory_mb=1000)
    try:
        old = store.submit(("c1178",), _steps())
        assert _until(lambda: old.status == "running")
        assert store.cancel(old.id) is True
        new = store.submit(("c1178",), _steps(5))
        assert new is not old
        assert _until(lambda: old.status == "cancelled", 2.0)
        assert _until(lambda: new.status == "done") and new.result == "built"
        # And the finished one is shared again, as before.
        assert store.submit(("c1178",), _steps()) is new
    finally:
        store.close()


# -- MeshLab's core gate --------------------------------------------------------------

@pytest.mark.skipif(sys.platform == "win32", reason="no fcntl: nothing is held")
def test_a_build_waiting_for_the_cores_stops_waiting(tmp_path, monkeypatch):
    monkeypatch.setenv("SBFSEM_CORE_LOCK_DIR", str(tmp_path))
    monkeypatch.setattr(meshlab.os, "cpu_count", lambda: 2)
    monkeypatch.setattr(meshlab, "CORE_POLL_S", 0.02)
    asked = threading.Event()
    with meshlab._cores(2, "another cell's solve"):
        threading.Timer(0.2, asked.set).start()
        started = time.monotonic()
        with progress.stoppable(asked.is_set), pytest.raises(progress.Stopped), \
                meshlab._cores(2, "solving"):
            pytest.fail("got cores that were held")
        assert time.monotonic() - started < 2
    with meshlab._cores(2, "solving") as n:   # nothing left held by the stopped wait
        assert n == 2


# -- the service: in this process and in a build process --------------------------------

@pytest.fixture
def svc_factory(c943, tmp_path):
    made = []

    def make(processes: int):
        from sbfsem.service.facade import SbfsemService

        svc = SbfsemService(offline=True, build_processes=processes, cache_dir=tmp_path / "cache")
        svc.add_neuron(c943)
        made.append(svc)
        return svc

    yield make
    for svc in made:
        svc.close()


def _stop_files() -> set[str]:
    return set(glob.glob(os.path.join(tempfile.gettempdir(), "sbfsem-stop-*")))


@pytest.mark.parametrize("processes", [0, 1])
def test_a_stopped_build_leaves_nothing_cached(svc_factory, tmp_path, processes):
    svc = svc_factory(processes)
    before = _stop_files()
    started = time.monotonic()
    with progress.stoppable(lambda: True), pytest.raises(progress.Stopped):
        svc.mesh_object(943, "i", method="cylinder", pathway="voxel2")
    assert not svc._meshes
    assert not list((tmp_path / "cache").rglob("*.npz"))
    assert _stop_files() == before            # the build's stop file is gone with it
    assert time.monotonic() - started < 30    # a pool's first worker spawns and imports
    # The service builds on: the pool is whole, and the stop was no failure left
    # for the next request of the same surface.
    mesh = svc.mesh_object(943, "i", method="cylinder", pathway="voxel2")
    assert len(mesh.faces) > 0 and len(svc._meshes) == 1
    assert list((tmp_path / "cache").rglob("*.npz"))


def test_a_build_stops_between_its_blocks(svc_factory):
    """Asked while it contours, a Voxel remesh stops at the next block."""
    svc = svc_factory(0)
    asked = threading.Event()
    heard: list[tuple] = []

    def listen(stage, done, total):
        heard.append((stage, done, total))
        if stage == "contouring":
            asked.set()

    with progress.reporting(listen), progress.stoppable(asked.is_set), \
            pytest.raises(progress.Stopped):
        svc.mesh_object(943, "i", method="cylinder", pathway="voxel2")
    contoured = [d for s, d, _t in heard if s == "contouring"]
    assert contoured == [0]                   # the first block, and no further
    assert "smoothing" not in [s for s, _d, _t in heard]
    assert not svc._meshes


def test_a_build_process_is_told_of_a_stop_asked_while_it_builds(svc_factory, monkeypatch):
    """The stop asked after the build went to its process reaches it there."""
    from sbfsem.service import facade

    monkeypatch.setattr(facade, "STOP_POLL_S", 0.01)
    svc = svc_factory(1)
    svc.mesh_object(943, "i", method="cylinder", pathway="original")   # the worker is up
    asked = threading.Event()
    heard: list[str] = []

    def listen(stage, done, total):
        heard.append(stage)
        if stage == "contouring":
            asked.set()

    with progress.reporting(listen), progress.stoppable(asked.is_set), \
            pytest.raises(progress.Stopped):
        # Fine enough that the build is still contouring when the file is written.
        svc.mesh_object(943, "i", method="cylinder", pathway="voxel2", voxel2_um=0.03)
    assert "contouring" in heard and "decimating" not in heard
    assert len(svc._meshes) == 1              # only the first, whole build


# -- a build another request waits on ------------------------------------------------

def _slow_build(svc, monkeypatch, steps: int = 100):
    """``svc``'s builds made a run of stoppable 10 ms steps."""
    built = []

    def run_build(neuron, method, *args):
        for _ in range(steps):
            progress.check_stop()
            time.sleep(0.01)
        built.append(method)
        return Mesh(np.eye(3), np.array([[0, 1, 2]]))

    monkeypatch.setattr(svc, "_run_build", run_build)
    return built


def _flight_users(svc) -> int:
    with svc._lock:
        return max((f[1] for f in svc._flights.values()), default=0)


def test_a_build_another_request_waits_on_keeps_going(svc_factory, monkeypatch):
    """One tab's Stop must not take the surface another tab's job is waiting for
    (two jobs, one surface: a render and a measurement of it, or two views)."""
    svc = svc_factory(0)
    built = _slow_build(svc, monkeypatch)
    asked = threading.Event()
    results: dict[str, object] = {}

    def mine():
        try:
            with progress.stoppable(asked.is_set):
                results["mine"] = svc.mesh_object(943, "i", method="cylinder")
        except progress.Stopped as exc:
            results["mine"] = exc

    def theirs():
        results["theirs"] = svc.mesh_object(943, "i", method="cylinder")

    a = threading.Thread(target=mine)
    a.start()
    assert _until(lambda: _flight_users(svc) == 1)
    b = threading.Thread(target=theirs)
    b.start()
    assert _until(lambda: _flight_users(svc) == 2)
    asked.set()
    a.join(10)
    b.join(10)
    assert isinstance(results["mine"], Mesh) and results["theirs"] is results["mine"]
    assert built == ["cylinder"]              # built once, for both


def test_a_build_whose_waiters_all_stopped_stops(svc_factory, monkeypatch):
    """Everyone waiting let go: the waiter leaves its place, then the build stops,
    and nothing is left as a failure for the next request."""
    svc = svc_factory(0)
    built = _slow_build(svc, monkeypatch, steps=300)
    asked = threading.Event()
    results: dict[str, object] = {}

    def ask(name):
        try:
            with progress.stoppable(asked.is_set):
                results[name] = svc.mesh_object(943, "i", method="cylinder")
        except progress.Stopped as exc:
            results[name] = exc

    a = threading.Thread(target=ask, args=("first",))
    a.start()
    assert _until(lambda: _flight_users(svc) == 1)
    b = threading.Thread(target=ask, args=("second",))
    b.start()
    assert _until(lambda: _flight_users(svc) == 2)
    started = time.monotonic()
    asked.set()
    a.join(10)
    b.join(10)
    assert time.monotonic() - started < 1.5
    assert isinstance(results["first"], progress.Stopped)
    assert isinstance(results["second"], progress.Stopped)
    assert built == [] and not svc._meshes and not svc._flights
    # The next request builds it.
    monkeypatch.setattr(svc, "_run_build", lambda *a: Mesh(np.eye(3), np.array([[0, 1, 2]])))
    assert len(svc.mesh_object(943, "i", method="cylinder").faces) == 1


def test_a_stop_taken_back_reaches_the_build_process(monkeypatch, tmp_path):
    """The parent withdraws a stop it passed on once somebody else waits again."""
    from concurrent.futures import Future

    from sbfsem.service import facade

    monkeypatch.setattr(facade, "STOP_POLL_S", 0.01)
    path = str(tmp_path / "stop")
    future: Future = Future()
    wanted = {"stop": False}
    seen: list[bool] = []

    def child():
        for want in (True, False, True):
            wanted["stop"] = want
            assert _until(lambda w=want: os.path.exists(path) == w, 2.0)
            seen.append(os.path.exists(path))
        future.set_result("built")

    threading.Thread(target=child).start()
    with progress.stoppable(lambda: wanted["stop"]):
        assert facade.SbfsemService._await_build(future, path) == "built"
    assert seen == [True, False, True]


# -- measurements: error maps and differences ------------------------------------------

def test_an_error_map_stops_between_its_blocks(svc_factory):
    """An error map of a large cell takes minutes (7 million triangles: 11 to 13
    on the server); asked to stop, it stops at its next block of points, and
    nothing of it is kept."""
    svc = svc_factory(0)
    neuron = svc.neuron(943, "i")
    options = {"method": "cylinder", "pathway": "voxel2"}
    svc.mesh_for(neuron, options)                       # built outside the stop
    asked = threading.Event()
    heard: list[str] = []

    def listen(stage, done, total):
        heard.append(stage)
        if done is not None and stage.startswith("vertices:"):
            asked.set()

    with progress.reporting(listen), progress.stoppable(asked.is_set), \
            pytest.raises(progress.Stopped):
        svc.deviation_buffers(neuron, options)
    assert heard[-1].startswith("vertices:")            # no further stage began
    assert not svc._deviation_maps and not svc._deviations
    # Asked again without a stop, it is measured whole.
    assert svc.deviation_buffers(neuron, options) is not None
    assert len(svc._deviation_maps) == 1


def test_a_difference_stops_between_its_blocks(svc_factory):
    svc = svc_factory(0)
    neuron = svc.neuron(943, "i")
    a = {"method": "cylinder", "pathway": "voxel2"}
    b = {"method": "cylinder", "pathway": "original"}
    svc.mesh_for(neuron, a)
    svc.mesh_for(neuron, b)
    asked = threading.Event()
    heard: list[str] = []

    def listen(stage, done, total):
        heard.append(stage)
        if done is not None and "which side" in stage:
            asked.set()

    with progress.reporting(listen), progress.stoppable(asked.is_set), \
            pytest.raises(progress.Stopped):
        svc.diff_buffers(neuron, a, b, sign="enclosure", both=True)
    assert "which side" in heard[-1] and not svc._differences


def test_an_error_map_another_request_waits_on_keeps_going(svc_factory, monkeypatch):
    from sbfsem.service import facade

    svc = svc_factory(0)
    neuron = svc.neuron(943, "i")
    options = {"method": "cylinder", "pathway": "voxel2"}
    mesh = svc.mesh_for(neuron, options)
    measured = []
    the_map = SimpleNamespace(vertex_um=np.zeros(mesh.n_vertices))

    def slow_map(*args, **kwargs):
        for _ in range(100):
            progress.check_stop()
            time.sleep(0.01)
        measured.append(1)
        return the_map

    monkeypatch.setattr(facade, "deviation_map", slow_map)
    asked = threading.Event()
    results: dict[str, object] = {}

    def mine():
        try:
            with progress.stoppable(asked.is_set):
                results["mine"] = svc._cached_deviation_map(neuron, options, mesh)
        except progress.Stopped as exc:
            results["mine"] = exc

    def theirs():
        results["theirs"] = svc._cached_deviation_map(neuron, options, mesh)

    a = threading.Thread(target=mine)
    a.start()
    assert _until(lambda: _flight_users(svc) == 1)
    b = threading.Thread(target=theirs)
    b.start()
    assert _until(lambda: _flight_users(svc) == 2)
    asked.set()
    a.join(10)
    b.join(10)
    assert results == {"mine": the_map, "theirs": the_map} and measured == [1]
