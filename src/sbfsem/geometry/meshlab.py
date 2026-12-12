"""Remeshing through MeshLab, as an optional step after any render.

pymeshlab (the ``[meshlab]`` extra) gives three things this code base has no
equal of: an isotropic remesher that turns marching-cubes slivers into
uniform, well-shaped triangles; quadric-error decimation that keeps fidelity
at a quarter of the faces; and screened Poisson reconstruction, the step Becca
Pfeiffer applies to VikingMesh output before Blender.  Measured on voxel2
meshes with the disc metric (2026-09-17): c943 isotropic at 0.25 um, 147,700
-> 8,380 faces in 0.6 s, surface deviation 0.546 -> 0.578 um; QEM to 25 %,
0.546 -> 0.547 um.  The gain is triangle quality and face count, never
fidelity to the annotations -- that is set by the render technique.

pymeshlab is GPL-3, so it is never imported here.  It is an optional
dependency, looked for with ``find_spec`` (which does not load it) and run in
a child process (:mod:`sbfsem.geometry._meshlab_worker`) that receives the
mesh on stdin and returns it on stdout.  Without the extra installed,
:func:`available` is false and :func:`remesh` says how to get it.

A run that is asked to stop (:func:`sbfsem.progress.check_stop`, the page's
Stop) kills its child within :data:`STOP_POLL_S`, and a build waiting for a
core stops waiting: a Screened Poisson solve is most of its build (Inferior
c8232: 17 of 21 s on a Mac, 2026-12-12), and nothing else could end it.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Iterator

import numpy as np

from ..progress import check_stop, report
from .mesh import Mesh

__all__ = ["MODES", "MeshlabError", "MeshlabUnavailable", "available", "poisson_points", "remesh"]

#: What :func:`remesh` can do.  ``none`` is the identity, so callers can pass
#: the option straight through.
MODES = ("none", "isotropic", "qem", "poisson")

def _env_seconds(name: str, default: float) -> float:
    try:
        value = float(os.environ.get(name, "") or default)
    except ValueError:
        return default
    return value if value > 0 else default


#: A MeshLab run that has not come back by now is killed.  It was 600 s when
#: the largest run measured took 7.5 s; on 2026-10-15, with one core and the
#: load of a busy box, isotropic took 115 CPU-seconds on c1178 and Poisson
#: 174, which is 225 to 520 s on the server.  No HTTP request waits on it
#: any more (renders and measurements are jobs), so the ceiling is generous:
#: ``SBFSEM_MESHLAB_TIMEOUT_S`` sets it.
TIMEOUT_S = _env_seconds("SBFSEM_MESHLAB_TIMEOUT_S", 1800.0)


class MeshlabError(ValueError):
    """MeshLab ran and failed, or returned nothing usable.

    A ``ValueError`` so the HTTP layer reports it as it reports every other
    render option that cannot be honored: a 400 with the message.
    """


class MeshlabUnavailable(MeshlabError):
    """pymeshlab is not installed in this environment."""


def available() -> bool:
    """Whether pymeshlab can be found -- without importing it."""
    try:
        return importlib.util.find_spec("pymeshlab") is not None
    except (ImportError, ValueError):
        return False


def _threads() -> int:
    """Threads the Poisson solver may use: ``SBFSEM_POISSON_THREADS``, else
    the machine's cores up to 4 (the server's).  On more than one the surface
    is the same to within about 3e-14 um, not bit for bit, from run to run;
    on one it is the same bytes, at about twice the time (RPC1 c262: 43 s on
    one, 30 on two, 20 on four)."""
    try:
        value = int(os.environ.get("SBFSEM_POISSON_THREADS", "") or 0)
    except ValueError:
        value = 0
    return value if value > 0 else max(1, min(4, os.cpu_count() or 1))


#: How often a solve waiting for a core looks again, in seconds.
CORE_POLL_S = 0.25

#: How often a running MeshLab child is checked for a stop, in seconds.
STOP_POLL_S = 0.25

#: What a build waiting for a core says it is doing.
WAITING_STAGE = "waiting for the cores: another cell's Screened Poisson solve is using them"


def _core_paths() -> list[str]:
    """One lock file per core of the machine, in ``SBFSEM_CORE_LOCK_DIR`` or
    the temporary directory (the service's own, under ``PrivateTmp``, which its
    build processes share)."""
    directory = os.environ.get("SBFSEM_CORE_LOCK_DIR") or tempfile.gettempdir()
    return [os.path.join(directory, f"sbfsem-core-{i}.lock") for i in range(os.cpu_count() or 1)]


def _grab(paths: list[str], wanted: int, flock) -> list | None:
    """Lock as many of ``paths`` as are free, up to ``wanted``: their open files
    (closing one lets it go), or ``None`` when the files cannot be opened."""
    held: list = []
    for path in paths:
        if len(held) >= wanted:
            break
        try:
            handle = open(path, "a", encoding="utf-8")  # noqa: SIM115 - held past this call
        except OSError:
            for h in held:
                h.close()
            return None
        try:
            flock(handle.fileno())
        except OSError:
            handle.close()
        else:
            held.append(handle)
    return held


@contextlib.contextmanager
def _cores(wanted: int, stage: str) -> Iterator[int]:
    """Hold up to ``wanted`` of the machine's cores for a threaded MeshLab run and
    yield how many it got: at least one, waiting until one is free.

    MeshLab's Poisson solver runs on OpenMP, whose waiting threads spin.  Solves
    whose threads together outnumber the cores spend most of their CPU spinning:
    on the server (4 vCPUs, libgomp) Inferior c8232 built in 65 s alone and in
    1,207 s beside c4555, each build using 36 CPU-minutes (2026-12-12); on a
    16-core Mac its solve took 17 s on 4 threads, 61 s on 16, and four solves on
    16 threads each had not finished after 10 minutes, where four on 4 took 42 s.
    A core is a lock file (``flock``) every process on the machine draws on, the
    service's build processes included, and the system lets it go when its
    process ends, however it ends.  While none is free the build says so
    (:data:`WAITING_STAGE`), then ``stage`` again once it has one.  Where the
    files cannot be locked (no ``fcntl``, as on Windows, or no writable
    directory) nothing is held and ``wanted`` is yielded."""
    wanted = max(1, min(int(wanted), os.cpu_count() or 1))
    try:
        import fcntl
    except ImportError:
        yield wanted
        return

    def flock(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    paths = _core_paths()
    waited = False
    while True:
        held = _grab(paths, wanted, flock)
        if held is None:
            yield wanted
            return
        if held:
            break
        if not waited:
            report(WAITING_STAGE)
            waited = True
        # A build stopped while it waits lets its turn go (nothing is held yet).
        check_stop()
        time.sleep(CORE_POLL_S)
    try:
        if waited:
            report(stage)
        yield len(held)
    finally:
        for handle in held:
            handle.close()


def _worker_command() -> list[str]:
    """The command that runs :mod:`sbfsem.geometry._meshlab_worker`."""
    return [sys.executable, "-m", "sbfsem.geometry._meshlab_worker"]


def _child(cmd: list[str], data: bytes, what: str, timeout_s: float) -> tuple[int, bytes, bytes]:
    """Run ``cmd`` with ``data`` on its stdin: its exit code, stdout and stderr.

    Looked at every :data:`STOP_POLL_S` while it runs: a stop asked for the build
    (:func:`~sbfsem.progress.check_stop`) or ``timeout_s`` passing kills it, and
    the stop (:class:`~sbfsem.progress.Stopped`) or a :class:`MeshlabError` is
    raised once it is gone.  The pipes are fed and drained by a thread of their
    own (``communicate`` asked again after a timeout stops feeding the input, as
    of Python 3.13), so this thread is free to look.
    """
    deadline = time.monotonic() + timeout_s
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as proc:
        answer: list = []

        def talk() -> None:
            try:
                answer.append(proc.communicate(data))
            except BaseException as exc:  # noqa: BLE001 - handed to the waiting thread
                answer.append(exc)

        talker = threading.Thread(target=talk, name="meshlab-io", daemon=True)
        talker.start()
        try:
            while True:
                talker.join(max(min(STOP_POLL_S, deadline - time.monotonic()), 0.0))
                if not talker.is_alive():
                    break
                if time.monotonic() >= deadline:
                    raise MeshlabError(f"MeshLab {what} did not finish in {timeout_s:.0f} s")
                check_stop()
        except BaseException:
            # Stopped, timed out, or the build itself going down: the child goes
            # with it, its threads and memory with it, before anything else runs.
            proc.kill()
            talker.join(10.0)
            raise
    result = answer[0]
    if isinstance(result, BaseException):
        raise result
    stdout, stderr = result
    return proc.returncode, stdout, stderr


def _run(payload: dict, what: str, timeout_s: float) -> Mesh:
    """Send ``payload`` (arrays and a ``job`` dict) to the worker; its mesh back."""
    if not available():
        raise MeshlabUnavailable(
            "MeshLab remeshing needs the optional pymeshlab package: "
            "pip install 'sbfsem[meshlab]' (GPL-3, about 300 MB installed)"
        )
    buffer = io.BytesIO()
    job = payload.pop("job")
    np.savez(buffer, job=np.array(json.dumps(job)), **payload)
    returncode, stdout, stderr = _child(_worker_command(), buffer.getvalue(), what, timeout_s)
    del buffer
    if returncode != 0:
        tail = stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise MeshlabError(f"MeshLab {what} failed (exit {returncode}): " + " | ".join(tail))
    try:
        with np.load(io.BytesIO(stdout), allow_pickle=False) as data:
            vertices, faces = data["vertices"], data["faces"]
    except Exception as exc:  # noqa: BLE001 - whatever came back was not a mesh
        raise MeshlabError(f"MeshLab {what} returned no mesh") from exc
    if not len(faces):
        raise MeshlabError(f"MeshLab {what} returned an empty mesh")
    return Mesh(vertices, faces).fix_winding()


def poisson_points(points: np.ndarray, normals: np.ndarray, *, depth: int,
                   point_weight: float = 4.0, samples_per_node: float = 1.5,
                   scale: float = 1.1, timeout_s: float = TIMEOUT_S) -> Mesh:
    """Screened Poisson reconstruction (Kazhdan and Hoppe 2013) of oriented
    ``points`` (``(n, 3)``, with unit ``normals``) on an octree of ``depth``
    over their box times ``scale``.  ``point_weight`` is the paper's screening
    weight alpha (0: the unscreened reconstruction); ``samples_per_node`` its
    adaptive refinement's target.  Run by MeshLab in a child process
    (:mod:`sbfsem.geometry.poisson` makes the points from annotations)."""
    points = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    normals = np.asarray(normals, dtype=np.float64).reshape(-1, 3)
    if len(points) != len(normals):
        raise ValueError("points and normals differ in length")
    if len(points) < 4:
        raise MeshlabError("Screened Poisson needs at least 4 points")
    if not 1 <= int(depth) <= 16:
        raise ValueError(f"octree depth must be 1 to 16; got {depth}")
    with _cores(_threads(), "solving the screened Poisson equation") as threads:
        job = {"mode": "points", "depth": int(depth), "point_weight": float(point_weight),
               "samples_per_node": float(samples_per_node), "scale": float(scale),
               "threads": threads}
        return _run({"vertices": points, "normals": normals,
                     "faces": np.zeros((0, 3), dtype=np.int64), "job": job},
                    "screened Poisson", timeout_s)


def remesh(
    mesh: Mesh,
    mode: str = "none",
    *,
    edge_um: float = 0.25,
    fraction: float = 0.25,
    depth: int = 9,
    timeout_s: float = TIMEOUT_S,
) -> Mesh:
    """``mesh`` remeshed by MeshLab in a child process.

    ``isotropic``: uniform triangles with edges about ``edge_um`` long, kept
    within a tenth of that of the input surface.  ``qem``: quadric edge
    collapse down to ``fraction`` of the faces, topology and normals
    preserved.  ``poisson``: screened Poisson reconstruction at octree
    ``depth`` -- a new watertight surface fitted to the vertices and normals,
    which rounds sharp features and closes holes; the only mode that moves
    the surface by more than a few hundredths of a micron.  Per-vertex data
    does not survive any of them.
    """
    if mode not in MODES:
        raise ValueError(f"meshlab mode must be one of {MODES}; got {mode!r}")
    if mode == "none" or mesh.is_empty:
        return mesh
    if mode == "isotropic" and not edge_um > 0:
        raise ValueError("edge_um must be positive")
    if mode == "qem" and not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0, 1]")
    job = {"mode": mode, "edge_um": float(edge_um), "fraction": float(fraction),
           "depth": int(depth)}
    payload = {"vertices": np.asarray(mesh.vertices, dtype=np.float64),
               "faces": np.asarray(mesh.faces, dtype=np.int64), "job": job}
    if mode != "poisson":
        return _run(payload, mode, timeout_s)
    # MeshLab's own default is 16 threads, whatever the machine.
    with _cores(_threads(), "MeshLab remesh") as threads:
        job["threads"] = threads
        return _run(payload, mode, timeout_s)
