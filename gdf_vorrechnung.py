"""Vorrechnen aller Zahlen der Demo; schreibt gdf_tabellen.json.

Aufruf: python gdf_vorrechnung.py [Teil ...]     (ohne Angabe: alle Teile, dann zusammenführen)
Teile: fall:<aufgabe>_<q>, filter:<aufgabe>_<q>, zusatz, raster_tiger, raster_gang, raster_zufall, zusammen.
Jeder Teil schreibt eine eigene Datei nach gdf_teile/ (nicht im Repo), „zusammen“ baut daraus gdf_tabellen.json. Die Laufzeit (mehrere
Teile je einige Minuten) und die Zahlen der lokalen Suche („u“) hängen am Rechner; die gespeicherten Belegungen werden in den Tests neu
bewertet, die Suche selbst wird dort nicht wiederholt."""

import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

import rw_pomdp as M  # noqa: E402
import rw_rng as rng  # noqa: E402

import gdf_constants as C  # noqa: E402
import gdf_fenster as F  # noqa: E402
import gdf_filter as Fi  # noqa: E402
import gdf_modell as G  # noqa: E402

HIER = Path(__file__).resolve().parent
TEILE = HIER / "gdf_teile"
ZIEL = HIER / "gdf_tabellen.json"


def g(x, v, vb, mindest=1.0):
    r = M.anteil_verfehlt(x, v, vb, mindest)
    return None if r != r else r


def eintrag(erg, v, vb):
    return {"wert": erg.wert, "g": g(erg.wert, v, vb), "art": "e" if erg.exakt else "u", "voll": [int(a) for a in erg.voll],
            "praefix": None if erg.praefix is None else [[int(a) for a in p] for p in erg.praefix]}


def fall(aufgabe, q):
    P = G.baue(aufgabe, q)
    L = M.loese(P)
    assert L.ok
    v, vb = L.wert(), M.wert_blind(P)
    out = {"aufgabe": aufgabe, "q": q, "v": v, "vb": vb, "D": v - vb, "schranke": L.schranke, "v_mdp": M.wert_mdp(P)}
    k0 = F.feste_aktion(P)
    out["k0"] = {"wert": k0.wert, "g": g(k0.wert, v, vb), "art": "e", "aktion": int(k0.voll[0])}
    out["O"] = {str(k): eintrag(e, v, vb) for k, e in F.suche_reihe(P, L, C.K_MAX, "O").items()}
    out["AO"] = {str(k): eintrag(e, v, vb) for k, e in F.suche_reihe(P, L, C.K_AO_GESUCHT, "AO").items()}
    out["anfang"] = {}
    for k in range(1, C.K_MAX + 1):
        w, a = F.anfang_allein(P, k, "O")
        out["anfang"][str(k)] = {"wert": w, "g": g(w, v, vb), "aktion": a}
    for inhalt in ("AO", "O"):
        werte = {}
        for k in range(0, C.K_FENSTERBELIEF + 1):
            try:
                w, n = F.wert_fensterbelief(P, L, k, inhalt, C.MAX_KNOTEN)
            except M.Grenze:
                break
            werte[str(k)] = {"wert": w, "g": g(w, v, vb), "knoten": n}
        out["fb_" + inhalt] = werte
    out["startfenster"] = {}
    for start in ("null", "frei"):
        out["startfenster"][start] = {
            "O": {str(k): eintrag(e, v, vb) for k, e in F.suche_reihe(P, L, 3, "O", start).items()},
            "AO": {str(k): eintrag(e, v, vb) for k, e in F.suche_reihe(P, L, 2, "AO", start).items()},
        }
    h = C.SCHICHT_H[aufgabe]
    Ls = M.loese(P, h=h)
    vs, vbs = Ls.wert(), M.wert_blind(P, h)
    s = {"h": h, "v": vs, "vb": vbs, "D": vs - vbs, "O": {}, "AO": {}}
    for inhalt, kmax in (("O", 4), ("AO", 2)):
        alt = []
        for k in range(1, kmax + 1):
            e = M.beste_fenster(P, k, h=h, inhalt=inhalt, vorschlaege=alt, neustarts=2, paare_bis=40)
            alt = [M.fenster_erweitern(P, e, inhalt)]
            s[inhalt][str(k)] = {"wert": e.wert, "g": g(e.wert, vs, vbs), "art": "e" if e.exakt else "u"}
    out["schicht"] = s
    return out


