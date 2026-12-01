"""Bearbeitungszeiten ziehen: SplitMix64 blockweise mit numpy, je Station und Zweck ein eigener Strom.

`pfe_rng.py` ist die unveränderte skalare Vorlage (`exact_log` und `exact_cos` mit `decimal`). `gleichverteilt`, `vln`, `vexp` und
`vcos` sind aus `verklemmung-verhindern-demo/vkv_zufall.py` kopiert: SplitMix64 mit `numpy.uint64` (bitgleich) sowie
Logarithmus, Exponentialfunktion und Kosinus nach den Verfahren der Bibliothek fdlibm, nur aus Grundrechenarten, `frexp` und
`ldexp`. `numpy.log`, `math.log` und `numpy.random` werden nicht benutzt. Abweichung von der Vorlage: tests/test_zufall.py.

Zeiten sind ganze Ticks, 1 000 000 Ticks = 1 Zeiteinheit (eine mittlere Bearbeitung), jede Zeit mindestens 1 Tick.
Die Zeit von Stück n hängt nicht davon ab, wie viele Stücke gezogen werden.

Beschreibung einer Station (`art`):
    ("erlang", k), ("lognormal", c), ("stillstand", c, p), ("phasen", c, q, delta), ("ar1", c, phi)
"""

import numpy as np

from pfe_rng import SplitMix64, exact_log

TICKS = 1_000_000

# Zwecke: je Zweck und Station ein eigener Strom. Eine neue Verwendung bekommt eine neue Nummer.
Z_ERLANG, Z_LOGNORMAL, Z_STILL_WANN, Z_STILL_DAUER, Z_PHASE_START, Z_PHASE_WECHSEL, Z_PHASE_RAUSCHEN, Z_AR = range(1, 9)
JE_ZWECK = 4                       # Platz für Stationen 1 und 2 (und zwei Reserven)
ZWECKE_MAX = 64
WDH_MAX = 4096

_GAMMA = np.uint64(0x9E3779B97F4A7C15)
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)


def strom_zustand(seed: int, wdh: int, zweck: int, station: int) -> int:
    """Startzustand des Stroms (Zufalls-Seed, Wiederholung, Zweck, Station), einmal durchmischt."""
    if not (0 <= wdh < WDH_MAX and 0 <= zweck < ZWECKE_MAX and 0 <= station < JE_ZWECK) or seed < 0:
        raise ValueError("Strom außerhalb des Bereichs")
    schluessel = ((int(seed) * WDH_MAX + wdh) * ZWECKE_MAX + zweck) * JE_ZWECK + station
    return SplitMix64(schluessel).next_u64()


def gleichverteilt(zustand: int, n: int) -> np.ndarray:
    """Die ersten n Zahlen in [0, 1) des Stroms mit diesem Startzustand: bitgleich zu n Aufrufen von `SplitMix64(zustand).random()`."""
    with np.errstate(over="ignore"):
        z = np.uint64(zustand) + _GAMMA * np.arange(1, n + 1, dtype=np.uint64)
        z = (z ^ (z >> np.uint64(30))) * _M1
        z = (z ^ (z >> np.uint64(27))) * _M2
        z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


# ---------------------------------------------------------------------- Funktionen aus Grundrechenarten (Verfahren nach fdlibm)

_LN2_HI = 6.93147180369123816490e-01
_LN2_LO = 1.90821492927058770002e-10
_LG = (6.666666666666735130e-01, 3.999999999940941908e-01, 2.857142874366239149e-01, 2.222219843214978396e-01,
       1.818357216161805012e-01, 1.531383769920937332e-01, 1.479819860511658591e-01)
_WURZEL_HALB = 0.7071067811865476


def vln(x: np.ndarray) -> np.ndarray:
    """Natürlicher Logarithmus für x > 0."""
    m, e = np.frexp(np.asarray(x, dtype=np.float64))
    klein = m < _WURZEL_HALB
    m = np.where(klein, 2.0 * m, m)
    k = (e - klein).astype(np.float64)
    f = m - 1.0
    s = f / (2.0 + f)
    z = s * s
    w = z * z
    t1 = w * (_LG[1] + w * (_LG[3] + w * _LG[5]))
    t2 = z * (_LG[0] + w * (_LG[2] + w * (_LG[4] + w * _LG[6])))
    r = t2 + t1
    hfsq = 0.5 * f * f
    return k * _LN2_HI - ((hfsq - (s * (hfsq + r) + k * _LN2_LO)) - f)


