"""Vorgerechnete Tabelle lesen, die Kurven des Hauptbilds bilden, Zahlen formatieren und die Verdikte (reine Funktionen)."""

import json
import math
from pathlib import Path

import gdf_constants as C
import gdf_modell as G

TABELLE = Path(__file__).resolve().parent / "gdf_tabellen.json"


def lade_tabelle(pfad=TABELLE):
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def fall(tab, aufgabe, q):
    return tab["faelle"][G.schluessel(aufgabe, q)]


def zahl(x, n=2):
    """Deutsches Dezimalkomma; ohne negative Null; None als „–“."""
    if x is None:
        return "–"
    s = f"{x:.{n}f}"
    if s.startswith("-") and float(s) == 0:
        s = s[1:]
    return s.replace(".", ",").replace("-", "−")


def schranke(x, n=3):
    """Eine obere Schranke („≤“) wird aufgerundet, damit die Aussage auch gerundet stimmt; negative Rundungsreste werden zu null."""
    return zahl(max(0.0, math.ceil(x * 10 ** n - 1e-6) / 10 ** n), n)


def g_zelle(eintrag):
    """Tabellenzelle „g Art“: exakte Werte gerundet („e“), gefundene aufgerundet („u“)."""
    g, art = eintrag["g"], eintrag["art"]
    return f"{zahl(g, 3) if art == 'e' or g is None else schranke(g)} {art}"


def kurven_texte(kurve):
    """Die Zahlen einer Zeile [(k, g, Art)] als Text mit drei Stellen. Exakte Werte („e“) werden gerundet, obere Schranken („u“ gefunden, „s“
    mindestens so gut) aufgerundet. Ist ein Wert gleich dem links daneben, steht derselbe Text da: sonst sähe das längere Fenster nur durch
    das Aufrunden schlechter aus."""
    texte = []
    for i, (_, g, art) in enumerate(kurve):
        if i and abs(g - kurve[i - 1][1]) < 1e-9:
            texte.append(texte[-1])
        else:
            texte.append(zahl(g, 3) if art == "e" else schranke(g))
    return texte


def prozent(x, n=0):
    return zahl(100 * x, n) + " %"


def q_text(q):
    return f"{q:g}".replace(".", ",")


# ---------------------------------------------------------------------------------------------- Kurven des Hauptbilds

def kurve_o(f):
    """[(k, g, Art)] für nur Meldungen, k = 0 ... K_MAX; Art „e“ (exakt) oder „u“ (gefundener Wert, g höchstens)."""
    out = [(0, f["k0"]["g"], "e")]
    out += [(k, f["O"][str(k)]["g"], f["O"][str(k)]["art"]) for k in range(1, C.K_MAX + 1)]
    return out


def schranke_ao(f, k):
    """„Mindestens so gut“: kleinstes g aus dem besten gefundenen AO-Fenster der Länge 2 und den Fensterbelief-Politiken der Länge 0 ... k.
    Gültig, weil sich eine Fensterbelief-Politik der Länge j in jedem Fenster der Länge k >= j ausführen lässt (ältere Einträge ignorieren)."""
    werte = [f["AO"][str(C.K_AO_GESUCHT)]["g"]]
    werte += [f["fb_AO"][str(j)]["g"] for j in range(0, k + 1) if str(j) in f["fb_AO"]]
    return min(werte)


def kurve_ao(f):
    """[(k, g, Art)] für Meldungen und eigene Züge; k = 0 bis 2 gesucht, darüber Art „s“ („mindestens so gut“, g höchstens)."""
    out = [(0, f["k0"]["g"], "e")]
    out += [(k, f["AO"][str(k)]["g"], f["AO"][str(k)]["art"]) for k in range(1, C.K_AO_GESUCHT + 1)]
    out += [(k, schranke_ao(f, k), "s") for k in range(C.K_AO_GESUCHT + 1, C.K_MAX + 1)]
    return out


def kurve_anfang(f):
    return [(0, f["k0"]["g"])] + [(k, f["anfang"][str(k)]["g"]) for k in range(1, C.K_MAX + 1)]


def gezeigte_regel(f):
    """(Länge, Eintrag) der Regel, die unter dem Bild in Worten beschrieben wird: das kürzeste gesuchte AO-Fenster mit g höchstens 0,01,
    sonst das der Länge 2."""
    for k in range(1, C.K_AO_GESUCHT + 1):
        if f["AO"][str(k)]["g"] <= C.RASTER_GUT:
            return k, f["AO"][str(k)]
    return C.K_AO_GESUCHT, f["AO"][str(C.K_AO_GESUCHT)]


# ---------------------------------------------------------------------------------------------- Verdikte

def _schritte(k):
    return "einem Schritt" if k == 1 else f"{k} Schritten"


