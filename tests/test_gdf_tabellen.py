"""Die vorgerechnete Tabelle gegen Neuberechnung: Optimum, Fensterbelief, Anfang allein, Filtersimulation und Raster (mit Toleranzband).

Die lokale Suche selbst wird hier nicht wiederholt (ihr Ergebnis kann je Rechner anders sein); die gespeicherten Belegungen werden neu
bewertet (test_gdf_oracle)."""

import pytest

import rw_pomdp as M

import gdf_constants as C
import gdf_evaluation as E
import gdf_fenster as F
import gdf_filter as Fi
import gdf_modell as G
import gdf_vorrechnung as V

TAB = E.lade_tabelle()
NAMEN = list(TAB["faelle"])


@pytest.mark.parametrize("name", NAMEN)
def test_optimum_blind_fensterbelief_und_anfang(name):
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    L = M.loese(P)
    assert L.ok
    assert L.wert() == pytest.approx(f["v"], abs=2e-4)
    assert M.wert_blind(P) == pytest.approx(f["vb"], abs=2e-4)
    for k in (0, 1, 2, 3, 5):
        assert F.wert_fensterbelief(P, L, k, "AO")[0] == pytest.approx(f["fb_AO"][str(k)]["wert"], abs=5e-4), k
    for k in range(1, C.K_MAX + 1):
        w, _ = F.anfang_allein(P, k, "O")
        assert w == pytest.approx(f["anfang"][str(k)]["wert"], abs=1e-6), k


def test_feste_aktion_neu_berechnet():
    for name, f in TAB["faelle"].items():
        P = G.baue(f["aufgabe"], f["q"])
        assert F.feste_aktion(P).wert == pytest.approx(f["k0"]["wert"], abs=1e-9), name


def test_bitgleiche_quelle_der_zufallsaufgaben():
    """Die Zufallsaufgaben entstehen aus SplitMix64: dieselbe Instanz gibt auf jedem Rechner dieselben Größen."""
    P = V.zufallsaufgabe(3)
    zeile = TAB["raster"]["zufall"][3]
    assert (P.S, P.A, P.O) == (zeile["S"], zeile["A"], 2)


@pytest.mark.slow
@pytest.mark.parametrize("name", ["tiger_0.85", "gang_0.9"])
def test_filtersimulation_neu_berechnet(name):
    """Dieselben Zufalls-Seeds und Läufe wie in der Vorrechnung; verglichen wird mit Band (Summenreihenfolgen können je Rechner abweichen)."""
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    neu = Fi.messe(P, M.loese(P))
    for art in ("optimal", "zufall"):
        for k in C.FILTER_KS:
            assert neu[art]["tv"][k] == pytest.approx(f["filter"][art]["tv"][k], rel=1e-3, abs=2e-4), (art, k)
    for k in C.FILTER_KS:
        assert neu["falsch"][k] == pytest.approx(f["filter"]["falsch"][k], abs=2e-3), k
    assert neu["alpha"] == pytest.approx(f["filter"]["alpha"], abs=1e-12)


@pytest.mark.parametrize("name", NAMEN)
def test_zwei_zufalls_seeds_stimmen_ueberein(name):
    f = TAB["faelle"][name]["filter"]
    for art in ("optimal", "zufall"):
        for k in C.FILTER_KS:
            assert abs(f[art]["tv"][k] - f[art]["tv_seed2"][k]) <= 5 * f[art]["se"][k] + 2e-4, (art, k)


@pytest.mark.slow
def test_tiger_raster_neu_berechnet():
    neu = V.raster_tiger()
    for a, b in zip(neu, TAB["raster"]["tiger"]):
        assert (a["q"], a["c"]) == (b["q"], b["c"])
        for schluessel in ("O1", "O2", "O3", "AO1"):
            assert a[schluessel] == pytest.approx(b[schluessel], abs=1e-4), (a["q"], a["c"], schluessel)


def test_raster_stichprobe_gang_und_zufall():
    fertige = [z for z in TAB["raster"]["gang"] if z["fertig"] and "AO1" in z and z["n"] == 3]
    for z in fertige[::3]:
        neu = V.raster_zeile(M.gang(n=z["n"], ziel=z["n"] - 1, q=z["q"], p=z["p"]), {})
        assert neu["AO1"] == pytest.approx(z["AO1"], abs=1e-4)
        assert neu["O3"] == pytest.approx(z["O3"], abs=1e-4)
    for z in [z for z in TAB["raster"]["zufall"] if "AO1" in z][::11]:
        neu = V.raster_zeile(V.zufallsaufgabe(z["inst"]), {}, mindest=C.RASTER_ZUFALL_MIN_D)
        assert neu["AO1"] == pytest.approx(z["AO1"], abs=1e-4)
