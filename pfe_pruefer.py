"""Unabhängiger Prüfer für einen Verlauf (eine Wiederholung): prüft die Regeln der Linie am Ergebnis, ohne die Rekursion zu
benutzen. Die App ruft ihn vor der Anzeige des Ablaufbilds."""


def pruefe_verlauf(fertig1, verlassen1, beginn2, ende2, s1, s2, b: int) -> list[str]:
    """Liste der verletzten Regeln (leer = in Ordnung). Alle Eingaben sind Folgen ganzer Zahlen gleicher Länge."""
    fertig1, verlassen1, beginn2, ende2, s1, s2 = ([int(x) for x in f] for f in (fertig1, verlassen1, beginn2, ende2, s1, s2))
    n = len(s1)
    fehler = []
    for i in range(n):
        frei1 = verlassen1[i - 1] if i else 0
        frei2 = ende2[i - 1] if i else 0
        if fertig1[i] != frei1 + s1[i]:
            fehler.append(f"Stück {i}: Station 1 beginnt nicht, sobald sie frei ist, oder die Dauer stimmt nicht")
        if verlassen1[i] < fertig1[i]:
            fehler.append(f"Stück {i}: verlässt Station 1 vor dem Ende der Bearbeitung")
        if beginn2[i] != max(verlassen1[i], frei2):
            fehler.append(f"Stück {i}: Station 2 beginnt nicht, sobald Stück und Station da sind")
        if ende2[i] != beginn2[i] + s2[i]:
            fehler.append(f"Stück {i}: Dauer an Station 2 stimmt nicht")
        blockiert = verlassen1[i] > fertig1[i]
        if blockiert and (i - b - 1 < 0 or verlassen1[i] != ende2[i - b - 1]):
            fehler.append(f"Stück {i}: Station 1 ist blockiert, obwohl ein Platz frei ist")
        if i - b - 1 >= 0 and verlassen1[i] < ende2[i - b - 1]:
            fehler.append(f"Stück {i}: kein freier Platz beim Verlassen von Station 1")
    # Pufferbestand nach allen Ereignissen eines Zeitpunkts
    aenderung: dict[int, int] = {}
    for i in range(n):
        aenderung[verlassen1[i]] = aenderung.get(verlassen1[i], 0) + 1
        aenderung[beginn2[i]] = aenderung.get(beginn2[i], 0) - 1
    stand = 0
    for t in sorted(aenderung):
        stand += aenderung[t]
        if not 0 <= stand <= b:
            fehler.append(f"Zeitpunkt {t}: {stand} Stücke im Puffer bei {b} Plätzen")
    return fehler
