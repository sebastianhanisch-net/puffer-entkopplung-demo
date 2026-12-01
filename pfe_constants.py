"""Konstanten: Messung und Urteile (vorab festgeschrieben, siehe tests/hypothesen.py), Regler, Presets, Farben, Annahmentext."""

from pfe_faelle import KURVEN_B

# ---------------------------------------------------------------------- Messung und Urteile
SAETZE = (101, 202)                  # die beiden Sätze Zufalls-Seeds
WIEDERHOLUNGEN = 50
VORLAUF_MIN, VORLAUF_SCHRITT, VORLAUF_FAKTOR = 20_000, 10_000, 9409       # 9409 = 97²
LAENGE_JE_VORLAUF = 10               # N = 10 W
OBERGRENZE_B = 3000
ZIELE = (0.90, 0.95, 0.99)
SE_ANTEIL_MAX = 0.10                 # Standardfehler des Verlusts höchstens 10 % des Verlusts
MASSPRUEFUNG_B = (17, 97)
MASSPRUEFUNG_SE_FAKTOR = 3.0
REGEL_FAKTOR = {0.95: 17, 0.99: 97}
REGEL_TOLERANZ = {0.95: (2.0, 0.25), 0.99: (3.0, 0.15)}                 # (Plätze, Anteil der Vorhersage)
BRUCH_FAKTOR, BRUCH_PLAETZE = 2.0, 3
KLEINE_VORHERSAGE = 3.0              # darunter ist die Toleranz von 2 Plätzen im Verhältnis weit

# Fälle, an denen die Faustregel vorab festgelegt geprüft wurde
VORAB_UNABHAENGIG = ("E4", "E16", "EXP", "LN025", "LN05", "LN1", "LN15", "LN075", "LN2", "LN05_LN15", "EXP_E16", "E16_EXP")
VORAB_LANGZEIT = ("M1", "M2", "M3", "M4", "M5", "M6", "M7")
STILLSTAENDE = (("ST05_50", "LN05"), ("ST05_200", "LN05"), ("ST1_50", "LN1"), ("ST1_200", "LN1"))   # (Fall, Vergleich)
# Experiment 2: Paare „halbe Streuung“ (VK halbiert) aus den unabhängig lognormalen Fällen
HALBE_PAARE = (("LN025", "LN05"), ("LN05", "LN1"), ("LN075", "LN15"), ("LN1", "LN2"))
# Experiment 3: gleicher VK je Stück 0,5
GLEICHER_VK = ("LN05", "PH05_Q02", "PH05_Q005", "PH05_Q002", "ST05_50", "ST05_200")

# ---------------------------------------------------------------------- Regler
VERTEILUNGEN = {
    "erlang": "Erlang (VK 1 = exponentiell)",
    "lognormal": "Lognormal",
    "stillstand": "Seltene lange Stillstände",
    "phasen": "Phasen: schnell und langsam",
    "ar1": "Gleitende Korrelation (AR(1))",
}
ERLANG_VK = (1.0, 0.5, 0.25)
LOGNORMAL_VK = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0)
STILLSTAND_VK = (0.5, 1.0)
STILLSTAND_JEDE = (50, 200)
PHASEN_VK = (0.5, 1.0)
PHASEN_Q = (0.2, 0.05, 0.02)
PHASEN_NAMEN = {0.2: "kurze Phasen (q = 0,2)", 0.05: "mittlere Phasen (q = 0,05)", 0.02: "lange Phasen (q = 0,02)"}
AR_WAHL = {"05_n06": (0.5, -0.6), "05_p08": (0.5, 0.8), "05_p095": (0.5, 0.95), "1_n06": (1.0, -0.6), "1_p08": (1.0, 0.8)}
B_RASTER = KURVEN_B
SEED_MAX = 999999
DEFAULT_VERTEILUNG, DEFAULT_EVK, DEFAULT_LVK, DEFAULT_SVK, DEFAULT_SJEDE = "erlang", 1.0, 0.5, 0.5, 50
DEFAULT_PVK, DEFAULT_PQ, DEFAULT_AR, DEFAULT_B, DEFAULT_SEED = 0.5, 0.05, "1_n06", 17, 1
ABLAUF_STUECKE = 60

# ---------------------------------------------------------------------- Presets (Kriterien: tests/preset_kriterien.py)
PRESETS = {
    "Die letzten Prozent": {"verteilung": "erlang", "evk": 1.0, "b": 17, "seed": 1},
    "Halbe Streuung": {"verteilung": "lognormal", "lvk": 0.5, "b": 4, "seed": 1},
    "Gleiche Streuung, Phasen": {"verteilung": "phasen", "pvk": 0.5, "pq": 0.05, "b": 4, "seed": 1},
    "Seltene Stillstände": {"verteilung": "stillstand", "svk": 0.5, "sjede": 50, "b": 0, "seed": 1},
    "Im Wechsel": {"verteilung": "ar1", "ar": "1_n06", "b": 11, "seed": 1},
}
PRESET_HELP = {
    "Die letzten Prozent": "Exponentielle Zeiten (VK 1) mit 17 Pufferplätzen. Der Abschnitt zur Kernfrage zeigt, wie viele Plätze 99 % verlangen.",
    "Halbe Streuung": "Lognormal verteilte Zeiten mit VK 0,5 und 4 Pufferplätzen.",
    "Gleiche Streuung, Phasen": "Wieder VK 0,5 je Stück und 4 Pufferplätze, aber mit schnellen und langsamen Phasen.",
    "Seltene Stillstände": "Im Mittel jede 50. Bearbeitung hat einen langen Stillstand (VK 0,5). Kein Pufferplatz.",
    "Im Wechsel": "Auf eine lange Zeit folgt eher eine kurze (AR(1), φ = −0,6, VK 1), 11 Pufferplätze.",
}

