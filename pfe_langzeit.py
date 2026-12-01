"""Langzeit-Streuung je Stück, aus den Parametern gerechnet (nicht aus Läufen geschätzt).

V = Var S + 2 * Summe der Autokovarianzen zu allen späteren Zeiten derselben Station; alle Zeiten haben Mittel 1.
Bei unabhängigen Zeiten ist V = c² (c = Variationskoeffizient). `v_aus_bloecken` misst V zur Kontrolle aus Blocksummen.
"""

import numpy as np

from pfe_rng import exact_log
from pfe_zufall import vexp

ABBRUCH = 1e-15
GLIEDER_MAX = 200_000


def variationskoeffizient(art: tuple) -> float:
    """VK der Zeit je Stück (ohne Rücksicht auf die Reihenfolge)."""
    if art[0] == "erlang":
        return float(1.0 / np.sqrt(art[1]))
    return float(art[1])


def autokovarianz(art: tuple, abstand: int) -> float:
    """Kovarianz zweier Zeiten derselben Station im Abstand `abstand` >= 1."""
    if abstand < 1:
        raise ValueError("Abstand ab 1")
    name = art[0]
    if name in ("erlang", "lognormal", "stillstand"):
        return 0.0
    if name == "phasen":
        q, delta = art[2], art[3]
        return delta * delta * (1.0 - 2.0 * q) ** abstand
    if name == "ar1":
        c, phi = art[1], art[2]
        v = exact_log(1.0 + c * c)
        return float(vexp(v * phi ** abstand)) - 1.0
    raise ValueError(f"Unbekannte Art: {name}")


def langzeit_v(art: tuple) -> float:
    """V einer Station. Phasen in geschlossener Form: c² + delta² (1 - 2q) / q; AR(1) als Reihe bis zum Abklingen."""
    name = art[0]
    c = variationskoeffizient(art)
    if name == "erlang":
        return 1.0 / art[1]
    if name in ("lognormal", "stillstand"):
        return c * c
    if name == "phasen":
        q, delta = art[2], art[3]
        return c * c + delta * delta * (1.0 - 2.0 * q) / q
    if name == "ar1":
        summe = 0.0
        for k in range(1, GLIEDER_MAX):
            glied = autokovarianz(art, k)
            summe += glied
            if abs(glied) < ABBRUCH:
                return c * c + 2.0 * summe
        raise ValueError("Die Reihe klingt zu langsam ab")
    raise ValueError(f"Unbekannte Art: {name}")


def v_mittel(fall: tuple) -> float:
    """(V1 + V2) / 2 für die beiden Stationen."""
    return (langzeit_v(fall[0]) + langzeit_v(fall[1])) / 2.0


def vk2_mittel(fall: tuple) -> float:
    return (variationskoeffizient(fall[0]) ** 2 + variationskoeffizient(fall[1]) ** 2) / 2.0


def v_aus_bloecken(zeiten: np.ndarray, blocklaenge: int = 2000) -> float:
    """Schätzung aus Blocksummen: Varianz der Summe von `blocklaenge` Zeiten (um blocklaenge * 1) durch die Blocklänge.

    `zeiten` in Zeiteinheiten, Form (Stücke,) oder (Stücke, Wiederholungen). Bei endlicher Blocklänge bleibt eine kleine
    Verzerrung der Größe 2 * Summe(k * Autokovarianz(k)) / blocklaenge."""
    bloecke = zeiten.shape[0] // blocklaenge
    if bloecke < 2:
        raise ValueError("Mindestens zwei Blöcke")
    teil = zeiten[: bloecke * blocklaenge]
    summen = teil.reshape((bloecke, blocklaenge) + teil.shape[1:]).sum(axis=1)
    return float(((summen - summen.mean()) ** 2).sum() / (summen.size - 1) / blocklaenge)
