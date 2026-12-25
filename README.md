# Wie weit zurück? Merken, was man selbst getan hat

Wer den Zustand der Welt nicht sieht, kann nur auf das reagieren, was ihm gemeldet wurde und was er selbst getan hat. Alles aufzuheben ist unhandlich. **Wie viele der letzten Schritte muss man sich merken, und reicht es, nur die Meldungen aufzuheben?** Hier entscheidet eine Regel allein nach einem Fenster: den letzten k Schritten.

**[→ Demo live ausprobieren](https://sebastianhanisch-gedaechtnis-fenster-demo.streamlit.app/)** · [GitHub](https://github.com/sebastianhanisch-net/gedaechtnis-fenster-demo)

Teil der Reihe „Teilbeobachtbare Entscheidungen“: [Reicht die letzte Meldung?](https://github.com/sebastianhanisch-net/verdeckter-zustand-demo), [Wie sicher muss man sein?](https://github.com/sebastianhanisch-net/belief-demo), [Was ist ein Belief wert?](https://github.com/sebastianhanisch-net/belief-wertfunktion-demo), [Abkürzungen beim Entscheiden unter Unsicherheit](https://github.com/sebastianhanisch-net/punktbasiert-demo), [Lernen, ohne alles zu sehen](https://github.com/sebastianhanisch-net/pomdp-lernen-demo) und [Welches Verfahren wann?](https://github.com/sebastianhanisch-net/pomdp-verfahrenswahl-demo).

## Die Kernaussage

Bei gleicher Länge des Fensters hilft es, sich auch die eigenen Züge zu merken: nie schlechter (eine Regel auf Meldungen lässt sich auch auf Paaren aus eigener Aktion und Meldung ausführen), beim Tiger oft entscheidend. Wie viel besser, hängt von der Aufgabe ab und kann null sein.

## Die zwei Aufgaben und die Messzahl

* **Tiger hinter zwei Türen:** Hören kostet 1 und meldet richtig mit Wahrscheinlichkeit q (Sensorgüte). Eine Tür öffnen bringt +10, hinter der Tiger-Tür −100; danach wird neu gelegt, die Meldung sagt nichts.
* **Lagerroboter im Gang:** vier Zellen, Ziel am rechten Ende. Fahren kostet 1 und misslingt mit Wahrscheinlichkeit 0,1; abliefern bringt am Ziel +10 (neuer Auftrag in einer zufälligen Zelle), sonst −30. Der Sensor meldet „Stirnwand“ oder „Regalgang“, richtig mit q.
* **Messzahl g** (verfehlter Anteil des Beobachtungswerts): g = (V\* − Ertrag der Regel) / (V\* − Ertrag ohne Sensor). g = 0: nichts verloren, g = 1: so gut wie ohne Sensor, g > 1: schlechter. V\* ist der beste Ertrag mit vollem Gedächtnis (Belief-optimal), „ohne Sensor“ darf sich eigene Züge und Zeit merken. Dauerbetrieb, Zukunft mit 0,95 je Schritt abgezinst, Ertrag ab dem Start (Tiger links oder rechts je zur Hälfte; im Gang jede Zelle gleich wahrscheinlich).

## Ergebnisse

g je Fensterlänge k. „u“: beste gefundene Regel (das wahre g ist höchstens so groß); „≤“: „mindestens so gut“ (aus einer Regel, die sich in diesem Fenster ausführen lässt); ohne Zeichen: alle Regeln geprüft. Werte mit „u“ und „≤“ sind aufgerundet; gleiche Werte nebeneinander sind gleich geschrieben. Jede kurze Vorgeschichte hat ihre eigene Aktion.

| Aufgabe | Fenster | k = 1 | k = 2 | k = 3 | k = 4 | k = 5 |
|---|---|---|---|---|---|---|
| Tiger q = 0,85 | nur Meldungen | 1,000 | 1,000 | 0,830 | 0,286 u | 0,286 u |
| Tiger q = 0,85 | mit eigenen Zügen | 1,000 | 0,187 u | ≤ 0,020 | ≤ 0,020 | ≤ 0,003 |
| Tiger q = 0,95 | nur Meldungen | 1,000 | 0,917 | 0,489 | 0,448 u | 0,189 u |
| Tiger q = 0,95 | mit eigenen Zügen | 0,151 | 0,005 u | ≤ 0,005 | ≤ 0,001 | ≤ 0,001 |
| Gang q = 0,9 | nur Meldungen | 3,310 | 1,190 | 0,726 | 0,529 u | 0,291 u |
| Gang q = 0,9 | mit eigenen Zügen | 0,467 | 0,143 u | ≤ 0,000 | ≤ 0,000 | ≤ 0,000 |
| Gang, Sensor ohne Fehler | nur Meldungen | 2,307 | 1,369 | 0,426 | 0,337 u | 0,103 u |
| Gang, Sensor ohne Fehler | mit eigenen Zügen | 0,007 | 0,007 u | ≤ 0,007 | ≤ 0,000 | ≤ 0,000 |

* **Nichts gemerkt** (dieselbe Aktion in jedem Schritt) ist im Tiger so gut wie ohne Sensor (g = 1,000), im Gang dagegen viel schlechter (g = 3,310 bei q = 0,9), weil die Regel ohne Sensor sich eigene Züge und Zeit merken darf.
* **Vorsicht beim Lesen der Meldungsfenster:** Auch hier sind die Aktionen der kurzen Vorgeschichten mit dem Modell gesetzt (wie bei Fenstern mit eigenen Zügen). Beim Tiger holt dieser Anfang im kürzesten Meldungsfenster, das überhaupt besser ist als ohne Sensor, bei vier von fünf Sensorgüten mehr als die Hälfte dessen, was die beste gefundene Regel über „ohne Sensor“ hinaus holt. Tiger q = 0,95, k = 2: alles. Tiger q = 0,85, k = 3: 77 %.
* **Vergessen:** Die Einschätzung aus den letzten zwei Paaren (ab dem Start gefiltert) weicht unter der optimalen Politik im Mittel um 0,022 (Tiger q = 0,85) bzw. 0,070 (Gang q = 0,9) in Gesamtvariation von der aus allen Schritten ab. Gemessen, nicht bewiesen.
* **Kein endliches Fenster ist im Tiger (q = 0,85, Hörkosten 1) exakt optimal:** Zwei Geschichten, deren letzte 2m + 1 Paare übereinstimmen, verlangen verschiedene Aktionen (hören bei „Tiger rechts“ 15 %, rechts öffnen bei 3 %). Ein Zähler mit fünf Ständen erreicht dagegen das Optimum; das Fenster ist nur die einfachste Form von Gedächtnis.
* **Startfenster:** Füllt man das leere Fenster beim Start mit einem festen Zeichen auf (hier dem ersten der Liste, „hören → links gehört“), behauptet es etwas, das niemand gehört hat. Tiger q = 0,95, ein Paar: Ertrag 33,59 mit eigenem Start, −13,09 mit aufgefülltem Fenster.
* **Warum die eigenen Züge helfen:** Wer sie nicht kennt, weiß nicht, ob die Welt neu begonnen hat. Meldet der Tiger in einer geänderten Aufgabe nach dem Öffnen ein eigenes Zeichen, sinkt g bei drei Meldungen (q = 0,85) von 0,830 auf höchstens 0,020 (gefundene Regel).

### Ein Paar gegen mehrere Meldungen (Breitenmessung, alles exakt)

Ein gemerktes Paar aus eigener Aktion und Meldung gegen ein, zwei oder drei gemerkte Meldungen (besser / gleich / schlechter):

| Familie | Aufgaben | gegen 1 Meldung | gegen 2 Meldungen | gegen 3 Meldungen |
|---|---|---|---|---|
| Tiger (Sensorgüte und Hörkosten variiert) | 36 von 36 | 20 / 16 / 0 | 20 / 16 / 0 | 17 / 7 / 12 |
| Gang (Länge, Rutschen, Sensorgüte variiert) | 31 von 36 | 31 / 0 / 0 | 28 / 0 / 3 | 25 / 0 / 6 |
| Zufallsaufgaben (2 bis 4 Zustände) | 55 von 120 | 36 / 19 / 0 | 31 / 14 / 10 | 27 / 12 / 16 |

Gezählt ab einem Beobachtungswert über 1 (Zufallsaufgaben, Zufalls-Seed 777: über 0,1); was nicht in der Zeitgrenze fertig wurde (60 s, Zufallsaufgaben 30 s), fehlt, diese Zahl hängt vom Rechner ab.

## Wie gerechnet wird

* **Optimum:** exakte Wertiteration über den Belief (α-Vektoren) mit Fehlerschranke.
* **Fensterregeln:** exakt bewertet als Markow-Kette über (Zustand, Fensterinhalt). Gesucht wird bis 20 000 Belegungen durch vollständiges Aufzählen, sonst lokal (dann „u“). Die Suche je Länge startet auch bei der erweiterten besten Regel der nächstkürzeren Länge.
* **„Mindestens so gut“:** Fensterbelief (Belief aus den letzten j Paaren ab dem Start, dessen beste Aktion) für j ≤ k und die beste gefundene Regel mit zwei Paaren.
* **Filter:** Simulation mit 2000 Läufen zu 300 Schritten (die ersten 100 zählen nicht), SplitMix64, Zufalls-Seeds 1 und 2.
* **Vorrechnen:** `python gdf_vorrechnung.py` schreibt `gdf_tabellen.json`; auf dem Entwicklungsrechner etwa 50 Minuten (ein Faden, neben anderen Programmen). Die App rechnet daraus live nur die gezeigte Regel nach. Die Zahlen der lokalen Suche können auf einem anderen Rechner anders ausfallen; die Tests bewerten die gespeicherten Regeln neu, ohne die Suche zu wiederholen.
* Der Rechenkern (`rw_pomdp.py`, `rw_rng.py`) wird in der Reihe gemeinsam verwendet.

## Grenzen

* Nur Fenster mit fester Aktion je Inhalt; keine Regeln, die würfeln, kein Gedächtnis, das zählt oder zusammenfasst.
* Gefundene Werte („u“) sind nicht bewiesen optimal.
* Eine Einstellung: Dauerbetrieb, fester Start, eigene Aktion je kurzer Vorgeschichte.
* „Eigene Züge merken ist nie schlechter“ gilt bei gleicher Länge und gleicher Startregel.
* Kleine, gebaute Welten (Tiger 2 Zustände, Gang 4 Zellen, Zufallsaufgaben 2 bis 4).
* Das einfache Maß α = (1 − δ(T))(2 − δ(Z)) < 1 für Filterstabilität (eine Voraussetzung der Fehlerschranken von Kara und Yüksel, bei ihnen Theorem 5 nach McDonald und Yüksel) ist hier nicht erfüllt (α zwischen 1,40 und 2,00). Für δ(Z) ist beim Tiger das Minimum über die Aktionen genommen, weil sein Sensor von der Aktion abhängt (eigene Anpassung). Dass der Filter trotzdem schnell vergisst, ist gemessen, nicht bewiesen.
* „Kein endliches k“ ist nur für den Tiger mit q = 0,85 und Hörkosten 1 gezeigt.

## Literatur

* A. D. Kara, S. Yüksel: Near Optimality of Finite Memory Feedback Policies in Partially Observed Markov Decision Processes, https://arxiv.org/abs/2010.07452. Bei endlich vielen Meldungen und Aktionen ist eine Regel auf einem Fenster der jüngsten Meldungen und Aktionen nahezu optimal, wenn der Filter stabil ist (abgezinste Kosten).
* S. Singh, T. Jaakkola, M. Jordan: Learning Without State-Estimation in Partially Observable Markovian Decision Processes, ICML 1994. Zeitlich gleichbleibende Regeln ohne Gedächtnis; die beste würfelnde solche Regel kann beliebig besser sein als die beste ohne Würfeln.
* M. Hausknecht, P. Stone: Deep Recurrent Q-Learning for Partially Observable MDPs, https://arxiv.org/abs/1507.06527. Ein gelerntes Gedächtnis (LSTM) in einem Deep-Q-Netz statt eines Fensters aus den letzten vier Bildern.

## Verwandte Demos

* [RNN – Zustand über die Zeit](https://github.com/sebastian-hanisch/rnn-demo): ein Gedächtnis, das aus Beispielen gelernt wird.
* [HMM-Dekodieren](https://github.com/sebastian-hanisch/hmm-decode-demo): filtern, ohne zu entscheiden.
* [Reicht die letzte Meldung?](https://github.com/sebastianhanisch-net/verdeckter-zustand-demo): Regeln, die nur auf die letzte Meldung reagieren.

## Lokal starten

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -q
```

Die Suite hat 279 Tests (Handrechnung, zweite Rechenwege, Eigenschaften, Neuberechnung, App mit AppTest, Zahlen dieser README gegen `gdf_tabellen.json`). Ohne die längeren: `pytest tests/ -q -m "not slow"`.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
