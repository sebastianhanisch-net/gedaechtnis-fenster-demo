"""Alle längeren Texte der App. Zahlen kommen immer aus der vorgerechneten Tabelle (Funktionen mit `tab` bzw. `f`)."""

import gdf_constants as C
import gdf_evaluation as E
import gdf_fenster as F
import gdf_modell as G

TITEL = "🧠 Wie weit zurück? Merken, was man selbst getan hat"

# Prüfsummen (SHA-256, Zeilenenden auf LF) des unverändert mitgelieferten Rechenkerns
KERN_PRUEFSUMMEN = {
    "rw_pomdp.py": "bdd1473d51c15749f284d1149ed7736d1fb8a92dfae4839bfb84b3eeeea3239e",
    "rw_rng.py": "76eb2bca74ed0acf557f780937f4f2bf8b07178ec9a36f6b27da0f28e8cdd186",
}

INTRO = (
    "Wer den Zustand der Welt nicht sieht, kann nur auf das reagieren, was ihm gemeldet wurde und was er selbst getan hat. Alles aufzuheben "
    "ist unhandlich. **Wie viele der letzten Schritte muss man sich merken, und reicht es, nur die Meldungen aufzuheben?** Hier entscheidet "
    "eine Regel allein nach einem Fenster: den letzten k Schritten."
)

REIHE = (
    "Teil der Reihe „Teilbeobachtbare Entscheidungen“: "
    "[Reicht die letzte Meldung?](https://github.com/sebastianhanisch-net/verdeckter-zustand-demo), "
    "[Wie sicher muss man sein?](https://github.com/sebastianhanisch-net/belief-demo), "
    "[Was ist ein Belief wert?](https://github.com/sebastianhanisch-net/belief-wertfunktion-demo), "
    "[Abkürzungen beim Entscheiden unter Unsicherheit](https://github.com/sebastianhanisch-net/punktbasiert-demo), "
    "[Lernen, ohne alles zu sehen](https://github.com/sebastianhanisch-net/pomdp-lernen-demo) und "
    "[Welches Verfahren wann?](https://github.com/sebastianhanisch-net/pomdp-verfahrenswahl-demo)."
)

SO_FUNKTIONIERT = """
**Zwei kleine Welten.**

* **Tiger hinter zwei Türen:** Hinter einer Tür sitzt ein Tiger. Hören kostet 1 und meldet „links gehört“ oder „rechts gehört“, richtig mit der
  Wahrscheinlichkeit q (Sensorgüte). Eine Tür öffnen bringt +10, hinter der Tiger-Tür −100; danach wird der Tiger neu gelegt und die Meldung sagt
  nichts.
* **Lagerroboter im Gang:** vier Zellen, das Ziel liegt am rechten Ende. Fahren kostet 1 und misslingt mit Wahrscheinlichkeit 0,1; abliefern bringt
  am Ziel +10 (danach neuer Auftrag in einer zufälligen Zelle), sonst −30. Der Sensor meldet nur „Stirnwand“ (an den Enden) oder „Regalgang“,
  richtig mit der Wahrscheinlichkeit q.

**Die Regel.** Sie sieht nur das Fenster: die letzten k Meldungen, oder die letzten k Paare aus eigener Aktion und Meldung. Für jeden möglichen
Inhalt legt sie eine Aktion fest. Solange noch keine k Schritte vergangen sind, ist auch dafür je Inhalt eine eigene Aktion festgelegt.

**Die Messzahl g** ist der verfehlte Anteil des Beobachtungswerts: g = (V\\* − Ertrag der Regel) / (V\\* − Ertrag ohne Sensor). V\\* ist der beste
Ertrag, wenn man sich alles merkt. g = 0: nichts verloren; g = 1: so gut wie ganz ohne Sensor; g > 1: schlechter. Ertrag im Dauerbetrieb, Zukunft
mit 0,95 je Schritt abgezinst, ab dem Start.
"""

