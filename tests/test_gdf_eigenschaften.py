"""Eigenschaften, die für jede Zeile der Tabelle gelten müssen (Schranken, Monotonie, Einschluss, Filter)."""

import numpy as np
import pytest

import rw_pomdp as M

import gdf_ansicht_fenster as AF
import gdf_constants as C
import gdf_evaluation as E
import gdf_filter as Fi
import gdf_modell as G

TAB = E.lade_tabelle()
NAMEN = list(TAB["faelle"])
TOL = 1e-4          # Fehlerschranke von V* im Dauerbetrieb


def alle_werte(f):
    """Alle gespeicherten Erträge von Fensterpolitiken mit Start „eigen“ eines Falls."""
    yield f["k0"]["wert"]
    for inhalt in ("O", "AO", "fb_O", "fb_AO", "anfang"):
        for e in f[inhalt].values():
            yield e["wert"]


@pytest.mark.parametrize("name", NAMEN)
def test_e1_keine_fensterpolitik_uebertrifft_das_optimum(name):
    f = TAB["faelle"][name]
    assert max(alle_werte(f)) <= f["v"] + TOL
    for start in ("null", "frei"):
        for inhalt in ("O", "AO"):
            assert max(e["wert"] for e in f["startfenster"][start][inhalt].values()) <= f["v"] + TOL


@pytest.mark.parametrize("name", NAMEN)
def test_e1_auch_in_der_schicht(name):
    s = TAB["faelle"][name]["schicht"]
    for inhalt in ("O", "AO"):
        assert max(e["wert"] for e in s[inhalt].values()) <= s["v"] + 1e-6


@pytest.mark.parametrize("name", NAMEN)
def test_e2_mit_eigenen_zuegen_nie_schlechter_bei_gleicher_laenge(name):
    f = TAB["faelle"][name]
    for k in range(1, C.K_AO_GESUCHT + 1):
        assert f["AO"][str(k)]["wert"] >= f["O"][str(k)]["wert"] - 1e-6, k
    # auch die „mindestens so gut“-Werte liegen nie unter dem, was nur Meldungen erreichen
    ao = E.kurve_ao(f)
    for k, g, _ in E.kurve_o(f):
        assert ao[k][1] <= g + 1e-6, k


@pytest.mark.parametrize("name", NAMEN)
def test_e3_mehr_gemerkt_schadet_bei_startfenster_eigen_nie(name):
    f = TAB["faelle"][name]
    for inhalt in ("O", "AO"):
        werte = [f["k0"]["wert"]] + [f[inhalt][k]["wert"] for k in sorted(f[inhalt], key=int)]
        assert all(b >= a - 1e-6 for a, b in zip(werte, werte[1:])), inhalt


@pytest.mark.parametrize("name", NAMEN)
def test_e4_nichts_gemerkt_ist_die_beste_feste_aktion(name):
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    werte = [M.wert_regler(P, M.Regler(np.eye(P.A)[[a]], np.zeros((1, P.A, P.O), int))) for a in range(P.A)]
    assert f["k0"]["wert"] == pytest.approx(max(werte), abs=1e-9)
    if f["aufgabe"] == "tiger":                                   # im Tiger ist die beste feste Aktion („hören“) auch „blind“
        assert f["k0"]["g"] == pytest.approx(1.0, abs=1e-4)
    else:                                                         # im Gang nicht: blind nutzt eigene Züge und die Uhr
        assert f["k0"]["g"] > 1.5


def test_e5_filter_ueber_mehr_schritte_als_gelaufen_ist_exakt():
    P = M.tiger(0.85)
    L = M.loese(P)
    tv, _ = Fi.simuliere(P, L.politik, 1, laeufe=60, schritte=8, anlauf=0, k_max=8)
    assert np.all(tv[8] < 1e-12)
    assert np.all(tv[0] > 0.01)


