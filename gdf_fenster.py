"""Fenster-Politiken: Suche nach der besten Belegung, „Fensterbelief“, „nur der gesetzte Anfang“ und die erreichbaren Regeln.

Bewertet wird immer exakt (lineares System über Zustand und Fensterknoten, Kern-Funktionen), nie durch Stichproben."""

import numpy as np

import rw_pomdp as M

import gdf_modell as G


# ---------------------------------------------------------------------------------------------- Suche

def suche_reihe(P, L, k_max: int, inhalt: str, start: str = "eigen"):
    """Beste Fensterpolitik je Länge k = 1 ... k_max. Die Suche bei k startet auch bei der erweiterten besten Politik der Länge k - 1
    und beim Vorschlag aus der Belief-Politik, damit die Kurve nie unter die kürzere Länge fällt. Ergebnisse sind „e“ (alle Belegungen
    geprüft) oder „u“ (lokale Suche: Ertrag ist eine untere Schranke)."""
    reihe, alt = {}, []
    for k in range(1, k_max + 1):
        vor = alt + [M.fenster_vorschlag(P, k, L.politik, inhalt)]
        erg = M.beste_fenster(P, k, inhalt=inhalt, start=start, vorschlaege=vor, neustarts=2, paare_bis=40)
        reihe[k] = erg
        alt = [M.fenster_erweitern(P, erg, inhalt)]
    return reihe


def feste_aktion(P, start: str = "eigen"):
    """k = 0: nichts gemerkt, also dieselbe feste Aktion in jedem Schritt (exakt)."""
    return M.beste_fenster(P, 0, start=start)


def regler(P, k: int, voll, inhalt: str, praefix=None, start: str = "eigen"):
    """Regler einer gespeicherten Belegung (volle Fenster; bei Start „eigen“ zusätzlich die Aktionen der kurzen Vorgeschichten)."""
    return M.fenster_regler(P, k, np.asarray(voll, int), inhalt, start, None if praefix is None else [np.asarray(p, int) for p in praefix])


def wert_belegung(P, k: int, voll, inhalt: str, praefix=None, start: str = "eigen") -> float:
    return M.wert_regler(P, regler(P, k, voll, inhalt, praefix, start))


def anfang_allein(P, k: int, inhalt: str = "O"):
    """„Nur der gesetzte Anfang“: die kurzen Vorgeschichten (Fenster noch nicht voll) optimal, in allen vollen Fenstern dieselbe feste
    Aktion (die beste der festen Aktionen). Gibt (Ertrag, Aktion). Exakt."""
    W = G.basis(P, inhalt) ** k
    tabellen = np.repeat(np.arange(P.A)[:, None], W, axis=1)
    werte = M._fenster_werte(P, k, inhalt, "eigen", tabellen, None, M.GAMMA_DAUER)[0]
    a = int(np.argmax(werte))
    return float(werte[a]), a


# ---------------------------------------------------------------------------------------------- Fensterbelief

