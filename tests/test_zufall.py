"""Ziehung: die vektorisierten Bausteine gegen die skalare Vorlage `pfe_rng` (decimal), Ströme, je Art eine Ziehung."""

import decimal
import math

import numpy as np
import pytest

import pfe_langzeit as lz
import pfe_rng
import pfe_zufall as F
from pfe_faelle import FAELLE

CTX = decimal.Context(prec=45)


def ulp_abstand(a, b):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    assert np.all(np.signbit(a) == np.signbit(b))
    return np.abs(np.abs(a).view(np.int64) - np.abs(b).view(np.int64))


def exp_exakt(x):
    return float(CTX.exp(decimal.Decimal(float(x))))


def test_splitmix64_startwert():
    """Veröffentlichte erste Ausgabe von SplitMix64 mit Zustand 0."""
    assert pfe_rng.SplitMix64(0).next_u64() == 0xE220A8397B1DCDAF


@pytest.mark.parametrize("zustand", [0, 1, 35, 2**63 + 12345, 2**64 - 1])
def test_gleichverteilung_ist_bitgleich_zur_vorlage(zustand):
    ref = pfe_rng.SplitMix64(zustand)
    assert F.gleichverteilt(zustand, 500).tolist() == [ref.random() for _ in range(500)]


def test_logarithmus_hoechstens_ein_ulp():
    x = 1.0 - F.gleichverteilt(7, 3000)
    x = np.concatenate([x, [2.0, 2.0**-53, 1.0 - 2.0**-53, 1e-12, 0.5, 0.75, 1.4142135623730951]])
    ref = np.array([pfe_rng.exact_log(float(v)) for v in x])
    assert ulp_abstand(F.vln(x)[ref != 0], ref[ref != 0]).max() <= 1
    assert F.vln(np.array([1.0]))[0] == 0.0


def test_kosinus_hoechstens_ein_ulp():
    x = np.concatenate([2.0 * np.pi * F.gleichverteilt(8, 600), 2.0 * np.pi * np.array([0.0, 0.25, 0.5, 0.75, 0.125, 0.999999])])
    ref = np.array([pfe_rng.exact_cos(float(v)) for v in x])
    assert ulp_abstand(F.vcos(x), ref).max() <= 1


def test_exponentialfunktion_hoechstens_ein_ulp():
    x = np.concatenate([1.27 * (F.gleichverteilt(9, 3000) * 15.0 - 7.5) - 0.81, [0.0, -12.0, 9.0]])   # Bereich bis VK 2
    assert ulp_abstand(F.vexp(x), np.array([exp_exakt(v) for v in x])).max() <= 1


def test_exponentielle_werte_gegen_die_vorlage():
    zustand = F.strom_zustand(35, 0, F.Z_ERLANG, 1)
    ref = pfe_rng.SplitMix64(zustand)
    erwartet = np.array([ref.expovariate(1.0) for _ in range(2000)])
    assert ulp_abstand(F.exponential(F.gleichverteilt(zustand, 2000)), erwartet).max() <= 1


def test_normalzahlen_und_lognormale_gegen_die_vorlage():
    zustand = F.strom_zustand(35, 3, F.Z_LOGNORMAL, 2)
    ref = pfe_rng.SplitMix64(zustand)
    z_ref = np.array([ref.normal() for _ in range(300)])
    z = F.normal(F.gleichverteilt(zustand, 600))
    assert np.max(np.abs(z - z_ref)) < 1e-14
    v = pfe_rng.exact_log(1.25)
    erwartet = np.array([exp_exakt(math.sqrt(v) * x - 0.5 * v) for x in z_ref])
    gemessen = F.zeiten_einheiten(("lognormal", 0.5), 35, 3, 2, 300)
    assert ulp_abstand(gemessen, erwartet).max() <= 6
    assert F.ticks(gemessen).tolist() == F.ticks(erwartet).tolist()


def test_erlang_ist_die_summe_der_vorlage():
    zustand = F.strom_zustand(35, 0, F.Z_ERLANG, 1)
    ref = pfe_rng.SplitMix64(zustand)
    erwartet = [sum(ref.expovariate(1.0) for _ in range(4)) / 4 for _ in range(200)]
    assert F.zeiten_einheiten(("erlang", 4), 35, 0, 1, 200) == pytest.approx(erwartet, rel=1e-14)


def test_stillstand_stueck_fuer_stueck():
    c, p = 1.0, 0.02
    m, a = F.stillstand_werte(c, p)
    wann = pfe_rng.SplitMix64(F.strom_zustand(35, 1, F.Z_STILL_WANN, 1))
    dauer = pfe_rng.SplitMix64(F.strom_zustand(35, 1, F.Z_STILL_DAUER, 1))
    erwartet = []
    for _ in range(500):
        trifft, laenge = wann.random() < p, dauer.expovariate(m)
        erwartet.append(a + (laenge if trifft else 0.0))
    assert F.zeiten_einheiten(("stillstand", c, p), 35, 1, 1, 500) == pytest.approx(erwartet, rel=1e-14)
    assert sum(x > a + 1e-12 for x in erwartet) > 0          # der Zweig mit Stillstand kommt vor