_INV_LN2 = 1.44269504088896338700e+00
_P = (1.66666666666666019037e-01, -2.77777777770154933936e-03, 6.61375632143793436117e-05, -1.65339022054652515390e-06,
      4.13813679705723846039e-08)


def vexp(x: np.ndarray) -> np.ndarray:
    """Exponentialfunktion für |x| < 700."""
    x = np.asarray(x, dtype=np.float64)
    k = np.floor(_INV_LN2 * x + 0.5)
    hi = x - k * _LN2_HI
    lo = k * _LN2_LO
    r = hi - lo
    t = r * r
    c = r - t * (_P[0] + t * (_P[1] + t * (_P[2] + t * (_P[3] + t * _P[4]))))
    y = 1.0 - ((lo - (r * c) / (2.0 - c)) - hi)
    return np.ldexp(y, k.astype(np.int32))


_PIO2_1 = 1.57079632673412561417e+00
_PIO2_2 = 6.07710050630396597660e-11
_PIO2_2T = 2.02226624879595063154e-21
_INV_PIO2 = 6.36619772367581382433e-01
_C = (4.16666666666666019037e-02, -1.38888888888741095749e-03, 2.48015872894767294178e-05, -2.75573143513906633035e-07,
      2.08757232129817482790e-09, -1.13596475577881948265e-11)
_S = (-1.66666666666666324348e-01, 8.33333333332248946124e-03, -1.98412698298579493134e-04, 2.75573137070700676789e-06,
      -2.50507602534068634195e-08, 1.58969099521155010221e-10)


def vcos(x: np.ndarray) -> np.ndarray:
    """Kosinus für 0 <= x < 7 (Argument in Viertelkreise zerlegt, dann Polynome auf [-pi/4, pi/4])."""
    x = np.asarray(x, dtype=np.float64)
    n = np.floor(x * _INV_PIO2 + 0.5)
    t = x - n * _PIO2_1
    w = n * _PIO2_2
    r = t - w
    w = n * _PIO2_2T - ((t - r) - w)
    y0 = r - w
    y1 = (r - y0) - w

    z = y0 * y0
    rc = z * (_C[0] + z * (_C[1] + z * (_C[2] + z * (_C[3] + z * (_C[4] + z * _C[5])))))
    hz = 0.5 * z
    eins = 1.0 - hz
    kos = eins + (((1.0 - eins) - hz) + (z * rc - y0 * y1))
    v = z * y0
    rs = _S[1] + z * (_S[2] + z * (_S[3] + z * (_S[4] + z * _S[5])))
    sin = y0 - ((z * (0.5 * y1 - v * rs) - y1) - v * _S[0])

    q = n.astype(np.int64) % 4
    return np.where(q == 0, kos, np.where(q == 1, -sin, np.where(q == 2, -kos, sin)))


# ---------------------------------------------------------------------- Bausteine


def exponential(u: np.ndarray) -> np.ndarray:
    """Exponentialverteilt mit Mittel 1 (Inversionsverfahren)."""
    return -vln(1.0 - u)


def normal(u: np.ndarray) -> np.ndarray:
    """Standardnormalverteilt (Box-Muller wie `SplitMix64.normal`): Stück n bekommt die Zahlen 2n und 2n+1."""
    return np.sqrt(-2.0 * vln(np.maximum(u[0::2], 1e-12))) * vcos(2.0 * np.pi * u[1::2])


def ticks(zeit: np.ndarray) -> np.ndarray:
    """Zeiteinheiten auf ganze Ticks (nächste, bei genau der Hälfte aufwärts), mindestens 1."""
    return np.maximum(np.floor(zeit * TICKS + 0.5).astype(np.int64), 1)


def stillstand_werte(c: float, p: float) -> tuple[float, float]:
    """(Mittel m des Stillstands, fester Anteil a), so dass die Zeit Mittel 1 und Variationskoeffizient c hat."""
    m = c / float(np.sqrt(p * (2.0 - p)))
    a = 1.0 - p * m
    if a < 0:
        raise ValueError("Der feste Anteil wäre negativ")
    return m, a


