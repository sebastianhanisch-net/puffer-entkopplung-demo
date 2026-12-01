"""Vorab festgeschriebene Hypothesen, geschrieben am 2026-12-01 VOR dem ersten Lauf dieser Umsetzung.

Diese Datei enthält nur Daten und die Auslegung der Regeln; sie importiert
keinen Code der Demo. Fälle, Kriterien, Toleranzen und Zufalls-Seeds werden nach dem ersten Lauf nicht mehr geändert.

Wirkungsgrad je Wiederholung über die Stücke W ... N-1:
    X = (N - W) / (D2(N-1) - D2(W-1)),   X_i = (N - W) / Summe der Zeiten von Station i im Fenster,
    E = X / ((X_1 + X_2) / 2),           berichtet wird das Mittel über die Wiederholungen. Verlust = 1 - E.

Beschreibung einer Station:
    ("erlang", k)               Summe aus k Exponentialzeiten, Mittel 1 (k = 1 exponentiell, k = 4 VK 0,5, k = 16 VK 0,25)
    ("lognormal", c)            Mittel 1, VK c
    ("stillstand", c, p)        fester Anteil plus mit Wahrscheinlichkeit p ein exponentieller Stillstand, Mittel 1, VK c
    ("phasen", c, q, delta)     zwei Phasen mit Mittel 1 - delta und 1 + delta, Wechsel mit Wahrscheinlichkeit q je Stück,
                                darin lognormales Rauschen so, dass der VK je Stück c ist
    ("ar1", c, phi)             ln S ist normalverteilt und folgt einem AR(1) mit Koeffizient phi, Mittel 1, VK c

Auslegung (vorab):
  * H1, L1, L2 gelten in einem Satz nur, wenn ALLE ihre Fälle in der Toleranz liegen.
  * H2 gilt in einem Satz, wenn mindestens 2 von 3 Fällen das Kriterium erfüllen; H3 bei mindestens 2 von 4.
  * Jede Hypothese gilt nur, wenn sie in BEIDEN Sätzen erfüllt ist.
  * Genauigkeit: An jeder berichteten Schwelle ist der Standardfehler des Verlusts höchstens 10 % des Verlusts. Sonst wird
    der ganze Fall (in diesem Satz) mit doppeltem Vorlauf und doppelter Länge neu gerechnet, bevor ein Urteil fällt.
  * Länge: V_quer = Mittel der beiden Langzeit-Streuungen (aus den Parametern gerechnet). Vorlauf
    W = max(20 000, 10 000 * aufrunden(9409 * V_quer / 10 000)), das ist die Größenordnung (97 V_quer)^2 / V_quer;
    Länge N = 10 W; 50 Wiederholungen.
  * Maßprüfung: exponentielle Zeiten, B = 17 und 97, in beiden Sätzen mit derselben Längenregel:
    |E - (B+2)/(B+3)| <= 3 Standardfehler.
  * Einschwingen: In jeder Familie wird der Fall mit der größten Schwelle B99 (größter Wert aus beiden Sätzen) in dem
    Satz, in dem er auftritt, mit doppeltem Vorlauf und doppelter Länge vollständig neu gesucht und gegenübergestellt.
  * Kleinstes B: Verdoppeln und Halbieren mit denselben Zufallszahlen für alle B, Obergrenze 3000.
"""

SAETZE = (101, 202)                  # die beiden Sätze Zufalls-Seeds
WIEDERHOLUNGEN = 50
VORLAUF_MIN = 20_000
VORLAUF_SCHRITT = 10_000
VORLAUF_FAKTOR = 9409                # 97^2
LAENGE_JE_VORLAUF = 10
OBERGRENZE_B = 3000
ZIELE = (0.90, 0.95, 0.99)
SE_ANTEIL_MAX = 0.10

MASSPRUEFUNG_B = (17, 97)
MASSPRUEFUNG_SE_FAKTOR = 3.0

FAKTOR = {0.95: 17, 0.99: 97}                          # Vorhersage = Faktor * (V1 + V2) / 2
TOLERANZ = {0.95: (2.0, 0.25), 0.99: (3.0, 0.15)}     # erlaubt: max(Plätze, Anteil * Vorhersage)


