"""Verdikte als reine Funktionen: jede Fallunterscheidung, dazu die Aussage für jeden Fall der Tabelle."""

import pytest

import gdf_constants as C
import gdf_evaluation as E

TAB = E.lade_tabelle()


def _fall(o2, ao2, art="e", o=None, anfang=None, tv=0.01, falsch=0.05):
    o = o or {k: o2 for k in range(1, C.K_MAX + 1)}
    return {
        "v": 10.0, "vb": 0.0,
        "O": {str(k): {"g": g, "art": "e", "wert": 10 * (1 - g)} for k, g in o.items()},
        "AO": {"1": {"g": ao2, "art": art, "wert": 10 * (1 - ao2)}, "2": {"g": ao2, "art": art, "wert": 10 * (1 - ao2)}},
        "anfang": {str(k): {"wert": anfang if anfang is not None else 0.0, "g": 1.0} for k in range(1, C.K_MAX + 1)},
        "filter": {"optimal": {"tv": [tv] * 25}, "falsch": [falsch] * 25},
    }


@pytest.mark.parametrize("o2,ao2,art,erwartet,teil", [
    (0.8, 0.005, "u", "success", "reicht es mit den eigenen Zügen"),
    (1.4, 0.3, "e", "info", "schlechter, als gäbe es den Sensor nicht"),
    (0.8, 0.3, "u", "info", "gefundener Wert"),
    (0.5, 0.5, "e", "warning", "ändern die eigenen Züge hier nichts"),
])
def test_verdict_vergleich_faelle(o2, ao2, art, erwartet, teil):
    typ, text = E.verdict_vergleich(_fall(o2, ao2, art))
    assert typ == erwartet and teil in text


def test_beide_werte_ueber_eins_werden_so_genannt():
    text = E.verdict_vergleich(_fall(4.0, 1.4, "u"))[1]
    assert "Beide Werte liegen über 1" in text and "Nur mit Meldungen liegt der Wert über 1" not in text
    text = E.verdict_vergleich(_fall(1.4, 0.3))[1]
    assert "Nur mit Meldungen liegt der Wert über 1" in text and "Beide Werte" not in text
    assert "über 1" not in E.verdict_vergleich(_fall(0.8, 0.3))[1]
    echt = E.verdict_vergleich(E.fall(TAB, "gang", 0.7))[1]
    assert "Beide Werte liegen über 1" in echt


def test_gefundene_werte_werden_nicht_als_bewiesen_ausgegeben():
    text = E.verdict_vergleich(_fall(0.5, 0.5, "u"))[1]
    assert "findet die Suche mit den eigenen Zügen nichts Besseres" in text and "ändern die eigenen Züge hier nichts" not in text
    f = _fall(0.5, 0.1, anfang=5.0)
    f["O"]["1"]["art"] = "u"
    assert "In der gefundenen Regel tragen die vollen Fenster nichts bei" in E.verdict_anfang(f)[1]
    assert "Die vollen Fenster tragen dort nichts bei" in E.verdict_anfang(_fall(0.5, 0.1, anfang=5.0))[1]
    assert "Die vollen Fenster tragen dort nichts bei" not in E.verdict_anfang(E.fall(TAB, "tiger", 0.7))[1]     # dort „u“
    assert "Ohne die Regel für die vollen Fenster bringen die Meldungen hier nichts" in E.verdict_anfang(E.fall(TAB, "gang", 0.9))[1]
    assert "(Simulation)" in E.verdict_vergessen(E.fall(TAB, "tiger", 0.85))[1]


def test_zeilentexte_runden_schranken_auf_und_schreiben_gleiche_werte_gleich():
    kurve = [(0, 1.0, "e"), (1, 0.151404, "e"), (2, 0.004440, "u"), (3, 0.004440, "s"), (4, 0.000362, "s")]
    assert E.kurven_texte(kurve) == ["1,000", "0,151", "0,005", "0,005", "0,001"]
    assert E.kurven_texte([(1, 0.007407, "e"), (2, 0.007407, "u"), (3, 0.007407, "s")]) == ["0,007", "0,007", "0,007"]


def test_tabellenzelle_rundet_nur_gefundene_werte_auf():
    assert E.g_zelle({"g": 0.020405, "art": "e"}) == "0,020 e"
    assert E.g_zelle({"g": 0.020405, "art": "u"}) == "0,021 u"
    assert E.g_zelle({"g": None, "art": "u"}) == "– u"


@pytest.mark.parametrize("anfang,erwartet,teil", [
    (5.0, "warning", "alles, was die beste gefundene"),        # Anfang holt so viel wie das Fenster (Ertrag 5 = 10 * (1 - 0,5))
    (4.0, "warning", "80 %"),
    (1.0, "info", "20 %"),
    (-1.0, "info", "unter „blind“"),
])
def test_verdict_anfang_faelle(anfang, erwartet, teil):
    typ, text = E.verdict_anfang(_fall(0.5, 0.1, anfang=anfang))
    assert typ == erwartet and teil in text, text


def test_verdict_anfang_ohne_fenster_besser_als_blind():
    typ, text = E.verdict_anfang(_fall(1.0, 0.1))
    assert typ == "info" and "kein gefundenes Fenster besser" in text


@pytest.mark.parametrize("falsch,erwartet", [(0.001, "success"), (0.05, "info"), (0.3, "warning")])
def test_verdict_vergessen_faelle(falsch, erwartet):
    assert E.verdict_vergessen(_fall(0.5, 0.1, falsch=falsch))[0] == erwartet


def test_verdikte_der_voreinstellung():
    f = E.fall(TAB, "tiger", 0.85)
    assert E.verdict_vergleich(f) == ("info", "Bei zwei Schritten hilft es, sich die eigenen Züge zu merken: g = 0,19, gefundener Wert, nur mit "
                                              "Meldungen g = 1,00.")
    assert E.verdict_anfang(f)[0] == "warning"
    assert E.verdict_vergessen(f)[0] == "info"


def test_alle_faelle_haben_verdikte():
    for name, f in TAB["faelle"].items():
        for art, text in (E.verdict_vergleich(f), E.verdict_anfang(f), E.verdict_vergessen(f)):
            assert art in ("success", "info", "warning") and text, name


def test_zahlformat():
    assert E.zahl(-13.0897) == "−13,09"
    assert E.zahl(-0.0001) == "0,00"
    assert E.zahl(None) == "–"
    assert E.schranke(0.0004) == "0,001" and E.schranke(0.019953) == "0,020" and E.schranke(-4e-7) == "0,000"
    assert E.prozent(0.048, 1) == "4,8 %"