def phasen_rauschen_varianz(c: float, delta: float) -> float:
    """Varianz von ln(Rauschen): (1 + delta²)(1 + c_r²) = 1 + c²."""
    verhaeltnis = (1.0 + c * c) / (1.0 + delta * delta)
    if verhaeltnis < 1.0:
        raise ValueError("Der VK je Stück ist kleiner als delta")
    return exact_log(verhaeltnis)


def lognormal_aus_normal(z: np.ndarray, log_var: float) -> np.ndarray:
    """exp(sqrt(v) z - v/2): Mittel 1, ln-Varianz v."""
    return vexp(float(np.sqrt(log_var)) * z - 0.5 * log_var)


def ar1_folge(e: np.ndarray, phi: float) -> np.ndarray:
    """z(0) = e(0), z(n) = phi z(n-1) + sqrt(1 - phi²) e(n) entlang der ersten Achse (stationärer Start)."""
    if not -1.0 < phi < 1.0:
        raise ValueError("phi muss zwischen -1 und 1 liegen")
    skala = float(np.sqrt(1.0 - phi * phi))
    z = np.empty_like(e)
    z[0] = e[0]
    if e.ndim == 1:                                       # eine Spalte: Schleife über Python-Zahlen (IEEE, gleiche Bits)
        werte = e.tolist()
        stand = werte[0]
        for n in range(1, len(werte)):
            stand = phi * stand + skala * werte[n]
            werte[n] = stand
        return np.array(werte, dtype=np.float64)
    for n in range(1, e.shape[0]):
        z[n] = phi * z[n - 1] + skala * e[n]
    return z


def phasen_zustand(u_start: np.ndarray, u_wechsel: np.ndarray, q: float) -> np.ndarray:
    """True = langsame Phase. Start je zur Hälfte; vor jedem Stück ab dem zweiten wechselt die Phase mit Wahrscheinlichkeit q."""
    wechsel = u_wechsel < q
    wechsel[0] = False
    return np.logical_xor.accumulate(wechsel) ^ (u_start[0] < 0.5)


# ---------------------------------------------------------------------- eine Spalte (eine Station, eine Wiederholung)


def zeiten_einheiten(art: tuple, seed: int, wdh: int, station: int, n: int) -> np.ndarray:
    """n Bearbeitungszeiten in Zeiteinheiten (Gleitkommazahlen, Mittel 1) für eine Station und eine Wiederholung."""
    def u(zweck, anzahl):
        return gleichverteilt(strom_zustand(seed, wdh, zweck, station), anzahl)

    name = art[0]
    if name == "erlang":
        k = int(art[1])
        summe = np.zeros(n)
        werte = u(Z_ERLANG, n * k)                       # Stück n bekommt die Zahlen n*k ... n*k + k - 1
        for j in range(k):
            summe += exponential(werte[j::k])
        return summe / k
    if name == "lognormal":
        c = art[1]
        return lognormal_aus_normal(normal(u(Z_LOGNORMAL, 2 * n)), exact_log(1.0 + c * c))
    if name == "stillstand":
        c, p = art[1], art[2]
        m, a = stillstand_werte(c, p)
        return a + (u(Z_STILL_WANN, n) < p) * (m * exponential(u(Z_STILL_DAUER, n)))
    if name == "phasen":
        c, q, delta = art[1], art[2], art[3]
        langsam = phasen_zustand(u(Z_PHASE_START, 1), u(Z_PHASE_WECHSEL, n), q)
        rauschen = lognormal_aus_normal(normal(u(Z_PHASE_RAUSCHEN, 2 * n)), phasen_rauschen_varianz(c, delta))
        return np.where(langsam, 1.0 + delta, 1.0 - delta) * rauschen
    if name == "ar1":
        c, phi = art[1], art[2]
        return lognormal_aus_normal(ar1_folge(normal(u(Z_AR, 2 * n)), phi), exact_log(1.0 + c * c))
    raise ValueError(f"Unbekannte Art: {name}")


def ziehe(art: tuple, seed: int, station: int, n: int, wiederholungen: int) -> np.ndarray:
    """Ticks mit Form (n, wiederholungen). Spalte r gehört zur Wiederholung r; spaltenweise erzeugt, um Speicher zu sparen."""
    aus = np.empty((n, wiederholungen), dtype=np.int64)
    for r in range(wiederholungen):
        aus[:, r] = ticks(zeiten_einheiten(art, seed, r, station, n))
    return aus
