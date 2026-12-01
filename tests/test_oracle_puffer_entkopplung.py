"""Orakel: andere Rechenwege für die Markov-Kette, die Simulation und die Langzeit-Streuung.

1. Kette: eigener Zustandsraum aus der Anlage (Phase an Station 1 oder „blockiert“, Zahl im Puffer, Phase an Station 2 oder
   „leer“), voll aufgestellt und als dichtes Gleichungssystem gelöst, gegen die stufenweise Lösung in pfe_kette.
2. Geschlossene Formel für Exponentialzeiten (M/M/1/K, auch mit ungleichen Mitteln).
3. Simulation (pfe_linie) gegen Formel und Kette.
4. Langzeit-Streuung: Phasen über die Matrixreihe der Zwei-Zustands-Kette, AR(1) über die Reihe mit math.expm1.
"""

import math

import numpy as np
import pytest

import pfe_kette as K
import pfe_langzeit as lz
import pfe_linie as L
import pfe_zufall as F

LEER, BLOCKIERT = -1, -1


def dichter_durchsatz(b, k1, k2, mu1=1.0, mu2=1.0):
    """Zustand (p1, puffer, p2): p1 = erledigte Phasen oder BLOCKIERT, p2 = erledigte Phasen oder LEER."""
    start = (0, 0, LEER)
    nummer, liste, kanten = {start: 0}, [start], []
    i = 0
    while i < len(liste):
        p1, puffer, p2 = liste[i]
        uebergaenge = []
        if p1 != BLOCKIERT:
            if p1 < k1 - 1:
                uebergaenge.append(((p1 + 1, puffer, p2), k1 * mu1, 0))
            elif p2 == LEER:                                    # Übergabe an die leere Station 2
                uebergaenge.append(((0, puffer, 0), k1 * mu1, 0))
            elif puffer < b:
                uebergaenge.append(((0, puffer + 1, p2), k1 * mu1, 0))
            else:
                uebergaenge.append(((BLOCKIERT, puffer, p2), k1 * mu1, 0))
        if p2 != LEER:
            if p2 < k2 - 1:
                uebergaenge.append(((p1, puffer, p2 + 1), k2 * mu2, 0))
            else:                                               # ein Stück geht ab
                if puffer > 0:
                    neu = (0, puffer, 0) if p1 == BLOCKIERT else (p1, puffer - 1, 0)
                elif p1 == BLOCKIERT:
                    neu = (0, 0, 0)                             # das blockierte Stück rückt direkt nach
                else:
                    neu = (p1, 0, LEER)
                uebergaenge.append((neu, k2 * mu2, 1))
        for ziel, rate, abgang in uebergaenge:
            if ziel not in nummer:
                nummer[ziel] = len(liste)
                liste.append(ziel)
            kanten.append((i, nummer[ziel], rate, abgang))
        i += 1
    q = np.zeros((len(liste), len(liste)))
    for von, nach, rate, _ in kanten:
        q[von, nach] += rate
        q[von, von] -= rate
    a = q.T.copy()
    a[-1] = 1.0
    rechts = np.zeros(len(liste))
    rechts[-1] = 1.0
    pi = np.linalg.solve(a, rechts)
    return sum(pi[von] * rate for von, _, rate, abgang in kanten if abgang)


def test_das_orakel_selbst_an_der_formel_und_von_hand():
    """B = 0 exponentiell: Zykluszeit E[max] = 1,5, also Durchsatz 2/3."""
    assert dichter_durchsatz(0, 1, 1) == pytest.approx(2 / 3)
    for b in range(8):
        assert dichter_durchsatz(b, 1, 1) == pytest.approx((b + 2) / (b + 3))


@pytest.mark.parametrize("k1,k2", [(1, 1), (4, 4), (1, 16), (16, 1), (2, 3), (4, 1)])
def test_kette_gegen_dichte_loesung(k1, k2):
    for b in (0, 1, 2, 4):
        assert K.durchsatz(b, k1, k2) == pytest.approx(dichter_durchsatz(b, k1, k2), rel=1e-11)


def test_kette_gegen_dichte_loesung_mit_ungleichen_mitteln():
    for b, mu1, mu2 in ((0, 1.0, 1.2), (3, 1.2, 1.0), (5, 0.7, 1.9)):
        assert K.durchsatz(b, 3, 2, mu1, mu2) == pytest.approx(dichter_durchsatz(b, 3, 2, mu1, mu2), rel=1e-11)


def test_kette_exponentiell_gegen_die_formel():
    for b in (0, 1, 5, 17, 97, 300):
        assert K.durchsatz(b, 1, 1) == pytest.approx((b + 2) / (b + 3), rel=1e-12)
    for b in (0, 2, 9, 40):
        for mu1, mu2 in ((1.0, 1.2), (1.2, 1.0), (2.0, 0.5)):
            assert K.durchsatz(b, 1, 1, mu1, mu2) == pytest.approx(K.formel_exponentiell(b, mu1, mu2), rel=1e-12)


