"""Reiter „Was man vergessen darf“: Abstand des Beliefs aus den letzten k Paaren vom Belief aus allen Schritten (Gesamtvariation)."""

import plotly.graph_objects as go

import gdf_constants as C
import gdf_evaluation as E

FARBE_GUT = "#00b894"
FARBE_ZUFALL = "#6a4ce2"
UNTERGRENZE = 1e-5              # darunter wird nicht eingezeichnet (logarithmische Achse)


def bild(f):
    fig = go.Figure()
    for schluessel, name, farbe, strich, symbol in (("optimal", "bei guter Politik", FARBE_GUT, "solid", "circle"),
                                                     ("zufall", "bei zufälligen Zügen", FARBE_ZUFALL, "dash", "square")):
        tv = f["filter"][schluessel]["tv"]
        punkte = [(k, tv[k]) for k in C.FILTER_KS if tv[k] >= UNTERGRENZE]
        fig.add_trace(go.Scatter(x=[k for k, _ in punkte], y=[v for _, v in punkte], mode="lines+markers", name=name,
                                 line=dict(color=farbe, width=2, dash=strich), marker=dict(symbol=symbol, size=9, color=farbe),
                                 customdata=[[E.zahl(v, 5)] for _, v in punkte],
                                 hovertemplate="k = %{x}<br>mittlere Gesamtvariation %{customdata[0]}<extra>" + name + "</extra>"))
    fig.update_xaxes(title="k: so viele Paare (eigene Aktion, Meldung) werden gemerkt", range=[-0.5, C.FILTER_K_MAX + 0.5], fixedrange=True,
                     showgrid=False, zeroline=False)
    fig.update_yaxes(title="mittlere Gesamtvariation (0 = gleiche Einschätzung)", type="log", range=[-5.05, 0.05], fixedrange=True,
                     tickvals=[1e-5, 1e-4, 1e-3, 1e-2, 0.1, 1.0], ticktext=["0,00001", "0,0001", "0,001", "0,01", "0,1", "1"])
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      separators=", ")
    return fig


def werte_tabelle(f) -> str:
    t = f["filter"]
    zeilen = ["| k | bei guter Politik | bei zufälligen Zügen | andere Aktion (gute Politik) |", "|---|---|---|---|"]
    for k in C.FILTER_KS:
        zeilen.append(f"| {k} | {E.zahl(t['optimal']['tv'][k], 5)} | {E.zahl(t['zufall']['tv'][k], 5)} | {E.prozent(t['falsch'][k], 1)} |")
    return "\n".join(zeilen)
