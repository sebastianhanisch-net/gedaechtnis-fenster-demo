"""Jede Zahl der README wird aus der vorgerechneten Tabelle (oder von Hand) neu gebildet und muss dort so stehen."""

from pathlib import Path

import pytest

import gdf_constants as C
import gdf_evaluation as E
import gdf_texte as T

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
TAB = E.lade_tabelle()

FAELLE = [("Tiger q = 0,85", "tiger", 0.85), ("Tiger q = 0,95", "tiger", 0.95), ("Gang q = 0,9", "gang", 0.9),
          ("Gang, Sensor ohne Fehler", "gang", 1.0)]


def _zellen(kurve):
    marke = {"e": "{}", "u": "{} u", "s": "≤ {}"}
    return [marke[a].format(text) for (k, _, a), text in zip(kurve, E.kurven_texte(kurve)) if k >= 1]


@pytest.mark.parametrize("titel,aufgabe,q", FAELLE, ids=[f[0] for f in FAELLE])
def test_tabelle_der_ergebnisse(titel, aufgabe, q):
    f = E.fall(TAB, aufgabe, q)
    for name, kurve in (("nur Meldungen", E.kurve_o(f)), ("mit eigenen Zügen", E.kurve_ao(f))):
        zeile = f"| {titel} | {name} | " + " | ".join(_zellen(kurve)) + " |"
        assert zeile in README, zeile


def test_nichts_gemerkt():
    t, g = E.fall(TAB, "tiger", 0.85), E.fall(TAB, "gang", 0.9)
    assert f"(g = {E.zahl(t['k0']['g'], 3)})" in README and f"(g = {E.zahl(g['k0']['g'], 3)} bei q = 0,9)" in README


def test_anteil_des_gesetzten_anfangs():
    k95, a95 = E.anfang_anteil(E.fall(TAB, "tiger", 0.95))
    k85, a85 = E.anfang_anteil(E.fall(TAB, "tiger", 0.85))
    assert (k95, k85) == (2, 3) and a95 >= 0.995
    assert f"Tiger q = 0,95, k = 2: alles. Tiger q = 0,85, k = 3: {E.prozent(a85)}." in README
    mehr_als_haelfte = [q for q in C.Q_STUFEN["tiger"] if E.anfang_anteil(E.fall(TAB, "tiger", q))[1] > 0.5]
    assert len(mehr_als_haelfte) == 4 and len(C.Q_STUFEN["tiger"]) == 5
    assert "bei vier von fünf Sensorgüten mehr als die Hälfte" in README


def test_filter():
    a = E.fall(TAB, "tiger", 0.85)["filter"]["optimal"]["tv"][2]
    b = E.fall(TAB, "gang", 0.9)["filter"]["optimal"]["tv"][2]
    assert f"um {E.zahl(a, 3)} (Tiger q = 0,85) bzw. {E.zahl(b, 3)} (Gang q = 0,9)" in README


def test_zwei_geschichten_und_zaehler():
    assert "(hören bei „Tiger rechts“ 15 %, rechts öffnen bei 3 %)" in README
    z = TAB["zusatz"]["zaehler"]
    assert z["wert"] == pytest.approx(z["v"], abs=1e-4) and "Zähler mit fünf Ständen erreicht dagegen das Optimum" in README


def test_startfenster():
    f = E.fall(TAB, "tiger", 0.95)
    assert f"Ertrag {E.zahl(f['AO']['1']['wert'])} mit eigenem Start, {E.zahl(f['startfenster']['null']['AO']['1']['wert'])} mit" in README


def test_eigenes_zeichen_nach_dem_oeffnen():
    zeilen = {(e["q"], e["sichtbar"]): e for e in TAB["zusatz"]["sichtbar"]}
    vor, nach = zeilen[(0.85, False)]["O3"], zeilen[(0.85, True)]["O3"]
    assert (vor["art"], nach["art"]) == ("e", "u")
    assert f"von {E.zahl(vor['g'], 3)} auf höchstens {E.schranke(nach['g'])} (gefundene Regel)" in README


def test_breitenmessung():
    b = T.breite(TAB)
    for name, titel in T.RASTER_NAMEN.items():
        e = b[name]
        zeile = f"| {titel} | {e['gerechnet']} von {e['gesamt']} | " + " | ".join(" / ".join(str(x) for x in e[k]) for k in ("O1", "O2", "O3")) + " |"
        assert zeile in README, zeile
    assert (f"Gezählt ab einem Beobachtungswert über {E.zahl(C.RASTER_MIN_D, 0)} (Zufallsaufgaben, Zufalls-Seed 777: über "
            f"{E.zahl(C.RASTER_ZUFALL_MIN_D, 1)})") in README
    assert f"({E.zahl(C.RASTER_MAX_SEK, 0)} s, Zufallsaufgaben {E.zahl(C.RASTER_ZUFALL_MAX_SEK, 0)} s), fehlt" in README
    for zeilen in (TAB["raster"]["tiger"], TAB["raster"]["gang"]):
        assert all(z["D"] > C.RASTER_MIN_D for z in zeilen if z["fertig"] and "AO1" in z)
    assert all((z["D"] > C.RASTER_ZUFALL_MIN_D) == ("AO1" in z) for z in TAB["raster"]["zufall"] if z["fertig"])


def test_bedingung_und_einstellungen():
    alphas = [f["filter"]["alpha"] for f in TAB["faelle"].values()]
    assert f"α zwischen {E.zahl(min(alphas))} und {E.zahl(max(alphas))}" in README
    assert f"Simulation mit {C.FILTER_LAEUFE} Läufen zu {C.FILTER_SCHRITTE} Schritten (die ersten {C.FILTER_ANLAUF} zählen nicht)" in README
    assert "bis 20 000 Belegungen" in README and C.EXAKT_GRENZE == 20_000
    assert f"Zufalls-Seeds {C.FILTER_SEEDS[0]} und {C.FILTER_SEEDS[1]}" in README


def test_keine_live_saetze_ohne_adresse():
    assert README.count("https://sebastianhanisch-gedaechtnis-fenster-demo.streamlit.app/") == 1
