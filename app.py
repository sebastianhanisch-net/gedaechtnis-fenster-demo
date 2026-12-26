"""Wie weit zurück? Merken, was man selbst getan hat - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Teil der Reihe „Teilbeobachtbare Entscheidungen“. Eine Regel sieht nicht den Zustand, sondern nur ein Fenster der letzten k Schritte:
nur die Meldungen, oder auch die eigenen Züge. Wie lang muss das Fenster sein, und was darf man vergessen?

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import os

# BLAS auf einen Thread: muss vor dem ersten numpy-Import stehen (np.linalg.solve ist bei überbuchten Kernen sehr langsam).
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)

import gdf_ansicht_fenster as AF
import gdf_ansicht_vergessen as AV
import gdf_constants as C
import gdf_evaluation as E
import gdf_fenster as F
import gdf_modell as G
import gdf_texte as T
from gdf_layout import dunkles_design, kopf_css
from gdf_presets import (
    aufgabe_gewechselt,
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)

st.set_page_config(page_title="Wie weit zurück? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tabelle():
    return E.lade_tabelle()


@st.cache_data(show_spinner=False, max_entries=20)
def _regel(aufgabe, q):
    """Die gezeigte Regel in Worten und ihr Ertrag, hier neu bewertet (exakt)."""
    f = E.fall(_tabelle(), aufgabe, q)
    P = G.baue(aufgabe, q)
    satz, tabelle, k, g = T.regel_in_worten(aufgabe, q, f, P)
    e = f["AO"][str(k)]
    return satz, tabelle, k, g, F.wert_belegung(P, k, e["voll"], "AO", e["praefix"])


TAB = _tabelle()

# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in gdf_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title(T.TITEL)
st.markdown(T.INTRO)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/eigene-zuege-merken-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Wer nicht sieht, was wirklich ist, kann nur auf das reagieren, was ihm gemeldet wurde und was er selbst getan hat. Die Demo merkt sich davon nur die letzten paar Schritte.

Merkt man sich neben den Meldungen auch die eigenen Züge, ist die beste Regel bei gleich langem Gedächtnis und gleichem Anfang nie schlechter, denn sie kann die Züge auch übergehen. Beim Tiger ist sie oft viel besser, weil die eigenen Züge die Welt verändern.

Ein kurzes Gedächtnis reicht aber nicht immer. Beim Tiger, dessen Gehör in 85 % der Fälle stimmt, gibt es keine Länge, die alles perfekt macht; ein anderes Gedächtnis, das einen Unterschied mitzählt, schafft es.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/eigene-zuege-merken-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.markdown(T.REIHE)

with st.expander("So funktioniert die Demo", expanded=True):
    st.markdown(T.SO_FUNKTIONIERT)

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    aufgabe = st.radio("Aufgabe", C.AUFGABEN, format_func=C.AUFGABE_NAMEN.get, key="aufgabe", on_change=aufgabe_gewechselt)
    q = st.select_slider("Sensorgüte q", options=list(C.Q_STUFEN[aufgabe]), format_func=E.q_text, key="q",
                         help="Wahrscheinlichkeit, mit der eine Meldung stimmt. Vorgerechnet sind genau diese Stufen.")

sync_query_params({"aufgabe": aufgabe, "q": q})

fall = E.fall(TAB, aufgabe, q)
satz, regeltabelle, k_regel, g_regel, wert_regel = _regel(aufgabe, q)
art_regel = fall["AO"][str(k_regel)]["art"]

s1, s2, s3, s4 = st.columns(4)
s1.metric("Bester Ertrag V* (alles gemerkt)", E.zahl(fall["v"]))
s2.metric("Ohne Sensor", E.zahl(fall["vb"]))
s3.metric("Wert der Beobachtung D", E.zahl(fall["D"]))
s4.metric(f"Gezeigte Regel ({k_regel} {'Paar' if k_regel == 1 else 'Paare'}{'' if art_regel == 'e' else ', gefunden'})", E.zahl(wert_regel))
START = {"tiger": "Tiger links oder rechts je zur Hälfte", "gang": "jede Zelle gleich wahrscheinlich"}[aufgabe]
st.caption(f"{C.AUFGABE_NAMEN[aufgabe]}, q = {E.q_text(q)}. Alle Erträge im Dauerbetrieb (Zukunft mit 0,95 je Schritt abgezinst), ab dem Start "
           f"gerechnet ({START}). „Ohne Sensor“ darf sich die eigenen Züge und die Zeit merken. D = V* − ohne Sensor.")

tab_fenster, tab_vergessen = st.tabs(["1 · Wie weit zurück?", "2 · Was man vergessen darf"])

with tab_fenster:
    st.subheader("Wie viele der letzten Meldungen muss man sich merken?")
    st.plotly_chart(AF.bild(fall), width="stretch", key=f"bild_fenster_{aufgabe}_{q}", config={"displayModeBar": False})
    st.caption(T.ZEICHEN_ERKLAERUNG)
    art, text = E.verdict_vergleich(fall)
    getattr(st, art)(text)
    art, text = E.verdict_anfang(fall)
    getattr(st, art)(text)
    if art_regel == "e":
        st.markdown(satz + f" Ertrag {E.zahl(wert_regel)}, g = {E.zahl(g_regel, 3)} (alle Regeln geprüft).")
    else:
        st.markdown(satz + f" Ertrag {E.zahl(wert_regel)}, g höchstens {E.schranke(g_regel)} (gefundene Regel).")
    with st.expander("Alle Fensterinhalte, die bei dieser Regel vorkommen können"):
        st.markdown(regeltabelle)
    with st.expander("Werte des Bildes als Tabelle"):
        st.markdown(AF.werte_tabelle(fall))
        st.caption("e = exakt, u = gefundener Wert (g höchstens, aufgerundet), ≤ = mindestens so gut (g höchstens, aufgerundet). Gleiche Werte "
                   "nebeneinander sind gleich geschrieben.")

with tab_vergessen:
    st.subheader("Wie weit weicht die Einschätzung aus den letzten k Schritten von der aus allen ab?")
    st.markdown("Verglichen wird die Wahrscheinlichkeit für jeden Zustand: einmal aus allen Schritten berechnet, einmal nur aus den letzten k Paaren "
                "ab dem Start. 0 heißt gleiche Einschätzung, 1 völlig verschiedene.")
    st.plotly_chart(AV.bild(fall), width="stretch", key=f"bild_vergessen_{aufgabe}_{q}", config={"displayModeBar": False})
    st.caption(f"Simulation mit {C.FILTER_LAEUFE} Läufen zu {C.FILTER_SCHRITTE} Schritten (die ersten {C.FILTER_ANLAUF} zählen nicht), Zufalls-Seed "
               f"{C.FILTER_SEEDS[0]}. „Gute Politik“ ist die beste mit vollem Gedächtnis. Punkte unter 0,00001 sind nicht eingezeichnet. "
               "Gemessen, nicht bewiesen.")
    art, text = E.verdict_vergessen(fall, 2)
    getattr(st, art)(text)
    with st.expander("Werte des Bildes als Tabelle"):
        st.markdown(AV.werte_tabelle(fall))

with st.expander("🔬 Fachteil"):
    st.markdown(T.fachteil_anfang(TAB))
    st.markdown(T.fachteil_fensterbelief(TAB))
    st.markdown(T.fachteil_kein_endliches_k(TAB))
    st.markdown(T.fachteil_bedingung(TAB))
    st.markdown(T.fachteil_breite(TAB))
    st.markdown(T.fachteil_mechanik(TAB))
    st.markdown(T.fachteil_schicht(TAB))

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(T.ANNAHMEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/eigene-zuege-merken-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Gedächtnis aus den letzten $k$ Schritten. Gesucht ist die beste Aktion für jeden möglichen Inhalt, und wie viel damit verloren geht.

| Symbol | Bedeutung |
|---|---|
| $k$ | Zahl der gemerkten Schritte |
| $g$ | verfehlter Anteil: 0 = nichts verloren, 1 = so gut wie ohne Sensor, über 1 = schlechter |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/eigene-zuege-merken-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.FORMELN)

st.markdown(T.LITERATUR)
st.markdown(T.VERWANDT)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