def filterfall(aufgabe, q):
    P = G.baue(aufgabe, q)
    L = M.loese(P)
    return Fi.messe(P, L)


def gang_mit_marke(q, marke):
    """Gang mit zusätzlicher Beobachtung: nach bestimmten Aktionen meldet der Sensor statt der Wandmeldung ein eigenes Zeichen
    (eine geänderte Aufgabe, nur für die Frage, was die eigene Aktion verrät)."""
    B = M.gang(q=q)
    Z = np.concatenate([B.Z, np.zeros((B.A, B.S, len(marke)))], axis=2)
    for j, a in enumerate(marke):
        Z[a] = 0.0
        Z[a, :, 2 + j] = 1.0
    return M.POMDP(B.T, Z, B.R, B.b0, name="gang-marke")


def zaehler_regler():
    """Fünf Stände: Unterschied der Hörergebnisse („links“ minus „rechts“) seit dem letzten Öffnen, gekappt bei -2 ... 2."""
    stand = [-2, -1, 0, 1, 2]
    pi = np.zeros((5, 3))
    weiter = np.zeros((5, 3, 2), int)
    for i, d in enumerate(stand):
        pi[i, 2 if d == 2 else 1 if d == -2 else 0] = 1.0          # viel „links“: Tiger links, also rechts öffnen
        for o in range(2):
            weiter[i, 0, o] = stand.index(max(-2, min(2, d + (1 if o == 0 else -1))))
            weiter[i, 1, o] = weiter[i, 2, o] = 2
    return M.Regler(pi, weiter, 2)


def fenster_g(P, L, v, vb, k_max=3, ao=True):
    out = {}
    alt = []
    for k in range(1, k_max + 1):
        e = M.beste_fenster(P, k, vorschlaege=alt, neustarts=2, paare_bis=30)
        alt = [M.fenster_erweitern(P, e)]
        out["O%d" % k] = {"g": g(e.wert, v, vb), "art": "e" if e.exakt else "u"}
    if ao:
        e = M.beste_fenster(P, 1, inhalt="AO")
        out["AO1"] = {"g": g(e.wert, v, vb), "art": "e" if e.exakt else "u"}
    return out


def zusatz():
    out = {"sichtbar": [], "gang_marke": [], "zaehler": {}}
    for q in (0.85, 0.95, 0.99):
        for sichtbar in (False, True):
            P = M.tiger(q, sichtbar=sichtbar)
            L = M.loese(P)
            v, vb = L.wert(), M.wert_blind(P)
            out["sichtbar"].append({"q": q, "sichtbar": sichtbar, "v": v, "vb": vb, **fenster_g(P, L, v, vb, ao=False)})
    for name, marke in (("ohne", ()), ("abliefern", (2,))):
        P = gang_mit_marke(0.9, marke) if marke else M.gang()
        L = M.loese(P, max_sek=120)
        v, vb = L.wert(), M.wert_blind(P)
        out["gang_marke"].append({"name": name, "v": v, "vb": vb, **fenster_g(P, L, v, vb)})
    P = M.tiger()
    L = M.loese(P)
    out["zaehler"] = {"wert": M.wert_regler(P, zaehler_regler()), "v": L.wert()}
    return out


