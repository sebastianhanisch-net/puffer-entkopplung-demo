"""Zwei Stationen in Reihe mit endlichem Puffer: zweite Umsetzung, nur nach BESCHREIBUNG.md.

Teil 1: simulate(s1, s2, b)            Ereignissimulation mit Zustand, ganze Zahlen
Teil 2: kette_durchsatz(k1, k2, b)     exakte Markov-Kette, Erlang-Zeiten mit Mittel 1
Teil 3: langzeit_v(art)                V = lim Var(X_0 + ... + X_{n-1}) / n

Entscheidungen zu offenen Punkten stehen in UNKLARHEITEN.md.
"""

import math
import operator
from collections import deque

import numpy as np

# ---------------------------------------------------------------------------
# Teil 1: Ereignissimulation
# ---------------------------------------------------------------------------

_FREI = "frei"          # Station 1 hat kein Stück
_ARBEITET = "arbeitet"  # Station 1 bearbeitet ein Stück
_FERTIG = "fertig"      # Station 1 hält ein fertiges Stück

_REGELN = ("ende_1", "ende_2", "holen_2", "ablegen_1", "beginn_1")


def _simuliere(s1, s2, b, reihenfolge):
    """Wie simulate; `reihenfolge` legt fest, in welcher Folge die Regeln probiert werden.

    Jede Regel prüft nur den aktuellen Zustand. Zu jedem Zeitpunkt werden alle
    Regeln so lange angewandt, bis keine mehr etwas ändert; erst dann läuft die
    Zeit weiter. Der Parameter dient allein der Prüfung, dass die Folge der
    Regeln das Ergebnis nicht ändert.
    """
    s1 = [operator.index(x) for x in s1]
    s2 = [operator.index(x) for x in s2]
    b = operator.index(b)
    if len(s1) != len(s2):
        raise ValueError("s1 und s2 müssen gleich lang sein")
    if any(x < 1 for x in s1) or any(x < 1 for x in s2):
        raise ValueError("jede Bearbeitungszeit muss mindestens 1 sein")
    if b < 0:
        raise ValueError("b darf nicht negativ sein")

    n = len(s1)
    ende1 = [None] * n
    ab1 = [None] * n
    start2 = [None] * n
    ende2 = [None] * n

    t = 0
    zustand1, stueck1, fertig1 = _FREI, None, None
    stueck2, fertig2 = None, None
    puffer = deque()
    naechstes = 0   # nächstes Stück, das Station 1 beginnt
    erledigt = 0    # Stücke, die das System verlassen haben
    blockiert1 = wartet2 = bestand_zeit = 0

    def ende_1():
        nonlocal zustand1
        if zustand1 == _ARBEITET and fertig1 == t:
            zustand1 = _FERTIG
            ende1[stueck1] = t
            return True
        return False

    def ende_2():
        nonlocal stueck2, fertig2, erledigt
        if stueck2 is not None and fertig2 == t:
            ende2[stueck2] = t
            stueck2, fertig2 = None, None
            erledigt += 1
            return True
        return False

    def holen_2():
        # Freie Station 2: zuerst das vorderste Pufferstück, bei leerem Puffer
        # das an Station 1 wartende fertige Stück.
        nonlocal zustand1, stueck1, stueck2, fertig2
        if stueck2 is not None:
            return False
        if puffer:
            stueck2 = puffer.popleft()
        elif zustand1 == _FERTIG:
            stueck2 = stueck1
            ab1[stueck1] = t
            zustand1, stueck1 = _FREI, None
        else:
            return False
        start2[stueck2] = t
        fertig2 = t + s2[stueck2]
        return True

    def ablegen_1():
        # Fertiges Stück in Station 1 geht auf einen freien Pufferplatz.
        nonlocal zustand1, stueck1
        if zustand1 == _FERTIG and len(puffer) < b:
            puffer.append(stueck1)
            ab1[stueck1] = t
            zustand1, stueck1 = _FREI, None
            return True
        return False

    def beginn_1():
        nonlocal zustand1, stueck1, fertig1, naechstes
        if zustand1 == _FREI and naechstes < n:
            zustand1, stueck1 = _ARBEITET, naechstes
            fertig1 = t + s1[naechstes]
            naechstes += 1
            return True
        return False

    alle = {f.__name__: f for f in (ende_1, ende_2, holen_2, ablegen_1, beginn_1)}
    regeln = [alle[name] for name in reihenfolge]

    while True:
        geaendert = True
        while geaendert:
            geaendert = False
            for regel in regeln:
                if regel():
                    geaendert = True

        if erledigt == n:
            break

        ereignisse = []
        if zustand1 == _ARBEITET:
            ereignisse.append(fertig1)
        if stueck2 is not None:
            ereignisse.append(fertig2)
        if not ereignisse:
            raise RuntimeError("Simulation steht, obwohl Stücke offen sind")
        neu = min(ereignisse)
        dauer = neu - t
        # Zwischen zwei Ereignissen ist der Zustand konstant.
        if zustand1 == _FERTIG:
            blockiert1 += dauer
        if stueck2 is None:
            wartet2 += dauer
        bestand_zeit += len(puffer) * dauer
        t = neu

    return {
        "ende1": ende1,
        "ab1": ab1,
        "start2": start2,
        "ende2": ende2,
        "blockiert1": blockiert1,
        "wartet2": wartet2,
        "bestand_zeit": bestand_zeit,
    }


