"""The core gate MeshLab's threaded runs go through (``meshlab._cores``).

Several Screened Poisson solves whose OpenMP threads outnumber the cores spend
most of their CPU spinning: on the server two builds of Inferior M2 ipRGCs took
1,200 s each where one alone took 65 s (2026-12-12).  A core is a lock file
every process draws on; these tests hold them from threads, which ``flock``
treats as separate holders because each opens its own file.
"""

from __future__ import annotations

import sys
import threading
import time

import numpy as np
import pytest

from sbfsem import progress
from sbfsem.geometry import meshlab
from sbfsem.geometry.mesh import Mesh

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="no fcntl: nothing is held")


@pytest.fixture
def four_cores(tmp_path, monkeypatch):
    """A machine of four cores whose lock files are this test's own."""
    monkeypatch.setenv("SBFSEM_CORE_LOCK_DIR", str(tmp_path))
    monkeypatch.setattr(meshlab.os, "cpu_count", lambda: 4)
    monkeypatch.setattr(meshlab, "CORE_POLL_S", 0.02)
    return tmp_path


def test_a_run_gets_the_cores_it_asks_for_and_no_more_than_there_are(four_cores):
    with meshlab._cores(3, "solving") as n:
        assert n == 3
    with meshlab._cores(16, "solving") as n:
        assert n == 4


def test_a_second_run_takes_what_is_left(four_cores):
    with meshlab._cores(3, "solving") as first, meshlab._cores(4, "solving") as second:
        assert (first, second) == (3, 1)


def test_a_run_waits_while_every_core_is_held_and_says_so(four_cores, monkeypatch):
    """The holder lets its four cores go one at a time, and a waiter that looks
    between two of them takes the ones already free, as it should (on GitHub's
    macOS runner it took 3, 2026-12-12).  So the waiter's next look, the stop
    check before each wait, comes only once the holder has let all four go."""
    stages: list[str] = []
    got: list[int] = []
    holding = threading.Event()
    release = threading.Event()
    waiting = threading.Event()
    let_go = threading.Event()

    def check_stop() -> None:
        waiting.set()
        assert let_go.wait(5)

    monkeypatch.setattr(meshlab, "check_stop", check_stop)

    def hold() -> None:
        with meshlab._cores(4, "solving"):
            holding.set()
            release.wait(5)

    def wait_for_cores() -> None:
        with progress.reporting(lambda stage, done, total: stages.append(stage)), \
                meshlab._cores(4, "solving the screened Poisson equation") as n:
            got.append(n)

    holder = threading.Thread(target=hold)
    holder.start()
    assert holding.wait(5)
    waiter = threading.Thread(target=wait_for_cores)
    waiter.start()
    assert waiting.wait(5)
    time.sleep(0.05)
    assert got == []                       # still waiting: every core is held
    assert stages == [meshlab.WAITING_STAGE]
    release.set()
    holder.join(5)
    assert not holder.is_alive()
    let_go.set()
    waiter.join(5)
    assert got == [4]                      # all four, once they were let go
    assert stages == [meshlab.WAITING_STAGE, "solving the screened Poisson equation"]


def test_a_run_that_never_waited_reports_nothing(four_cores):
    stages: list[str] = []
    with progress.reporting(lambda stage, done, total: stages.append(stage)), \
            meshlab._cores(4, "solving"):
        pass
    assert stages == []


def test_the_cores_are_let_go_when_the_run_fails(four_cores):
    with pytest.raises(RuntimeError), meshlab._cores(4, "solving"):
        raise RuntimeError("MeshLab failed")
    with meshlab._cores(4, "solving") as n:
        assert n == 4


def test_without_a_place_for_the_lock_files_nothing_is_held(tmp_path, monkeypatch):
    monkeypatch.setenv("SBFSEM_CORE_LOCK_DIR", str(tmp_path / "missing"))
    monkeypatch.setattr(meshlab.os, "cpu_count", lambda: 4)
    with meshlab._cores(4, "solving") as a, meshlab._cores(4, "solving") as b:
        assert (a, b) == (4, 4)


def _capture_jobs(monkeypatch) -> list[dict]:
    jobs: list[dict] = []

    def fake_run(payload: dict, what: str, timeout_s: float) -> Mesh:
        jobs.append(dict(payload["job"]))
        return Mesh(np.eye(3), np.array([[0, 1, 2]]))

    monkeypatch.setattr(meshlab, "_run", fake_run)
    return jobs


def test_the_solver_is_told_the_threads_it_was_given(four_cores, monkeypatch):
    jobs = _capture_jobs(monkeypatch)
    monkeypatch.setenv("SBFSEM_POISSON_THREADS", "4")
    points = np.random.default_rng(0).normal(size=(10, 3))
    with meshlab._cores(3, "another solve"):
        meshlab.poisson_points(points, points / np.linalg.norm(points, axis=1)[:, None], depth=6)
    assert jobs[0]["threads"] == 1        # the one core the other solve left
    meshlab.poisson_points(points, points / np.linalg.norm(points, axis=1)[:, None], depth=6)
    assert jobs[1]["threads"] == 4


def test_meshlab_poisson_as_a_finish_is_gated_and_names_its_threads(four_cores, monkeypatch):
    jobs = _capture_jobs(monkeypatch)
    monkeypatch.setattr(meshlab, "available", lambda: True)
    monkeypatch.setenv("SBFSEM_POISSON_THREADS", "4")
    mesh = Mesh(np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float),
                np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]]))
    with meshlab._cores(2, "another solve"):
        meshlab.remesh(mesh, "poisson", depth=6)
        meshlab.remesh(mesh, "qem", fraction=0.5)
    assert jobs[0]["threads"] == 2
    assert "threads" not in jobs[1]       # single-threaded: never waits for a core