# ---------------------------------------------------------------------- Farben
FARBE_ARBEITET = "#2F6B65"
FARBE_BLOCKIERT = "#C2512F"
FARBE_WARTET = "#BDBDBD"
FARBE_PUFFER = "#4c78a8"
FARBE_ZIEL = "rgba(120,120,120,0.7)"
LINIENFARBEN = ("#4c78a8", "#f2a93b", "#d1495b", "#7b3294", "#2F6B65", "#8c8c8c")

# ---------------------------------------------------------------------- Annahmen (wortgleich in der README, tests/test_claims.py)
ANNAHMEN_MARKDOWN = """**Annahmen** (alle Anlagenwerte sind angenommen, an keinem Betrieb gemessen):
* Zwei Stationen hintereinander. Station 1 hat immer ein nächstes Stück, Station 2 gibt jedes fertige Stück sofort ab.
* B zählt nur die Pufferplätze zwischen den Stationen, nicht die Plätze in den Stationen. Blockieren nach der Bedienung: Station 1 behält ein fertiges Stück, bis Station 2 oder ein Pufferplatz es nimmt. B = 0 heißt Übergabe von Hand zu Hand; beide Stationen dürfen vorher gleichzeitig arbeiten. Übergabe und Transport kosten keine Zeit.
* Beide Stationen haben im Mittel dieselbe Bearbeitungsdauer 1 (Zeiteinheit: eine mittlere Bearbeitung) und sind voneinander unabhängig. An den Reglern haben beide dieselbe Verteilung; ungleiche Verteilungen kommen nur in den Experimenten 2 und 4 vor.
* Erlang: Summe aus 1, 4 oder 16 Exponentialzeiten. Lognormal: unabhängige Zeiten. Seltene Stillstände: ein fester Anteil, dazu mit Wahrscheinlichkeit 1/50 oder 1/200 je Bearbeitung ein exponentiell verteilter Stillstand. Phasen: schnelle und langsame Phase mit mittlerer Dauer 0,6 und 1,4, Wechsel mit Wahrscheinlichkeit q je Stück, darin lognormales Rauschen. Gleitende Korrelation: der Logarithmus der Zeit folgt einem AR(1) mit Koeffizient φ.

**Grenzen:**
* Nicht betrachtet: mehr als zwei Stationen, ungleiche mittlere Dauern, voneinander abhängige Stationen, andere Blockierarten, Stillstände nach Uhrzeit, Kosten. Nichts davon ist auf ein Terminal übertragen.
* Die Faustregel B ≈ 17 · (V1 + V2) / 2 für 95 % und 97 · (V1 + V2) / 2 für 99 % ist eine Messung an diesem Modell, kein Beweis. Gefunden wurde sie in früheren Läufen mit einem anderen Zufallsgenerator; 9 der 12 Fälle mit unabhängigen Zeiten kamen dort schon in gleicher oder entsprechender Form vor (neu: lognormal VK 0,75, VK 2 und das Paar 0,5 / 1,5), die sieben Fälle zu Phasen und AR(1) nicht. Vorab festgelegt geprüft wurde sie bei 95 % an 12 Fällen mit unabhängigen Zeiten sowie bei 95 % und 99 % an 7 gewählten neuen Fällen mit Phasen und AR(1). Seltene lange Stillstände sind eine Ausnahme: Bei 95 % liegt keiner der vier Stillstandsfälle in der Toleranz, bei 99 % nur einer von vier (ein weiterer verfehlt die Toleranz um weniger als einen Platz).

**Bekannte Probleme und Unsicherheiten:**
* Die Kennzahlen sind Messwerte aus 50 Wiederholungen eines langen Laufs. Nahe 99 % ist die Kurve flach, und das kleinste B ist dort nur ungefähr bestimmt: In den vorab festgelegten Läufen liegen die beiden Zufalls-Seeds beim Ziel 95 % höchstens 1 Platz auseinander, beim Ziel 99 % bis zu 25 Plätze und bis zu 5,8 %. In 70 von 156 Schwellen liegt der Wirkungsgrad (bei B oder B − 1) weniger als zwei Standardfehler vom Ziel entfernt. Bei Exponentialzeiten erreicht die exakte Kurve 95 % genau bei B = 17 und 99 % genau bei B = 97; gemessen wurden mit dem Zufalls-Seed 101 18 und 100 Plätze.
* Das Ablaufbild zeigt nur die ersten 60 Stücke und beginnt mit leerem Puffer. Seine Anteile weichen von den Kennzahlen ab. Nur dieses Bild hängt am Zufalls-Seed des Reglers.
* Simulation, exakte Kette und Langzeit-Streuung sind gegen eine zweite Umsetzung geprüft, die ein Helfer nach schriftlicher Beschreibung geschrieben hat, mit dem Auftrag, den Code nicht zu lesen. Er stammt vom selben KI-Anbieter; eine menschliche Gegenprüfung gibt es nicht."""
