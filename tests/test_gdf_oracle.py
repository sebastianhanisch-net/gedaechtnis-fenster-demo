"""Orakel: die Werte der Tabelle auf einem zweiten Weg.

Fensterpolitiken werden hier ohne die Fenster-Routinen des Kerns bewertet: eine eigene Markow-Kette über (Zustand, Fensterinhalt), mit
dem Fensterinhalt als Zeichentupel, und ein eigenes lineares System. Das Optimum des Tigers kommt aus einer MDP über den Zählerstand
(„Hört-rechts minus Hört-links seit dem letzten Öffnen“), das Optimum im Gang in der Schicht aus der Rekursion über den Belief-Baum."""

import itertools

import numpy as np
import pytest

import rw_pomdp as M

import gdf_constants as C
import gdf_evaluation as E
import gdf_fenster as F
import gdf_modell as G

TAB = E.lade_tabelle()
GAMMA = 0.95


def nummer(w, b):
    n = 0
    for z in w:
        n = n * b + z
    return n


def wert_eigen(P, regel, k, inhalt, start="eigen"):
    """Exakter Ertrag ab b0 einer Regel Fensterinhalt (Tupel der Zeichen, ältestes zuerst) -> Aktion. start: „eigen“ (kurze Inhalte sind
    eigene Lagen), „null“ (mit Zeichen 0 aufgefüllt) oder „frei“ (bestes volles Startfenster)."""
    b = G.basis(P, inhalt)
    if start == "frei":
        return max(_wert_ab(P, regel, k, inhalt, w) for w in itertools.product(range(b), repeat=k))
    return _wert_ab(P, regel, k, inhalt, () if start == "eigen" else (0,) * k)


def _wert_ab(P, regel, k, inhalt, anfang):
    index = {}
    knoten = []

    def nr(s, w):
        if (s, w) not in index:
            index[(s, w)] = len(knoten)
            knoten.append((s, w))
        return index[(s, w)]

    starts = [(nr(s, anfang), P.b0[s]) for s in range(P.S) if P.b0[s] > 0]
    zeilen = []
    i = 0
    while i < len(knoten):
        s, w = knoten[i]
        a = regel(w)
        uebergaenge = []
        for s2 in range(P.S):
            for o in range(P.O):
                p = P.T[a, s, s2] * P.Z[a, s2, o]
                if p > 0:
                    z = o if inhalt == "O" else a * P.O + o
                    w2 = (w + (z,))[-k:] if k else ()
                    uebergaenge.append((nr(s2, w2), p))
        zeilen.append((float(P.R[s, a]), uebergaenge))
        i += 1
    n = len(knoten)
    A = np.eye(n)
    r = np.zeros(n)
    for i, (belohnung, uebergaenge) in enumerate(zeilen):
        r[i] = belohnung
        for j, p in uebergaenge:
            A[i, j] -= GAMMA * p
    v = np.linalg.solve(A, r)
    return float(sum(p * v[j] for j, p in starts))


def regel_aus_tabelle(P, k, inhalt, voll, praefix):
    b = G.basis(P, inhalt)

    def regel(w):
        if len(w) == k:
            return voll[nummer(w, b)]
        return praefix[len(w)][nummer(w, b)]
    return regel


@pytest.mark.parametrize("name", list(TAB["faelle"]))
def test_gespeicherte_belegungen_haben_den_gespeicherten_wert(name):
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    for inhalt in ("O", "AO"):
        for k, e in f[inhalt].items():
            regel = regel_aus_tabelle(P, int(k), inhalt, e["voll"], e["praefix"])
            assert wert_eigen(P, regel, int(k), inhalt) == pytest.approx(e["wert"], abs=1e-6), (inhalt, k)


@pytest.mark.parametrize("start", ["null", "frei"])
def test_startfenster_null_und_frei(start):
    for name, f in TAB["faelle"].items():
        P = G.baue(f["aufgabe"], f["q"])
        for inhalt, k in (("O", "2"), ("AO", "1")):
            e = f["startfenster"][start][inhalt][k]
            b = G.basis(P, inhalt)
            regel = lambda w, voll=e["voll"], b=b: voll[nummer(w, b)]
            assert wert_eigen(P, regel, int(k), inhalt, start) == pytest.approx(e["wert"], abs=1e-6), (name, inhalt, k)


def alle_regeln(P, k, inhalt):
    """Alle deterministischen Fensterregeln mit eigenem Anfang: jede Lage (kurz oder voll) bekommt eine eigene Aktion."""
    b = G.basis(P, inhalt)
    lagen = [w for t in range(k + 1) for w in itertools.product(range(b), repeat=t)]
    for wahl in itertools.product(range(P.A), repeat=len(lagen)):
        tabelle = dict(zip(lagen, wahl))
        yield tabelle.__getitem__


def bestes_durch_aufzaehlen(P, k, inhalt):
    return max(wert_eigen(P, regel, k, inhalt) for regel in alle_regeln(P, k, inhalt))


@pytest.mark.parametrize("name", list(TAB["faelle"]))
def test_reaktiv_exakt_durch_eigenes_aufzaehlen(name):
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    assert f["O"]["1"]["art"] == "e"
    assert bestes_durch_aufzaehlen(P, 1, "O") == pytest.approx(f["O"]["1"]["wert"], abs=1e-6)


