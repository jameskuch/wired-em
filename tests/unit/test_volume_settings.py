"""Per-volume settings changed from Settings → Volumes: the store, the defaults they change,
who may change them, and the parameter list served for James Anderson
(#ai-requests 1793414193.734589, 2026-11-18)."""

from __future__ import annotations

import csv
import io
import json
import time

import pytest
from fastapi.testclient import TestClient

from sbfsem.core.volumes import Volumes
from sbfsem.service.facade import SbfsemService
from sbfsem.service.volume_settings import (
    EDITABLE,
    NOTE_MAX,
    PARAMETERS,
    VolumeSettingsError,
    VolumeSettingsStore,
    clean_value,
    parameters_csv,
    parameters_json,
)
from sbfsem_web.api import admin
from sbfsem_web.app import create_app
from sbfsem_web.auth import UserStore
from sbfsem_web.viking import VIKING_COOKIE

BUILTIN = {"flip_z": False, "default_correction": "neighbor", "default_registration": True, "note": ""}


# --- the store ---------------------------------------------------------------


def test_a_change_is_kept_logged_and_read_back(tmp_path):
    store = VolumeSettingsStore(tmp_path / "vs")
    entries = store.change("RC1", {"flip_z": True, "note": "  GCL up  "}, builtin=BUILTIN,
                           user="jkuchen", user_id="abc", right="Review", viking_name="RC1")
    assert [(e["key"], e["old"], e["new"]) for e in entries] == [("flip_z", False, True),
                                                                  ("note", "", "GCL up")]
    assert all(e["volume"] == "RC1" and e["viking_name"] == "RC1" and e["right"] == "Review"
               and e["user"] == "jkuchen" and e["user_id"] == "abc" and e["at"].endswith("Z")
               for e in entries)
    assert store.effective("RC1", BUILTIN) == {**BUILTIN, "flip_z": True, "note": "GCL up"}
    assert store.effective("RC2", BUILTIN) == BUILTIN
    on_disk = json.loads(store.overrides_path.read_text(encoding="utf-8"))
    assert on_disk["volumes"]["RC1"]["flip_z"]["value"] is True
    assert on_disk["volumes"]["RC1"]["flip_z"]["by"] == "jkuchen"
    # Another store over the same directory (another process) reads it.
    assert VolumeSettingsStore(tmp_path / "vs").effective("RC1", BUILTIN)["flip_z"] is True
    lines = store.audit_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and json.loads(lines[0])["key"] == "flip_z"


def test_a_change_back_to_the_built_in_value_removes_it_and_is_logged(tmp_path):
    store = VolumeSettingsStore(tmp_path)
    store.change("RC1", {"flip_z": True}, builtin=BUILTIN, user="a")
    back = store.change("RC1", {"flip_z": None}, builtin=BUILTIN, user="b")
    assert [(e["old"], e["new"], e["user"]) for e in back] == [(True, False, "b")]
    assert store.overrides() == {}
    assert [e["user"] for e in store.history()] == ["b", "a"]
    # A value already in force changes nothing and logs nothing.
    assert store.change("RC1", {"flip_z": False}, builtin=BUILTIN, user="c") == []
    assert len(store.history()) == 2


def test_another_writer_s_change_is_not_lost(tmp_path):
    one, two = VolumeSettingsStore(tmp_path), VolumeSettingsStore(tmp_path)
    one.overrides()  # cached empty
    two.change("RC1", {"flip_z": True}, builtin=BUILTIN, user="b")
    one.change("RC2", {"note": "x"}, builtin=BUILTIN, user="a")
    assert set(one.overrides()) == {"RC1", "RC2"} == set(two.overrides())