def simulate(s1, s2, b) -> dict:
    return _simuliere(s1, s2, b, _REGELN)


# ---------------------------------------------------------------------------
# Teil 2: exakte Markov-Kette
# ---------------------------------------------------------------------------
#
# Zustand (m, p1, p2): m = Zahl der Stücke, die Station 1 fertig bearbeitet und
# das System noch nicht verlassen haben, m = 0 ... b + 2.
#   m = 0          Station 2 leer (p2 = None), Station 1 in Phase p1
#   1 <= m <= b+1  Station 2 in Phase p2, m - 1 Stücke im Puffer, Station 1 in p1
#   m = b + 2      Puffer voll, Station 1 blockiert (p1 = None)
# Jede Phase von Station i ist exponentialverteilt mit Rate k_i, damit der
# Mittelwert der ganzen Bearbeitungszeit 1 ist.

def _uebergaenge(zustand, k1, k2, b):
    """Liste aus (Folgezustand, Rate, ist_Abgang)."""
    m, p1, p2 = zustand
    folge = []
    if p1 is not None:  # Station 1 arbeitet
        if p1 < k1 - 1:
            folge.append(((m, p1 + 1, p2), k1, False))
        elif m == 0:    # Stück geht direkt an die leere Station 2
            folge.append(((1, 0, 0), k1, False))
        elif m <= b:    # Stück geht in den Puffer
            folge.append(((m + 1, 0, p2), k1, False))
        else:           # m = b + 1: kein Platz, Station 1 blockiert
            folge.append(((b + 2, None, p2), k1, False))
    if p2 is not None:  # Station 2 arbeitet
        if p2 < k2 - 1:
            folge.append(((m, p1, p2 + 1), k2, False))
        elif m == b + 2:  # blockiertes Stück rückt nach, Station 1 beginnt neu
            folge.append(((b + 1, 0, 0), k2, True))
        elif m == 1:
            folge.append(((0, p1, None), k2, True))
        else:
            folge.append(((m - 1, p1, 0), k2, True))
    return folge


def kette_durchsatz(k1, k2, b) -> float:
    k1, k2, b = operator.index(k1), operator.index(k2), operator.index(b)
    if k1 < 1 or k2 < 1 or b < 0:
        raise ValueError("k1, k2 >= 1 und b >= 0 erforderlich")

    zustaende = [(0, p1, None) for p1 in range(k1)]
    zustaende += [(m, p1, p2) for m in range(1, b + 2)
                  for p1 in range(k1) for p2 in range(k2)]
    zustaende += [(b + 2, None, p2) for p2 in range(k2)]
    index = {z: i for i, z in enumerate(zustaende)}

    groesse = len(zustaende)
    q = np.zeros((groesse, groesse))          # Generator
    abgangsrate = np.zeros(groesse)           # Abgänge je Zeiteinheit im Zustand
    for i, z in enumerate(zustaende):
        for ziel, rate, ist_abgang in _uebergaenge(z, k1, k2, b):
            q[i, index[ziel]] += rate
            q[i, i] -= rate
            if ist_abgang:
                abgangsrate[i] += rate

    # pi Q = 0 mit Summe(pi) = 1: eine (redundante) Gleichung ersetzen.
    a = q.T.copy()
    a[-1, :] = 1.0
    rechts = np.zeros(groesse)
    rechts[-1] = 1.0
    pi = np.linalg.solve(a, rechts)
    return float(pi @ abgangsrate)


