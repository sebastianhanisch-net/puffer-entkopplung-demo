"""Zwei gesättigte Stationen mit B Pufferplätzen dazwischen, Blockieren nach der Bedienung.

Stück n (ab 0) an den Stationen 1 und 2, Zeiten in ganzen Ticks:
    fertig1(n)  = D1(n-1) + S1(n)                    Station 1 hat Stück n fertig
    D1(n)       = max(fertig1(n), D2(n-B-1))         Stück n verlässt Station 1 (in den Puffer oder an Station 2)
    beginn2(n)  = max(D1(n), D2(n-1))                Station 2 beginnt
    D2(n)       = beginn2(n) + S2(n)                 Station 2 ist fertig, das Stück geht ab
D mit negativem Index ist 0. B zählt nur die Plätze zwischen den Stationen. B = 0 heißt Übergabe von Hand zu Hand:
beide Stationen dürfen vorher gleichzeitig arbeiten.

Je Station eine Regel je Funktion; Zeiten als Feld mit Form (Stücke,) oder (Stücke, Wiederholungen).

Wirkungsgrad je Wiederholung über die Stücke W ... N-1:
    X = (N - W) / (D2(N-1) - D2(W-1)),  X_i = (N - W) / Summe der Zeiten von Station i im selben Fenster,
    E = X / ((X_1 + X_2) / 2).
"""

from dataclasses import dataclass

import numpy as np

BLOCK_AB = 24      # ab dieser Blocklänge B + 1 wird blockweise gerechnet, darunter Stück für Stück


# ---------------------------------------------------------------------- Regeln


def verlassen_station1(fertig1, platz_frei):
    """Station 1 gibt das Stück ab, sobald es fertig ist und Stück n-B-1 Station 2 verlassen hat (sonst ist sie blockiert)."""
    return np.maximum(fertig1, platz_frei)


def beginn_station2(da, station2_frei):
    """Station 2 beginnt, sobald das Stück da ist und sie das vorige beendet hat (sonst wartet sie)."""
    return np.maximum(da, station2_frei)


def _pruefe(s1, s2, b):
    if s1.shape != s2.shape or s1.shape[0] == 0:
        raise ValueError("s1 und s2 brauchen dieselbe Form und mindestens ein Stück")
    if b < 0:
        raise ValueError("B darf nicht negativ sein")


# ---------------------------------------------------------------------- voller Verlauf (lesbare Fassung)


@dataclass(frozen=True)
class Verlauf:
    """Alle Zeitpunkte in Ticks; die letzten drei Felder sind je Wiederholung Summen über den ganzen Lauf."""
    fertig1: np.ndarray          # Zeitpunkt „fertig an Station 1“
    verlassen1: np.ndarray       # Zeitpunkt „verlässt Station 1“ (D1)
    beginn2: np.ndarray          # Beginn an Station 2
    ende2: np.ndarray            # Ende an Station 2 (D2)
    blockierzeit: np.ndarray     # Summe verlassen1 - fertig1 (Station 1 blockiert)
    wartezeit: np.ndarray        # Summe beginn2(n) - ende2(n-1), einschließlich des Wartens auf das erste Stück
    bestandsintegral: np.ndarray  # Integral des Pufferbestands über die Zeit = Summe beginn2 - verlassen1 (Stück-Ticks)


def verlauf(s1: np.ndarray, s2: np.ndarray, b: int) -> Verlauf:
    _pruefe(s1, s2, b)
    fertig1 = np.zeros(s1.shape, dtype=np.int64)
    d1 = np.zeros(s1.shape, dtype=np.int64)
    a2 = np.zeros(s1.shape, dtype=np.int64)
    d2 = np.zeros(s1.shape, dtype=np.int64)
    null = np.zeros(s1.shape[1:], dtype=np.int64)
    for n in range(s1.shape[0]):
        fertig1[n] = (d1[n - 1] if n >= 1 else null) + s1[n]
        d1[n] = verlassen_station1(fertig1[n], d2[n - b - 1] if n >= b + 1 else null)
        a2[n] = beginn_station2(d1[n], d2[n - 1] if n >= 1 else null)
        d2[n] = a2[n] + s2[n]
    vorher = np.concatenate([null[None], d2[:-1]])
    return Verlauf(fertig1, d1, a2, d2, (d1 - fertig1).sum(axis=0), (a2 - vorher).sum(axis=0), (a2 - d1).sum(axis=0))


# ---------------------------------------------------------------------- schnelle Fassung: nur das Messfenster


@dataclass(frozen=True)
class Fenster:
    """Messfenster über die Stücke W ... N-1, je Wiederholung."""
    stueck: int                   # N - W
    dauer1: np.ndarray            # D1(N-1) - D1(W-1)
    dauer2: np.ndarray            # D2(N-1) - D2(W-1)
    arbeit1: np.ndarray           # Summe S1 im Fenster
    arbeit2: np.ndarray           # Summe S2 im Fenster
    aufenthalt: np.ndarray        # Summe D2(n) - D1(n) über die Fensterstücke (in Puffer und Station 2)

    def wirkungsgrad(self) -> np.ndarray:
        x = self.stueck / self.dauer2
        x1, x2 = self.stueck / self.arbeit1, self.stueck / self.arbeit2
        return x / ((x1 + x2) / 2.0)

    def blockiert_anteil(self) -> np.ndarray:
        """Anteil der Zeit, in der Station 1 blockiert ist."""
        return (self.dauer1 - self.arbeit1) / self.dauer1

    def wartet_anteil(self) -> np.ndarray:
        """Anteil der Zeit, in der Station 2 auf ein Stück wartet."""
        return (self.dauer2 - self.arbeit2) / self.dauer2

    def bestand(self) -> np.ndarray:
        """Mittlerer Bestand im Puffer (Little: Summe der Liegezeiten durch die Dauer des Fensters)."""
        return (self.aufenthalt - self.arbeit2) / self.dauer2