def test_a_bad_change_keeps_nothing(tmp_path):
    store = VolumeSettingsStore(tmp_path)
    for changes, words in (
        ({"flip_z": "yes"}, "true or false"),
        ({"default_correction": "curvefit"}, "neighbor or off"),
        ({"scale_nm": [1, 1, 1]}, "cannot be changed here"),
        ({"note": "x" * (NOTE_MAX + 1)}, "characters at most"),
        ({"flip_z": True, "note": 5}, "takes text"),
        ({}, "No change"),
    ):
        with pytest.raises(VolumeSettingsError, match=words):
            store.change("RC1", changes, builtin=BUILTIN, user="a")
    with pytest.raises(VolumeSettingsError, match="not read here"):
        store.change("RC1", {"default_registration": False}, builtin=BUILTIN, user="a",
                     has_transforms=False)
    assert store.overrides() == {} and store.history() == []


def test_a_note_is_one_line_of_printable_text():
    assert clean_value("note", "first\r\nsecond\x07 ") == "first second"


def test_history_is_newest_first_limited_and_only_for_the_volumes_asked(tmp_path):
    store = VolumeSettingsStore(tmp_path)
    for i in range(5):
        store.change("RC1" if i % 2 else "RC2", {"note": f"n{i}"}, builtin=BUILTIN, user="a")
    assert [e["new"] for e in store.history(limit=3)] == ["n4", "n3", "n2"]
    assert [e["new"] for e in store.history(volumes={"RC1"})] == ["n3", "n1"]


# --- the parameter list --------------------------------------------------------


def test_the_parameter_list_names_every_editable_key_and_each_status():
    assert set(EDITABLE) == {"flip_z", "default_correction", "default_registration", "note"}
    assert {p.status for p in PARAMETERS} == {"editable", "read-only", "candidate"}
    keys = [p.key for p in PARAMETERS]
    assert len(keys) == len(set(keys))
    for p in PARAMETERS:
        assert p.label and p.meaning and p.type and p.source, p.key
    body = parameters_json("9.9.9")
    assert body["version"] == "9.9.9" and set(body["statuses"]) == {"editable", "read-only", "candidate"}
    rows = list(csv.DictReader(io.StringIO(parameters_csv())))
    assert [r["key"] for r in rows] == keys
    assert next(r for r in rows if r["key"] == "default_correction")["choices"] == "neighbor | off"


def test_every_volume_info_field_and_facts_field_the_card_shows_is_in_the_list():
    from sbfsem.service.dto import VolumeFactsDTO, VolumeInfoDTO

    keys = {p.key for p in PARAMETERS}
    shown = set(VolumeInfoDTO.model_fields) - {"is_odata", "display_defaults", "organization_from"} | {"flip_z"}
    assert shown <= keys, shown - keys
    facts = set(VolumeFactsDTO.model_fields) - {"name", "damaged_listed", "damaged_note",
                                                "volume_name", "stos_group", "built_utc"}
    assert facts <= keys, facts - keys


# --- the defaults a change reaches ---------------------------------------------


def test_the_service_s_defaults_follow_the_changes_and_the_library_s_do_not(tmp_path):
    store = VolumeSettingsStore(tmp_path)
    svc = SbfsemService(offline=True, section_corrections="neighbor", live_registration=True,
                        volume_settings=store)
    assert svc.builtin_volume_settings("RC2") == {"flip_z": True, "default_correction": "neighbor",
                                                  "default_registration": True, "note": ""}
    store.change("RC2", {"flip_z": False, "default_correction": "off", "note": "hi"},
                 builtin=svc.builtin_volume_settings("RC2"), user="a")
    store.change("RPC1", {"default_registration": False},
                 builtin=svc.builtin_volume_settings("RPC1"), user="a")
    info = svc.volume_info("RC2")
    assert info.display_defaults == {"flip_z": False}
    assert info.default_correction == "off" and info.note == "hi"
    assert svc.default_correction("RC2") == "off" and svc.default_correction("RC1") == "neighbor"
    assert svc.default_registration("RPC1") is False and svc.default_registration("RPC2") is True
    assert svc.volume_info("RPC1").default_registration is False
    # The library alone: the volume table, untouched.
    bare = SbfsemService(offline=True)
    assert bare.volume_settings is None
    assert bare.volume_info("RC2").display_defaults == {"flip_z": True}
    assert bare.default_correction("RC2") == "off" and bare.default_registration("RC2") is False
    assert Volumes.RC2.flip_z is True