# ---------------------------------------------------------------------------
# Teil 3: Langzeit-Streuung
# ---------------------------------------------------------------------------
#
# Für eine stationäre Folge mit Autokovarianz g(k) = Cov(X_0, X_k) gilt
#   Var(X_0 + ... + X_{n-1}) = n g(0) + 2 * Summe_{k=1}^{n-1} (n - k) g(k).
# Ist g absolut summierbar (hier: geometrisches Abklingen), so folgt
#   V = g(0) + 2 * Summe_{k>=1} g(k).
# In allen drei Fällen ist E X = 1, also g(0) = c^2.
#
# "unabhaengig": g(k) = 0 für k >= 1, also V = c^2.
#
# "phasen": M_n = 1 + delta * Z_n mit Z_n aus {-1, +1}. Z_0 ist gleichverteilt,
# also ist die Kette von Anfang an stationär. E[Z_{n+1} | Z_n] = (1 - 2q) Z_n,
# daher E[Z_0 Z_k] = (1 - 2q)^k. Die Faktoren R_n sind unabhängig mit Mittel 1,
# für k >= 1 also
#   g(k) = E[M_0 M_k] E[R_0] E[R_k] - 1 = delta^2 (1 - 2q)^k.
# Mit Summe_{k>=1} r^k = r / (1 - r) und r = 1 - 2q:
#   V = c^2 + delta^2 (1 - 2q) / q.
# Die Streuung von R geht nur in g(0) ein. Aus E[X^2] = (1 + delta^2) E[R^2]
# = 1 + c^2 folgt Var R = (c^2 - delta^2) / (1 + delta^2); das verlangt
# c >= |delta|.
#
# "ar1": z_0 und z_k sind gemeinsam normal, je Varianz 1, Korrelation phi^k.
# sqrt(v) (z_0 + z_k) hat Varianz 2 v (1 + phi^k), also
#   E[X_0 X_k] = exp(-v + v (1 + phi^k)) = exp(v phi^k),
#   g(k) = exp(v phi^k) - 1,      g(0) = exp(v) - 1 = c^2.
# Exponentialreihe einsetzen und die Summen vertauschen (absolut konvergent):
#   Summe_{k>=1} g(k) = Summe_{m>=1} v^m / m!  *  phi^m / (1 - phi^m).
# Diese Reihe konvergiert auch für |phi| nahe 1 schnell.

def _v_ar1(c, phi):
    v = math.log1p(c * c)
    summe = 0.0
    koeffizient = 1.0  # v^m / m!
    m = 0
    while True:
        m += 1
        koeffizient *= v / m
        potenz = phi ** m
        summe += koeffizient * potenz / (1.0 - potenz)
        # Ab m > 2v halbiert sich der Koeffizient je Schritt mindestens; der
        # Rest ist dann höchstens so groß wie diese Schranke.
        schranke = koeffizient * abs(potenz) / (1.0 - abs(phi))
        if m > 2.0 * v and schranke <= 1e-17 * c * c:
            break
    return c * c + 2.0 * summe


def langzeit_v(art) -> float:
    name = art[0]
    if name == "unabhaengig":
        _, c = art
        if c < 0:
            raise ValueError("c darf nicht negativ sein")
        return float(c * c)
    if name == "phasen":
        _, c, q, delta = art
        if not 0 < q <= 0.5:
            raise ValueError("0 < q <= 0,5 erforderlich")
        if not abs(delta) < 1:
            raise ValueError("|delta| < 1 erforderlich (Zeiten positiv)")
        if c < 0 or c * c - delta * delta < -1e-12:
            raise ValueError("c >= |delta| erforderlich, sonst wäre Var R < 0")
        return float(c * c + delta * delta * (1.0 - 2.0 * q) / q)
    if name == "ar1":
        _, c, phi = art
        if c < 0:
            raise ValueError("c darf nicht negativ sein")
        if not abs(phi) < 1:
            raise ValueError("|phi| < 1 erforderlich")
        return float(_v_ar1(c, phi))
    raise ValueError(f"unbekannte Art: {name!r}")


