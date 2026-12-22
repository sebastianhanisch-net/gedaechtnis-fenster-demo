"""Die App läuft in jeder Einstellung fehlerfrei; Permalink, Kennzahlen und Regel in Worten."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import gdf_constants as C
import gdf_evaluation as E

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TAB = E.lade_tabelle()


def _app(params=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _text(at) -> str:
    return " ".join(m.value for m in at.markdown)


@pytest.mark.parametrize("aufgabe,q", [(a, q) for a in C.AUFGABEN for q in C.Q_STUFEN[a]])
def test_jede_einstellung_laeuft_und_zeigt_die_werte_der_tabelle(aufgabe, q):
    at = _app({"aufgabe": aufgabe, "q": f"{q:g}"})
    assert at.sidebar.radio(key="aufgabe").value == aufgabe
    assert at.sidebar.select_slider(key="q").value == q
    f = E.fall(TAB, aufgabe, q)
    werte = [m.value for m in at.metric]
    assert werte[:3] == [E.zahl(f["v"]), E.zahl(f["vb"]), E.zahl(f["D"])]
    k, e = E.gezeigte_regel(f)
    assert werte[3] == E.zahl(e["wert"])
    assert "Die gezeigte Regel merkt sich" in _text(at)
    assert [t.label for t in at.tabs] == ["1 · Wie weit zurück?", "2 · Was man vergessen darf"]


def test_permalink_rastet_ein_und_ignoriert_unsinn():
    at = _app({"aufgabe": "gang", "q": "0,86"})
    assert at.sidebar.select_slider(key="q").value == 0.9
    at = _app({"aufgabe": "quatsch", "q": "nan"})
    assert at.sidebar.radio(key="aufgabe").value == C.DEFAULT_AUFGABE
    assert at.sidebar.select_slider(key="q").value == C.DEFAULT_Q[C.DEFAULT_AUFGABE]


def test_adresszeile_spiegelt_die_einstellung():
    at = _app()
    at.sidebar.radio(key="aufgabe").set_value("gang").run()
    at.sidebar.select_slider(key="q").set_value(1.0).run()
    assert not at.exception
    assert at.query_params["aufgabe"] in ("gang", ["gang"])
    assert at.query_params["q"] in ("1", ["1"])


def test_regel_im_tiger_q085():
    """Zwei Paare: geöffnet wird nach zweimal demselben Hörergebnis, sonst gehört."""
    at = _app()
    text = _text(at)
    assert "rechts öffnen** bei „hören → links gehört · hören → links gehört“" in text
    assert "links öffnen** bei „hören → rechts gehört · hören → rechts gehört“" in text
    assert "sonst **hören**" in text


def test_gefundene_regel_wird_als_schranke_ausgewiesen_exakte_als_geprueft():
    at = _app()                                                           # Tiger 0,85: zwei Paare, gefunden
    f = E.fall(TAB, "tiger", 0.85)
    assert f"g höchstens {E.schranke(f['AO']['2']['g'])} (gefundene Regel)" in _text(at)
    assert at.metric[3].label == "Gezeigte Regel (2 Paare, gefunden)"
    at = _app({"aufgabe": "gang", "q": "1"})                              # ein Paar, alle Regeln geprüft
    assert "(alle Regeln geprüft)" in _text(at) and "(gefundene Regel)" not in _text(at)
    assert at.metric[3].label == "Gezeigte Regel (1 Paar)"


def test_gefundene_werte_in_den_tabellen_des_fachteils_gekennzeichnet():
    text = _text(_app())
    z = TAB["zusatz"]
    for e in z["sichtbar"] + z["gang_marke"]:
        for k in ("O2", "O3"):
            g = e[k]["g"]
            assert f"{E.zahl(g, 3) if e[k]['art'] == 'e' else E.schranke(g)} {e[k]['art']}" in text
    fliesstext = " ".join(text.split())                                     # die Textbausteine sind im Quelltext umbrochen
    assert "(gefundene Regeln)" in fliesstext and "Die Fensterregel hat hier keine Uhr" in fliesstext


def test_fachteil_und_literatur_vorhanden():
    at = _app()
    text = _text(at)
    for stueck in ("Fensterbelief", "kein endliches Fenster", "Dobrushin", "Breitenmessung", "Schicht statt Dauerbetrieb", "Lesehilfe",
                   "Teil der Reihe", "am Original", "Verwandte Demos"):
        assert stueck in text, stueck