def _stueckweise(s1, s2, b, w):
    """Stück für Stück; gespeichert werden nur die letzten B+1 Zeitpunkte D2."""
    n, r = s1.shape
    ring = np.zeros((b + 1, r), dtype=np.int64)      # ring[i % (b+1)] enthält vor dem Überschreiben D2(i-b-1)
    a1 = np.zeros(r, dtype=np.int64)
    a2 = np.zeros(r, dtype=np.int64)
    aufenthalt = np.zeros(r, dtype=np.int64)
    start1 = start2 = None
    for i in range(n):
        platz = ring[i % (b + 1)]                    # in den ersten b+1 Schritten noch 0
        a1 += s1[i]
        np.maximum(a1, platz, out=a1)
        np.maximum(a2, a1, out=a2)
        a2 += s2[i]
        platz[:] = a2
        if i >= w:
            aufenthalt += a2 - a1
        elif i == w - 1:
            start1, start2 = a1.copy(), a2.copy()
    return start1, a1, start2, a2, aufenthalt


def _blockweise(s1, s2, b, w):
    """In Blöcken der Länge B+1: dort stehen alle D2(n-B-1) aus dem vorigen Block schon fest.

    Aus D(n) = max(D(n-1) + s(n), c(n)) folgt mit P(n) = Summe der s im Block:
    D(n) = P(n) + max(D(vor dem Block), max über k <= n von c(k) - P(k)). Ganzzahlig, also ohne Rundung."""
    n, r = s1.shape
    laenge = b + 1
    vorblock = np.zeros((laenge, r), dtype=np.int64)  # D2 des vorigen Blocks; vor dem ersten Block 0
    a1 = np.zeros(r, dtype=np.int64)
    a2 = np.zeros(r, dtype=np.int64)
    aufenthalt = np.zeros(r, dtype=np.int64)
    start1 = start2 = None
    for i0 in range(0, n, laenge):
        i1 = min(i0 + laenge, n)
        p = np.cumsum(s1[i0:i1], axis=0)
        d1 = vorblock[: i1 - i0] - p
        np.maximum.accumulate(d1, axis=0, out=d1)
        np.maximum(d1, a1, out=d1)
        d1 += p
        teil2 = s2[i0:i1]
        q = np.cumsum(teil2, axis=0)
        d2 = d1 + teil2
        d2 -= q                                       # c(k) - Q(k) mit c(k) = D1(k) + S2(k)
        np.maximum.accumulate(d2, axis=0, out=d2)
        np.maximum(d2, a2, out=d2)
        d2 += q
        a1, a2 = d1[-1], d2[-1]
        if i0 <= w - 1 < i1:
            start1, start2 = d1[w - 1 - i0].copy(), d2[w - 1 - i0].copy()
        ab = max(w - i0, 0)
        if ab < i1 - i0:
            aufenthalt += (d2[ab:] - d1[ab:]).sum(axis=0)
        vorblock = d2
    return start1, a1.copy(), start2, a2.copy(), aufenthalt


def fenster(s1: np.ndarray, s2: np.ndarray, b: int, w: int, verfahren: str | None = None) -> Fenster:
    """Messfenster nach dem Vorlauf w (1 <= w < N). `verfahren` erzwingt „stueck“ oder „block“ (beide ganzzahlig gleich)."""
    _pruefe(s1, s2, b)
    if s1.ndim == 1:
        s1, s2 = s1[:, None], s2[:, None]
    n = s1.shape[0]
    if not 1 <= w < n:
        raise ValueError("Der Vorlauf muss zwischen 1 und N - 1 liegen")
    b = min(b, n)                                     # mehr Plätze als Stücke wirken nicht
    if verfahren is None:
        verfahren = "block" if b + 1 >= BLOCK_AB else "stueck"
    kern = {"stueck": _stueckweise, "block": _blockweise}[verfahren]
    start1, ende1, start2, ende2, aufenthalt = kern(s1, s2, b, w)
    return Fenster(n - w, ende1 - start1, ende2 - start2, s1[w:].sum(axis=0), s2[w:].sum(axis=0), aufenthalt)


def mittel_und_fehler(werte: np.ndarray) -> tuple[float, float]:
    """(Mittel über die Wiederholungen, Standardfehler des Mittels); bei einer Wiederholung ist der Fehler nicht bestimmt."""
    r = len(werte)
    if r < 2:
        return float(werte[0]), float("nan")
    return float(np.mean(werte)), float(np.std(werte, ddof=1) / np.sqrt(r))


# ---------------------------------------------------------------------- kleinstes B


class UeberDerGrenze(ValueError):
    """Auch an der Obergrenze wird das Ziel nicht erreicht."""


def kleinstes_b(wert, ziel: float, grenze: int = 3000) -> int:
    """Kleinstes B in 0 ... grenze mit wert(B) >= ziel: verdoppeln, dann halbieren. `wert` muss mit B (im Wesentlichen) steigen.

    Die Obergrenze selbst wird geprüft. Ergebnis B* erfüllt wert(B*) >= ziel und, falls B* > 0, wert(B* - 1) < ziel."""
    if wert(0) >= ziel:
        return 0
    unten, oben = 0, min(1, grenze)
    while wert(oben) < ziel:
        if oben >= grenze:
            raise UeberDerGrenze(f"Ziel {ziel} auch mit B = {grenze} nicht erreicht")
        unten, oben = oben, min(oben * 2, grenze)
    while oben - unten > 1:
        mitte = (unten + oben) // 2
        if wert(mitte) >= ziel:
            oben = mitte
        else:
            unten = mitte
    return oben
