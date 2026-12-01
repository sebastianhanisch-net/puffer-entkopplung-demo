"""Rekursion, Wirkungsgrad und kleinstes B: Handbeispiele und Eigenschaften."""

import numpy as np
import pytest

import pfe_linie as L
import pfe_zufall as F


def feld(*werte):
    return np.array(werte, dtype=np.int64)


def test_regeln_einzeln():
    assert L.verlassen_station1(3, 6) == 6 and L.verlassen_station1(7, 6) == 7
    assert L.beginn_station2(3, 6) == 6 and L.beginn_station2(7, 6) == 7


def test_handbeispiel_ohne_puffer_blockiert_und_leer():
    """S1 = 2, 1, 5 und S2 = 4, 2, 1, B = 0.
    Stück 0: fertig 2, geht sofort (2), Station 2 von 2 bis 6.
    Stück 1: fertig 3, Station 2 frei erst 6 -> blockiert 3; Station 2 von 6 bis 8.
    Stück 2: fertig 6 + 5 = 11, geht 11; Station 2 wartet 8 bis 11, rechnet bis 12."""
    v = L.verlauf(feld(2, 1, 5), feld(4, 2, 1), 0)
    assert v.fertig1.tolist() == [2, 3, 11]
    assert v.verlassen1.tolist() == [2, 6, 11]
    assert v.beginn2.tolist() == [2, 6, 11]
    assert v.ende2.tolist() == [6, 8, 12]
    assert (v.blockierzeit, v.wartezeit, v.bestandsintegral) == (3, 2 + 3, 0)


def test_handbeispiel_ein_pufferplatz():
    """Dieselben Zeiten, B = 1: Stück 1 liegt von 3 bis 6 im Puffer, Stück 2 (fertig 8) wird sofort bearbeitet."""
    v = L.verlauf(feld(2, 1, 5), feld(4, 2, 1), 1)
    assert v.verlassen1.tolist() == [2, 3, 8]
    assert v.beginn2.tolist() == [2, 6, 8]
    assert v.ende2.tolist() == [6, 8, 9]
    assert (v.blockierzeit, v.wartezeit, v.bestandsintegral) == (0, 2, 3)


def test_handbeispiel_ein_pufferplatz_blockiert():
    """S1 = 2, 1, 1, B = 1: Stück 2 ist bei 4 fertig, der Platz ist bis 6 belegt (Stück 1) -> Station 1 blockiert 2."""
    v = L.verlauf(feld(2, 1, 1), feld(4, 2, 1), 1)
    assert v.fertig1.tolist() == [2, 3, 4]
    assert v.verlassen1.tolist() == [2, 3, 6]
    assert v.beginn2.tolist() == [2, 6, 8]
    assert v.ende2.tolist() == [6, 8, 9]
    assert (v.blockierzeit, v.wartezeit, v.bestandsintegral) == (2, 2, 3 + 2)


def test_wirkungsgrad_und_kennzahlen_von_hand():
    """Wie das erste Handbeispiel, Vorlauf 1 (Stücke 1 und 2): X = 2 / (12 - 6), X1 = 2 / 6, X2 = 2 / 3, E = 2/3.
    Station 1: Fenster 2 bis 11 (9), Arbeit 6, blockiert 3/9. Station 2: Fenster 6 bis 12 (6), Arbeit 3, wartet 3/6."""
    for verfahren in ("stueck", "block"):
        f = L.fenster(feld(2, 1, 5), feld(4, 2, 1), 0, 1, verfahren)
        assert f.wirkungsgrad()[0] == pytest.approx(2 / 3)
        assert f.blockiert_anteil()[0] == pytest.approx(3 / 9)
        assert f.wartet_anteil()[0] == pytest.approx(3 / 6)
        assert f.bestand()[0] == 0.0
        g = L.fenster(feld(2, 1, 1), feld(4, 2, 1), 1, 1, verfahren)   # Liegezeiten im Fenster: 3 und 2, Dauer 9 - 6 = 3
        assert g.bestand()[0] == pytest.approx(5 / 3)


