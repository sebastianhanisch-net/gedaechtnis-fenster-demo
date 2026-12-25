"""Filterstabilität: wie weit liegt der Belief aus den letzten k Paaren (eigene Aktion, Beobachtung), ab dem Start-Belief gefiltert, vom
Belief aus der ganzen Geschichte entfernt (Gesamtvariation TV)? Simulation mit SplitMix64; die ersten FILTER_ANLAUF Schritte zählen nicht."""

import numpy as np

import rw_rng as rng

import gdf_constants as C


def aktualisiere(P, B, a, o):
    """B (..., R, S), a und o (R,) -> gefilterte Beliefs (bei unmöglicher Beobachtung eine Nullzeile)."""
    U = np.einsum("...rs,rst->...rt", B, P.M[a, o])
    p = U.sum(-1, keepdims=True)
    return U / np.where(p > 0, p, 1.0)


def simuliere(P, pol, seed: int, laeufe: int = C.FILTER_LAEUFE, schritte: int = C.FILTER_SCHRITTE, anlauf: int = C.FILTER_ANLAUF,
              k_max: int = C.FILTER_K_MAX, optimal=None):
    """Simuliert `laeufe` Läufe unter der Politik pol (Belief aus allem). Gibt (tv, falsch):
    tv[k] = mittlere Gesamtvariation je Lauf, Array (k_max + 1, laeufe);
    falsch[k] = (nur mit `optimal`) Wahrscheinlichkeit, dass die Aktion aus dem Fensterbelief beim vollen Belief nicht optimal ist.
    Gezählt wird in jedem Schritt ein Viertel der Läufe, reihum: „jeder vierte Schritt für alle Läufe“ träfe bei Politiken, die streng
    abwechseln (hören, öffnen), immer dieselbe Phase. `optimal` ist die Belief-optimale Politik (Belief -> Verteilung über die optimalen
    Aktionen)."""
    L_ = np.arange(laeufe)
    s = rng.auswahl(seed, C.STROM_FILTER_START, L_, 0, np.tile(P.b0, (laeufe, 1)))
    b = np.tile(P.b0, (laeufe, 1))
    bk = np.tile(P.b0, (k_max + 1, laeufe, 1))                  # bk[j]: Belief aus den letzten j Paaren
    cT = np.cumsum(P.T, axis=2)
    cT /= cT[..., -1:]
    cZ = np.cumsum(P.Z, axis=2)
    cZ /= cZ[..., -1:]
    tv = np.zeros((k_max + 1, laeufe))
    falsch = np.zeros(k_max + 1)
    n_falsch = 0
    for t in range(schritte):
        pr = pol(b)
        c = np.cumsum(pr, axis=1)
        u = rng.uniform(seed, C.STROM_FILTER_AKTION, L_, t) * c[:, -1]
        a = np.minimum((c <= u[:, None]).sum(1), P.A - 1)
        s = (rng.uniform(seed, C.STROM_FILTER_ZUSTAND, L_, t)[:, None] >= cT[a, s]).sum(1)
        o = (rng.uniform(seed, C.STROM_FILTER_BEOBACHTUNG, L_, t)[:, None] >= cZ[a, s]).sum(1)
        b = aktualisiere(P, b, a, o)
        bk[1:] = aktualisiere(P, bk[:-1], a, o)                 # letzte j Paare = letzte j-1 plus das neue
        if t >= anlauf:
            tv += 0.5 * np.abs(bk - b[None]).sum(-1)
            if optimal is not None:
                wahl = (L_ + t) % 4 == 0
                gut = optimal(b[wahl]) > 0
                for k in range(k_max + 1):
                    falsch[k] += (optimal(bk[k][wahl]) * ~gut).sum()
                n_falsch += int(wahl.sum())
    return tv / (schritte - anlauf), (falsch / n_falsch if n_falsch else None)


def zufaellig(P):
    """Politik: jede Aktion gleich wahrscheinlich."""
    return lambda B: np.full((len(B), P.A), 1.0 / P.A)


def dobrushin(Kern) -> float:
    n = len(Kern)
    return float(min(np.minimum(Kern[i], Kern[j]).sum() for i in range(n) for j in range(n) if i != j))


def alpha(P) -> float:
    """alpha = (1 - delta(T)) (2 - delta(Z)) (McDonald/Yüksel, bei Kara/Yüksel Theorem 5 und Annahme 4: alpha < 1). delta = Dobrushin-Koeffizient.
    Weil der Sensor im Tiger von der Aktion abhängt, wird delta(Z) als Minimum über die Aktionen gebildet (eigene Anpassung)."""
    dT = min(dobrushin(P.T[a]) for a in range(P.A))
    dZ = min(dobrushin(P.Z[a]) for a in range(P.A))
    return float((1 - dT) * (2 - dZ))


def messe(P, L, laeufe: int = C.FILTER_LAEUFE, schritte: int = C.FILTER_SCHRITTE, anlauf: int = C.FILTER_ANLAUF):
    """Alles für einen Fall: E[TV] je k unter der optimalen und unter zufälligen Aktionen (zwei Zufalls-Seeds, Standardfehler aus dem ersten)
    und der Anteil der Schritte mit anderer Aktion (optimale Politik, erster Zufalls-Seed)."""
    out = {"alpha": alpha(P)}
    for name, pol in (("optimal", L.politik), ("zufall", zufaellig(P))):
        tv, falsch = simuliere(P, pol, C.FILTER_SEEDS[0], laeufe, schritte, anlauf, optimal=L.politik if name == "optimal" else None)
        tv2, _ = simuliere(P, pol, C.FILTER_SEEDS[1], laeufe, schritte, anlauf)
        out[name] = {
            "tv": [float(x) for x in tv.mean(1)],
            "se": [float(x) for x in tv.std(1, ddof=1) / np.sqrt(laeufe)],
            "tv_seed2": [float(x) for x in tv2.mean(1)],
        }
        if falsch is not None:
            out["falsch"] = [float(x) for x in falsch]
    return out
