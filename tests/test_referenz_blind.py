"""Kern gegen `tests/referenz/linie_blind.py`: eine zweite Umsetzung, geschrieben von einem Helfer, der den Code dieser Demo
nicht gesehen hat, nur nach einer schriftlichen Beschreibung. Sie rechnet als Ereignissimulation mit Zustand, der Kern als
Rekursion über die Stücke. Verglichen werden alle Zeitpunkte und Summen (ganze Zahlen, ohne Toleranz), die exakte Kette und
die Langzeit-Streuung."""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "referenz"))

import linie_blind as ref  # noqa: E402

import pfe_faelle  # noqa: E402
import pfe_kette  # noqa: E402
import pfe_langzeit  # noqa: E402
import pfe_linie  # noqa: E402
import pfe_zufall  # noqa: E402

PUFFER = (0, 1, 2, 3, 7, 23, 24, 61, 400)
FELDER = (("fertig1", "ende1"), ("verlassen1", "ab1"), ("beginn2", "start2"), ("ende2", "ende2"))
SUMMEN = (("blockierzeit", "blockiert1"), ("wartezeit", "wartet2"), ("bestandsintegral", "bestand_zeit"))


def vergleiche(s1, s2, b):
    hier = pfe_linie.verlauf(s1, s2, b)
    for r in range(s1.shape[1]):
        dort = ref.simulate([int(x) for x in s1[:, r]], [int(x) for x in s2[:, r]], b)
        for a, z in FELDER:
            assert getattr(hier, a)[:, r].tolist() == dort[z], (a, b, r)
        for a, z in SUMMEN:
            assert int(getattr(hier, a)[r]) == dort[z], (a, b, r)


@pytest.mark.parametrize("name", sorted(pfe_faelle.FAELLE))
def test_jeder_fall_wie_die_zweite_umsetzung(name):
    fall = pfe_faelle.FAELLE[name]
    s1 = pfe_zufall.ziehe(fall[0], 4711, 1, 600, 2)
    s2 = pfe_zufall.ziehe(fall[1], 4711, 2, 600, 2)
    for b in PUFFER:
        vergleiche(s1, s2, b)


@pytest.mark.parametrize("b", (0, 1, 2, 5, 30))
def test_viele_gleichzeitige_ereignisse(b):
    for seed in range(40):
        zufall = np.random.RandomState(seed)             # nur Testeingaben
        s1 = zufall.randint(1, 4, (200, 1)).astype(np.int64)
        s2 = zufall.randint(1, 4, (200, 1)).astype(np.int64)
        vergleiche(s1, s2, b)


@pytest.mark.parametrize("b", (0, 3, 24, 61))
def test_schnelle_fensterrechnung_wie_die_zweite_umsetzung(b):
    """Wirkungsgrad aus dem Messfenster gegen dieselbe Größe, nachgerechnet aus den Zeitpunkten der zweiten Umsetzung."""
    fall, n, w = pfe_faelle.FAELLE["PH05_Q005"], 3000, 500
    s1 = pfe_zufall.ziehe(fall[0], 99, 1, n, 3)
    s2 = pfe_zufall.ziehe(fall[1], 99, 2, n, 3)
    e = pfe_linie.fenster(s1, s2, b, w).wirkungsgrad()
    for r in range(3):
        dort = ref.simulate(s1[:, r].tolist(), s2[:, r].tolist(), b)
        stueck = n - w
        x = stueck / (dort["ende2"][-1] - dort["ende2"][w - 1])
        x1, x2 = stueck / sum(s1[w:, r].tolist()), stueck / sum(s2[w:, r].tolist())
        assert e[r] == pytest.approx(x / ((x1 + x2) / 2), rel=1e-12)


def test_der_vergleich_merkt_einen_pufferplatz_zu_viel():
    """Gegenprobe: Rechnet die eine Seite mit B + 1, muss der Vergleich scheitern, sonst prüft er nichts."""
    fall = pfe_faelle.FAELLE["PH05_Q005"]
    s1 = pfe_zufall.ziehe(fall[0], 4711, 1, 600, 1)
    s2 = pfe_zufall.ziehe(fall[1], 4711, 2, 600, 1)
    hier = pfe_linie.verlauf(s1, s2, 3)
    dort = ref.simulate(s1[:, 0].tolist(), s2[:, 0].tolist(), 4)
    assert hier.verlassen1[:, 0].tolist() != dort["ab1"]


@pytest.mark.parametrize("k1,k2", [(1, 1), (4, 4), (16, 16), (1, 16), (16, 1), (4, 1)])
def test_exakte_kette_wie_die_zweite_umsetzung(k1, k2):
    for b in (0, 1, 2, 5, 9):
        assert pfe_kette.durchsatz(b, k1, k2) == pytest.approx(ref.kette_durchsatz(k1, k2, b), rel=1e-9)


def _fuer_referenz(art):
    if art[0] == "erlang":
        return ("unabhaengig", 1.0 / math.sqrt(art[1]))
    if art[0] in ("lognormal", "stillstand"):
        return ("unabhaengig", art[1])
    return art


@pytest.mark.parametrize("name", sorted(pfe_faelle.FAELLE))
def test_langzeit_streuung_wie_die_zweite_umsetzung(name):
    for art in pfe_faelle.FAELLE[name]:
        assert pfe_langzeit.langzeit_v(art) == pytest.approx(ref.langzeit_v(_fuer_referenz(art)), rel=1e-9)