def test_a_load_that_names_no_setting_gets_the_volume_s(tmp_path, monkeypatch):
    store = VolumeSettingsStore(tmp_path)
    svc = SbfsemService(offline=True, section_corrections="neighbor", live_registration=True,
                        volume_settings=store)
    store.change("RPC1", {"default_correction": "off", "default_registration": False},
                 builtin=svc.builtin_volume_settings("RPC1"), user="a")
    seen = {}

    def satisfies(key, want, live, *args, **kw):
        seen.update(want=want, live=live)
        raise RuntimeError("stop")

    monkeypatch.setattr(svc, "_satisfies", satisfies)
    with pytest.raises(RuntimeError, match="stop"):
        svc.load_neuron(1, "RPC1")
    assert seen == {"want": "off", "live": False}
    with pytest.raises(RuntimeError, match="stop"):
        svc.load_neuron(1, "RPC2")
    assert seen == {"want": "neighbor", "live": True}


# --- the routes ------------------------------------------------------------------

JSON = {"Content-Type": "application/json"}


@pytest.fixture()
def open_client(monkeypatch, tmp_path):
    """No sign-in configured: a local checkout, where everyone may change them."""
    monkeypatch.setenv("SBFSEM_AUTH_DIR", str(tmp_path / "no-auth"))
    monkeypatch.setenv("SBFSEM_VOLUME_SETTINGS_DIR", str(tmp_path / "vs"))
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture()
def built_in(monkeypatch, tmp_path):
    """The built-in sign-in, alice signed in; whether she is an admin is up to each test."""
    auth_dir = tmp_path / "auth"
    UserStore(auth_dir / "users.json").add("alice", "sesame")
    monkeypatch.setenv("SBFSEM_AUTH_DIR", str(auth_dir))
    monkeypatch.setenv("SBFSEM_VOLUME_SETTINGS_DIR", str(tmp_path / "vs"))
    monkeypatch.delenv(admin.ADMIN_ENV, raising=False)
    with TestClient(create_app()) as client:
        client.post("/login", data={"username": "alice", "password": "sesame", "next": "/"})
        yield client


@pytest.fixture()
def viking(tmp_path, monkeypatch):
    """Viking sign-in: Review on RC1, Read and Annotate on RC2, nothing on the rest."""
    monkeypatch.setenv("SBFSEM_AUTH_DIR", str(tmp_path / "auth"))
    monkeypatch.setenv("SBFSEM_VOLUME_SETTINGS_DIR", str(tmp_path / "vs"))
    monkeypatch.setenv("SBFSEM_VIKING_AUTH", "1")
    monkeypatch.setenv("SBFSEM_VIKING_CLIENT_SECRET", "shh")
    monkeypatch.delenv(admin.ADMIN_ENV, raising=False)
    app = create_app()
    session = app.state.viking.store.create(
        user="reviewer", user_id="id-7", access_token="at", refresh_token="rt",
        expires_at=time.time() + 3600, volumes={"RC1": ["Read", "Annotate", "Review"],
                                                "RC2": ["Read", "Annotate"]},
        volumes_at=time.time())
    app.state.viking.current = lambda sid: session if sid == session.sid else None
    with TestClient(app) as client:
        app.state.service.offline = True
        client.cookies.set(VIKING_COOKIE, session.sid)
        yield client


def test_the_parameter_list_needs_no_sign_in(viking):
    viking.cookies.clear()
    answer = viking.get("/api/volumes/parameters")
    assert answer.status_code == 200
    body = answer.json()
    assert [p["key"] for p in body["parameters"]] == [p.key for p in PARAMETERS]
    as_csv = viking.get("/api/volumes/parameters?format=csv")
    assert as_csv.status_code == 200 and as_csv.headers["content-type"].startswith("text/csv")
    assert as_csv.text.splitlines()[0].startswith("key,label,type,unit,status")
    # The values and the people who set them are not open.
    assert viking.get("/api/volumes/settings").status_code == 401
    assert viking.get("/api/volumes/parameters?format=xml").status_code == 422