def _beide(art):
    return (art, art)


FAELLE = {
    # H1: unabhängige Zeiten
    "E4": _beide(("erlang", 4)),
    "E16": _beide(("erlang", 16)),
    "EXP": _beide(("erlang", 1)),
    "LN025": _beide(("lognormal", 0.25)),
    "LN05": _beide(("lognormal", 0.5)),
    "LN1": _beide(("lognormal", 1.0)),
    "LN15": _beide(("lognormal", 1.5)),
    "LN075": _beide(("lognormal", 0.75)),
    "LN2": _beide(("lognormal", 2.0)),
    "LN05_LN15": (("lognormal", 0.5), ("lognormal", 1.5)),
    "EXP_E16": (("erlang", 1), ("erlang", 16)),
    "E16_EXP": (("erlang", 16), ("erlang", 1)),
    # H2: Phasen
    "PH05_Q02": _beide(("phasen", 0.5, 0.2, 0.4)),
    "PH05_Q005": _beide(("phasen", 0.5, 0.05, 0.4)),
    "PH05_Q002": _beide(("phasen", 0.5, 0.02, 0.4)),
    # H3: seltene Stillstände
    "ST05_50": _beide(("stillstand", 0.5, 0.02)),
    "ST05_200": _beide(("stillstand", 0.5, 0.005)),
    "ST1_50": _beide(("stillstand", 1.0, 0.02)),
    "ST1_200": _beide(("stillstand", 1.0, 0.005)),
    # L1 und L2: neue Fälle zur Langzeit-Streuung
    "M1": _beide(("phasen", 1.0, 0.02, 0.4)),
    "M2": _beide(("ar1", 0.75, 0.9)),
    "M3": _beide(("ar1", 0.5, -0.3)),
    "M4": _beide(("ar1", 1.0, -0.6)),
    "M5": (("ar1", 0.5, 0.9), ("phasen", 0.5, 0.2, 0.4)),
    "M6": _beide(("phasen", 1.0, 0.2, 0.4)),
    "M7": _beide(("ar1", 0.5, 0.6)),
}

H1_FAELLE = ("E4", "E16", "EXP", "LN025", "LN05", "LN1", "LN15", "LN075", "LN2", "LN05_LN15", "EXP_E16", "E16_EXP")

# H2: B95 mindestens doppelt so groß wie beim Vergleichsfall UND mindestens 3 Plätze mehr; mindestens 2 von 3
H2_PAARE = (("PH05_Q02", "LN05"), ("PH05_Q005", "LN05"), ("PH05_Q002", "LN05"))
H2_MINDESTENS = 2

# H3: B95 mindestens doppelt ODER höchstens halb so groß wie beim Vergleichsfall UND mindestens 3 Plätze Unterschied
H3_PAARE = (("ST05_50", "LN05"), ("ST05_200", "LN05"), ("ST1_50", "LN1"), ("ST1_200", "LN1"))
H3_MINDESTENS = 2

BRUCH_FAKTOR = 2.0
BRUCH_PLAETZE = 3

L_FAELLE = ("M1", "M2", "M3", "M4", "M5", "M6", "M7")        # L1: 99 %, L2: 95 %

# Familien für die Gegenrechnung zum Einschwingen
FAMILIEN = {
    "Erlang": ("E4", "E16", "EXP", "EXP_E16", "E16_EXP"),
    "Lognormal": ("LN025", "LN05", "LN075", "LN1", "LN15", "LN2", "LN05_LN15"),
    "Stillstände": ("ST05_50", "ST05_200", "ST1_50", "ST1_200"),
    "Phasen": ("PH05_Q02", "PH05_Q005", "PH05_Q002", "M1", "M6"),
    "AR(1)": ("M2", "M3", "M4", "M7"),
    "gemischt": ("M5",),
}

FOLGEN = """
Fällt H1: anhalten und melden, bevor App oder Texte entstehen.
Fällt L1: Experiment 4 zeigt die Regel nur bis 95 %.
Fallen L1 und L2: Experiment 4 zeigt die Zahlen als Beobachtung ohne Regel.
Fallen H2 oder H3: Texte und Presets werden geändert.
Nie wird ein Kriterium, Fall oder Seed geändert, bis es passt.
"""