ZEICHEN_ERKLAERUNG = (
    "Gefüllter Punkt: alle Regeln geprüft (exakt). Hohler Punkt: beste gefundene Regel, die wahre liegt bei diesem g oder darunter. Hohles "
    "Dreieck nach unten: „mindestens so gut“, aus einer Regel, die sich im Fenster dieser Länge ausführen lässt (g höchstens so groß). Pfeil am "
    "oberen Rand (gefüllt exakt, hohl gefunden) mit Zahl: g über 1, schlechter als ohne Sensor."
)


def regel_in_worten(aufgabe: str, q: float, f, P=None):
    """(Satz, Tabelle als Markdown, k, g) der unter dem Bild gezeigten Regel. Die erreichbaren Fensterinhalte werden live aus der gespeicherten
    Belegung bestimmt."""
    P = P or G.baue(aufgabe, q)
    k, e = E.gezeigte_regel(f)
    r = F.regler(P, k, e["voll"], "AO", e["praefix"])
    regeln = F.erreichbare_regeln(P, r, k, "AO")

    def inhalt(w):
        return " · ".join(G.zeichen_wort(aufgabe, z, "AO") for z in w) if w else "noch nichts gemerkt"

    voll = [(w, a) for w, a in regeln if len(w) == k]
    haeufig = max(range(P.A), key=lambda a: sum(1 for _, x in voll if x == a))
    teile = []
    for a in range(P.A):
        liste = [w for w, x in voll if x == a]
        if a != haeufig and liste:
            teile.append(f"**{G.AKTION_WORT[aufgabe][a]}** bei " + " oder ".join(f"„{inhalt(w)}“" for w in liste))
    kurz = "das letzte Paar (eigene Aktion → Meldung)" if k == 1 else f"die letzten {k} Paare (eigene Aktion → Meldung, das ältere zuerst)"
    if teile:
        regel = "; ".join(teile) + f"; sonst **{G.AKTION_WORT[aufgabe][haeufig]}**."
    else:
        regel = f"immer **{G.AKTION_WORT[aufgabe][haeufig]}**."
    satz = f"Die gezeigte Regel merkt sich {kurz}. Ist das Fenster voll, heißt sie: " + regel
    zeilen = ["| gemerkt | dann |", "|---|---|"]
    zeilen += [f"| {inhalt(w)} | {G.AKTION_WORT[aufgabe][a]} |" for w, a in regeln]
    return satz, "\n".join(zeilen), k, e["g"]


# ---------------------------------------------------------------------------------------------- Fachteil

def erstes_k(f, schwelle=C.RASTER_GUT):
    """Kleinste Länge, ab der der Fensterbelief (mit eigenen Aktionen) g <= schwelle erreicht, sonst None."""
    for k in sorted(f["fb_AO"], key=int):
        if f["fb_AO"][k]["g"] <= schwelle:
            return int(k)
    return None


def fachteil_anfang(tab):
    f95, f85 = E.fall(tab, "tiger", 0.95), E.fall(tab, "tiger", 0.85)
    null = f95["startfenster"]["null"]["AO"]["1"]["wert"]
    eigen = f95["AO"]["1"]["wert"]
    return f"""
**Was in einem noch leeren Fenster steht, entscheidet mit.** In den Bildern oben hat jede kurze Vorgeschichte ihre eigene Aktion (Start „eigen“).
Füllt man das leere Fenster beim Start mit einem festen Zeichen auf (hier dem ersten der Liste, beim Tiger „hören → links gehört“; Start „null“),
behauptet es etwas, das niemand gehört hat. Tiger q = 0,95, ein Paar gemerkt: Ertrag {E.zahl(eigen)} mit eigenem Start, {E.zahl(null)} mit
aufgefülltem Fenster. Von Hand: Das aufgefüllte Fenster sagt „hören → links gehört“, die Regel öffnet deshalb sofort blind (Erwartung −45) und
läuft danach normal weiter: −45 + 0,95 · {E.zahl(eigen)} = {E.zahl(-45 + 0.95 * eigen)}. Bei q = 0,85 und zwei Paaren (gefundene Regeln):
{E.zahl(f85["AO"]["2"]["wert"])} mit eigenem Start, {E.zahl(f85["startfenster"]["null"]["AO"]["2"]["wert"])} aufgefüllt. Wer ein volles
Startfenster frei wählen darf (Start „frei“), bekommt {E.zahl(f85["startfenster"]["frei"]["AO"]["2"]["wert"])}. Besser als mit eigenem Start kann
es nicht werden (mit eigenem Start lässt sich jedes gewählte Startfenster nachahmen); ob es gleich gut ist, hängt vom Fall ab.

**Der gesetzte Anfang ist Modellwissen.** Die kurzen Vorgeschichten haben Aktionen, die mit Kenntnis des Modells gewählt sind. Die gepunktete Linie
im Bild (beim Tiger; beim Gang liegt sie ganz über g = 1 und steht nur in der Wertetabelle) zeigt, was allein dieser Anfang holt, wenn in allen
vollen Fenstern dieselbe feste Aktion gespielt wird.
"""