def fensterbelief_regler(P, L, k: int, inhalt: str = "AO", max_knoten: int = 150_000):
    """Regler der Politik „Fensterbelief“: aus den letzten k Zeichen wird ab dem Start-Belief ein Belief gefiltert, dessen optimale Aktion
    gespielt wird (Gleichstand: gleiche Anteile). Kürzere Vorgeschichten sind eigene Knoten. Bei „O“ werden die fehlenden eigenen Aktionen
    im Fenster durch die Belief-Politik nachgebildet (erste beste Aktion)."""
    memo_b, memo_a = {(): P.b0}, {}

    def aktionen(ws):
        neu = [w for w in ws if w not in memo_a]
        if neu:
            for w, p in zip(neu, L.politik(np.array([belief(w) for w in neu]))):
                memo_a[w] = p
        return [memo_a[w] for w in ws]

    def belief(w):
        b = memo_b.get(w)
        if b is None:
            vor = belief(w[:-1])
            if inhalt == "AO":
                a, o = divmod(w[-1], P.O)
            else:
                a, o = int(np.argmax(aktionen([w[:-1]])[0])), w[-1]
            neu, _ = M.belief_schritt(P, vor, a, o)
            b = vor if neu is None else neu
            memo_b[w] = b
        return b

    moeglich = P.M.sum(axis=(2, 3)) > 0                              # (A, O): Beobachtung o nach a überhaupt möglich
    nummer, knoten = {(): 0}, [()]
    pis, weiter = [], []
    i = 0
    while i < len(knoten):
        stufe = knoten[i:len(knoten)]
        for w, pr in zip(stufe, aktionen(stufe)):
            z = np.zeros((P.A, P.O), int)
            for a in range(P.A):
                if pr[a] <= 0:
                    continue
                po = (belief(w) @ P.M[a]).sum(axis=-1) if inhalt == "AO" else None
                for o in range(P.O):
                    if (inhalt == "AO" and po[o] <= 1e-15) or (inhalt == "O" and not moeglich[a, o]):
                        continue
                    sym = a * P.O + o if inhalt == "AO" else o
                    w2 = (w + (sym,))[-k:] if k else ()
                    nr = nummer.get(w2)
                    if nr is None:
                        nr = nummer[w2] = len(knoten)
                        knoten.append(w2)
                    z[a, o] = nr
            pis.append(pr)
            weiter.append(z)
        i += len(stufe)
        if len(knoten) > max_knoten:
            raise M.Grenze(f"mehr als {max_knoten} Fenster bei k = {k}")
    return M.Regler(np.array(pis), np.array(weiter), 0)


def wert_fensterbelief(P, L, k: int, inhalt: str = "AO", max_knoten: int = 150_000):
    """(Ertrag, Zahl der Fensterknoten) der Fensterbelief-Politik."""
    r = fensterbelief_regler(P, L, k, inhalt, max_knoten)
    return M.wert_regler(P, r), r.n


# ---------------------------------------------------------------------------------------------- Erreichbare Regeln

def knoten_fenster(P, k: int, inhalt: str, knoten: int) -> tuple[int, ...]:
    """Fensterinhalt (Zeichen, ältestes zuerst) eines Knotens im Regler mit Start „eigen“: erst die kurzen Vorgeschichten, dann die vollen."""
    b = G.basis(P, inhalt)
    ab = 0
    for t in range(k):
        if knoten < ab + b ** t:
            return tuple(G.fenster_zeichen(knoten - ab, t, b))
        ab += b ** t
    return tuple(G.fenster_zeichen(knoten - ab, k, b))


def erreichbare_regeln(P, r, k: int, inhalt: str):
    """Fensterinhalte, die unter der Politik des Reglers vorkommen können (ab Start), mit der dort gespielten Aktion.
    Reihenfolge: kurze Inhalte zuerst, gleiche Länge in Fensternummer-Reihenfolge."""
    moeglich = (P.M.sum(axis=3) > 0)                                  # (A, O, s): Beobachtung o aus Zustand s möglich
    seen = {(r.start, s) for s in range(P.S) if P.b0[s] > 0}
    stapel = list(seen)
    while stapel:
        m, s = stapel.pop()
        a = int(np.argmax(r.pi[m]))
        for o in range(P.O):
            if not moeglich[a, o, s]:
                continue
            m2 = int(r.weiter[m, a, o])
            for s2 in np.flatnonzero(P.M[a, o][s] > 0):
                if (m2, int(s2)) not in seen:
                    seen.add((m2, int(s2)))
                    stapel.append((m2, int(s2)))
    regeln = {}
    for m, _ in seen:
        regeln[knoten_fenster(P, k, inhalt, m)] = int(np.argmax(r.pi[m]))
    b = G.basis(P, inhalt)
    return sorted(regeln.items(), key=lambda kv: (len(kv[0]), G.fenster_nummer(kv[0], b)))