# ---------------------------------------------------------------------------
# Prüfungen
# ---------------------------------------------------------------------------

def _erwartet(ende1, ab1, start2, ende2, blockiert1, wartet2, bestand_zeit):
    return {"ende1": ende1, "ab1": ab1, "start2": start2, "ende2": ende2,
            "blockiert1": blockiert1, "wartet2": wartet2,
            "bestand_zeit": bestand_zeit}


def _pruefe_handbeispiele():
    # A: Station 2 langsam, kein Puffer. Stück 1 und 2 blockieren je 3.
    assert simulate([2, 2, 2], [5, 5, 5], 0) == _erwartet(
        [2, 4, 9], [2, 7, 12], [2, 7, 12], [7, 12, 17], 6, 2, 0)
    # B: wie A mit einem Platz. Stück 1 liegt 4..7, Stück 2 ist 6..7
    # blockiert und liegt 7..12.
    assert simulate([2, 2, 2], [5, 5, 5], 1) == _erwartet(
        [2, 4, 6], [2, 4, 7], [2, 7, 12], [7, 12, 17], 1, 2, 8)
    # C: Station 1 langsam, Puffer bleibt unbenutzt.
    assert simulate([3, 3], [1, 1], 2) == _erwartet(
        [3, 6], [3, 6], [3, 6], [4, 7], 0, 5, 0)
    # D: beide Stationen werden zur Zeit 4 fertig, direkte Übergabe.
    assert simulate([1, 3], [3, 1], 0) == _erwartet(
        [1, 4], [1, 4], [1, 4], [4, 5], 0, 1, 0)
    # E: bei voller Belegung werden beide zur Zeit 5 fertig; Stück 2 rückt
    # ohne Blockierzeit nach.
    assert simulate([1, 1, 3], [4, 1, 1], 1) == _erwartet(
        [1, 2, 5], [1, 2, 5], [1, 5, 6], [5, 6, 7], 0, 1, 4)
    # F: keine Stücke.
    assert simulate([], [], 3) == _erwartet([], [], [], [], 0, 0, 0)


def _pruefe_zufall():
    """Gegenprobe mit einer Rekursion über die Stücke, nur zur Prüfung."""
    import itertools

    rng = np.random.default_rng(12345)
    folgen = list(itertools.permutations(_REGELN))  # alle 120 Regelfolgen
    faelle = 3000
    for fall in range(faelle):
        n = int(rng.integers(1, 15))
        b = int(rng.integers(0, 5))
        hoch = int(rng.integers(2, 7))
        s1 = [int(x) for x in rng.integers(1, hoch, n)]
        s2 = [int(x) for x in rng.integers(1, hoch, n)]
        r = simulate(s1, s2, b)

        e1, a1, a2, e2 = [], [], [], []
        for i in range(n):
            e1.append((a1[i - 1] if i else 0) + s1[i])
            if b == 0:  # erst wenn Station 2 das vorige Stück abgegeben hat
                frei = e2[i - 1] if i else 0
            else:       # erst wenn Stück i - b den Puffer verlassen hat
                frei = a2[i - b] if i >= b else 0
            a1.append(max(e1[i], frei))
            a2.append(max(a1[i], e2[i - 1] if i else 0))
            e2.append(a2[i] + s2[i])
        assert (r["ende1"], r["ab1"], r["start2"], r["ende2"]) == (e1, a1, a2, e2)
        assert r["blockiert1"] == sum(x - y for x, y in zip(a1, e1))
        assert r["wartet2"] == e2[-1] - sum(s2)
        assert r["bestand_zeit"] == sum(x - y for x, y in zip(a2, a1))

        if fall % 10 == 0:
            for folge in folgen:
                assert _simuliere(s1, s2, b, folge) == r
        else:
            assert _simuliere(s1, s2, b, _REGELN[::-1]) == r
    return faelle


