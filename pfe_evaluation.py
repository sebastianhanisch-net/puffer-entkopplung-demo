"""Regeln, Urteile und die Tabellen der Experimente. Reine Funktionen: Sie bekommen die vorgerechneten Daten übergeben.

Verdikte sind Paare (Art, Text); die App ruft `getattr(st, Art)(Text)`. Die Schwellen stehen in pfe_constants und sind vorab
festgeschrieben (tests/hypothesen.py)."""

from dataclasses import dataclass

import pfe_constants as C
from pfe_faelle import ALLE_FAELLE, REGLER_ZUSTAENDE


# Wo die Faustregel genannt wird, steht ihre Ausnahme im selben Absatz.
AUSNAHME = "Ausnahme der Faustregel sind seltene lange Stillstände (Experimente 3 und 4)."


# ---------------------------------------------------------------------- Regeln und Urteile an Zahlen


def vorlauf_laenge(v_quer: float) -> tuple[int, int]:
    """(W, N): Vorlauf in der Größenordnung (97 V)² / V Stücke, auf Zehntausend aufgerundet, mindestens 20 000; N = 10 W."""
    roh = C.VORLAUF_FAKTOR * v_quer
    schritte = -int(-(roh - 1e-6) // C.VORLAUF_SCHRITT)
    w = max(C.VORLAUF_MIN, schritte * C.VORLAUF_SCHRITT)
    return w, C.LAENGE_JE_VORLAUF * w


def vorhersage(v_quer: float, ziel: float) -> float | None:
    """Faustregel B = Faktor * (V1 + V2) / 2; für 90 % gibt es keine."""
    faktor = C.REGEL_FAKTOR.get(ziel)
    return None if faktor is None else faktor * v_quer


def erlaubte_abweichung(vorher: float, ziel: float) -> float:
    plaetze, anteil = C.REGEL_TOLERANZ[ziel]
    return max(plaetze, anteil * vorher)


def passt(gemessen: int | None, vorher: float, ziel: float) -> bool:
    """Liegt das gemessene kleinste B in der Toleranz (Grenzen eingeschlossen)? None = über der Obergrenze: passt nicht."""
    return gemessen is not None and abs(gemessen - vorher) <= erlaubte_abweichung(vorher, ziel) + 1e-9


def viel_mehr(b: int, vergleich: int) -> bool:
    """Mindestens doppelt so viel Puffer und mindestens 3 Plätze mehr."""
    return b >= C.BRUCH_FAKTOR * vergleich and b - vergleich >= C.BRUCH_PLAETZE


def viel_weniger(b: int, vergleich: int) -> bool:
    """Höchstens halb so viel Puffer und mindestens 3 Plätze weniger."""
    return b * C.BRUCH_FAKTOR <= vergleich and vergleich - b >= C.BRUCH_PLAETZE


def genau_genug(verlust: float, fehler: float) -> bool:
    return fehler <= C.SE_ANTEIL_MAX * verlust


def mass_passt(e: float, fehler: float, exakt: float) -> bool:
    return abs(e - exakt) <= C.MASSPRUEFUNG_SE_FAKTOR * fehler + 1e-12


def exaktes_b_exponentiell(ziel_prozent: int) -> int:
    """Kleinstes B mit (B+2)/(B+3) >= Ziel, in ganzen Zahlen gerechnet (das Ziel wird bei B = 17 und 97 genau erreicht)."""
    b = 0
    while (b + 2) * 100 < ziel_prozent * (b + 3):
        b += 1
    return b


# ---------------------------------------------------------------------- Darstellung


def zahl(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def kurz(x: float) -> str:
    """Parameterwert ohne überflüssige Nullen, mit Dezimalkomma und echtem Minuszeichen."""
    return f"{x:g}".replace(".", ",").replace("-", "−")


def prozent(anteil: float, stellen: int = 1) -> str:
    return f"{zahl(100 * anteil, stellen)} %"


def prozent_spanne(anteile) -> str:
    """Ein Prozentwert oder „kleinster bis größter“, je nach gerundeter Anzeige."""
    unten, oben = prozent(min(anteile)), prozent(max(anteile))
    return unten if unten == oben else f"{unten[:-2]} bis {oben}"


def plaetze(n: int) -> str:
    return "1 Platz" if n == 1 else f"{n} Plätze"


def art_text(art: tuple) -> str:
    name = art[0]
    if name == "erlang":
        return "exponentiell (VK 1)" if art[1] == 1 else f"Erlang, VK {kurz(1 / art[1] ** 0.5)}"
    if name == "lognormal":
        return f"lognormal, VK {kurz(art[1])}"
    if name == "stillstand":
        return f"seltene Stillstände, VK {kurz(art[1])}, jede {round(1 / art[2])}. Bearbeitung"
    if name == "phasen":
        return f"Phasen, VK {kurz(art[1])}, q = {kurz(art[2])}"
    if name == "ar1":
        return f"AR(1), VK {kurz(art[1])}, φ = {kurz(art[2])}"
    raise ValueError(f"Unbekannte Art: {name}")


def variationskoeffizient_text(schluessel: str) -> str:
    """VK je Stück an Station 1 als Anzeige."""
    art = ALLE_FAELLE[schluessel][0]
    return kurz(1 / art[1] ** 0.5 if art[0] == "erlang" else art[1])


def fall_text(schluessel: str) -> str:
    """Beschreibung eines Falls; bei ungleichen Stationen beide."""
    a, b = ALLE_FAELLE[schluessel]
    return art_text(a) if a == b else f"Station 1 {art_text(a)}; Station 2 {art_text(b)}"


# ---------------------------------------------------------------------- Einstellungen


@dataclass(frozen=True, kw_only=True)
class Settings:
    verteilung: str = C.DEFAULT_VERTEILUNG
    evk: float = C.DEFAULT_EVK
    lvk: float = C.DEFAULT_LVK
    svk: float = C.DEFAULT_SVK
    sjede: int = C.DEFAULT_SJEDE
    pvk: float = C.DEFAULT_PVK
    pq: float = C.DEFAULT_PQ
    ar: str = C.DEFAULT_AR
    b: int = C.DEFAULT_B
    seed: int = C.DEFAULT_SEED


def zustand(s: Settings) -> str:
    """Der Fall, den die Regler beschreiben."""
    wahl = {"erlang": lambda: (s.evk,), "lognormal": lambda: (s.lvk,), "stillstand": lambda: (s.svk, s.sjede),
            "phasen": lambda: (s.pvk, s.pq), "ar1": lambda: C.AR_WAHL[s.ar]}[s.verteilung]()
    return REGLER_ZUSTAENDE[(s.verteilung, *wahl)]


def punkt_bei(eintrag: dict, b: int) -> dict:
    """Die Kennzahlen eines Reglerstands bei B (B muss auf dem Raster liegen)."""
    kurve = eintrag["kurve"]
    i = kurve["b"].index(b)
    return {feld: kurve[feld][i] for feld in ("e", "se", "blockiert", "wartet", "bestand")}


def schwelle(eintrag: dict, ziel: float) -> dict | None:
    return eintrag["schwellen"][f"{ziel:.2f}"]


def b_von(daten: dict, name: str, satz: int, ziel: float) -> int:
    """Kleinstes B eines vorab gerechneten Falls in einem Satz."""
    return schwelle(daten["faelle"][name][str(satz)], ziel)["b"]


def b_text(s: dict | None, ziel: float) -> str:
    """Anzeige eines kleinsten B: „≈“ bei 99 % immer und sonst bei knappen Schwellen."""
    if s is None:
        return f"über {C.OBERGRENZE_B}"
    return f"≈ {s['b']}" if ziel >= 0.99 or s["knapp"] else str(s["b"])


def beide_saetze(daten: dict, name: str, ziel: float) -> str:
    """„a / b“ für die Zufalls-Seeds 101 und 202."""
    return " / ".join(str(b_von(daten, name, satz, ziel)) for satz in C.SAETZE)


def anzahl_wort(werte) -> str:
    """Zählung je Satz in Worten: „keiner“, „nur einer“ oder die Zahl bzw. Spanne."""
    return {(0, 0): "keiner", (1, 1): "nur einer"}.get((min(werte), max(werte)), spanne(werte))


def spanne(werte) -> str:
    """Ein Wert oder „kleinster bis größter“."""
    unten, oben = min(werte), max(werte)
    return str(unten) if unten == oben else f"{unten} bis {oben}"


def ist_stillstand(name: str) -> bool:
    return any(art[0] == "stillstand" for art in ALLE_FAELLE[name])


def pruefstand(name: str) -> str:
    """Wie wurde die Faustregel an diesem Fall geprüft?"""
    if ist_stillstand(name):
        return "ausnahme"
    if name in C.VORAB_UNABHAENGIG:
        return "vorab_unabhaengig"
    if name in C.VORAB_LANGZEIT:
        return "vorab_langzeit"
    return "gezeigt"


PRUEFSTAND_TEXT = {
    "vorab_unabhaengig": ("Dieser Fall gehörte bei 95 % zu den vorab festgelegten Prüffällen (unabhängige Zeiten, dort ist V = VK²); "
                          "der Vergleich bei 99 % ist nur gezeigt."),
    "vorab_langzeit": "Dieser Fall gehörte zu den sieben gewählten neuen Fällen, an denen die Regel mit V vorab festgelegt geprüft wurde.",
    "gezeigt": "Dieser Fall war kein vorab festgelegter Prüffall der Faustregel; der Vergleich ist nur gezeigt.",
}


def regel_zeilen(eintrag: dict) -> list[dict]:
    """Je Ziel mit Faustregel: gemessenes B, Vorhersage, erlaubte Abweichung, passt."""
    zeilen = []
    for ziel in (0.95, 0.99):
        s = schwelle(eintrag, ziel)
        vorher = vorhersage(eintrag["v"], ziel)
        zeilen.append({"ziel": ziel, "schwelle": s, "vorhersage": vorher, "erlaubt": erlaubte_abweichung(vorher, ziel),
                       "passt": passt(None if s is None else s["b"], vorher, ziel)})
    return zeilen


def verdict_regel(name: str, eintrag: dict) -> tuple[str, str]:
    """Verdikt der Kernfrage: passt die Faustregel zur gewählten Linie?"""
    zeilen = regel_zeilen(eintrag)
    teile = []
    for z in zeilen:
        teile.append(f"bei {zahl(100 * z['ziel'], 0)} % gemessen {b_text(z['schwelle'], z['ziel'])}, Faustregel "
                     f"{zahl(z['vorhersage'])} (erlaubt ± {zahl(z['erlaubt'])}): **{'passt' if z['passt'] else 'passt nicht'}**")
    befund = "; ".join(teile) + "."
    stand = pruefstand(name)
    if stand == "ausnahme":
        return "warning", ("**Seltene lange Stillstände sind eine Ausnahme der Faustregel**, auch wenn sie bei einem einzelnen Ziel passen kann: "
                           + befund + f" Ohne Puffer liegt der Wirkungsgrad hier schon bei {prozent(punkt_bei(eintrag, 0)['e'])}.")
    zusatz = " " + PRUEFSTAND_TEXT[stand]
    if zeilen[0]["vorhersage"] < C.KLEINE_VORHERSAGE:
        zusatz += " Bei einer so kleinen Vorhersage ist die erlaubte Abweichung von 2 Plätzen weit; der Vergleich bei 95 % prüft hier wenig."
    if all(z["passt"] for z in zeilen):
        return "success", "Die Faustregel liegt hier bei beiden Zielen in der Toleranz: " + befund + zusatz + " " + AUSNAHME
    return "warning", ("Die Faustregel liegt hier **nicht** bei beiden Zielen in der Toleranz: " + befund
                       + " Eine Ursache dafür ist nicht gemessen." + zusatz + " " + AUSNAHME)


def satz_exakt_exponentiell(eintrag: dict) -> str:
    """Nur für exponentielle Zeiten: Hier ist die Kurve bekannt, und an den Zielen 95 und 99 % entscheidet der Messfehler."""
    messung = f"bei B = 17 gemessen {prozent(punkt_bei(eintrag, 17)['e'], 3)}"
    return (f"Bei exponentiellen Zeiten ist die Kurve exakt bekannt: Sie erreicht 95 % genau bei B = {exaktes_b_exponentiell(95)} "
            f"und 99 % genau bei B = {exaktes_b_exponentiell(99)}. Weil das Ziel dort genau getroffen wird, entscheidet der "
            f"Messfehler über das gemessene kleinste B ({schwelle(eintrag, 0.95)['b']} bzw. {schwelle(eintrag, 0.99)['b']}; "
            f"{messung}).")


# ---------------------------------------------------------------------- Experiment 1: die letzten Prozent


def zeilen_letzte_prozent(daten: dict) -> list[dict]:
    """Ziele 90, 95, 99 % für die lognormal verteilten Fälle, je „Satz 101 / Satz 202“."""
    return [{"fall": fall_text(n), **{f"{z:.2f}": beide_saetze(daten, n, z) for z in C.ZIELE}}
            for n in ("LN025", "LN05", "LN075", "LN1", "LN15", "LN2")]


def verdict_letzte_prozent() -> tuple[str, str]:
    b90, b95, b99 = (exaktes_b_exponentiell(p) for p in (90, 95, 99))
    return "info", (f"Exakt für exponentielle Zeiten: **{b90} Plätze für 90 %, {b95} für 95 %, {b99} für 99 %.** Von 95 % auf 99 % "
                    f"kommen {b99 - b95} Plätze dazu, von 90 % auf 95 % nur {b95 - b90}. Der Verlust ist hier genau 1/(B+3): Ein "
                    "Fünftel des Verlusts verlangt das Fünffache von B + 3.")


# ---------------------------------------------------------------------- Experiment 2: halbe Streuung, ein Viertel Puffer


def zeilen_unabhaengig(daten: dict) -> list[dict]:
    zeilen = []
    for name in C.VORAB_UNABHAENGIG:
        v = daten["faelle"][name][str(C.SAETZE[0])]["v"]
        vorher = vorhersage(v, 0.95)
        gemessen = [b_von(daten, name, s, 0.95) for s in C.SAETZE]
        zeilen.append({"name": name, "fall": fall_text(name), "v": v, "vorhersage": vorher,
                       "erlaubt": erlaubte_abweichung(vorher, 0.95), "gemessen": gemessen,
                       "passt": [passt(g, vorher, 0.95) for g in gemessen]})
    return zeilen


def verdict_unabhaengig(zeilen: list[dict]) -> tuple[str, str]:
    m = len(zeilen)
    treffer = [sum(z["passt"][i] for z in zeilen) for i in range(len(C.SAETZE))]
    um_eins = sum(z["vorhersage"] < 2 for z in zeilen)
    zaehlung = " und ".join(f"{k} von {m} (Zufalls-Seed {s})" for k, s in zip(treffer, C.SAETZE))
    text = (f"Bei 95 % liegen mit unabhängigen Zeiten **{zaehlung}** Fälle in der Toleranz von 2 Plätzen oder 25 % der Vorhersage. "
            f"Das prüft nicht überall gleich viel: Bei {um_eins} Fällen sagt die Regel nur rund 1 Platz voraus, dort wäre jedes B "
            "von 0 bis 3 durchgegangen. " + AUSNAHME)
    return ("success" if all(k == m for k in treffer) else "warning"), text


def zeilen_halbe_streuung(daten: dict) -> list[dict]:
    zeilen = []
    for klein, gross in C.HALBE_PAARE:
        for ziel in (0.95, 0.99):
            verh = [b_von(daten, gross, s, ziel) / b_von(daten, klein, s, ziel) for s in C.SAETZE]
            zeilen.append({"klein": klein, "gross": gross, "ziel": ziel, "b_klein": beide_saetze(daten, klein, ziel),
                           "b_gross": beide_saetze(daten, gross, ziel), "verhaeltnis": verh})
    return zeilen


def verdict_halbe_streuung(zeilen: list[dict]) -> tuple[str, str]:
    werte = {z: [x for zeile in zeilen if zeile["ziel"] == z for x in zeile["verhaeltnis"]] for z in (0.95, 0.99)}
    return "info", (f"Bei unabhängigen Zeiten heißt doppelter VK viermal so viel V. In den {len(C.HALBE_PAARE)} lognormalen Paaren ist der Bedarf beim doppelten VK "
                    f"das {zahl(min(werte[0.95]), 2)}- bis {zahl(max(werte[0.95]), 2)}-Fache bei 95 % und das "
                    f"{zahl(min(werte[0.99]), 2)}- bis {zahl(max(werte[0.99]), 2)}-Fache bei 99 % (beide Zufalls-Seeds). Umgekehrt "
                    "gelesen: halber VK, in diesen Paaren rund ein Viertel des Puffers. Für seltene lange Stillstände, die Ausnahme "
                    "der Faustregel, ist das nicht gesagt.")


# ---------------------------------------------------------------------- Experiment 3: gleiche Streuung je Stück


def zeilen_gleicher_vk(daten: dict) -> list[dict]:
    zeilen = []
    for name in C.GLEICHER_VK:
        ohne = [daten["faelle"][name][str(s)]["punkte"]["0"]["e"] for s in C.SAETZE]
        zeilen.append({"name": name, "fall": fall_text(name), "ohne": ohne,
                       **{f"{z:.2f}": beide_saetze(daten, name, z) for z in C.ZIELE}})
    return zeilen


def stillstand_anteile(daten: dict, ziel: float = 0.99) -> list[float]:
    """Bedarf jedes Stillstandsfalls durch den Bedarf der Lognormalverteilung mit gleichem VK, je Satz."""
    return [b_von(daten, n, s, ziel) / b_von(daten, ref, s, ziel) for n, ref in C.STILLSTAENDE for s in C.SAETZE]


def regel_treffer_stillstaende(daten: dict, ziel: float) -> list[int]:
    """Je Satz: Wie viele der vier Stillstandsfälle liegen mit der Faustregel in der Toleranz?"""
    return [sum(passt(b_von(daten, n, s, ziel), vorhersage(daten["faelle"][n][str(s)]["v"], ziel), ziel)
                for n, _ in C.STILLSTAENDE) for s in C.SAETZE]


def verdict_gleicher_vk(daten: dict) -> tuple[str, str]:
    phasen = [n for n in C.GLEICHER_VK if n.startswith("PH")]
    ohne = [daten["faelle"][n][str(s)]["punkte"]["0"]["e"] for n in phasen for s in C.SAETZE]
    b95 = {n: [b_von(daten, n, s, 0.95) for s in C.SAETZE] for n in C.GLEICHER_VK}
    still = [x for n in C.GLEICHER_VK if n.startswith("ST") for x in b95[n]]
    text = (f"Alle sechs Kurven haben denselben VK 0,5 je Stück. Für 95 % braucht die unabhängige Lognormalverteilung "
            f"{spanne(b95['LN05'])} Plätze, die Phasen brauchen "
            + ", ".join(spanne(b95[n]) for n in phasen)
            + f" (kurz, mittel, lang), die seltenen Stillstände {spanne(still)}. **Der VK je Stück legt den Bedarf also nicht fest.** "
            f"Ohne Puffer liegen die drei Phasenfälle aufeinander ({prozent_spanne(ohne)}): Bei B = 0 zählt "
            "nur die Verteilung je Stück, nicht die Reihenfolge.")
    return "warning", text


def verdict_stillstaende(daten: dict) -> tuple[str, str]:
    """Ein Absatz: der Befund zu den Stillständen bei 95 % und im selben Absatz der zum Ziel 99 %."""
    anteile = stillstand_anteile(daten)
    gegen = [f"{spanne([b_von(daten, n, s, 0.95) for s in C.SAETZE])} statt {spanne([b_von(daten, r, s, 0.95) for s in C.SAETZE])}"
             for n, r in C.STILLSTAENDE]
    return "info", ("**Bei den seltenen Stillständen hängt der Unterschied am Ziel.** Für 95 % stehen die vier Stillstandsfälle "
                    "(in dieser Reihenfolge VK 0,5 jede 50. und jede 200., VK 1 jede 50. und jede 200.) gegen die Lognormalverteilung "
                    f"mit gleichem VK bei {'; '.join(gegen)} Plätzen; bei VK 1, jede 50., ist das mehr als die Hälfte. Beim Ziel 99 % "
                    f"ist der Abstand im Verhältnis viel kleiner (in Plätzen nicht überall): Sie brauchen {zahl(100 * min(anteile), 0)} bis {zahl(100 * max(anteile), 0)} % "
                    "des Puffers der Lognormalverteilung (beide Zufalls-Seeds).")


# ---------------------------------------------------------------------- Experiment 4: die Streuung über viele Stücke


def zeilen_langzeit(daten: dict) -> list[dict]:
    zeilen = []
    for name in C.VORAB_LANGZEIT:
        e = daten["faelle"][name][str(C.SAETZE[0])]
        zeile = {"name": name, "fall": fall_text(name), "vk2": e["vk2"], "v": e["v"]}
        for ziel in (0.95, 0.99):
            vorher = vorhersage(e["v"], ziel)
            gemessen = [b_von(daten, name, s, ziel) for s in C.SAETZE]
            zeile[ziel] = {"vorhersage": vorher, "gemessen": gemessen, "passt": [passt(g, vorher, ziel) for g in gemessen],
                           "passt_vk2": [passt(g, vorhersage(e["vk2"], ziel), ziel) for g in gemessen]}
        zeilen.append(zeile)
    return zeilen


def verdict_langzeit(zeilen: list[dict], daten: dict) -> tuple[str, str]:
    m = len(zeilen)
    teile, alle = [], True
    for ziel in (0.95, 0.99):
        treffer = [sum(z[ziel]["passt"][i] for z in zeilen) for i in range(len(C.SAETZE))]
        alle &= all(k == m for k in treffer)
        teile.append(f"bei {zahl(100 * ziel, 0)} % " + " und ".join(f"{k} von {m}" for k in treffer))
    still95, still99 = (regel_treffer_stillstaende(daten, z) for z in (0.95, 0.99))
    text = (f"An den {m} gewählten neuen Fällen mit Phasen und AR(1) liegt die Regel mit der Langzeit-Streuung V in der Toleranz: "
            f"{teile[0]}, {teile[1]} (Zufalls-Seeds 101 und 202). **Ausnahme sind seltene lange Stillstände:** Dort ist V = VK², "
            f"und in der Toleranz liegt von den vier Stillstandsfällen bei 95 % {anzahl_wort(still95)}, bei 99 % "
            f"{anzahl_wort(still99)}.")
    return ("success" if alle else "warning"), text


def verdict_vk2(zeilen: list[dict]) -> tuple[str, str]:
    m = len(zeilen)
    treffer = {z: [sum(zeile[z]["passt_vk2"][i] for zeile in zeilen) for i in range(len(C.SAETZE))] for z in (0.95, 0.99)}
    unter = [sum(zeile[0.95]["gemessen"][i] < zeile[0.95]["vorhersage"] for zeile in zeilen) for i in range(len(C.SAETZE))]
    return "info", (f"Zur Einordnung, nicht vorab festgelegt: Mit dem VK² je Stück statt V läge von denselben {m} Fällen in der "
                    f"Toleranz bei 95 % {anzahl_wort(treffer[0.95])}, bei 99 % {anzahl_wort(treffer[0.99])}. Und bei 95 % liegt das "
                    f"gemessene B in {spanne(unter)} von {m} Fällen unter der Vorhersage mit V (Ausnahme der Faustregel selbst: seltene "
                    "lange Stillstände).")


# ---------------------------------------------------------------------- Sätze zur Primäransicht


def satz_gewaehltes_b(b: int, p: dict) -> str:
    """Ein Satz zum gewählten B: Verlust gegen die ungestörten Einzelstationen."""
    return (f"Mit {plaetze(b)} schafft die Linie {prozent(p['e'])} dessen, was die Stationen im Mittel einzeln schaffen; "
            f"der Verlust ist {prozent(1 - p['e'])}.")