def fachteil_fensterbelief(tab):
    faelle = [(a, q) for a in C.AUFGABEN for q in C.Q_STUFEN[a]]
    zeilen = ["| Aufgabe | q | Fensterbelief: erstes k mit g höchstens 0,01 |", "|---|---|---|"]
    for a, q in faelle:
        k = erstes_k(E.fall(tab, a, q))
        groesste = max(int(x) for x in E.fall(tab, a, q)["fb_AO"])
        zeilen.append(f"| {C.AUFGABE_NAMEN[a]} | {E.q_text(q)} | {k if k is not None else f'keines bis {groesste}'} |")
    return """
**Fensterbelief.** Eine naheliegende Regel ohne jede Suche: aus den letzten k Paaren ab dem Start-Belief die Einschätzung neu rechnen und die dafür
beste Aktion spielen. Sie ist nicht die beste Regel ihres Fensters, gibt aber eine Schranke: Was sie erreicht, erreicht die beste Regel gleicher
oder größerer Länge auch. Ihr Wert steigt nicht immer mit k.

""" + "\n".join(zeilen)


def fachteil_kein_endliches_k(tab):
    z = tab["zusatz"]["zaehler"]
    return f"""
**Im Tiger (q = 0,85, Hörkosten 1) ist kein endliches Fenster exakt optimal.** Zwei Geschichten ab dem Start, m beliebig: *Geschichte 1* ist m-mal
(hören → rechts gehört, hören → links gehört) und dann noch einmal hören → links gehört. *Geschichte 2* hat davor zusätzlich ein hören →
links gehört. Die letzten 2m + 1 Paare beider sind gleich. Nach Geschichte 1 ist „Tiger rechts“ 15 % wahrscheinlich und die beste Aktion **hören**,
nach Geschichte 2 sind es 3 % und die beste Aktion ist **rechts öffnen**, beides mit deutlichem Abstand zur zweitbesten. Eine Regel, die nur die
letzten k ≤ 2m + 1 Paare sieht, kann beides nicht zugleich richtig machen; das gilt auch für Regeln, die würfeln. Für Fenster nur aus
Meldungen folgt es daraus, denn jede solche Regel lässt sich auch auf Paaren ausführen.

**Ein anderes Gedächtnis schafft es.** Merkt man sich statt des Fensters nur den Unterschied „links gehört“ minus „rechts gehört“ seit dem letzten
Öffnen (fünf Stände von −2 bis 2), erreicht diese Regel {E.zahl(z["wert"], 4)} bei V\\* = {E.zahl(z["v"], 4)}. Das Fenster ist also nur die
einfachste Form von Gedächtnis, nicht die beste.
"""


def fachteil_bedingung(tab):
    alphas = [E.fall(tab, a, q)["filter"]["alpha"] for a in C.AUFGABEN for q in C.Q_STUFEN[a]]
    return f"""
**Ein einfaches Maß für Filterstabilität schlägt hier nicht an.** Kara und Yüksel geben Fehlerschranken für Fenster aus Meldungen **und**
Aktionen an. Eine ihrer Voraussetzungen ist α = (1 − δ(T))(2 − δ(Z)) < 1 mit dem Dobrushin-Koeffizienten δ der Übergänge T (kleinster Wert über
die Aktionen) und des Sensors Z; dass der Filter dann exponentiell schnell vergisst, steht bei ihnen als Theorem 5 nach McDonald und Yüksel.
Hier liegt α zwischen {E.zahl(min(alphas))} und {E.zahl(max(alphas))}, also nie unter 1. (Bei Kara und Yüksel hängt der Sensor nicht von der
Aktion ab; weil er das beim Tiger tut, nehme ich für δ(Z) das Minimum über die Aktionen. Das ist eine eigene Anpassung.) Dass der Filter hier
trotzdem schnell vergisst, ist **gemessen, nicht bewiesen**. Aus α ≥ 1 folgt nicht, dass er nicht vergisst.
"""