def test_formel_ohne_puffer_ungleiche_raten_von_hand():
    """B = 0: Zykluszeit E[max(S1, S2)] = 1/mu1 + 1/mu2 - 1/(mu1 + mu2)."""
    mu1, mu2 = 1.0, 1.2
    assert K.formel_exponentiell(0, mu1, mu2) == pytest.approx(1 / (1 / mu1 + 1 / mu2 - 1 / (mu1 + mu2)))


def test_kette_ist_beim_tauschen_der_stationen_gleich():
    for b in (0, 3, 7):
        assert K.durchsatz(b, 4, 1) == pytest.approx(K.durchsatz(b, 1, 4), rel=1e-12)


def test_wahrscheinlichkeiten_summieren_zu_eins():
    pi = K.stationaer(6, 4, 3)
    assert sum(p.sum() for p in pi) == pytest.approx(1.0) and min(p.min() for p in pi) > -1e-14
    assert [len(p) for p in pi] == [4] + [12] * 7 + [3]


@pytest.mark.parametrize("k1,k2,b", [(1, 1, 0), (1, 1, 5), (4, 4, 0), (4, 4, 6), (16, 16, 2), (1, 16, 3), (16, 1, 3)])
def test_simulation_gegen_die_kette(k1, k2, b):
    """Wirkungsgrad aus 20 Wiederholungen je 60 000 Stücke innerhalb von 4 Standardfehlern der exakten Rechnung."""
    s1 = F.ziehe(("erlang", k1), 55, 1, 60_000, 20)
    s2 = F.ziehe(("erlang", k2), 55, 2, 60_000, 20)
    e, se = L.mittel_und_fehler(L.fenster(s1, s2, b, 5000).wirkungsgrad())
    assert abs(e - K.durchsatz(b, k1, k2)) <= 4 * se
    assert se < 0.001


def test_simulation_mit_ungleichen_mitteln_gegen_die_formel():
    """Station 2 mit Rate 1,25 (Zeiten mal 0,8): Durchsatz X = Stücke je Zeiteinheit im Fenster."""
    s1 = F.ziehe(("erlang", 1), 56, 1, 60_000, 20)
    s2 = (F.ziehe(("erlang", 1), 56, 2, 60_000, 20) * 4 + 2) // 5
    for b in (0, 3):
        f = L.fenster(s1, s2, b, 5000)
        e, se = L.mittel_und_fehler(f.stueck * F.TICKS / f.dauer2)
        assert abs(e - K.formel_exponentiell(b, 1.0, 1.25)) <= 4 * se


@pytest.mark.parametrize("q", [0.02, 0.05, 0.2, 0.5, 0.9])
def test_langzeit_phasen_gegen_die_matrixreihe(q):
    """Zwei-Zustands-Kette mit Übergangsmatrix P: Kovarianz im Abstand k = Summe pi_i (m_i - 1) (P^k (m - 1))_i;
    die Summe über k >= 1 ist mit der Fundamentalmatrix (I - P + 1 pi)^-1 - I geschlossen rechenbar."""
    c, delta = 1.0, 0.4
    p = np.array([[1 - q, q], [q, 1 - q]])
    pi = np.array([0.5, 0.5])
    abw = np.array([-delta, delta])
    z = np.linalg.inv(np.eye(2) - p + np.outer(np.ones(2), pi)) - np.eye(2)
    assert lz.langzeit_v(("phasen", c, q, delta)) == pytest.approx(c * c + 2 * pi @ (abw * (z @ abw)), rel=1e-12)


@pytest.mark.parametrize("c,phi", [(0.75, 0.9), (0.5, -0.3), (1.0, -0.6), (0.5, 0.9), (0.5, 0.6), (1.0, 0.0)])
def test_langzeit_ar1_gegen_die_reihe(c, phi):
    v = math.log1p(c * c)
    erwartet = c * c + 2 * math.fsum(math.expm1(v * phi**k) for k in range(1, 2000))
    assert lz.langzeit_v(("ar1", c, phi)) == pytest.approx(erwartet, rel=1e-11)


def test_langzeit_ar1_gegen_die_potenzreihe():
    """Zweiter Weg: exp(v phi^k) - 1 = Summe_j (v phi^k)^j / j!; die Summe über k ist je j eine geometrische Reihe."""
    c, phi = 0.75, 0.9
    v = math.log1p(c * c)
    summe = math.fsum(v**j / math.factorial(j) * phi**j / (1 - phi**j) for j in range(1, 30))
    assert lz.langzeit_v(("ar1", c, phi)) == pytest.approx(c * c + 2 * summe, rel=1e-11)