def raster_zeile(P, kopf, ks=(1, 2, 3), max_sek=C.RASTER_MAX_SEK, mindest=C.RASTER_MIN_D):
    """Eine Aufgabe des Rasters: bestes Fenster O k = 1 ... 3 und AO k = 1, alles exakt aufgezählt."""
    L = M.loese(P, max_sek=max_sek)
    if not L.ok:
        return {**kopf, "fertig": False}
    try:
        v, vb = L.wert(), M.wert_blind(P, max_sek=max_sek)
    except M.Grenze:
        return {**kopf, "fertig": False}
    z = {**kopf, "fertig": True, "v": v, "vb": vb, "D": v - vb}
    if v - vb <= mindest:
        return z
    alt = []
    for k in ks:
        if P.A ** (P.O ** k) > C.EXAKT_GRENZE:
            continue
        e = M.beste_fenster(P, k, vorschlaege=alt)
        assert e.exakt
        z["O%d" % k] = g(e.wert, v, vb, mindest)
    ao = M.beste_fenster(P, 1, inhalt="AO")
    assert ao.exakt
    z["AO1"] = g(ao.wert, v, vb, mindest)
    return z


def raster_tiger():
    return [raster_zeile(M.tiger(q, c), {"q": q, "c": c}) for q in C.RASTER_TIGER_Q for c in C.RASTER_TIGER_C]


def raster_gang():
    return [raster_zeile(M.gang(n=n, ziel=n - 1, q=q, p=p), {"n": n, "p": p, "q": q})
            for n in C.RASTER_GANG_N for p in C.RASTER_GANG_P for q in C.RASTER_GANG_Q]


def zufallsaufgabe(inst):
    """Größe der Zufallsaufgabe Nummer inst: S 2 bis 4, A 2 oder 3, O 2 (SplitMix64)."""
    d = rng.ganzzahl(777, 61, inst, 500 + np.arange(3), 6)
    return M.zufalls_pomdp(inst, 2 + int(d[0] % 3), 2 + int(d[1] % 2), 2)


def raster_zufall():
    out = []
    for inst in range(C.RASTER_ZUFALL_ANZAHL):
        P = zufallsaufgabe(inst)
        out.append(raster_zeile(P, {"inst": inst, "S": P.S, "A": P.A}, max_sek=C.RASTER_ZUFALL_MAX_SEK, mindest=C.RASTER_ZUFALL_MIN_D))
    return out


def rechne(teil):
    if teil.startswith("fall:"):
        a, q = teil.split(":")[1].rsplit("_", 1)
        return fall(a, float(q))
    if teil.startswith("filter:"):
        a, q = teil.split(":")[1].rsplit("_", 1)
        return filterfall(a, float(q))
    return {"zusatz": zusatz, "raster_tiger": raster_tiger, "raster_gang": raster_gang, "raster_zufall": raster_zufall}[teil]()


def alle_teile():
    namen = [G.schluessel(a, q) for a, q in G.faelle()]
    return (["fall:" + n for n in namen] + ["filter:" + n for n in namen] + ["zusatz", "raster_tiger", "raster_zufall", "raster_gang"])


def datei(teil):
    return TEILE / (teil.replace(":", "__") + ".json")


def zusammen():
    lies = lambda t: json.loads(datei(t).read_text(encoding="utf-8"))
    namen = [G.schluessel(a, q) for a, q in G.faelle()]
    tab = {
        "faelle": {n: {**lies("fall:" + n), "filter": lies("filter:" + n)} for n in namen},
        "zusatz": lies("zusatz"),
        "raster": {"tiger": lies("raster_tiger"), "gang": lies("raster_gang"), "zufall": lies("raster_zufall")},
    }
    ZIEL.write_text(json.dumps(tab, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8", newline="\n")


def main(teile):
    TEILE.mkdir(exist_ok=True)
    if not teile:
        teile = alle_teile() + ["zusammen"]
    for teil in teile:
        t = time.time()
        if teil == "zusammen":
            zusammen()
        else:
            datei(teil).write_text(json.dumps(rechne(teil), ensure_ascii=False), encoding="utf-8", newline="\n")
        print(f"{teil}: {time.time() - t:.1f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