def test_stillstand_werte_von_hand():
    """c = 0,5, p = 1/50: m = 0,5 / sqrt(0,02 * 1,98); Mittel a + p m = 1, Varianz p 2m² - (p m)² = c²."""
    m, a = F.stillstand_werte(0.5, 0.02)
    assert m == pytest.approx(0.5 / math.sqrt(0.0396))
    assert a + 0.02 * m == pytest.approx(1.0)
    assert 0.02 * 2 * m * m - (0.02 * m) ** 2 == pytest.approx(0.25)
    with pytest.raises(ValueError):
        F.stillstand_werte(20.0, 0.5)


def test_phasen_zustand_von_hand():
    """Start langsam (u < 0,5); u_wechsel < q wechselt, beim ersten Stück nie."""
    z = F.phasen_zustand(np.array([0.2]), np.array([0.0, 0.9, 0.05, 0.9, 0.05]), 0.1)
    assert z.tolist() == [True, True, False, False, True]
    assert F.phasen_zustand(np.array([0.7]), np.array([0.0, 0.05]), 0.1).tolist() == [False, True]


def test_phasen_rauschen_gibt_den_vk_je_stueck():
    for c, delta in ((0.5, 0.4), (1.0, 0.4)):
        v = F.phasen_rauschen_varianz(c, delta)
        assert (1 + delta**2) * math.exp(v) - 1 == pytest.approx(c * c)
    with pytest.raises(ValueError):
        F.phasen_rauschen_varianz(0.3, 0.4)


def test_ar1_folge_von_hand():
    """phi = 0,6: sqrt(1 - phi²) = 0,8; z = 1, 0,6 + 0,8 * 2 = 2,2, 1,32 + 0,8 * (-1) = 0,52."""
    e = np.array([1.0, 2.0, -1.0])
    assert F.ar1_folge(e, 0.6) == pytest.approx([1.0, 2.2, 0.52])
    breit = F.ar1_folge(np.stack([e, -e], axis=1), 0.6)
    assert breit[:, 0].tolist() == F.ar1_folge(e, 0.6).tolist() and breit[:, 1].tolist() == (-breit[:, 0]).tolist()
    with pytest.raises(ValueError):
        F.ar1_folge(e, 1.0)


def test_ticks_rundung_und_mindestwert():
    assert F.ticks(np.array([0.0, 1.0, 1e-9, 2.5e-6, 80.0])).tolist() == [1, 1_000_000, 1, 3, 80_000_000]


ARTEN = [("erlang", 1), ("erlang", 16), ("lognormal", 2.0), ("stillstand", 0.5, 0.02), ("phasen", 1.0, 0.02, 0.4),
         ("ar1", 0.75, 0.9)]


@pytest.mark.parametrize("art", ARTEN)
def test_stueck_n_haengt_nicht_an_der_laenge_und_stationen_sind_verschieden(art):
    kurz = F.ziehe(art, 5, 1, 300, 3)
    lang = F.ziehe(art, 5, 1, 900, 4)
    assert np.array_equal(kurz, lang[:300, :3])
    assert not np.array_equal(kurz, F.ziehe(art, 5, 2, 300, 3))
    assert not np.array_equal(kurz, F.ziehe(art, 6, 1, 300, 3))
    assert not np.array_equal(kurz[:, 0], kurz[:, 1])
    assert kurz.dtype == np.int64 and kurz.min() >= 1


def test_stroeme_sind_verschieden():
    zustaende = [F.strom_zustand(s, w, z, st) for s in (101, 202) for w in range(50) for z in range(1, 9) for st in (1, 2)]
    assert len(set(zustaende)) == len(zustaende)
    for falsch in ((1, F.WDH_MAX, 1, 1), (1, 0, F.ZWECKE_MAX, 1), (1, 0, 1, F.JE_ZWECK), (-1, 0, 1, 1)):
        with pytest.raises(ValueError):
            F.strom_zustand(*falsch)


@pytest.mark.parametrize("name", ["E4", "LN2", "ST1_200", "PH05_Q002", "M1", "M2", "M3", "M4", "M7"])
def test_mittel_vk_und_langzeit_streuung_der_ziehung(name):
    """Kurze Probe (20 Wiederholungen je 100 000 Stücke); die Probe über die volle Länge steht in precomputed.json."""
    art = FAELLE[name][0]
    x = F.ziehe(art, 77, 1, 100_000, 20) / F.TICKS
    assert x.mean() == pytest.approx(1.0, abs=0.02)
    assert x.std() / x.mean() == pytest.approx(lz.variationskoeffizient(art), rel=0.06)
    v = lz.langzeit_v(art)
    assert abs(lz.v_aus_bloecken(x) - v) <= (0.012 if v < 0.2 else 0.15 * v)


def test_ar1_autokorrelation_der_ziehung():
    c, phi = 0.5, -0.3
    x = F.ziehe(("ar1", c, phi), 78, 1, 100_000, 10) / F.TICKS
    for k in (1, 2):
        kov = np.mean((x[k:] - 1.0) * (x[:-k] - 1.0))
        assert kov == pytest.approx(lz.autokovarianz(("ar1", c, phi), k), abs=0.003)
