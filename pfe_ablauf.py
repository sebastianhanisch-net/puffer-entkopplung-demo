"""Das live gerechnete Ablaufbild: die ersten Stücke eines Laufs mit dem Zufalls-Seed des Reglers."""

from dataclasses import dataclass

import numpy as np

import pfe_linie as linie
import pfe_pruefer
import pfe_zufall as zufall

ARBEITET, BLOCKIERT, WARTET = "arbeitet", "blockiert", "wartet"
STATION1, STATION2 = "Station 1 (Kran)", "Station 2 (Stapelgerät)"


@dataclass(frozen=True)
class Ablauf:
    verlauf: linie.Verlauf        # eine Wiederholung, Zeiten in Ticks
    s1: np.ndarray
    s2: np.ndarray
    ende: float                   # Ende des Bildes in Zeiteinheiten
    abschnitte: tuple             # (Station, Zustand, Stück ab 1, Beginn, Ende) in Zeiteinheiten
    puffer_zeit: tuple            # Zeitpunkte, ab denen der Bestand gilt
    puffer_stand: tuple
    verletzungen: tuple           # Befund des unabhängigen Prüfers


def abschnitte(v: linie.Verlauf, ende_ticks: int) -> tuple:
    """Zustände beider Stationen von 0 bis `ende_ticks`; Abschnitte der Länge 0 fallen weg."""
    roh = []
    frei1 = frei2 = 0
    for i in range(len(v.ende2)):
        fertig, ab, beginn, ende = (int(f[i]) for f in (v.fertig1, v.verlassen1, v.beginn2, v.ende2))
        roh += [(STATION1, ARBEITET, i + 1, frei1, fertig), (STATION1, BLOCKIERT, i + 1, fertig, ab),
                (STATION2, WARTET, i + 1, frei2, beginn), (STATION2, ARBEITET, i + 1, beginn, ende)]
        frei1, frei2 = ab, ende
    return tuple((s, z, n, a / zufall.TICKS, min(e, ende_ticks) / zufall.TICKS)
                 for s, z, n, a, e in roh if min(e, ende_ticks) > a)


def pufferstand(v: linie.Verlauf, ende_ticks: int) -> tuple[tuple, tuple]:
    """Treppe des Bestands von 0 bis `ende_ticks`, je Zeitpunkt nach allen Ereignissen dieses Zeitpunkts."""
    aenderung: dict[int, int] = {}
    for ab, beginn in zip(v.verlassen1.tolist(), v.beginn2.tolist()):
        aenderung[ab] = aenderung.get(ab, 0) + 1
        aenderung[beginn] = aenderung.get(beginn, 0) - 1
    zeiten, staende, stand = [0.0], [0], 0
    for t in sorted(aenderung):
        if t > ende_ticks:
            break
        stand += aenderung[t]
        if stand != staende[-1]:
            zeiten.append(t / zufall.TICKS)
            staende.append(stand)
    if zeiten[-1] < ende_ticks / zufall.TICKS:
        zeiten.append(ende_ticks / zufall.TICKS)
        staende.append(staende[-1])
    return tuple(zeiten), tuple(staende)


def ablauf(fall: tuple, seed: int, b: int, stuecke: int) -> Ablauf:
    """Die ersten `stuecke` Stücke. Das Bild endet, wenn das letzte davon Station 1 verlassen hat und Station 2 so weit
    ist: bis dahin sind beide Stationen vollständig dargestellt."""
    s1 = zufall.ziehe(fall[0], seed, 1, stuecke, 1)[:, 0]
    s2 = zufall.ziehe(fall[1], seed, 2, stuecke, 1)[:, 0]
    v = linie.verlauf(s1, s2, b)
    ende_ticks = int(min(v.verlassen1[-1], v.ende2[-1]))
    zeiten, staende = pufferstand(v, ende_ticks)
    befund = pfe_pruefer.pruefe_verlauf(v.fertig1, v.verlassen1, v.beginn2, v.ende2, s1, s2, b)
    return Ablauf(v, s1, s2, ende_ticks / zufall.TICKS, abschnitte(v, ende_ticks), zeiten, staende, tuple(befund))
