"""Brücke zum gemeinsamen Kern: die beiden Aufgaben, Namen der Zeichen im Fenster und die Darstellung eines Fensters in Worten."""

import rw_pomdp as M

import gdf_constants as C

# Kurze Wörter für die Regel in Worten (je Aufgabe): Aktionen und Beobachtungen
AKTION_WORT = {"tiger": ("hören", "links öffnen", "rechts öffnen"), "gang": ("nach links", "nach rechts", "abliefern")}
BEOB_WORT = {"tiger": ("links gehört", "rechts gehört"), "gang": ("Stirnwand", "Regalgang")}


def baue(aufgabe: str, q: float) -> M.POMDP:
    """Die kanonische Aufgabe aus dem Kern (Tiger mit Hörkosten 1; Gang mit 4 Zellen, Ziel an der Wand)."""
    if aufgabe == "tiger":
        return M.tiger(float(q))
    if aufgabe == "gang":
        return M.gang(q=float(q))
    raise ValueError(aufgabe)


def schluessel(aufgabe: str, q: float) -> str:
    return f"{aufgabe}_{float(q):g}"


def faelle():
    """Alle acht Fälle des Hauptbilds als (Aufgabe, q)."""
    return [(a, q) for a in C.AUFGABEN for q in C.Q_STUFEN[a]]


def basis(P, inhalt: str) -> int:
    """Zahl der verschiedenen Zeichen im Fenster: Beobachtungen oder Paare (Aktion, Beobachtung)."""
    return P.O if inhalt == "O" else P.A * P.O


def zeichen_wort(aufgabe: str, zeichen: int, inhalt: str) -> str:
    """Ein Zeichen des Fensters in Worten; bei „AO“ ist das Zeichen a * O + o."""
    if inhalt == "O":
        return BEOB_WORT[aufgabe][zeichen]
    a, o = divmod(zeichen, len(BEOB_WORT[aufgabe]))
    return f"{AKTION_WORT[aufgabe][a]} → {BEOB_WORT[aufgabe][o]}"


def fenster_zeichen(nummer: int, laenge: int, b: int) -> list[int]:
    """Fensternummer (Basis b, ältestes Zeichen zuerst) als Liste der Zeichen."""
    out = []
    for _ in range(laenge):
        out.append(nummer % b)
        nummer //= b
    return out[::-1]


def fenster_nummer(zeichen, b: int) -> int:
    w = 0
    for z in zeichen:
        w = w * b + int(z)
    return w