@pytest.mark.parametrize("name", NAMEN)
def test_e6_gesamtvariation_liegt_zwischen_null_und_eins(name):
    f = TAB["faelle"][name]["filter"]
    for art in ("optimal", "zufall"):
        for liste in (f[art]["tv"], f[art]["tv_seed2"]):
            assert len(liste) == C.FILTER_K_MAX + 1 and all(0.0 <= v <= 1.0 for v in liste)
    assert all(0.0 <= v <= 1.0 for v in f["falsch"])


@pytest.mark.parametrize("name", NAMEN)
def test_e7_mindestens_so_gut_ist_monoton_und_hoechstens_das_beste_gefundene(name):
    f = TAB["faelle"][name]
    schranken = [E.schranke_ao(f, k) for k in range(C.K_AO_GESUCHT + 1, C.K_MAX + 1)]
    assert all(b <= a + 1e-12 for a, b in zip(schranken, schranken[1:]))
    assert max(schranken) <= f["AO"][str(C.K_AO_GESUCHT)]["g"] + 1e-12


@pytest.mark.parametrize("name", NAMEN)
def test_e8_mindestens_so_gut_ist_hoechstens_der_fensterbelief_gleicher_laenge(name):
    f = TAB["faelle"][name]
    for k in range(C.K_AO_GESUCHT + 1, C.K_MAX + 1):
        assert E.schranke_ao(f, k) <= f["fb_AO"][str(k)]["g"] + 1e-12


def test_kein_endliches_fenster_ist_im_tiger_exakt_optimal():
    """Tiger q = 0,85: auch das längste gerechnete Fenster liegt unter dem Optimum (Beweis: zwei Geschichten, test_gdf_hand)."""
    f = TAB["faelle"]["tiger_0.85"]
    assert all(e["wert"] < f["v"] - 1e-3 for k, e in f["fb_AO"].items() if int(k) <= 8)
    assert all(e["wert"] < f["v"] - 1e-3 for e in f["AO"].values())


@pytest.mark.parametrize("name", NAMEN)
def test_vorgegebenes_startfenster_nie_besser_als_eigener_start(name):
    """Mit eigener Aktion je kurzer Vorgeschichte lässt sich jedes aufgefüllte oder frei gewählte Startfenster nachahmen."""
    f = TAB["faelle"][name]
    for start in ("null", "frei"):
        for inhalt in ("O", "AO"):
            for k, e in f["startfenster"][start][inhalt].items():
                assert e["wert"] <= f[inhalt][k]["wert"] + 1e-6, (start, inhalt, k)


def test_gepunktete_linie_nur_beim_tiger_im_bild():
    """Beim Gang liegt „nur der gesetzte Anfang“ ganz über 1 (nicht gezeichnet), beim Tiger nirgends; so steht es im Fachteil."""
    for f in TAB["faelle"].values():
        werte = [g for _, g in E.kurve_anfang(f)]
        namen = [t.name for t in AF.bild(f).data]
        if f["aufgabe"] == "gang":
            assert min(werte) > 1.001 and C.ANFANG_NAME not in namen
        else:
            assert max(werte) <= 1.001 and C.ANFANG_NAME in namen


def test_pfeile_am_rand_sind_nur_bei_exakten_werten_gefuellt():
    f = TAB["faelle"]["gang_0.7"]
    spuren = {t.name: list(t.marker.symbol) for t in AF.bild(f).data}
    o, ao = spuren[C.INHALT_NAMEN["O"]], spuren[C.INHALT_NAMEN["AO"]]
    assert o[1:4] == ["triangle-up"] * 3 and o[4:6] == ["triangle-up-open"] * 2
    assert ao[1] == "triangle-up" and ao[2] == "triangle-up-open"


def test_g_ist_ein_anteil_des_abstands_zu_blind():
    for f in TAB["faelle"].values():
        assert f["D"] > 1.0
        e = f["O"]["3"]
        assert e["g"] == pytest.approx((f["v"] - e["wert"]) / f["D"], abs=1e-12)
        assert f["v_mdp"] >= f["v"] - TOL
