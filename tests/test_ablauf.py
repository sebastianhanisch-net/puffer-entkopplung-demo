"""Ablaufbild und unabhängiger Prüfer: das Handbeispiel, und jede verletzte Regel wird gemeldet."""

import numpy as np
import pytest

import pfe_ablauf as A
import pfe_linie as L
import pfe_pruefer
import pfe_zufall as F
from pfe_faelle import ALLE_FAELLE


def feld(*werte):
    return np.array(werte, dtype=np.int64)


S1, S2 = feld(2, 1, 1), feld(4, 2, 1)             # Handbeispiel aus test_linie: B = 1, Station 1 blockiert bei Stück 3


def handbeispiel():
    v = L.verlauf(S1, S2, 1)
    return [v.fertig1.tolist(), v.verlassen1.tolist(), v.beginn2.tolist(), v.ende2.tolist()]


def test_pruefer_nimmt_das_handbeispiel_an():
    assert handbeispiel() == [[2, 3, 4], [2, 3, 6], [2, 6, 8], [6, 8, 9]]
    assert pfe_pruefer.pruefe_verlauf(*handbeispiel(), S1, S2, 1) == []


@pytest.mark.parametrize("zeile,stueck,neu,wort", [
    (0, 1, 4, "Station 1 beginnt nicht"),
    (1, 2, 3, "vor dem Ende"),
    (2, 1, 7, "Station 2 beginnt nicht"),
    (3, 0, 7, "Dauer an Station 2"),
    (1, 1, 5, "blockiert, obwohl ein Platz frei ist"),
    (1, 2, 5, "kein freier Platz"),
])
def test_pruefer_meldet_jede_verletzung(zeile, stueck, neu, wort):
    zeiten = handbeispiel()
    zeiten[zeile][stueck] = neu
    assert any(wort in f for f in pfe_pruefer.pruefe_verlauf(*zeiten, S1, S2, 1))


def test_pruefer_meldet_zu_vollen_puffer():
    """Der gültige Verlauf mit 1 Platz ist mit 0 Plätzen ungültig."""
    befund = pfe_pruefer.pruefe_verlauf(*handbeispiel(), S1, S2, 0)
    assert any("Stücke im Puffer bei 0 Plätzen" in f for f in befund)


def test_abschnitte_und_pufferstand_von_hand():
    """Bis Zeit 8: Station 1 arbeitet 0-2, 2-3, 3-4, ist 4-6 blockiert; Station 2 wartet 0-2, arbeitet 2-6, 6-8.
    Puffer: ab 3 ein Stück (Stück 2), bei 6 geht es raus und Stück 3 kommt, bei 8 leer."""
    v = L.verlauf(S1, S2, 1)
    t = F.TICKS
    teile = [(s, z, n, round(a * t), round(e * t)) for s, z, n, a, e in A.abschnitte(v, 8)]
    s1 = [x[1:] for x in teile if x[0] == A.STATION1]
    s2 = [x[1:] for x in teile if x[0] == A.STATION2]
    assert s1 == [("arbeitet", 1, 0, 2), ("arbeitet", 2, 2, 3), ("arbeitet", 3, 3, 4), ("blockiert", 3, 4, 6)]
    assert s2 == [("wartet", 1, 0, 2), ("arbeitet", 1, 2, 6), ("arbeitet", 2, 6, 8)]
    zeiten, staende = A.pufferstand(v, 8)
    assert [round(z * t) for z in zeiten] == [0, 3, 8] and list(staende) == [0, 1, 0]


def test_ablauf_ist_der_anfang_eines_langen_laufs_und_haengt_am_seed():
    fall = ALLE_FAELLE["PH05_Q005"]
    bild = A.ablauf(fall, 5, 3, 60)
    lang = L.verlauf(F.ziehe(fall[0], 5, 1, 200, 1)[:, 0], F.ziehe(fall[1], 5, 2, 200, 1)[:, 0], 3)
    assert np.array_equal(bild.verlauf.ende2, lang.ende2[:60])
    assert not np.array_equal(bild.s1, A.ablauf(fall, 6, 3, 60).s1)


@pytest.mark.parametrize("b", [0, 1, 4, 11])
def test_bis_zum_bildende_ist_jede_station_lueckenlos(b):
    bild = A.ablauf(ALLE_FAELLE["LN1"], 1, b, 60)
    for station in (A.STATION1, A.STATION2):
        teile = sorted((a, e) for s, _, _, a, e in bild.abschnitte if s == station)
        assert teile[0][0] == 0.0 and teile[-1][1] == pytest.approx(bild.ende)
        assert all(x[1] == pytest.approx(y[0]) for x, y in zip(teile, teile[1:]))
    if b == 0:
        assert max(bild.puffer_stand) == 0
