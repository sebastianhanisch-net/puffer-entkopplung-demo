"""Langzeit-Streuung: Handrechnungen."""

import numpy as np
import pytest

import pfe_langzeit as lz


def test_unabhaengig_ist_v_gleich_vk_quadrat():
    assert lz.langzeit_v(("erlang", 1)) == 1.0
    assert lz.langzeit_v(("erlang", 4)) == 0.25 and lz.variationskoeffizient(("erlang", 4)) == 0.5
    assert lz.langzeit_v(("erlang", 16)) == 0.0625
    assert lz.langzeit_v(("lognormal", 1.5)) == 2.25
    assert lz.langzeit_v(("stillstand", 0.5, 0.02)) == 0.25
    assert lz.autokovarianz(("lognormal", 1.5), 1) == 0.0


def test_phasen_von_hand():
    """delta² = 0,16. q = 0,2: Summe 0,16 * (0,6 + 0,36 + ...) = 0,16 * 1,5; V = 0,25 + 2 * 0,24 = 0,73.
    q = 0,5: kein Gedächtnis. M1: 1 + 0,16 * 0,96 / 0,02 = 8,68."""
    assert lz.autokovarianz(("phasen", 0.5, 0.2, 0.4), 1) == pytest.approx(0.16 * 0.6)
    assert lz.langzeit_v(("phasen", 0.5, 0.2, 0.4)) == pytest.approx(0.73)
    assert lz.langzeit_v(("phasen", 0.5, 0.5, 0.4)) == pytest.approx(0.25)
    assert lz.langzeit_v(("phasen", 1.0, 0.02, 0.4)) == pytest.approx(8.68)
    assert lz.langzeit_v(("phasen", 0.5, 0.02, 0.4)) == pytest.approx(7.93)


def test_ar1_von_hand():
    """c = 1: v = ln 2, Autokovarianz im Abstand k ist 2^(phi^k) - 1. phi = 0,5: 0,414214 + 0,189207 + 0,090508 +
    0,044274 + 0,021897 + 0,010889 + 0,005430 + 0,002711 + 0,001355 + 2 * 0,000677 = 0,781838; V = 1 + 2 * 0,781838."""
    assert lz.autokovarianz(("ar1", 1.0, 0.5), 1) == pytest.approx(2**0.5 - 1)
    assert lz.autokovarianz(("ar1", 1.0, 0.5), 2) == pytest.approx(2**0.25 - 1)
    assert lz.langzeit_v(("ar1", 1.0, 0.5)) == pytest.approx(1 + 2 * 0.781838, abs=2e-5)
    assert lz.langzeit_v(("ar1", 0.5, 0.0)) == pytest.approx(0.25)
    assert lz.langzeit_v(("ar1", 0.5, -0.3)) < 0.25 < lz.langzeit_v(("ar1", 0.5, 0.6))


def test_mittel_ueber_beide_stationen():
    fall = (("lognormal", 0.5), ("lognormal", 1.5))
    assert lz.v_mittel(fall) == pytest.approx(1.25) and lz.vk2_mittel(fall) == pytest.approx(1.25)


def test_blockschaetzung_von_hand():
    """Blöcke der Länge 2 mit Summen 2, 6, 4: Varianz 4, durch die Blocklänge 2."""
    x = np.array([1.0, 1.0, 3.0, 3.0, 2.0, 2.0, 99.0])
    assert lz.v_aus_bloecken(x, 2) == pytest.approx(2.0)
    with pytest.raises(ValueError):
        lz.v_aus_bloecken(x, 4)


def test_ungueltig():
    with pytest.raises(ValueError):
        lz.autokovarianz(("ar1", 1.0, 0.5), 0)
    with pytest.raises(ValueError):
        lz.langzeit_v(("sonst", 1.0))
