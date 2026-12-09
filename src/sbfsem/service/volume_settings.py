"""Per-volume settings changed from the Settings tab, who changed them, and the list of every parameter.

The volume table (:mod:`sbfsem.core.volumes`) holds what is built in: a volume's
names, scale, markers, and the defaults the web app starts it with.  Some of
those defaults are a lab's call, not ours, so a person the identity server ranks
``Review`` on a volume (or a site admin) may change them for everyone, from the
Settings tab's Volumes card (James Kuchenbecker, #ai-requests 1793414193.734589,
2026-11-18).  This module keeps those changes.

* :data:`PARAMETERS` lists every parameter the Volumes card shows, and the few
  the viewer could keep per volume if asked, each with its type, unit, meaning,
  where it comes from and whether it may be changed here.  It is served as
  ``GET /api/volumes/parameters`` (JSON or CSV), for James Anderson to choose
  from.
* :class:`VolumeSettingsStore` keeps the changes: ``overrides.json`` (the value
  set, by whom and when, replaced whole so a reader sees the old file or the new
  one) and ``audit.jsonl`` (one line per change, appended, never rewritten).

Only defaults may be changed (the user's decision, 2026-12-08): Flip Z, the
section correction and the live registration a load gets when it names none,
and a note.  None of them changes the geometry built from a given setting (the
correction and the registration a cell was loaded with are in its copy tag and
the mesh key already), so no ``GEOMETRY_VERSION`` bump is needed.  A change
reaches the web app and the API's defaults; the library's volume table and its
MATLAB-faithful defaults are not touched (CLAUDE.md ground rule 1).
"""

from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import threading
import uuid
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:  # POSIX; a Windows checkout runs one process and needs no file lock.
    import fcntl
except ImportError:  # pragma: no cover - not on the server
    fcntl = None  # type: ignore[assignment]

__all__ = [
    "EDITABLE",
    "NOTE_MAX",
    "PARAMETERS",
    "EDIT_PERMISSIONS",
    "VolumeParameter",
    "VolumeSettingsError",
    "VolumeSettingsStore",
    "clean_value",
    "parameters_csv",
    "parameters_json",
]

#: The identity server's per-volume permissions that may change a volume's
#: settings.  Production's sessions hold ``Read``, ``Annotate`` and ``Review``
#: (42 sessions on 2026-12-08: 211 grants of all three, 20 of Read and Annotate,
#: 98 of Read alone); no ``Admin`` has been seen, but one would count.
EDIT_PERMISSIONS = frozenset({"review", "admin", "administrator"})

#: The longest note a volume may carry, in characters.
NOTE_MAX = 500

#: The section corrections a volume's default may name (``correction_mode``'s).
CORRECTION_CHOICES = ("neighbor", "off")


@dataclass(frozen=True)
class VolumeParameter:
    """One parameter of a volume, as the Volumes card shows it."""

    key: str
    label: str
    #: ``text``, ``integer``, ``boolean``, ``choice``, ``scale`` (three numbers,
    #: nm/pixel X, nm/pixel Y, nm/section Z), ``sections`` (a list of section
    #: numbers), ``timestamp`` (UTC) or ``number``.
    type: str
    meaning: str
    #: Where its value comes from: ``volume table`` (built into this server),
    #: ``Viking`` (asked of Viking's services), ``server`` (this server's
    #: configuration), ``measured`` (fitted here on request) or ``browser``
    #: (each browser's own setting today).
    source: str
    #: ``editable`` (a Reviewer or a site admin may change it for everyone, from
    #: the Volumes card), ``read-only`` (a fact) or ``candidate`` (a viewer
    #: setting kept per browser today that could become a per-volume default).
    status: str
    unit: str = ""
    #: For a ``choice``: the values it takes.
    choices: tuple[str, ...] = ()
    #: Where in the API its value is read.
    api: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key, "label": self.label, "type": self.type, "unit": self.unit,
            "status": self.status, "source": self.source, "choices": list(self.choices),
            "api": self.api, "meaning": self.meaning,
        }


_VOLUMES = "GET /api/volumes"
_FACTS = "GET /api/volumes/{source}/facts"
_SETTINGS = "GET /api/volumes/settings"