@pytest.mark.parametrize("name", ["tiger_0.85", "tiger_0.95", "gang_0.9"])
def test_zwei_meldungen_und_ein_paar_exakt_durch_eigenes_aufzaehlen(name):
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    assert f["O"]["2"]["art"] == "e" and f["AO"]["1"]["art"] == "e"
    assert bestes_durch_aufzaehlen(P, 2, "O") == pytest.approx(f["O"]["2"]["wert"], abs=1e-6)
    assert bestes_durch_aufzaehlen(P, 1, "AO") == pytest.approx(f["AO"]["1"]["wert"], abs=1e-6)


# ---------------------------------------------------------------------------------------------- Optimum auf zweitem Weg

def tiger_optimum(q, n=80, runden=900):
    """V*(b0) des Tigers über den Zählerstand d = Hört-rechts minus Hört-links seit dem letzten Öffnen; Belief P(rechts) = q^d / (q^d + (1-q)^d)."""
    d = np.arange(-n, n + 1)
    lq = d * np.log(q / (1 - q))
    b = 1 / (1 + np.exp(-lq))
    p_rechts = b * q + (1 - b) * (1 - q)                          # Wahrscheinlichkeit, „rechts“ zu hören
    hoch = np.minimum(np.arange(2 * n + 1) + 1, 2 * n)
    runter = np.maximum(np.arange(2 * n + 1) - 1, 0)
    r_links = b * 10 + (1 - b) * (-100)                           # links öffnen: gut, wenn der Tiger rechts ist
    r_rechts = b * (-100) + (1 - b) * 10
    V = np.zeros(2 * n + 1)
    for _ in range(runden):
        hoeren = -1 + GAMMA * (p_rechts * V[hoch] + (1 - p_rechts) * V[runter])
        oeffnen = np.maximum(r_links, r_rechts) + GAMMA * V[n]
        V = np.maximum(hoeren, oeffnen)
    return float(V[n])


@pytest.mark.parametrize("q", C.Q_STUFEN["tiger"])
def test_tiger_optimum_auf_zweitem_weg(q):
    assert tiger_optimum(q) == pytest.approx(E.fall(TAB, "tiger", q)["v"], abs=2e-4)


def schicht_rekursion(P, b, rest):
    if rest == 0:
        return 0.0
    werte = []
    for a in range(P.A):
        w = float(b @ P.R[:, a])
        for o in range(P.O):
            u = b @ P.M[a, o]
            po = u.sum()
            if po > 1e-15:
                w += po * schicht_rekursion(P, u / po, rest - 1)
        werte.append(w)
    return max(werte)


@pytest.mark.parametrize("q", C.Q_STUFEN["gang"])
def test_gang_optimum_in_kurzer_schicht_durch_belief_baum(q):
    P = M.gang(q=q)
    assert M.loese(P, h=5).wert() == pytest.approx(schicht_rekursion(P, P.b0, 5), abs=1e-9)


# ---------------------------------------------------------------------------------------------- Fensterbelief

def fensterbelief_eigen(P, L, k):
    """Regel „aus den letzten k Paaren den Belief ab b0 filtern, dessen optimale Aktion spielen“, hier mit eigener Belief-Rechnung.
    Bei Gleichstand würde die Demo mischen; die Fälle hier haben eindeutige Aktionen."""
    memo = {}

    def regel(w):
        if w not in memo:
            b = P.b0
            for z in w:
                a, o = divmod(z, P.O)
                u = (b @ P.T[a]) * P.Z[a][:, o]
                b = u / u.sum()
            aktionen = np.flatnonzero(L.politik(b)[0] > 0)
            assert len(aktionen) == 1
            memo[w] = int(aktionen[0])
        return memo[w]
    return regel


@pytest.mark.parametrize("name,k", [("tiger_0.85", 2), ("tiger_0.85", 3), ("tiger_0.85", 5), ("tiger_0.95", 4), ("gang_0.9", 3)])
def test_fensterbelief_auf_zweitem_weg(name, k):
    f = TAB["faelle"][name]
    P = G.baue(f["aufgabe"], f["q"])
    L = M.loese(P)
    erwartet = f["fb_AO"][str(k)]["wert"]
    assert wert_eigen(P, fensterbelief_eigen(P, L, k), k, "AO") == pytest.approx(erwartet, abs=2e-4)
    assert F.wert_fensterbelief(P, L, k, "AO")[0] == pytest.approx(erwartet, abs=2e-4)


def test_anfang_allein_auf_zweitem_weg():
    for name, f in TAB["faelle"].items():
        P = G.baue(f["aufgabe"], f["q"])
        for k in (1, 2):
            erwartet = f["anfang"][str(k)]["wert"]
            werte = []
            for fest in range(P.A):
                lagen = [w for t in range(k) for w in itertools.product(range(P.O), repeat=t)]
                for wahl in itertools.product(range(P.A), repeat=len(lagen)):
                    tabelle = dict(zip(lagen, wahl))
                    werte.append(wert_eigen(P, lambda w, t=tabelle, a=fest: t.get(w, a), k, "O"))
            assert max(werte) == pytest.approx(erwartet, abs=1e-6), (name, k)
