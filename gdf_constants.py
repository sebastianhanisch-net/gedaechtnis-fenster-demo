"""Feste Annahmen, Reglerstufen, Presets und Farben der Demo „Wie weit zurück?“."""

AUFGABEN = ("tiger", "gang")
AUFGABE_NAMEN = {"tiger": "Tiger hinter zwei Türen", "gang": "Lagerroboter im Gang"}
# Sensorgüten: genau die Stufen, für die das Hauptbild vollständig vorgerechnet ist
Q_STUFEN = {"tiger": (0.7, 0.85, 0.9, 0.95, 0.99), "gang": (0.7, 0.9, 1.0)}
DEFAULT_AUFGABE = "tiger"
DEFAULT_Q = {"tiger": 0.85, "gang": 0.9}
SCHICHT_H = {"tiger": 12, "gang": 8}

K_MAX = 5                       # x-Achse des Hauptbilds: k = 0 ... 5
K_AO_GESUCHT = 2                # beste AO-Fenster werden bis k = 2 gesucht, darüber nur „mindestens so gut“
K_FENSTERBELIEF = 10            # Fensterbelief wird bis zu dieser Länge gerechnet
MAX_KNOTEN = 120_000            # größer werdende Fensterbelief-Regler werden nicht mehr gerechnet
EXAKT_GRENZE = 20_000           # so viele Belegungen werden höchstens vollständig aufgezählt (Voreinstellung des Kerns)

# Filtersimulation: Läufe, Schritte, verworfener Anlauf, zwei Zufalls-Seeds; eigene Stromnummern (SplitMix64)
FILTER_LAEUFE = 2000
FILTER_SCHRITTE = 300
FILTER_ANLAUF = 100
FILTER_SEEDS = (1, 2)
FILTER_K_MAX = 24
FILTER_KS = (0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24)
STROM_FILTER_START = 81
STROM_FILTER_AKTION = 82
STROM_FILTER_ZUSTAND = 83
STROM_FILTER_BEOBACHTUNG = 84

# Raster der Breitenmessung (alles exakt): Tiger (q, c), Gang (n, p, q), Zufallsaufgaben
RASTER_TIGER_Q = (0.6, 0.7, 0.8, 0.85, 0.9, 0.92, 0.95, 0.97, 0.99)
RASTER_TIGER_C = (0.1, 1.0, 5.0, 20.0)
RASTER_GANG_N = (3, 4, 5)
RASTER_GANG_P = (0.0, 0.1, 0.2)
RASTER_GANG_Q = (0.8, 0.9, 0.95, 1.0)
RASTER_ZUFALL_ANZAHL = 120
RASTER_ZUFALL_MIN_D = 0.1
RASTER_MIN_D = 1.0              # gezählt ab diesem Beobachtungswert (Tiger, Gang)
RASTER_MAX_SEK = 60.0           # Zeitgrenze je Aufgabe (Tiger, Gang); was nicht fertig wird, fehlt
RASTER_ZUFALL_MAX_SEK = 30.0
RASTER_GUT = 0.01               # „g höchstens 0,01“

PRESETS = {
    "Tiger, q = 0,85": {"aufgabe": "tiger", "q": 0.85},
    "Tiger, q = 0,95": {"aufgabe": "tiger", "q": 0.95},
    "Gang, q = 0,9": {"aufgabe": "gang", "q": 0.9},
    "Gang, perfekter Sensor": {"aufgabe": "gang", "q": 1.0},
}
PRESET_HELP = {
    "Tiger, q = 0,85": "Die Voreinstellung: Nur Meldungen merken hilft bei einem oder zwei Schritten gar nicht. Mit den eigenen Zügen hilft es ab zwei.",
    "Tiger, q = 0,95": "Guter Sensor: Schon die letzte Meldung samt eigenem Zug trägt einen großen Teil.",
    "Gang, q = 0,9": "Der Lagerroboter: Wer nur Meldungen merkt, ist mit bis zu zwei davon schlechter als ganz ohne Sensor.",
    "Gang, perfekter Sensor": "Sensor ohne Fehler: Ein Paar aus eigenem Zug und Meldung genügt fast.",
}

# Farben (Kategorienplätze 1 und 2 einer farbsehschwächen-geprüften Palette), Hilfslinien neutral
FARBE_O = "#257de0"
FARBE_AO = "#f47230"
FARBE_HILFE = "#8a8a8a"
INHALT_NAMEN = {"O": "nur Meldungen", "AO": "Meldungen und eigene Züge"}
ANFANG_NAME = "nur der gesetzte Anfang (nur Meldungen)"