#: Every parameter of a volume the Volumes card shows, and the viewer settings
#: that could be kept per volume, in the card's order.
PARAMETERS: tuple[VolumeParameter, ...] = (
    VolumeParameter("name", "Volume (API name)", "text",
                    "The volume's name in API paths, cache files, saved sessions and exported files",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("display_name", "Volume", "text", "What the page calls the volume",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("viking_name", "Viking name", "text",
                    "What Viking's Identity Server calls the volume: the name its permissions, "
                    "Open in Viking and /open links use", "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("abbrev", "MATLAB short name", "text",
                    "The one-letter source name MATLAB's SBFSEM-tools accepts, as in Neuron(201, 't'), "
                    "and this library still does; RC2, RPC1 and RPC2 have none",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("organization", "Organization", "text",
                    "Who owns the volume, as Viking's Identity Server names it: the organizational "
                    "unit of its volume tree that holds the volume (Jones Lab). Where no tree read "
                    "here has listed the volume, the volume table's name (lab); organization_from "
                    "says which (viking or table)", "Viking", "read-only", api=_VOLUMES),
    VolumeParameter("lab", "Organization (volume table)", "text",
                    "Who owns the volume as this server's volume table types it (Neitz, Marc): the "
                    "Organization where Viking's tree has not listed the volume, and what the Neitz "
                    "volumes' default section correction is set by, whatever Viking calls them",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("animal", "Animal", "text", "The animal the volume was cut from", "volume table",
                    "read-only", api=_VOLUMES),
    VolumeParameter("service_root", "OData address", "text", "The volume's OData service root",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("scale_nm", "Scale", "scale",
                    "Nanometers per pixel in X and Y and per section in Z, as a load reads them; "
                    "Z in µm is the section number times the third value, over 1000",
                    "Viking", "read-only", unit="nm", api=_FACTS),
    VolumeParameter("scale_from", "Scale from", "choice",
                    "Where the scale came from: Viking's OData Scale, the volume table's stored one "
                    "(a volume whose Scale is not asked), or the stored one because Viking did not answer",
                    "Viking", "read-only", choices=("viking", "stored", "fallback"), api=_FACTS),
    VolumeParameter("volume_scale", "Stored scale", "scale",
                    "The scale this server uses when Viking does not answer", "volume table",
                    "read-only", unit="nm", api=_VOLUMES),
    VolumeParameter("n_sections", "Sections", "integer",
                    "How many sections the volume has, where the volume table knows it", "volume table",
                    "read-only", api=_VOLUMES),
    VolumeParameter("has_transforms", "Transforms read", "boolean",
                    "Whether the volume's current section transforms (the stos files its VikingXML "
                    "lists) are read here, so a cell can be drawn where Viking draws it now",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("default_registration", "Live registration by default", "boolean",
                    "Whether a load that names none draws its cells through the volume's current "
                    "section transforms (only where they are read here)", "server", "editable",
                    api=_VOLUMES),
    VolumeParameter("default_correction", "Section correction by default", "choice",
                    "The section correction a load that names none gets: neighbor is Viking's "
                    "residual field, off is none", "server", "editable", choices=CORRECTION_CHOICES,
                    api=_VOLUMES),
    VolumeParameter("correction_volume", "Correction set", "text",
                    "The volume name and stos group of the set Viking's section-correction service "
                    "uses for the volume, and when it was built", "Viking", "read-only", api=_FACTS),
    VolumeParameter("damaged_z", "Damaged sections", "sections",
                    "The sections Viking's slice-to-volume registration was built without, from that "
                    "set", "Viking", "read-only", api=_FACTS),
    VolumeParameter("ipl_thickness_um", "IPL thickness", "number",
                    "How thick the IPL is between the INL and GCL boundary markers, along the "
                    "layers' normals (median); measured on request, about a second",
                    "measured", "read-only", unit="µm", api="GET /api/volumes/{source}/ipl-thickness"),
    VolumeParameter("has_boundary", "IPL markers", "boolean",
                    "Whether the volume has INL and GCL boundary markers: IPL depth, stratification "
                    "and Flatten IPL need them", "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("flip_z", "Flip Z by default", "boolean",
                    "Whether the 3D render starts the volume with Flip Z on (Viking's Invert Z), "
                    "for a browser that has not set Flip Z by hand on the volume", "volume table",
                    "editable", api=_VOLUMES),
    VolumeParameter("has_cones", "Cones", "boolean",
                    "Whether the volume has traced cone outlines (lmTRACE, sTRACE, uTRACE)",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("has_custom_transform", "Custom XY", "boolean",
                    "Whether MATLAB's Custom transform (stored per-section XY offsets) can be applied",
                    "volume table", "read-only", api=_VOLUMES),
    VolumeParameter("note", "Note", "text",
                    f"A note on the volume for everyone who opens it, up to {NOTE_MAX} characters",
                    "server", "editable", api=_VOLUMES),
    VolumeParameter("invert", "Light background", "boolean",
                    "The Display panel's Light background; each browser keeps its own today",
                    "browser", "candidate"),
    VolumeParameter("scalebar_um", "Scale bar length", "number",
                    "The Display panel's scale bar length; each browser keeps its own today",
                    "browser", "candidate", unit="µm"),
    VolumeParameter("context_layers", "INL and GCL sheets", "boolean",
                    "The Display panel's INL and GCL context sheets; each browser keeps its own today",
                    "browser", "candidate"),
)

#: The keys a Reviewer or a site admin may change.
EDITABLE: tuple[str, ...] = tuple(p.key for p in PARAMETERS if p.status == "editable")

_BY_KEY = {p.key: p for p in PARAMETERS}


def parameters_json(version: str = "") -> dict[str, Any]:
    """The parameter list as ``GET /api/volumes/parameters`` serves it."""
    return {
        "version": version,
        "statuses": {
            "editable": "A Reviewer on the volume, or a site admin, may change it for everyone "
                        "from Settings → Volumes",
            "read-only": "A fact about the volume, read from the volume table or from Viking",
            "candidate": "A viewer setting each browser keeps today; it could become a "
                         "per-volume default",
        },
        "parameters": [p.as_dict() for p in PARAMETERS],
    }


def parameters_csv() -> str:
    """The parameter list as CSV, one row per parameter."""
    out = io.StringIO()
    fields = ("key", "label", "type", "unit", "status", "source", "choices", "api", "meaning")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(fields)
    for p in PARAMETERS:
        row = p.as_dict()
        row["choices"] = " | ".join(p.choices)
        writer.writerow([row[f] for f in fields])
    return out.getvalue()


class VolumeSettingsError(ValueError):
    """A change that cannot be made: an unknown parameter, or a value it does not take."""


def clean_value(key: str, value: Any, *, has_transforms: bool = True) -> Any:
    """``value`` as parameter ``key`` keeps it, or a :class:`VolumeSettingsError` saying why not."""
    if key not in EDITABLE:
        known = ", ".join(EDITABLE)
        raise VolumeSettingsError(f"{key!r} cannot be changed here; these can: {known}")
    if key in ("flip_z", "default_registration"):
        if not isinstance(value, bool):
            raise VolumeSettingsError(f"{key} takes true or false, not {value!r}")
        if key == "default_registration" and not has_transforms:
            raise VolumeSettingsError(
                "This volume's section transforms are not read here, so its cells are always at "
                "their stored positions: there is no live registration to switch")
        return value
    if key == "default_correction":
        if value not in CORRECTION_CHOICES:
            raise VolumeSettingsError(
                f"default_correction takes {' or '.join(CORRECTION_CHOICES)}, not {value!r}")
        return value
    # note
    if not isinstance(value, str):
        raise VolumeSettingsError(f"note takes text, not {value!r}")
    # One line of printable text: line breaks and control characters become
    # spaces, and runs of spaces one.
    text = " ".join("".join(ch if ch.isprintable() else " " for ch in value).split())
    if len(text) > NOTE_MAX:
        raise VolumeSettingsError(f"A note may be {NOTE_MAX} characters at most; this one is {len(text)}")
    return text


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _write_atomic(path: Path, body: bytes) -> None:
    """Write ``body`` so that a reader sees the old file or the new one."""
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_bytes(body)
        tmp.replace(path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


class VolumeSettingsStore:
    """The settings changed per volume (``overrides.json``) and every change made (``audit.jsonl``).

    ``overrides.json`` is ``{"volumes": {"RC2": {"flip_z": {"value": true, "by":
    "jkuchen", "at": "2026-12-08T19:00:00Z"}}}}``: only the values that differ from
    the built-in default.  A change back to the built-in value removes its entry,
    and is logged like any other.  ``audit.jsonl`` has one JSON object per line:
    ``at`` (UTC), ``user``, ``user_id``, ``right`` (what allowed it: ``Review``, ``site
    admin``, ...), ``volume`` (the API name, with ``viking_name``: an ID or a
    setting always travels with its volume), ``key``, ``old`` and ``new`` (the values
    in force before and after) and ``builtin`` (the volume table's).

    Every read checks the file's size and modification time, so a change made by
    another process is seen; a write holds a lock file, so two writers do not lose
    each other's change.
    """

    OVERRIDES = "overrides.json"
    AUDIT = "audit.jsonl"
    LOCK = ".lock"

    def __init__(self, base: str | os.PathLike[str]) -> None:
        self.base = Path(base)
        self._lock = threading.Lock()
        self._seen: tuple[int, int] | None = None
        self._cache: dict[str, dict[str, dict[str, Any]]] = {}

    def ensure_base(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)

    @property
    def overrides_path(self) -> Path:
        return self.base / self.OVERRIDES

    @property
    def audit_path(self) -> Path:
        return self.base / self.AUDIT

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        with self._lock:
            self.ensure_base()
            with open(self.base / self.LOCK, "a+", encoding="utf-8") as handle:
                if fcntl is not None:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    if fcntl is not None:
                        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _read(self) -> dict[str, dict[str, dict[str, Any]]]:
        path = self.overrides_path
        try:
            stat = path.stat()
        except FileNotFoundError:
            self._seen, self._cache = None, {}
            return {}
        seen = (stat.st_mtime_ns, stat.st_size)
        if seen != self._seen:
            data = json.loads(path.read_text(encoding="utf-8"))
            volumes = data.get("volumes") if isinstance(data, dict) else None
            clean: dict[str, dict[str, dict[str, Any]]] = {}
            for volume, values in (volumes or {}).items():
                if not isinstance(values, dict):
                    continue
                kept = {key: entry for key, entry in values.items()
                        if key in EDITABLE and isinstance(entry, dict) and "value" in entry}
                if kept:
                    clean[str(volume)] = kept
            self._seen, self._cache = seen, clean
        return self._cache

    def overrides(self) -> dict[str, dict[str, dict[str, Any]]]:
        """Volume -> key -> ``{"value", "by", "at"}``, for the values that differ from the built-in."""
        with self._lock:
            return {volume: {key: dict(entry) for key, entry in values.items()}
                    for volume, values in self._read().items()}

    def effective(self, volume: str, builtin: Mapping[str, Any]) -> dict[str, Any]:
        """The values in force for ``volume``: its overrides over ``builtin``."""
        out = dict(builtin)
        for key, entry in self.overrides().get(volume, {}).items():
            out[key] = entry["value"]
        return out

    def change(self, volume: str, changes: Mapping[str, Any], *, builtin: Mapping[str, Any],
               user: str, user_id: str = "", right: str = "", viking_name: str | None = None,
               has_transforms: bool = True) -> list[dict[str, Any]]:
        """Set each of ``changes`` (key -> value; ``None`` puts the built-in back) for ``volume``.

        All are checked before any is kept.  Returns the audit entries written, one
        per value that changed (none for a value already in force).
        """
        cleaned: dict[str, Any] = {}
        for key, value in changes.items():
            if key not in EDITABLE:
                clean_value(key, value)  # raises, naming the ones that can be changed
            cleaned[key] = (builtin.get(key) if value is None
                            else clean_value(key, value, has_transforms=has_transforms))
        if not cleaned:
            raise VolumeSettingsError("No change was sent")
        entries: list[dict[str, Any]] = []
        with self._locked():
            current = {v: {k: dict(e) for k, e in vals.items()} for v, vals in self._read().items()}
            mine = current.setdefault(volume, {})
            now = _utc_now()
            for key, value in cleaned.items():
                old = mine[key]["value"] if key in mine else builtin.get(key)
                if old == value:
                    continue
                if value == builtin.get(key):
                    mine.pop(key, None)
                else:
                    mine[key] = {"value": value, "by": user, "at": now}
                entries.append({
                    "at": now, "user": user, "user_id": user_id, "right": right,
                    "volume": volume, "viking_name": viking_name, "key": key,
                    "old": old, "new": value, "builtin": builtin.get(key),
                })
            if not entries:
                return []
            if not mine:
                current.pop(volume, None)
            body = json.dumps({"volumes": current}, indent=1, sort_keys=True, ensure_ascii=False)
            # The log first: a change is never in force without its line.
            with open(self.audit_path, "a", encoding="utf-8") as log:
                for entry in entries:
                    log.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
                log.flush()
                os.fsync(log.fileno())
            _write_atomic(self.overrides_path, (body + "\n").encode("utf-8"))
            self._seen = None
        return entries

    def history(self, *, volumes: set[str] | None = None, limit: int = 200) -> list[dict[str, Any]]:
        """The last ``limit`` changes, newest first; only those to ``volumes`` when it is given."""
        try:
            lines = self.audit_path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return []
        out: list[dict[str, Any]] = []
        for line in reversed(lines):
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(entry, dict):
                continue
            if volumes is not None and entry.get("volume") not in volumes:
                continue
            out.append(entry)
            if len(out) >= limit:
                break
        return out