@pytest.mark.parametrize("b", [0, 1, 5, 30])
def test_gleiche_feste_zeiten_geben_wirkungsgrad_eins(b):
    s = np.full((200, 2), 1_000_000, dtype=np.int64)
    assert L.fenster(s, s, b, 20).wirkungsgrad().tolist() == [1.0, 1.0]


def _zufallszeiten(rng, n, r, hoch):
    return rng.integers(1, hoch, size=(n, r)).astype(np.int64)


def test_beide_schnellen_fassungen_gleich_dem_vollen_verlauf():
    """Ganzzahlig, also exakt gleich; kleine Zeiten (hoch = 4) geben viele gleichzeitige Ereignisse."""
    rng = np.random.default_rng(1)                   # nur Testdaten, kein Teil der Demo
    for lauf in range(300):
        n, r = int(rng.integers(2, 90)), int(rng.integers(1, 4))
        b, w = int(rng.integers(0, 30)), int(rng.integers(1, n))
        s1, s2 = (_zufallszeiten(rng, n, r, 4 if lauf % 2 else 1000) for _ in range(2))
        v = L.verlauf(s1, s2, b)
        erwartet = (v.verlassen1[-1] - v.verlassen1[w - 1], v.ende2[-1] - v.ende2[w - 1],
                    (v.ende2[w:] - v.verlassen1[w:]).sum(axis=0))
        for verfahren in ("stueck", "block", None):
            f = L.fenster(s1, s2, b, w, verfahren)
            for ist, soll in zip((f.dauer1, f.dauer2, f.aufenthalt), erwartet):
                assert np.array_equal(ist, soll), (n, r, b, w, verfahren)


def test_pufferbestand_bleibt_zwischen_null_und_b():
    rng = np.random.default_rng(2)
    for b in (0, 1, 3):
        s1, s2 = _zufallszeiten(rng, 200, 1, 5)[:, 0], _zufallszeiten(rng, 200, 1, 5)[:, 0]
        v = L.verlauf(s1, s2, b)
        assert np.all(v.beginn2 >= v.verlassen1) and np.all(v.verlassen1 >= v.fertig1)
        ereignisse = [(int(t), 1) for t in v.verlassen1] + [(int(t), -1) for t in v.beginn2]
        zeitpunkte = sorted({t for t, _ in ereignisse})
        stand = vorher = integral = 0
        hoch = 0
        for t in zeitpunkte:                          # Stand erst nach allen Ereignissen eines Zeitpunkts prüfen
            integral += stand * (t - vorher)
            stand += sum(schritt for zeit, schritt in ereignisse if zeit == t)
            vorher = t
            hoch = max(hoch, stand)
            assert stand >= 0
        assert stand == 0 and hoch == b               # bei diesen Zeiten wird der Puffer auch einmal voll
        assert integral == v.bestandsintegral


def test_mehr_plaetze_machen_keinen_abgang_spaeter():
    rng = np.random.default_rng(3)
    s1, s2 = _zufallszeiten(rng, 400, 2, 100), _zufallszeiten(rng, 400, 2, 100)
    vorher = L.verlauf(s1, s2, 0).ende2
    for b in range(1, 8):
        jetzt = L.verlauf(s1, s2, b).ende2
        assert np.all(jetzt <= vorher)
        vorher = jetzt


def test_derselbe_faktor_auf_alle_zeiten_aendert_nichts():
    s1, s2 = F.ziehe(("lognormal", 1.0), 9, 1, 3000, 3), F.ziehe(("lognormal", 1.0), 9, 2, 3000, 3)
    for b in (0, 4, 40):
        a = L.fenster(s1, s2, b, 300).wirkungsgrad()
        assert L.fenster(7 * s1, 7 * s2, b, 300).wirkungsgrad() == pytest.approx(a, rel=1e-13)


def test_wirkungsgrad_steigt_mit_b():
    s1, s2 = F.ziehe(("phasen", 0.5, 0.05, 0.4), 9, 1, 20_000, 10), F.ziehe(("phasen", 0.5, 0.05, 0.4), 9, 2, 20_000, 10)
    werte = [L.fenster(s1, s2, b, 2000).wirkungsgrad().mean() for b in (0, 1, 2, 4, 8, 16, 32, 64, 128)]
    assert werte == sorted(werte) and werte[-1] > werte[0] + 0.1