def test_a_reviewer_changes_the_volume_they_review_and_no_other(viking):
    state = viking.get("/api/volumes/settings").json()
    assert set(state["volumes"]) == {"RC1", "RC2"}
    assert state["volumes"]["RC1"]["editable"] is True and state["volumes"]["RC1"]["right"] == "Review"
    assert state["volumes"]["RC2"]["editable"] is False
    assert state["volumes"]["RC1"]["inert"] == {
        "default_registration": "Its section transforms are not read here"}
    changed = viking.put("/api/volumes/RC1/settings", json={"changes": {"flip_z": True}})
    assert changed.status_code == 200, changed.text
    body = changed.json()
    assert body["values"]["flip_z"] is True and body["changed"]["flip_z"]["by"] == "reviewer"
    [entry] = body["changes"]
    assert entry["right"] == "Review" and entry["user_id"] == "id-7" and entry["viking_name"] == "RC1"
    rc1 = next(v for v in viking.get("/api/volumes").json() if v["name"] == "RC1")
    assert rc1["display_defaults"] == {"flip_z": True}
    # Annotate is not enough, and a volume not granted is refused by the gate.
    refused = viking.put("/api/volumes/RC2/settings", json={"changes": {"flip_z": False}})
    assert refused.status_code == 403 and "Review" in refused.json()["detail"]
    assert viking.put("/api/volumes/i/settings", json={"changes": {"flip_z": True}}).status_code == 403
    # The history shows only volumes this account may open.
    history = viking.get("/api/volumes/settings").json()["history"]
    assert [(e["volume"], e["key"]) for e in history] == [("RC1", "flip_z")]


def test_a_change_must_be_json_and_name_what_it_changes(viking):
    for kwargs in ({"data": {"changes": "x"}}, {"content": json.dumps({"changes": {"flip_z": True}}),
                                               "headers": {"Content-Type": "text/plain"}},
                   {"json": {"changes": {}}}, {"json": {"flip_z": True}}):
        assert viking.put("/api/volumes/RC1/settings", **kwargs).status_code == 400, kwargs
    bad = viking.put("/api/volumes/RC1/settings", json={"changes": {"default_registration": False}})
    assert bad.status_code == 400 and "not read here" in bad.json()["detail"]
    assert viking.put("/api/volumes/RC1/settings", json={"changes": {"n_sections": 3}}).status_code == 400


def test_a_built_in_account_looks_and_an_admin_changes(built_in, monkeypatch):
    state = built_in.get("/api/volumes/settings").json()
    assert state["user"] == "alice" and not any(v["editable"] for v in state["volumes"].values())
    assert built_in.put("/api/volumes/RC2/settings",
                        json={"changes": {"note": "x"}}).status_code == 403
    monkeypatch.setenv(admin.ADMIN_ENV, "Alice")
    answer = built_in.put("/api/volumes/RC2/settings", json={"changes": {"note": "rabbit"}})
    assert answer.status_code == 200 and answer.json()["changes"][0]["right"] == "site admin"
    rc2 = next(v for v in built_in.get("/api/volumes").json() if v["name"] == "RC2")
    assert rc2["note"] == "rabbit"


def test_with_no_sign_in_everyone_may_change_them(open_client):
    state = open_client.get("/api/volumes/settings").json()
    assert all(v["editable"] and v["right"] == "no sign-in" for v in state["volumes"].values())
    assert "DemoVolume" not in state["volumes"]
    answer = open_client.put("/api/volumes/Inferior Monkey/settings",
                             json={"changes": {"default_correction": "off"}})
    assert answer.status_code == 200 and answer.json()["volume"] == "NeitzInferiorMonkey"
    inferior = next(v for v in open_client.get("/api/volumes").json()
                    if v["name"] == "NeitzInferiorMonkey")
    assert inferior["default_correction"] == "off"
    assert open_client.put("/api/volumes/nowhere/settings",
                           json={"changes": {"flip_z": True}}).status_code == 404
