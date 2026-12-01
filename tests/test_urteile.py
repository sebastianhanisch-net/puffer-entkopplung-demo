"""Regeln und Urteile an jeder Grenze; dazu: Der Code benutzt genau die vorab festgeschriebenen Fälle und Schwellen."""

import hypothesen as H
import pytest

import pfe_constants as C
import pfe_evaluation as ev
import pfe_faelle
import pfe_linie


def test_code_benutzt_die_vorab_festgeschriebenen_werte():
    assert pfe_faelle.FAELLE == H.FAELLE
    assert (C.SAETZE, C.WIEDERHOLUNGEN, C.OBERGRENZE_B, C.ZIELE) == (H.SAETZE, H.WIEDERHOLUNGEN, H.OBERGRENZE_B, H.ZIELE)
    assert (C.VORLAUF_MIN, C.VORLAUF_SCHRITT, C.VORLAUF_FAKTOR) == (H.VORLAUF_MIN, H.VORLAUF_SCHRITT, H.VORLAUF_FAKTOR)
    assert C.LAENGE_JE_VORLAUF == H.LAENGE_JE_VORLAUF and C.SE_ANTEIL_MAX == H.SE_ANTEIL_MAX
    assert (C.MASSPRUEFUNG_B, C.MASSPRUEFUNG_SE_FAKTOR) == (H.MASSPRUEFUNG_B, H.MASSPRUEFUNG_SE_FAKTOR)
    assert C.REGEL_FAKTOR == H.FAKTOR and C.REGEL_TOLERANZ == H.TOLERANZ
    assert (C.BRUCH_FAKTOR, C.BRUCH_PLAETZE) == (H.BRUCH_FAKTOR, H.BRUCH_PLAETZE)
    assert pfe_linie.kleinstes_b.__defaults__ == (H.OBERGRENZE_B,)
    familien = [name for namen in H.FAMILIEN.values() for name in namen]
    assert sorted(familien) == sorted(H.FAELLE)


def test_vorlauf_und_laenge():
    """9409 V auf Zehntausend aufgerundet, mindestens 20 000; N = 10 W."""
    assert ev.vorlauf_laenge(0.0625) == (20_000, 200_000)
    assert ev.vorlauf_laenge(1.0) == (20_000, 200_000)
    assert ev.vorlauf_laenge(20_000 / 9409) == (20_000, 200_000)
    assert ev.vorlauf_laenge(20_001 / 9409) == (30_000, 300_000)
    assert ev.vorlauf_laenge(8.68) == (90_000, 900_000)
    assert ev.vorlauf_laenge(4.0) == (40_000, 400_000)


def test_vorhersage():
    assert ev.vorhersage(1.0, 0.95) == 17 and ev.vorhersage(1.0, 0.99) == 97
    assert ev.vorhersage(0.25, 0.95) == pytest.approx(4.25)
    assert ev.vorhersage(1.0, 0.90) is None


def test_toleranz_95_an_beiden_grenzen():
    assert ev.erlaubte_abweichung(4.25, 0.95) == 2.0
    assert ev.passt(3, 4.25, 0.95) and ev.passt(6, 4.25, 0.95)
    assert not ev.passt(2, 4.25, 0.95) and not ev.passt(7, 4.25, 0.95)
    assert ev.erlaubte_abweichung(20.0, 0.95) == 5.0
    assert ev.passt(15, 20.0, 0.95) and ev.passt(25, 20.0, 0.95)
    assert not ev.passt(14, 20.0, 0.95) and not ev.passt(26, 20.0, 0.95)


def test_toleranz_99_an_beiden_grenzen():
    assert ev.erlaubte_abweichung(10.0, 0.99) == 3.0
    assert ev.passt(13, 10.0, 0.99) and not ev.passt(14, 10.0, 0.99)
    assert ev.erlaubte_abweichung(100.0, 0.99) == pytest.approx(15.0)
    assert ev.passt(85, 100.0, 0.99) and ev.passt(115, 100.0, 0.99)
    assert not ev.passt(84, 100.0, 0.99) and not ev.passt(116, 100.0, 0.99)
    assert not ev.passt(None, 100.0, 0.99)


def test_viel_mehr():
    assert ev.viel_mehr(8, 4) and not ev.viel_mehr(7, 4)          # doppelt
    assert ev.viel_mehr(4, 1) and not ev.viel_mehr(3, 1)          # 3 Plätze
    assert ev.viel_mehr(3, 0) and not ev.viel_mehr(2, 0)


def test_viel_weniger():
    assert ev.viel_weniger(4, 8) and not ev.viel_weniger(5, 9)    # halb
    assert ev.viel_weniger(1, 4) and not ev.viel_weniger(2, 4)    # 3 Plätze
    assert ev.viel_weniger(0, 3) and not ev.viel_weniger(0, 2)
    assert not ev.viel_weniger(8, 4)


def test_genauigkeit_und_massurteil():
    assert ev.genau_genug(0.05, 0.005) and not ev.genau_genug(0.05, 0.0051)
    assert ev.mass_passt(0.953, 0.001, 0.95) and not ev.mass_passt(0.95301, 0.001, 0.95)
