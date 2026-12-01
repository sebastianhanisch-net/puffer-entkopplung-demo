"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Die B-Achse ist gestaucht: aufgetragen wird log10(B + 1), beschriftet mit B. So haben 0 bis 40 Plätze und 1000 Plätze auf
einem Bild Platz."""

import math

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import pfe_ablauf as A
import pfe_constants as C
from pfe_evaluation import zahl

B_MARKEN = (0, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)
ZUSTANDSFARBEN = {A.ARBEITET: C.FARBE_ARBEITET, A.BLOCKIERT: C.FARBE_BLOCKIERT, A.WARTET: C.FARBE_WARTET}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22),
                      plot_bgcolor="rgba(0,0,0,0)", separators=", ")
    return lock_axes(fig)


def x_von_b(b: float) -> float:
    return math.log10(b + 1)


def _b_achse(fig, **kw):
    fig.update_xaxes(title_text="Pufferplätze B (gestauchte Achse)", tickmode="array", tickvals=[x_von_b(b) for b in B_MARKEN],
                     ticktext=[str(b) for b in B_MARKEN], range=[-0.04, x_von_b(1000) + 0.04], **kw)


def build_ablauf(ablauf: A.Ablauf):
    """Oben je Station die Abschnitte „arbeitet“, „blockiert“, „wartet“, darunter der Bestand im Puffer über der Zeit."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.58, 0.42], vertical_spacing=0.08)
    for zustand, farbe in ZUSTANDSFARBEN.items():
        teile = [t for t in ablauf.abschnitte if t[1] == zustand]
        fig.add_trace(go.Bar(
            orientation="h", y=[t[0] for t in teile], x=[t[4] - t[3] for t in teile], base=[t[3] for t in teile], name=zustand,
            marker=dict(color=farbe, line=dict(color="rgba(255,255,255,0.7)", width=0.6)),
            customdata=[(t[2], zahl(t[3], 2), zahl(t[4], 2)) for t in teile],
            hovertemplate="%{y}: " + zustand + ", Stück %{customdata[0]}, von %{customdata[1]} bis %{customdata[2]}<extra></extra>"),
            row=1, col=1)
    fig.add_trace(go.Scatter(x=list(ablauf.puffer_zeit), y=list(ablauf.puffer_stand), mode="lines", line=dict(shape="hv", width=2, color=C.FARBE_PUFFER),
                             fill="tozeroy", name="Stücke im Puffer", hovertemplate="Zeit %{x:.2f}: %{y} im Puffer<extra></extra>"),
                  row=2, col=1)
    fig.update_layout(barmode="overlay")
    fig.update_yaxes(categoryorder="array", categoryarray=[A.STATION2, A.STATION1], row=1, col=1)
    fig.update_yaxes(title_text="im Puffer", rangemode="tozero", range=[0, max(max(ablauf.puffer_stand), 1) * 1.1], row=2, col=1)
    fig.update_xaxes(range=[0, ablauf.ende], row=1, col=1)
    fig.update_xaxes(title_text="Zeit (1 = eine mittlere Bearbeitung)", range=[0, ablauf.ende], row=2, col=1)
    return _base(fig, 400)


def _ziellinien(fig):
    for ziel in C.ZIELE:
        fig.add_hline(y=100 * ziel, line=dict(color=C.FARBE_ZIEL, width=1, dash="dot"), annotation_text=f"{zahl(100 * ziel, 0)} %",
                      annotation_position="bottom right")


def _linie(kurve, name, farbe, breite=2.5, dash=None):
    return go.Scatter(x=[x_von_b(b) for b in kurve["b"]], y=[100 * e for e in kurve["e"]], mode="lines", name=name,
                      line=dict(color=farbe, width=breite, dash=dash), customdata=[(b, zahl(100 * e, 2)) for b, e in zip(kurve["b"], kurve["e"])],
                      hovertemplate=name + ": B = %{customdata[0]}, %{customdata[1]} %<extra></extra>")


def _y_bereich(fig, kurven):
    unten = min(100 * k["e"][0] for k in kurven)
    fig.update_yaxes(title_text="Wirkungsgrad (%)", range=[max(0, min(math.floor(unten / 5) * 5 - 2, 88)), 101])      # die 90-%-Linie bleibt immer sichtbar


def build_kurve(kurve: dict, b: int, e_bei_b: float, schwellen: dict):
    """Wirkungsgrad gegen B mit der Marke beim gewählten B und den kleinsten B für 90, 95, 99 %."""
    fig = go.Figure(_linie(kurve, "Wirkungsgrad", C.LINIENFARBEN[0], 3))
    punkte = [(s["b"], float(z)) for z, s in schwellen.items() if s is not None and s["b"] <= 1000]
    fig.add_trace(go.Scatter(x=[x_von_b(p) for p, _ in punkte], y=[100 * z for _, z in punkte], mode="markers", name="kleinstes B je Ziel",
                             marker=dict(symbol="diamond", size=11, color=C.LINIENFARBEN[1]),
                             customdata=[p for p, _ in punkte], hovertemplate="%{y:.0f} % ab B = %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[x_von_b(b)], y=[100 * e_bei_b], mode="markers", name="gewähltes B",
                             marker=dict(size=15, color=C.LINIENFARBEN[2], line=dict(color="white", width=2)),
                             customdata=[(b, zahl(100 * e_bei_b, 2))], hovertemplate="gewählt: B = %{customdata[0]}, %{customdata[1]} %<extra></extra>"))
    _ziellinien(fig)
    _y_bereich(fig, [kurve])
    _b_achse(fig)
    return _base(fig, 400)


def build_vergleich(reihen: list[tuple[str, dict]]):
    """Mehrere Kurven in einem Bild (Experiment 3). `reihen`: (Name, Kurve)."""
    fig = go.Figure()
    for i, (name, kurve) in enumerate(reihen):
        fig.add_trace(_linie(kurve, name, C.LINIENFARBEN[i % len(C.LINIENFARBEN)], dash="dash" if name.startswith("seltene") else None))
    _ziellinien(fig)
    _y_bereich(fig, [k for _, k in reihen])
    _b_achse(fig)
    fig = _base(fig, 470)
    fig.update_layout(legend=dict(orientation="h", y=-0.25, font=dict(size=11)))
    return fig


def build_exakt():
    """Die exakte Kurve (B+2)/(B+3) für exponentielle Zeiten."""
    bs = list(C.B_RASTER)
    kurve = {"b": bs, "e": [(b + 2) / (b + 3) for b in bs]}
    fig = go.Figure(_linie(kurve, "exakt: (B + 2) / (B + 3)", C.LINIENFARBEN[0], 3))
    _ziellinien(fig)
    _y_bereich(fig, [kurve])
    _b_achse(fig)
    return _base(fig, 340)
