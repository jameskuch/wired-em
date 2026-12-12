"""The render options' hover-help movies shipped with the page (``static/help``).

``tools/help_movies.py`` builds them; ``static/js/helpmovies.js`` shows them
(``tests/js/test_helpmovies.mjs``).  Here: every movie names a render option the
panel shows, every technique that uses an option has a movie built under it or
standing for it (the user's rule of 2026-12-12: an option must make sense under
every technique that shows it), its image is the frames it says, side by side at
twice their size, and the folder stays small enough to ship."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sbfsem.service.render_schema import APP_PRESETS, FIELDS, techniques_of

HELP = Path(__file__).resolve().parents[2] / "src" / "sbfsem_web" / "static" / "help"
MANIFEST = HELP / "movies.json"
#: What the folder may weigh in all.
BUDGET_BYTES = 6_000_000

pytestmark = pytest.mark.skipif(not MANIFEST.exists(), reason="no movies built")


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


#: The technique picker's own movie: one piece of a cell under each technique.
TECHNIQUE = "technique"


def test_every_movie_is_of_an_option_the_panel_shows():
    by_key = {f.key: f for f in FIELDS}
    ids = {p.id for p in APP_PRESETS}
    for movie_id, movie in _manifest().items():
        if movie["key"] == TECHNIQUE:
            assert movie_id == TECHNIQUE and movie["values"] == [p.id for p in APP_PRESETS]
            continue
        field = by_key.get(movie["key"])
        assert field is not None and field.ui and not field.carried and field.scope == "geometry", movie_id
        assert movie["label"] == field.label, movie_id
        if movie["variant"]:
            assert movie["variant"] in ids and movie_id == f"{movie['key']}@{movie['variant']}", movie_id
            assert movie["techniques"][0] == movie["variant"], movie_id
        else:
            assert movie_id == movie["key"]
        # A movie stands only for techniques that use its option.
        uses = {p.id for p in techniques_of(field)}
        assert set(movie["techniques"]) <= uses, (movie_id, set(movie["techniques"]) - uses)
        assert len(movie["technique_names"]) == len(movie["techniques"]), movie_id


def test_every_technique_that_uses_an_option_has_its_movie():
    """The hover shows the movie built under the panel's technique, or one that stands
    for it; a technique left out would show another technique's surface, which is what
    the user found under Screened Poisson on 2026-12-12."""
    shown = {}
    for movie in _manifest().values():
        for technique in movie.get("techniques", []):
            shown.setdefault(movie["key"], set()).add(technique)
    missing = [
        (f.key, p.id) for f in FIELDS
        if f.ui and not f.carried and f.scope == "geometry"
        for p in techniques_of(f) if p.id not in shown.get(f.key, set())
    ]
    assert not missing, f"no movie built under or standing for: {missing}"


def test_the_technique_picker_has_its_movie():
    assert TECHNIQUE in _manifest()


def test_every_image_holds_its_frames():
    from PIL import Image

    for movie_id, movie in _manifest().items():
        n = movie["frames"]
        assert n >= 2 and all(len(movie[k]) == n for k in
                              ("values", "labels", "faces", "seconds", "deviation_um")), movie_id
        with Image.open(HELP / movie["image"]) as image:
            assert image.format == "WEBP", movie_id
            assert image.size == (2 * movie["width"] * n, 2 * movie["height"]), movie_id
        assert movie["less"] and movie["more"], movie_id


def test_the_folder_is_small_enough_to_ship():
    files = list(HELP.iterdir())
    names = {p.name for p in files}
    assert names == {"movies.json"} | {m["image"] for m in _manifest().values()}, \
        "an image no movie names, or a movie with no image"
    assert sum(p.stat().st_size for p in files) < BUDGET_BYTES