def _g_wort(g):
    return f"g = {zahl(g)}"


def verdict_vergleich(f):
    """(Art, Text) zum Vergleich beider Inhalte bei zwei Schritten."""
    o, ao = f["O"]["2"]["g"], f["AO"]["2"]["g"]
    art_ao = f["AO"]["2"]["art"]
    kennz = "" if art_ao == "e" else ", gefundener Wert"
    if ao <= C.RASTER_GUT:
        return ("success", f"Bei zwei Schritten reicht es mit den eigenen Zügen: {_g_wort(ao)}{kennz}. Nur mit Meldungen sind es bei gleicher Länge "
                           f"{_g_wort(o)}.")
    if ao < o - 0.005:
        if ao > 1.001:
            schlechter = " Beide Werte liegen über 1: Auch mit den eigenen Zügen ist die Regel schlechter, als gäbe es den Sensor nicht."
        elif o > 1.001:
            schlechter = " Nur mit Meldungen liegt der Wert über 1: schlechter, als gäbe es den Sensor nicht."
        else:
            schlechter = ""
        return ("info", f"Bei zwei Schritten hilft es, sich die eigenen Züge zu merken: {_g_wort(ao)}{kennz}, nur mit Meldungen {_g_wort(o)}."
                        f"{schlechter}")
    anfang = ("Bei zwei Schritten ändern die eigenen Züge hier nichts" if art_ao == "e"
              else "Bei zwei Schritten findet die Suche mit den eigenen Zügen nichts Besseres")
    return ("warning", f"{anfang}: {_g_wort(ao)} mit Zügen{kennz}, {_g_wort(o)} nur mit Meldungen.")


def anfang_anteil(f):
    """(k, Anteil) für das kürzeste Fenster „nur Meldungen“, das besser ist als blind (g < 1): welchen Teil dessen, was die beste gefundene
    Regel über blind hinaus holt, holt schon der gesetzte Anfang allein? Anteil None, wenn der Anfang unter blind liegt; (None, None), wenn
    kein Fenster bis K_MAX besser als blind ist."""
    for k in range(1, C.K_MAX + 1):
        e = f["O"][str(k)]
        if e["g"] < 1.0 - 1e-6:
            a = f["anfang"][str(k)]["wert"]
            anteil = (a - f["vb"]) / (e["wert"] - f["vb"])
            return k, (None if anteil < -1e-9 else max(0.0, anteil))
    return None, None


def verdict_anfang(f):
    """(Art, Text): wie viel der Kurve „nur Meldungen“ kommt vom mit Modellwissen gesetzten Anfang?"""
    k, anteil = anfang_anteil(f)
    if k is None:
        return ("info", f"Nur mit Meldungen ist auch bei {C.K_MAX} Schritten kein gefundenes Fenster besser, als gäbe es den Sensor nicht.")
    wort = _schritte(k)
    if anteil is None:
        return ("info", f"Der gesetzte Anfang allein liegt bei {wort} unter „blind“: Ohne die Regel für die vollen Fenster bringen die Meldungen "
                        "hier nichts.")
    if anteil >= 0.995:
        nichts = ("Die vollen Fenster tragen dort nichts bei." if f["O"][str(k)]["art"] == "e"
                  else "In der gefundenen Regel tragen die vollen Fenster nichts bei.")
        return ("warning", f"Vorsicht beim Lesen der Kurve „nur Meldungen“: Bei {wort} holt der gesetzte Anfang allein alles, was die beste gefundene "
                           f"Regel über „blind“ hinaus holt. {nichts}")
    if anteil >= 0.5:
        return ("warning", f"Vorsicht beim Lesen der Kurve „nur Meldungen“: Bei {wort} holt der gesetzte Anfang allein {prozent(anteil)} dessen, "
                           "was die beste gefundene Regel über „blind“ hinaus holt.")
    return ("info", f"Bei {wort} holt der gesetzte Anfang allein {prozent(anteil)} dessen, was die beste gefundene Regel nur mit Meldungen über "
                    "„blind“ hinaus holt.")


def verdict_vergessen(f, k=2):
    """(Art, Text) zur Filterstabilität bei k gemerkten Paaren."""
    tv = f["filter"]["optimal"]["tv"][k]
    anteil = f["filter"]["falsch"][k]
    text = (f"Mit den letzten {k} Paaren weicht die Einschätzung im Mittel um {zahl(tv, 3)} (Gesamtvariation) von der aus allen Schritten ab; "
            f"in {prozent(anteil, 1)} der Schritte wäre die Aktion aus diesen {k} Paaren beim vollen Wissen nicht optimal (Simulation).")
    if anteil < 0.01:
        return "success", text
    if anteil < 0.1:
        return "info", text
    return "warning", text