def test_ohne_puffer_ist_das_gedaechtnis_gleichgueltig():
    """Bei B = 0 ist der Abstand zweier Abgänge max(S1(n), S2(n-1)); bei unabhängigen Stationen zählt nur die Verteilung
    je Stück. Phasen mit gleicher Verteilung je Stück, aber anderer Phasenlänge, liegen deshalb gleichauf (bis auf Zufall)."""
    werte = []
    for q in (0.5, 0.2, 0.02):
        art = ("phasen", 0.5, q, 0.4)
        f = L.fenster(F.ziehe(art, 10, 1, 100_000, 20), F.ziehe(art, 10, 2, 100_000, 20), 0, 1000)
        werte.append(L.mittel_und_fehler(f.wirkungsgrad()))
    for e, se in werte[1:]:
        assert abs(e - werte[0][0]) <= 4 * (se * se + werte[0][1] ** 2) ** 0.5
    art = ("phasen", 0.5, 0.02, 0.4)                  # Gegenprobe: mit Puffer geht es auseinander
    mit = L.fenster(F.ziehe(art, 10, 1, 100_000, 20), F.ziehe(art, 10, 2, 100_000, 20), 10, 1000).wirkungsgrad().mean()
    art = ("phasen", 0.5, 0.5, 0.4)
    ohne = L.fenster(F.ziehe(art, 10, 1, 100_000, 20), F.ziehe(art, 10, 2, 100_000, 20), 10, 1000).wirkungsgrad().mean()
    assert ohne - mit > 0.03


# ---------------------------------------------------------------------- kleinstes B


def _stufe(schwelle, gesehen):
    def wert(b):
        gesehen.append(b)
        return 1.0 if b >= schwelle else 0.0
    return wert


@pytest.mark.parametrize("grenze", [1, 7, 64, 100, 3000])
def test_suche_trifft_jede_schwelle_bis_zur_grenze_selbst(grenze):
    schwellen = range(grenze + 1) if grenze <= 100 else [0, 1, 2, 3, 1023, 1024, 1025, 2047, 2048, 2049, 2999, 3000]
    for s in schwellen:
        gesehen = []
        assert L.kleinstes_b(_stufe(s, gesehen), 0.5, grenze) == s
        assert max(gesehen) <= grenze
        assert len(gesehen) == len(set(gesehen))


@pytest.mark.parametrize("grenze", [0, 1, 100, 3000])
def test_suche_meldet_ueber_der_grenze(grenze):
    gesehen = []
    with pytest.raises(L.UeberDerGrenze):
        L.kleinstes_b(_stufe(grenze + 1, gesehen), 0.5, grenze)
    assert max(gesehen) == grenze                     # die Obergrenze selbst wurde geprüft


def test_suche_nimmt_gleichheit_als_erreicht():
    assert L.kleinstes_b(lambda b: b / 10, 0.7, 100) == 7


def test_mittel_und_fehler_von_hand():
    m, se = L.mittel_und_fehler(np.array([1.0, 2.0, 3.0, 4.0]))
    assert m == 2.5 and se == pytest.approx((5 / 3) ** 0.5 / 2)
    assert np.isnan(L.mittel_und_fehler(np.array([1.0]))[1])


def test_ungueltige_eingaben():
    s = feld(1, 1, 1)
    for aufruf in (lambda: L.verlauf(s, s, -1), lambda: L.fenster(s, s, 0, 0), lambda: L.fenster(s, s, 0, 3),
                   lambda: L.verlauf(s, feld(1, 1), 0)):
        with pytest.raises(ValueError):
            aufruf()


def test_riesiger_puffer_wirkt_wie_unbegrenzt():
    rng = np.random.default_rng(4)
    s1, s2 = _zufallszeiten(rng, 50, 2, 100), _zufallszeiten(rng, 50, 2, 100)
    a, b = L.fenster(s1, s2, 3000, 5), L.fenster(s1, s2, 50, 5)
    assert np.array_equal(a.dauer1, b.dauer1) and np.array_equal(a.dauer2, b.dauer2)
    assert np.array_equal(L.verlauf(s1, s2, 3000).blockierzeit, np.zeros(2))
