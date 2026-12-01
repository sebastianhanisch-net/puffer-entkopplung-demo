"""Abbildungen: gesperrte Achsen, die gestauchte B-Achse, und dass die Marken auf den vorgerechneten Werten liegen."""

import math

import pytest

import pfe_ablauf as A
import pfe_constants as C
import pfe_evaluation as E
import pfe_visualization as V
from pfe_faelle import ALLE_FAELLE, REGLER_ZUSTAENDE


def gesperrt(fig):
    achsen = [fig.layout[k] for k in fig.layout if k.startswith(("xaxis", "yaxis"))]
    return achsen and all(a.fixedrange for a in achsen)


def test_b_achse_ist_gestaucht():
    assert V.x_von_b(0) == 0.0 and V.x_von_b(9) == 1.0 and V.x_von_b(999) == pytest.approx(3.0)


@pytest.mark.parametrize("name", list(REGLER_ZUSTAENDE.values()))
def test_kurve_mit_marken(daten, name):
    eintrag = daten["kurven"][name]
    p = E.punkt_bei(eintrag, 11)
    fig = V.build_kurve(eintrag["kurve"], 11, p["e"], eintrag["schwellen"])
    assert gesperrt(fig)
    linie, rauten, gewaehlt = fig.data
    assert list(linie.x) == [math.log10(b + 1) for b in C.B_RASTER]
    assert list(linie.y) == pytest.approx([100 * e for e in eintrag["kurve"]["e"]])
    assert gewaehlt.x[0] == pytest.approx(V.x_von_b(11)) and gewaehlt.y[0] == pytest.approx(100 * p["e"])
    erwartet = [s["b"] for s in eintrag["schwellen"].values() if s["b"] <= 1000]
    assert list(rauten.customdata) == erwartet
    assert fig.layout.yaxis.range[0] <= min(linie.y)                       # nichts abgeschnitten


def test_vergleich_hat_eine_linie_je_fall_und_stillstaende_gestrichelt(daten):
    fig = V.build_vergleich([(E.fall_text(n), daten["kurven"][n]["kurve"]) for n in C.GLEICHER_VK])
    assert gesperrt(fig) and [t.name for t in fig.data] == [E.fall_text(n) for n in C.GLEICHER_VK]
    assert [t.line.dash for t in fig.data] == [None] * 4 + ["dash"] * 2


def test_exakte_kurve():
    fig = V.build_exakt()
    assert gesperrt(fig)
    werte = dict(zip(C.B_RASTER, fig.data[0].y))
    assert werte[0] == pytest.approx(200 / 3) and werte[17] == pytest.approx(95.0)


def test_ablaufbild():
    bild = A.ablauf(ALLE_FAELLE["EXP"], 1, 2, C.ABLAUF_STUECKE)
    fig = V.build_ablauf(bild)
    assert gesperrt(fig)
    assert [t.name for t in fig.data] == ["arbeitet", "blockiert", "wartet", "Stücke im Puffer"]
    gesamt = sum(sum(t.x) for t in fig.data[:3])
    assert gesamt == pytest.approx(2 * bild.ende, rel=1e-9)                # beide Stationen füllen die Zeit lückenlos
    assert max(fig.data[3].y) <= 2

@pytest.mark.parametrize("name", list(REGLER_ZUSTAENDE.values()))
def test_alle_ziellinien_und_rauten_sind_sichtbar(daten, name):
    """Beginnt eine Kurve schon über 93 %, darf die Achse die 90-%-Linie und ihre Raute nicht abschneiden."""
    eintrag = daten["kurven"][name]
    fig = V.build_kurve(eintrag["kurve"], 0, eintrag["kurve"]["e"][0], eintrag["schwellen"])
    unten, oben = fig.layout.yaxis.range
    rauten = fig.data[1]
    assert unten < 90 and oben > 99
    assert all(unten < y < oben for y in rauten.y)
