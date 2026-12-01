"""Exakte Markov-Kette für Erlang-Zeiten an beiden Stationen (nur numpy).

Zustand (m, i, j): m = Stücke, die Station 1 fertig hat und Station 2 noch nicht (0 ... B+2); i = erledigte Phasen an
Station 1, j an Station 2. Bei m = 0 hat Station 2 nichts (kein j), bei m = B+2 ist Station 1 blockiert (kein i): B Stücke
im Puffer, eines an Station 2, eines fertig an Station 1. Station i hat k_i Phasen mit Rate k_i * mu_i, mittlere Zeit 1/mu_i.

Die Übergänge verbinden nur benachbarte Stufen m. Gelöst wird stufenweise von oben nach unten:
pi(m) = pi(m-1) * R(m), R(m) = Auf(m-1) * (-S(m))^-1, S(m) = Diagonalblock(m) + R(m+1) * Ab(m+1).
"""

import numpy as np


def _bloecke(b, k1, k2, mu1, mu2):
    """Listen der Blöcke (Diagonale je Stufe, Übergänge aufwärts und abwärts) des Generators."""
    oben = b + 2
    r1, r2 = k1 * mu1, k2 * mu2

    def form(m):
        return (1 if m == oben else k1), (1 if m == 0 else k2)

    diag, auf, ab = [], [], []
    for m in range(oben + 1):
        n1, n2 = form(m)
        d = np.zeros((n1 * n2, n1 * n2))
        hoch = np.zeros((n1 * n2, int(np.prod(form(m + 1))))) if m < oben else None
        runter = np.zeros((n1 * n2, int(np.prod(form(m - 1))))) if m > 0 else None
        for i in range(n1):
            for j in range(n2):
                x = i * n2 + j
                if m < oben:                                            # Station 1 arbeitet
                    d[x, x] -= r1
                    if i < k1 - 1:
                        d[x, (i + 1) * n2 + j] += r1
                    else:                                               # Stück fertig: Stufe m + 1, Station 1 neu bei 0
                        m1, m2 = form(m + 1)
                        ziel_j = j if m > 0 else 0                      # aus Stufe 0 beginnt Station 2 mit ihrer ersten Phase
                        hoch[x, 0 * m2 + ziel_j] += r1
                if m > 0:                                               # Station 2 arbeitet
                    d[x, x] -= r2
                    if j < k2 - 1:
                        d[x, i * n2 + (j + 1)] += r2
                    else:                                               # Stück geht ab: Stufe m - 1, Station 2 neu bei 0
                        m1, m2 = form(m - 1)
                        ziel_i = i if m < oben else 0                   # eine blockierte Station 1 beginnt neu
                        runter[x, ziel_i * m2 + 0] += r2
        diag.append(d)
        auf.append(hoch)
        ab.append(runter)
    return diag, auf, ab


def stationaer(b: int, k1: int, k2: int, mu1: float = 1.0, mu2: float = 1.0) -> list[np.ndarray]:
    """Stationäre Wahrscheinlichkeiten, je Stufe m ein Vektor."""
    if b < 0 or k1 < 1 or k2 < 1 or mu1 <= 0 or mu2 <= 0:
        raise ValueError("Ungültige Parameter")
    diag, auf, ab = _bloecke(b, k1, k2, mu1, mu2)
    oben = b + 2
    s = diag[oben]
    r = [None] * (oben + 1)
    for m in range(oben, 0, -1):
        r[m] = np.linalg.solve(-s.T, auf[m - 1].T).T
        s = diag[m - 1] + r[m] @ ab[m]
    # pi(0) * S(0) = 0 mit Normierung über alle Stufen
    gewicht = np.ones(diag[oben].shape[0])
    for m in range(oben, 0, -1):                                        # gewicht(m-1) = 1 + R(m) gewicht(m)
        gewicht = 1.0 + r[m] @ gewicht
    a = s.T.copy()
    a[-1] = gewicht
    rechts = np.zeros(s.shape[0])
    rechts[-1] = 1.0
    pi = [np.linalg.solve(a, rechts)]
    for m in range(1, oben + 1):
        pi.append(pi[-1] @ r[m])
    return pi


def durchsatz(b: int, k1: int, k2: int, mu1: float = 1.0, mu2: float = 1.0) -> float:
    """Stücke je Zeiteinheit: Rate der letzten Phase an Station 2 mal Wahrscheinlichkeit, in ihr zu sein."""
    pi = stationaer(b, k1, k2, mu1, mu2)
    letzte = sum(float(p.reshape(-1, k2)[:, k2 - 1].sum()) for p in pi[1:])
    return k2 * mu2 * letzte


def wirkungsgrad(b: int, k1: int, k2: int) -> float:
    """Für gleiche Mittel 1: der Durchsatz ist zugleich der Wirkungsgrad."""
    return durchsatz(b, k1, k2)


def formel_exponentiell(b: int, mu1: float = 1.0, mu2: float = 1.0) -> float:
    """Durchsatz bei Exponentialzeiten: M/M/1/K-Kette mit K = B + 2 (gleiche Raten: mu (B+2)/(B+3))."""
    k = b + 2
    if mu1 == mu2:
        return mu1 * k / (k + 1)
    rho = mu1 / mu2
    return mu1 * (1.0 - rho ** k) / (1.0 - rho ** (k + 1))
