"""Hauptbild: verfehlter Anteil g gegen die Fensterlänge k, getrennt nach dem Inhalt des Fensters."""

import plotly.graph_objects as go

import gdf_constants as C
import gdf_evaluation as E

Y_DECKEL = 1.14                 # Werte über 1 werden hier als Pfeil am Rand gezeichnet, mit Zahl
ART_WORT = {"e": "exakt (alle Belegungen geprüft)", "u": "gefundener Wert (g höchstens)", "s": "mindestens so gut (g höchstens)"}
MARKER = {"e": "circle", "u": "circle-open", "s": "triangle-down-open"}


def _y(g):
    return Y_DECKEL if g > 1.001 else max(0.0, g)


def _spur(punkte, name, farbe, versatz):
    x = [k + versatz for k, _, _ in punkte]
    # über 1: Pfeil am Rand, gefüllt nur bei exakten Werten
    symbole = [("triangle-up" if a == "e" else "triangle-up-open") if g > 1.001 else MARKER[a] for _, g, a in punkte]
    groesse = [13 if a == "s" else 11 for _, _, a in punkte]
    hover = [[f"k = {k}", f"g = {text}", ART_WORT[a]] for (k, _, a), text in zip(punkte, E.kurven_texte(punkte))]
    return go.Scatter(x=x, y=[_y(g) for _, g, _ in punkte], mode="lines+markers", name=name, line=dict(color=farbe, width=2),
                      marker=dict(symbol=symbole, size=groesse, color=farbe, line=dict(color=farbe, width=2)),
                      customdata=hover, hovertemplate="%{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra>" + name + "</extra>")


def bild(f):
    """Die Figur zum Fall f (Eintrag der vorgerechneten Tabelle)."""
    fig = go.Figure()
    anfang = E.kurve_anfang(f)
    if any(g <= 1.001 for _, g in anfang):                      # Werte über 1 nicht einzeichnen: am Rand sähen sie aus wie Messpunkte
        fig.add_trace(go.Scatter(x=[k for k, _ in anfang], y=[g if g <= 1.001 else None for _, g in anfang], mode="lines", name=C.ANFANG_NAME,
                                 line=dict(color=C.FARBE_O, width=1.5, dash="dot"), customdata=[[E.zahl(g, 3)] for _, g in anfang],
                                 hovertemplate="g = %{customdata[0]}<extra>" + C.ANFANG_NAME + "</extra>"))
    o, ao = E.kurve_o(f), E.kurve_ao(f)
    fig.add_trace(_spur(o, C.INHALT_NAMEN["O"], C.FARBE_O, -0.05))
    fig.add_trace(_spur(ao, C.INHALT_NAMEN["AO"], C.FARBE_AO, 0.05))
    # Zahlen an die Pfeile am oberen Rand (Werte über 1)
    for punkte, versatz, seite in ((o, -0.05, "right"), (ao, 0.05, "left")):
        for k, g, _ in punkte:
            if g > 1.001:
                fig.add_annotation(x=k + versatz, y=Y_DECKEL, text=E.zahl(g, 1), showarrow=False, yshift=13,
                                   xanchor=seite, font=dict(size=11))
    # Beschriftungen dort, wo keine Messpunkte liegen: g = 1 rechts, g = 0 links unter der Linie
    for wert, text, x, anker, versatz in ((1.0, "g = 1: so gut wie ohne Sensor", 1.0, "right", -9),
                                          (0.0, "g = 0: so gut wie mit vollem Gedächtnis", 0.0, "left", -15)):
        fig.add_hline(y=wert, line=dict(color=C.FARBE_HILFE, width=1, dash="dash"), layer="below")
        fig.add_annotation(x=x, xref="paper", y=wert, text=text, showarrow=False, xanchor=anker, yshift=versatz,
                           font=dict(size=11, color=C.FARBE_HILFE))
    fig.update_xaxes(title="k: so viele Schritte zurück wird gemerkt", tickmode="array", tickvals=list(range(C.K_MAX + 1)),
                     range=[-0.35, C.K_MAX + 0.35], fixedrange=True, showgrid=False, zeroline=False)
    fig.update_yaxes(title="g: verfehlter Anteil des Beobachtungswerts", range=[-0.12, 1.28], fixedrange=True, zeroline=False,
                     tickvals=[0, 0.25, 0.5, 0.75, 1.0], ticktext=["0", "0,25", "0,5", "0,75", "1"])
    fig.update_layout(height=460, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      separators=", ")
    return fig


def werte_tabelle(f) -> str:
    """Dieselben Werte als Tabelle (Markdown)."""
    o, ao, an = E.kurve_o(f), E.kurve_ao(f), E.kurve_anfang(f)
    o_texte, ao_texte = E.kurven_texte(o), E.kurven_texte(ao)
    zeilen = ["| k | nur Meldungen | Meldungen und eigene Züge | nur der gesetzte Anfang |", "|---|---|---|---|"]
    for i, k in enumerate(range(C.K_MAX + 1)):
        mit = f"≤ {ao_texte[i]}" if ao[i][2] == "s" else f"{ao_texte[i]} {ao[i][2]}"
        zeilen.append(f"| {k} | {o_texte[i]} {o[i][2]} | {mit} | {E.zahl(an[i][1], 3)} |")
    return "\n".join(zeilen)