def _pruefe_kette():
    def nah(x, y):
        assert abs(x - y) < 1e-10, (x, y)

    # k1 = k2 = 1: Geburts-Todes-Kette auf 0 ... b+2 mit gleichen Raten,
    # also gleichverteilt: Durchsatz 1 - 1/(b+3).
    for b in range(0, 12):
        nah(kette_durchsatz(1, 1, b), (b + 2) / (b + 3))
    # b = 0: beide Stationen starten stets gleichzeitig, Takt max(S1, S2),
    # E max = 2 - E min, E min = Integral von P(S1 > t) P(S2 > t).
    nah(kette_durchsatz(2, 2, 0), 8 / 11)   # E min = 5/8
    nah(kette_durchsatz(1, 2, 0), 9 / 13)   # E min = 5/9
    for k1 in range(1, 7):
        for k2 in range(1, 7):
            e_min = sum(math.comb(i + j, i) * k1 ** i * k2 ** j
                        / (k1 + k2) ** (i + j + 1)
                        for i in range(k1) for j in range(k2))
            nah(kette_durchsatz(k1, k2, 0), 1 / (2 - e_min))
    # Vertauschen der Stationen (Umkehr der Linie) ändert den Durchsatz nicht.
    for k1, k2, b in [(1, 3, 2), (2, 5, 4), (4, 7, 3)]:
        nah(kette_durchsatz(k1, k2, b), kette_durchsatz(k2, k1, b))
    # Mehr Platz hilft, der Durchsatz bleibt unter 1.
    werte = [kette_durchsatz(3, 2, b) for b in range(0, 15)]
    assert all(x < y < 1 for x, y in zip(werte, werte[1:]))


def _pruefe_v():
    def nah(x, y, tol=1e-9):
        assert abs(x - y) <= tol * max(1.0, abs(y)), (x, y)

    nah(langzeit_v(("unabhaengig", 0.7)), 0.49)
    nah(langzeit_v(("phasen", 1.0, 0.1, 0.5)), 3.0)    # 1 + 0,25 * 0,8 / 0,1
    nah(langzeit_v(("phasen", 0.8, 0.5, 0.5)), 0.64)   # q = 0,5: unkorreliert
    nah(langzeit_v(("phasen", 0.5, 0.25, 0.5)), 0.75)  # R = 1
    nah(langzeit_v(("ar1", 1.3, 0.0)), 1.69)
    nah(langzeit_v(("ar1", 0.0, 0.9)), 0.0)

    # Phasen direkt aus der Definition: Var(S_{n+1}) - Var(S_n)
    # = g(0) + 2 Summe_{k<=n} g(k), g(k) aus Potenzen der Übergangsmatrix.
    for c, q, delta in [(1.0, 0.05, 0.6), (0.9, 0.3, 0.9), (0.4, 0.5, 0.2)]:
        p = np.array([[1 - q, q], [q, 1 - q]])
        m = np.array([1 - delta, 1 + delta])
        summe, potenz = c * c, np.eye(2)
        for _ in range(2000):
            potenz = potenz @ p
            summe += 2 * (float((0.5 * m) @ potenz @ m) - 1.0)
        nah(langzeit_v(("phasen", c, q, delta)), summe)

    # AR(1): Reihe gegen die direkte Summe der Autokovarianzen.
    for c in (0.3, 1.0, 2.5):
        for phi in (-0.95, -0.5, 0.2, 0.8, 0.99):
            v = math.log1p(c * c)
            direkt = c * c + 2 * math.fsum(
                math.expm1(v * phi ** k) for k in range(1, 6000))
            nah(langzeit_v(("ar1", c, phi)), direkt)

    # AR(1): E[X_0 X_k] zusätzlich durch Gauß-Hermite-Quadratur.
    knoten, gewichte = np.polynomial.hermite_e.hermegauss(80)
    gewichte = gewichte / gewichte.sum()
    c, v = 1.2, math.log1p(1.44)
    for rho in (-0.7, 0.0, 0.6):
        z0 = knoten[:, None]
        zk = rho * knoten[:, None] + math.sqrt(1 - rho * rho) * knoten[None, :]
        produkt = np.exp(math.sqrt(v) * (z0 + zk) - v)
        nah(float(gewichte @ produkt @ gewichte) - 1.0, math.expm1(v * rho))


if __name__ == "__main__":
    import sys

    _pruefe_handbeispiele()
    print("Handbeispiele Simulation: ok")
    anzahl = _pruefe_zufall()
    print(f"Zufallsfälle gegen Rekursion und Regelfolgen ({anzahl}): ok")
    _pruefe_kette()
    print("Markov-Kette: ok")
    _pruefe_v()
    print("Langzeit-Streuung: ok")
    print(f"Python {sys.version.split()[0]}, numpy {np.__version__}")
