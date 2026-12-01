"""Abnahmekriterien der Presets, festgelegt vom Auftraggeber am 2026-12-01 und hier VOR dem Rechnen der Preset-Werte
(Kurven je Reglerstand) aufgeschrieben. Diese Datei enthält nur Daten und den Wortlaut; sie importiert keinen Code der Demo.

Offen gesagt: Vor dem Festlegen waren aus den Hypothesenläufen schon bekannt (Satz 101): exponentiell B = 17 rund 95,0 %,
B95 = 18 und B99 = 100; lognormal VK 0,5 bei B = 4 95,2 %; Phasen VK 0,5, q = 0,05 bei B = 4 85,3 %; Stillstände VK 0,5, jede
50., bei B = 0 95,3 %; AR(1) VK 1, phi = -0,6: B95 = 11. Noch nicht gerechnet war der Wert der unabhängigen
Lognormalverteilung VK 1 bei B = 11. Die Kriterien werden nicht nach dem Ergebnis geändert; ein verfehltes Kriterium
wird berichtet.

Werte: Wirkungsgrad aus dem vorgerechneten langen Lauf mit Zufalls-Seed 101. Das Ablaufbild aller Presets benutzt den
Zufalls-Seed 1 (nicht nach Ansicht gewählt).
"""

SATZ = 101
SEED_ABLAUFBILD = 1

PRESETS = {
    "Die letzten Prozent": {"zustand": "EXP", "b": 17, "e_min": 0.945, "e_max": 0.955, "b99_mindestens_mal_b95": 5},
    "Halbe Streuung": {"zustand": "LN05", "b": 4, "e_min": 0.945},
    "Gleiche Streuung, Phasen": {"zustand": "PH05_Q005", "b": 4, "e_unter": 0.90},
    "Seltene Stillstände": {"zustand": "ST05_50", "b": 0, "e_min": 0.945},
    "Im Wechsel": {"zustand": "M4", "b": 11, "e_min": 0.945, "vergleich": "LN1", "vergleich_mindestens_darunter": 0.01},
}
# Wortlaut:
#   a) exponentiell, B = 17: E in [94,5; 95,5] % und B99 mindestens fünfmal B95.
#   b) Lognormal VK 0,5, B = 4: E mindestens 94,5 %.
#   c) Phasen VK 0,5, q = 0,05, B = 4: E unter 90 %.
#   d) Stillstände VK 0,5, jede 50., B = 0: E mindestens 94,5 %.
#   e) AR(1) VK 1, phi = -0,6, B = 11: E mindestens 94,5 %, und unabhängig Lognormal VK 1 bei B = 11 mindestens
#      1 Prozentpunkt darunter.
#   (Der Fall "M4" ist AR(1) VK 1, phi = -0,6 an beiden Stationen.)