def breite(tab):
    """Kennzahlen der Breitenmessung je Familie: besser/gleich/schlechter von AO k = 1 gegen O k = 1, 2, 3, Mediane und Zahl mit g <= 0,01."""
    out = {}
    for name, zeilen in tab["raster"].items():
        fertig = [z for z in zeilen if z["fertig"] and "AO1" in z]
        eintrag = {"gerechnet": len(fertig), "gesamt": len(zeilen)}
        for k in ("O1", "O2", "O3"):
            paare = [(z["AO1"], z[k]) for z in fertig if k in z]
            eintrag[k] = (sum(1 for a, o in paare if a < o - 1e-6), sum(1 for a, o in paare if abs(a - o) <= 1e-6),
                          sum(1 for a, o in paare if a > o + 1e-6))
        for k in ("O1", "O2", "O3", "AO1"):
            werte = sorted(z[k] for z in fertig if k in z)
            n = len(werte)
            eintrag["median_" + k] = (werte[(n - 1) // 2] + werte[n // 2]) / 2
            eintrag["gut_" + k] = sum(1 for w in werte if w <= C.RASTER_GUT)
        out[name] = eintrag
    return out


RASTER_NAMEN = {"tiger": "Tiger (Sensorgüte und Hörkosten variiert)", "gang": "Gang (Länge, Rutschen, Sensorgüte variiert)",
                "zufall": "Zufallsaufgaben (2 bis 4 Zustände)"}


def fachteil_breite(tab):
    b = breite(tab)
    zeilen = ["| Familie | Aufgaben | besser / gleich / schlechter gegen 1 Meldung | gegen 2 Meldungen | gegen 3 Meldungen |", "|---|---|---|---|---|"]
    for name, e in b.items():
        zeilen.append(f"| {RASTER_NAMEN[name]} | {e['gerechnet']} von {e['gesamt']} | " +
                      " | ".join(" / ".join(str(x) for x in e[k]) for k in ("O1", "O2", "O3")) + " |")
    mediane = ["| Familie | 1 Meldung | 2 Meldungen | 3 Meldungen | 1 Paar |", "|---|---|---|---|---|"]
    for name, e in b.items():
        mediane.append(f"| {RASTER_NAMEN[name]} | " + " | ".join(E.zahl(e["median_" + k], 3) for k in ("O1", "O2", "O3", "AO1")) + " |")
    return f"""
**Ein Paar gegen mehrere Meldungen (Breitenmessung, alles exakt).** Verglichen wird **ein** gemerktes Paar aus eigener Aktion und Meldung mit
**bis zu drei** gemerkten Meldungen, alles im Dauerbetrieb. Gezählt ab einem Beobachtungswert über {E.zahl(C.RASTER_MIN_D, 0)} (Zufallsaufgaben:
über {E.zahl(C.RASTER_ZUFALL_MIN_D, 1)}); was nicht in der Zeitgrenze fertig wurde ({E.zahl(C.RASTER_MAX_SEK, 0)} s, Zufallsaufgaben
{E.zahl(C.RASTER_ZUFALL_MAX_SEK, 0)} s), fehlt, die Zahl hängt vom Rechner ab. Die Zufallsaufgaben entstehen aus dem Zufalls-Seed 777. Das eine
Paar ist nicht immer besser: Gegen längere Meldungsfenster verliert es auf einem Teil der Aufgaben.

""" + "\n".join(zeilen) + "\n\nMedian von g:\n\n" + "\n".join(mediane)


def fachteil_mechanik(tab):
    z = tab["zusatz"]
    zeilen = ["| Tiger q | Meldung nach dem Öffnen | 2 Meldungen | 3 Meldungen |", "|---|---|---|---|"]
    for e in z["sichtbar"]:
        art = "eigenes Zeichen „neu“" if e["sichtbar"] else "zufällig (wie im Original)"
        zeilen.append(f"| {E.q_text(e['q'])} | {art} | {E.g_zelle(e['O2'])} | {E.g_zelle(e['O3'])} |")
    gang = ["| Gang (q = 0,9) | 2 Meldungen | 3 Meldungen | 1 Paar |", "|---|---|---|---|"]
    for e in z["gang_marke"]:
        art = "wie oben" if e["name"] == "ohne" else "nach dem Abliefern eigenes Zeichen"
        gang.append(f"| {art} | {E.g_zelle(e['O2'])} | {E.g_zelle(e['O3'])} | {E.g_zelle(e['AO1'])} |")
    return """
**Warum die eigenen Züge helfen.** Wer die eigenen Züge nicht kennt, weiß nicht, ob die Welt seit der letzten Meldung neu begonnen hat. Macht man
das in einer geänderten Aufgabe sichtbar (eigenes Zeichen nach dem Öffnen bzw. Abliefern), holen Meldungsfenster stark auf. Das sind **andere
Aufgaben** mit eigenem Optimum, die Zahlen vergleichen nur innerhalb jeder Aufgabe. e = alle Regeln geprüft, u = gefundene Regel (g höchstens,
aufgerundet).

""" + "\n".join(zeilen) + "\n\n" + "\n".join(gang)


def fachteil_schicht(tab):
    zeilen = ["| Aufgabe | q | Schritte | V\\* | ohne Sensor | 3 Meldungen | 2 Paare |", "|---|---|---|---|---|---|---|"]
    for a in C.AUFGABEN:
        for q in C.Q_STUFEN[a]:
            s = E.fall(tab, a, q)["schicht"]
            o3, ao2 = s["O"]["3"], s["AO"]["2"]
            zeilen.append(f"| {C.AUFGABE_NAMEN[a]} | {E.q_text(q)} | {s['h']} | {E.zahl(s['v'])} | {E.zahl(s['vb'])} | "
                          f"{E.g_zelle(o3)} | {E.g_zelle(ao2)} |")
    return """
**Schicht statt Dauerbetrieb.** Endet der Betrieb nach einer festen Zahl von Schritten (ohne Abzinsung), ändert sich alles Weitere in den Zahlen,
und manchmal ist der Beobachtungswert so klein, dass g nicht mehr sinnvoll ist („–“, D höchstens 1). e = exakt, u = gefundener Wert
(aufgerundet). Die Fensterregel hat hier keine Uhr (außer in den ersten k Schritten); „ohne Sensor“ darf die Zeit nutzen.

""" + "\n".join(zeilen)


ANNAHMEN = """
* **Nur Fenster mit fester Aktion je Inhalt.** Keine Regeln, die würfeln, und kein Gedächtnis, das zählt oder zusammenfasst.
* **Gefundene Werte sind nicht bewiesen optimal.** Wo es zu viele Regeln zum Durchprobieren gibt, sucht die Demo lokal; das wahre g kann kleiner sein.
* **Eine Einstellung.** Dauerbetrieb mit 0,95 je Schritt, fester Start, eigene Aktion je kurzer Vorgeschichte.
* **„Eigene Züge merken ist nie schlechter“** gilt bei gleicher Länge und gleicher Startregel, weil eine Regel auf Meldungen auch auf Paaren
  ausführbar ist. Wie viel besser, hängt von der Aufgabe ab und kann null sein.
* **Kleine, gebaute Welten.** Tiger (2 Zustände) und Gang (4 Zellen); die Zufallsaufgaben der Breitenmessung haben 2 bis 4 Zustände.
* **Das einfache Maß α < 1 für Filterstabilität ist nicht erfüllt**; dass der Filter schnell vergisst, ist gemessen.
* **„Kein endliches k“ ist nur für den Tiger mit q = 0,85 und Hörkosten 1 gezeigt**; bei anderen Werten (etwa sehr gutem Sensor) kann ein
  endliches Fenster reichen.
"""

FORMELN = r"""
Zustand $s$, Aktion $a$, Beobachtung $o$, Übergänge $T(s' \mid s, a)$, Sensor $Z(o \mid s', a)$, Ertrag $R(s, a)$, Abzinsung $\gamma = 0{,}95$,
Start-Belief $b_0$.

**Fensterregel.** Mit $z_t = o_t$ („nur Meldungen“) bzw. $z_t = (a_t, o_t)$ („Meldungen und eigene Züge“) sieht die Regel
$w_t = (z_{t-k+1}, \dots, z_t)$ (kürzer, solange $t < k$) und spielt $a = \mu(w_t)$.

**Ertrag einer Regel (exakt).** Auf den Paaren (Zustand, Fensterinhalt) ist sie eine Markow-Kette, also
$V_\mu(s, w) = R(s, \mu(w)) + \gamma \sum_{s', o} T(s' \mid s, \mu(w))\, Z(o \mid s', \mu(w))\, V_\mu(s', w')$, ein lineares Gleichungssystem.

**Messzahl.** $g = \dfrac{V^* - V_\mu}{V^* - V_{\text{blind}}}$, mit $V^*$ aus der exakten Wertiteration über den Belief und $V_{\text{blind}}$
ohne Sensor.

**Filter aus dem Fenster.** $b^{(k)}_t$ entsteht, indem man ab $b_0$ nur die letzten $k$ Paare in den Belief-Filter
$b'(s') \propto Z(o \mid s', a) \sum_s T(s' \mid s, a)\, b(s)$ einsetzt. Gemessen wird
$\mathrm{TV}(b^{(k)}_t, b_t) = \tfrac12 \sum_s |b^{(k)}_t(s) - b_t(s)|$.

**Lesehilfe.**

| Zeichen | Bedeutung |
|---|---|
| $k$ | Zahl der gemerkten Schritte |
| $w$ | Fensterinhalt |
| $\mu$ | Regel: Aktion je Fensterinhalt |
| $V^*$ | bester Ertrag mit vollem Gedächtnis (Belief-optimal) |
| $g$ | verfehlter Anteil des Beobachtungswerts |
| TV | Gesamtvariation, 0 bis 1 |
"""

LITERATUR = (
    "**Literatur.** A. D. Kara, S. Yüksel: Near Optimality of Finite Memory Feedback Policies in Partially Observed Markov Decision Processes, "
    "[arXiv 2010.07452](https://arxiv.org/abs/2010.07452): Bei endlich vielen Meldungen und Aktionen ist eine Regel auf einem Fenster der jüngsten "
    "Meldungen und Aktionen nahezu optimal, wenn der Filter stabil ist (abgezinste Kosten; Fehlerschranken, die unter weiteren Voraussetzungen "
    "exponentiell mit der Fensterlänge fallen). S. Singh, T. Jaakkola, M. Jordan: Learning Without State-Estimation in Partially Observable "
    "Markovian Decision Processes, ICML 1994: untersucht Lernen ohne Zustandsschätzung mit zeitlich gleichbleibenden Regeln ohne Gedächtnis; die beste würfelnde "
    "solche Regel kann beliebig besser sein als die beste ohne Würfeln. M. Hausknecht, P. Stone: Deep Recurrent Q-Learning for Partially Observable MDPs, "
    "[arXiv 1507.06527](https://arxiv.org/abs/1507.06527): Ein Netz, das je Schritt nur ein Bild bekommt und sich mit einem LSTM erinnert, statt "
    "die letzten vier Bilder zu sehen; in ihren Atari-Versuchen eine brauchbare Alternative, beim Lernen ohne systematischen Vorteil."
)

VERWANDT = (
    "**Verwandte Demos:** Ein Gedächtnis, das aus Beispielen gelernt wird: "
    "[RNN – Zustand über die Zeit](https://github.com/sebastian-hanisch/rnn-demo). Filtern, ohne zu entscheiden: "
    "[HMM-Dekodieren](https://github.com/sebastian-hanisch/hmm-decode-demo). Regeln, die nur auf die letzte Meldung reagieren: "
    "[Reicht die letzte Meldung?](https://github.com/sebastianhanisch-net/verdeckter-zustand-demo)."
)
