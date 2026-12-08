"""The Volumes card's settings: who may change a volume's defaults, the changes, and the parameter list.

``GET /api/volumes/parameters``
    Open without sign-in, like ``/api/build``: every parameter the Volumes card
    shows, with its type, unit, meaning, source and whether it may be changed
    here (``?format=csv`` for a table).  It names no volume's values and no
    person, so it is the list James Anderson parses to choose the parameters he
    wants exposed (#ai-requests 1793414193.734589).

``GET /api/volumes/settings``
    Everyone's: for each volume the caller may open, the values in force, the
    built-in ones, which were changed (by whom, when) and whether this caller
    may change them; and the last changes, newest first.

``PUT /api/volumes/{source}/settings``
    A Reviewer's on that volume, or a site admin's: ``{"changes": {"flip_z":
    true, "note": "..."}}`` (``null`` puts the built-in value back).  Sent as
    ``application/json`` only, as the admin tools are, so a page elsewhere cannot
    press it for a signed-in reviewer.  Each change is kept for everyone and
    logged (:class:`sbfsem.service.volume_settings.VolumeSettingsStore`).

Who may change a volume's settings: a Viking user whose permissions on it include
``Review`` (or ``Admin``/``Administrator``, which production has not shown), and a
site admin (``SBFSEM_ADMIN_USERS``, a request from the machine itself, or anyone
when no sign-in is configured: :func:`.admin.is_admin`).  A built-in account that is
not an admin may look, not change.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Body, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from sbfsem import __version__
from sbfsem.core.volumes import Volumes
from sbfsem.service.volume_settings import (
    EDIT_PERMISSIONS,
    EDITABLE,
    NOTE_MAX,
    VolumeSettingsError,
    parameters_csv,
    parameters_json,
)

from ..json_response import SafeJSONRouter
from .admin import _login_configured, _loopback, is_admin
from .routes import _require_volume, _source, _volume_access_guard, service

log = logging.getLogger(__name__)

router = SafeJSONRouter(prefix="/api", dependencies=[Depends(_volume_access_guard)])

_BODY = Body(default=None)


def edit_right(request: Request, source: str) -> str | None:
    """What lets this caller change ``source``'s settings, or ``None`` when nothing does.

    ``Review`` (the permission as the identity server spells it) on the volume,
    else ``site admin``, ``this machine`` or ``no sign-in`` (:func:`.admin.is_admin`).
    """
    session = getattr(request.state, "viking_session", None)
    if session is not None:
        held = session.volumes.get(Volumes.from_str(source).source, [])
        for permission in held:
            if permission.strip().casefold() in EDIT_PERMISSIONS:
                return permission.strip()
    if is_admin(request):
        if not _login_configured(request):
            return "no sign-in"
        if _loopback(request):
            return "this machine"
        return "site admin"
    return None


def _readable(request: Request) -> list[Volumes]:
    """The volumes this caller may open (``GET /volumes``'s list): the gate's, when one applies."""
    session = getattr(request.state, "viking_session", None)
    if session is None or not request.app.state.viking.config.gate_volumes:
        return [v for v in Volumes if v.is_odata]
    return [v for v in Volumes if v.is_odata and session.may_read(v.source)]


def _volume_state(request: Request, volume: Volumes) -> dict[str, Any]:
    svc = service(request)
    builtin = svc.builtin_volume_settings(volume)
    store = svc.volume_settings
    changed = store.overrides().get(volume.source, {}) if store is not None else {}
    right = edit_right(request, volume.source)
    return {
        "values": svc.volume_settings_in_force(volume),
        "builtin": builtin,
        "changed": changed,
        "editable": right is not None and store is not None,
        "right": right,
        # A key that does nothing on this volume, and why: the card shows it, greyed.
        "inert": ({} if volume.vikingxml_url is not None else {
            "default_registration": "Its section transforms are not read here"}),
    }


@router.get("/volumes/parameters")
def volume_parameters(fmt: str = Query("json", alias="format", pattern="^(json|csv)$")):
    """Every parameter of a volume the Volumes card shows, for anyone (no sign-in)."""
    if fmt == "csv":
        return Response(parameters_csv(), media_type="text/csv; charset=utf-8", headers={
            "Content-Disposition": 'attachment; filename="sbfsem-volume-parameters.csv"'})
    return parameters_json(__version__)


@router.get("/volumes/settings")
def volume_settings(request: Request, limit: int = Query(200, ge=0, le=2000)):
    """Each volume's settings as they stand, who may change them, and the last changes."""
    readable = _readable(request)
    store = service(request).volume_settings
    history = (store.history(volumes={v.source for v in readable}, limit=limit)
               if store is not None and limit else [])
    user = getattr(request.state, "user", None)
    return {
        "editable_keys": list(EDITABLE),
        "note_max": NOTE_MAX,
        "kept": store is not None,
        "user": user if isinstance(user, str) else None,
        "volumes": {v.source: _volume_state(request, v) for v in readable},
        "history": history,
    }


@router.put("/volumes/{source}/settings")
def change_volume_settings(request: Request, source: str, body: Any = _BODY):
    """Change a volume's settings for everyone: a Reviewer's on it, or a site admin's."""
    volume = Volumes.from_str(_source(source))
    _require_volume(request, volume.source)
    declared = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    changes = body.get("changes") if isinstance(body, dict) else None
    if declared != "application/json" or not isinstance(changes, dict) or not changes:
        raise HTTPException(status_code=400, detail='send {"changes": {"key": value}} as application/json')
    svc = service(request)
    store = svc.volume_settings
    if store is None:
        raise HTTPException(status_code=409, detail="This server keeps no volume settings")
    right = edit_right(request, volume.source)
    user = getattr(request.state, "user", None)
    if right is None:
        raise HTTPException(
            status_code=403,
            detail=(f"Changing {volume.display_name}'s settings needs Review on it in Viking, or a "
                    f"site admin; {user or 'this account'} has neither"))
    session = getattr(request.state, "viking_session", None)
    try:
        entries = store.change(
            volume.source, changes, builtin=svc.builtin_volume_settings(volume),
            user=user if isinstance(user, str) else right, user_id=getattr(session, "user_id", "") or "",
            right=right, viking_name=volume.viking_name, has_transforms=volume.vikingxml_url is not None)
    except VolumeSettingsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    for entry in entries:
        log.info("volume setting: %s set %s %s %r -> %r (%s)", entry["user"], volume.source,
                 entry["key"], entry["old"], entry["new"], right)
    return {"volume": volume.source, "changes": entries, **_volume_state(request, volume)}
