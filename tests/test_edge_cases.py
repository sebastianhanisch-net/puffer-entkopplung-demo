"""Randfälle der Kernroutinen (DEMO-PLAYBOOK §12): zwei Stücke, ein Stück, Gleichstände, inklusive Grenzen."""

import numpy as np
import pytest

import pfe_ablauf as A
import pfe_constants as C
import pfe_evaluation as E
import pfe_linie as L
from pfe_faelle import ALLE_FAELLE, REGLER_ZUSTAENDE


def feld(*werte):
    return np.array(werte, dtype=np.int64)


def test_ein_stueck():
    v = L.verlauf(feld(5), feld(7), 0)
    assert (v.verlassen1.tolist(), v.beginn2.tolist(), v.ende2.tolist()) == ([5], [5], [12])
    assert (v.blockierzeit, v.wartezeit, v.bestandsintegral) == (0, 5, 0)
    with pytest.raises(ValueError):
        L.fenster(feld(5), feld(7), 0, 1)                     # ohne Stück nach dem Vorlauf gibt es kein Fenster


@pytest.mark.parametrize("verfahren", ["stueck", "block"])
def test_zwei_stuecke(verfahren):
    """Vorlauf 1, ein Stück im Fenster: S1 = (2, 2), S2 = (3, 3), B = 0: D2 = 5, 8; X = 1/3, X1 = 1/2, X2 = 1/3."""
    f = L.fenster(feld(2, 2), feld(3, 3), 0, 1, verfahren)
    assert f.wirkungsgrad()[0] == pytest.approx((1 / 3) / ((1 / 2 + 1 / 3) / 2))


def test_gleichzeitig_fertig_ist_weder_blockiert_noch_wartend():
    v = L.verlauf(feld(4, 4, 4), feld(4, 4, 4), 0)
    assert v.blockierzeit == 0 and v.wartezeit == 4          # nur das Warten auf das erste Stück


@pytest.mark.parametrize("b", [0, C.B_RASTER[-1]])
@pytest.mark.parametrize("seed", [0, C.SEED_MAX])
def test_ablauf_an_den_reglergrenzen(b, seed):
    for name in REGLER_ZUSTAENDE.values():
        bild = A.ablauf(ALLE_FAELLE[name], seed, b, C.ABLAUF_STUECKE)
        assert bild.verletzungen == () and bild.ende > 0 and max(bild.puffer_stand) <= b


def test_jede_reglerwahl_hat_einen_fall():
    wahlen = ([("erlang", v) for v in C.ERLANG_VK] + [("lognormal", v) for v in C.LOGNORMAL_VK]
              + [("stillstand", v, n) for v in C.STILLSTAND_VK for n in C.STILLSTAND_JEDE]
              + [("phasen", v, q) for v in C.PHASEN_VK for q in C.PHASEN_Q] + [("ar1", *w) for w in C.AR_WAHL.values()])
    assert sorted(map(str, wahlen)) == sorted(map(str, REGLER_ZUSTAENDE))
    assert len(set(REGLER_ZUSTAENDE.values())) == len(REGLER_ZUSTAENDE) == 24


def test_die_faelle_haben_die_beschriebene_art():
    """Der Schlüssel der Reglerwahl und die Beschreibung des Falls passen zusammen."""
    for wahl, name in REGLER_ZUSTAENDE.items():
        a, b = ALLE_FAELLE[name]
        assert a == b
        art = wahl[0]
        if art == "erlang":
            assert a[0] == "erlang" and 1 / a[1] ** 0.5 == wahl[1]
        elif art == "lognormal":
            assert a == ("lognormal", wahl[1])
        elif art == "stillstand":
            assert a[:2] == ("stillstand", wahl[1]) and a[2] == 1 / wahl[2]
        elif art == "phasen":
            assert a == ("phasen", wahl[1], wahl[2], 0.4)
        else:
            assert a == ("ar1", wahl[1], wahl[2])


def test_settings_zu_fall():
    assert E.zustand(E.Settings()) == "EXP"
    assert E.zustand(E.Settings(verteilung="stillstand", svk=1.0, sjede=200)) == "ST1_200"
    assert E.zustand(E.Settings(verteilung="ar1", ar="05_p095")) == "AR05_P095"
    assert E.zustand(E.Settings(verteilung="phasen", pvk=1.0, pq=0.05)) == "PH1_Q005"


@pytest.mark.parametrize("n,text", [(0, "0 Plätze"), (1, "1 Platz"), (2, "2 Plätze")])
def test_ein_platz(n, text):
    assert E.plaetze(n) == text
