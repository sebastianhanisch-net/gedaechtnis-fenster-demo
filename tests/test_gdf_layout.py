"""Layout: fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, genau zwei Regler."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gdf_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_genau_zwei_regler_und_keine_weiteren():
    at = _app()
    assert [w.key for w in at.sidebar.radio] == ["aufgabe"]
    assert [w.key for w in at.sidebar.select_slider] == ["q"]
    for art in ("slider", "number_input", "selectbox", "checkbox", "toggle", "text_input"):
        assert not getattr(at, art)
    assert len(at.radio) == 1 and len(at.select_slider) == 1


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert [n for n, typ in _typen(_app()).items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_setzt_beide_regler(name):
    at = _app()
    at.sidebar.radio(key="aufgabe").set_value("gang").run()
    at.sidebar.select_slider(key="q").set_value(0.7).run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    assert at.sidebar.radio(key="aufgabe").value == C.PRESETS[name]["aufgabe"]
    assert at.sidebar.select_slider(key="q").value == C.PRESETS[name]["q"]
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


@pytest.mark.parametrize("aufgabe,q", [("tiger", 0.7), ("gang", 0.7)])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(aufgabe, q):
    at = _app()
    at.sidebar.radio(key="aufgabe").set_value(aufgabe).run()
    at.sidebar.select_slider(key="q").set_value(q).run()
    assert not at.exception
    assert "primary" not in _typen(at).values()


def test_wechsel_der_aufgabe_stellt_deren_voreinstellung_ein():
    at = _app()
    at.sidebar.radio(key="aufgabe").set_value("gang").run()
    assert not at.exception
    assert at.sidebar.select_slider(key="q").value == C.DEFAULT_Q["gang"]
    at.sidebar.radio(key="aufgabe").set_value("tiger").run()
    assert at.sidebar.select_slider(key="q").value == C.DEFAULT_Q["tiger"]
