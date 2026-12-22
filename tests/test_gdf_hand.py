"""Handinstanzen: Formeln und Zahlen, die sich ohne die Demo nachrechnen lassen, gegen den Rechenkern."""

from fractions import Fraction as Fr

import numpy as np
import pytest

import rw_pomdp as M

import gdf_vorrechnung as V

GAMMA = Fr(19, 20)
HOEREN, LINKS_OEFFNEN, RECHTS_OEFFNEN = 0, 1, 2
HOERT_LINKS, HOERT_RECHTS = 0, 1


def handwert_ao1(q: Fr) -> Fr:
    """„Nach dem Öffnen hören, nach dem Hören die andere Tür öffnen“: V_N = -1 + g V_H, V_H = (110 q - 100) + g V_N."""
    return (-1 + GAMMA * (110 * q - 100)) / (1 - GAMMA ** 2)


@pytest.mark.parametrize("q", [Fr(85, 100), Fr(89, 100), Fr(9, 10), Fr(91, 100), Fr(95, 100), Fr(99, 100)])
def test_bestes_fenster_mit_eigenem_zug_bei_einem_schritt_ist_hand_oder_immer_hoeren(q):
    erg = M.beste_fenster(M.tiger(float(q)), 1, inhalt="AO")
    assert erg.exakt
    assert erg.wert == pytest.approx(float(max(handwert_ao1(q), Fr(-20))), abs=1e-8)


def test_schwelle_genau_neun_zehntel():
    """Besser als „immer hören“ (-20) genau für q > 9/10."""
    schwelle = ((-20 * (1 - GAMMA ** 2) + 1) / GAMMA + 100) / 110
    assert schwelle == Fr(9, 10)
    assert handwert_ao1(Fr(9, 10)) == -20


def test_startfenster_null_bei_q095():
    """Das aufgefüllte Fenster behauptet „gehört: links“, die Regel öffnet sofort blind (Erwartung -45), danach wie die Regel oben."""
    hand = -45 + 0.95 * float(handwert_ao1(Fr(95, 100)))
    erg = M.beste_fenster(M.tiger(0.95), 1, inhalt="AO", start="null")
    assert erg.exakt
    assert hand == pytest.approx(-13.0897, abs=1e-4)
    assert erg.wert == pytest.approx(hand, abs=1e-8)


def test_reaktiv_nur_meldungen_im_tiger_ist_immer_hoeren():
    erg = M.beste_fenster(M.tiger(), 1)
    assert erg.exakt
    assert erg.wert == pytest.approx(-20.0, abs=1e-9)


@pytest.mark.parametrize("m", [1, 2, 5, 20])
def test_zwei_geschichten_mit_gleichem_ende_verlangen_verschiedene_aktionen(m):
    """Geschichte 1: m-mal (hören, rechts), (hören, links). Geschichte 2: davor noch einmal (hören, links). Nach einem weiteren „links“
    sind die letzten 2m + 1 Paare gleich, die beste Aktion ist aber verschieden und jeweils eindeutig. Also gibt es für jedes k eine
    Situation, die ein Fenster der Länge k nicht unterscheiden kann."""
    P = M.tiger()
    L = M.loese(P)
    h1 = [(HOEREN, HOERT_RECHTS), (HOEREN, HOERT_LINKS)] * m
    h2 = [(HOEREN, HOERT_LINKS)] + h1
    for h in (h1, h2):                                           # unter der optimalen Politik erreichbar: überall wird gehört
        assert all(L.aktionen(b) == [HOEREN] for b in M.belief_folge(P, h))
    weiter = (HOEREN, HOERT_LINKS)
    a1 = L.aktionen(M.belief_folge(P, h1 + [weiter])[-1])
    a2 = L.aktionen(M.belief_folge(P, h2 + [weiter])[-1])
    assert (h1 + [weiter])[-(2 * m + 1):] == (h2 + [weiter])[-(2 * m + 1):]
    assert a1 == [HOEREN] and a2 == [RECHTS_OEFFNEN]
    assert M.belief_folge(P, h1 + [weiter])[-1][1] == pytest.approx(0.150, abs=5e-4)
    assert M.belief_folge(P, h2 + [weiter])[-1][1] == pytest.approx(0.0302, abs=5e-4)


def test_abstand_zur_zweitbesten_aktion_ist_groesser_als_die_fehlerschranke():
    P = M.tiger()
    L = M.loese(P)
    q1 = L.q(M.belief_folge(P, [(HOEREN, HOERT_LINKS)])[-1])[0]
    q2 = L.q(M.belief_folge(P, [(HOEREN, HOERT_LINKS)] * 2)[-1])[0]
    d1, d2 = (np.sort(q)[-1] - np.sort(q)[-2] for q in (q1, q2))
    assert d1 == pytest.approx(9.5, abs=0.05) and d2 == pytest.approx(0.70, abs=0.01)
    assert min(d1, d2) > 100 * L.schranke


def test_zaehler_mit_fuenf_staenden_erreicht_das_optimum():
    P = M.tiger()
    v = M.loese(P).wert()
    assert M.wert_regler(P, V.zaehler_regler()) == pytest.approx(v, abs=2e-4)


def test_immer_hoeren_ist_minus_zwanzig():
    """-1 je Schritt mit Diskont 0,95 gibt -1 / (1 - 0,95) = -20, der Wert „blind“ im Tiger."""
    assert M.wert_blind(M.tiger()) == pytest.approx(-20.0, abs=1e-3)
