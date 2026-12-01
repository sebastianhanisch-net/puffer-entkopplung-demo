# Wie viel Puffer entkoppelt? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-puffer-entkopplung-demo.streamlit.app/)**

Zusatzstück der Linie „Warteschlangentheorie: M/M/1 bis Surrogat“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“.
Zwei Stationen arbeiten hintereinander: Auf einem erfundenen Umschlaghof übergibt ein Kran (Station 1) an ein Stapelgerät (Station 2), dazwischen liegen B Pufferplätze.
Station 1 hat immer ein nächstes Stück, und Station 2 gibt jedes fertige Stück sofort ab: Aufgehalten werden die beiden nur voneinander. Alle Anlagenwerte sind Annahmen, an keinem Betrieb gemessen.

## Warum dieses Problem

**Wie viele Pufferplätze braucht es, damit sich die beiden Stationen kaum noch gegenseitig aufhalten?** Ein Platz kostet Fläche oder Gerät, und die Antwort hängt
stark davon ab, wie die Bearbeitungszeiten schwanken: wie stark je Stück und in welcher Reihenfolge.

## Modell

Der Annahmentext steht wortgleich in der App (Ausklapper „⚠️ Annahmen, Grenzen und bekannte Probleme“).

**Annahmen** (alle Anlagenwerte sind angenommen, an keinem Betrieb gemessen):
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
* Simulation, exakte Kette und Langzeit-Streuung sind gegen eine zweite Umsetzung geprüft, die ein Helfer nach schriftlicher Beschreibung geschrieben hat, mit dem Auftrag, den Code nicht zu lesen. Er stammt vom selben KI-Anbieter; eine menschliche Gegenprüfung gibt es nicht.

**Rekursion** für Stück n (Werte mit negativem Index sind 0): D1(n) = max(D1(n−1) + S1(n), D2(n−B−1)) und D2(n) = max(D2(n−1), D1(n)) + S2(n). D1(n) ist der
Zeitpunkt, zu dem das Stück Station 1 verlässt, D2(n) das Ende an Station 2.

**Wirkungsgrad** je Wiederholung über die Stücke nach dem Vorlauf: Durchsatz der Linie X geteilt durch den Mittelwert der beiden Einzeldurchsätze X1 und X2 (Stücke durch
Summe der eigenen Zeiten) **im selben Fenster**, gemittelt über die Wiederholungen.

**Verweise auf andere Stücke:** [verklemmung-demo](https://github.com/sebastian-hanisch/verklemmung-demo) rechnet im Reiter „Blockierarten“ andere Blockierarten für Stationen in einer
Reihe mit exponentiellen Dauern. [mg1-kingman-demo](https://github.com/sebastian-hanisch/mg1-kingman-demo) zeigt Streuung und Wartezeit an einer Station mit Ankünften,
[unterbrochene-uhr-demo](https://github.com/sebastian-hanisch/unterbrochene-uhr-demo) Ausfälle an einem Kran, [jackson-network-demo](https://github.com/sebastian-hanisch/jackson-network-demo)
Bediennetze mit mehreren Stationen. Blockierarten und die Verteilung des Puffers über mehrere Stationen sind hier nicht Thema.

## Methodik

* **Zeit und Zufall:** ganze Ticks (1 000 000 je Zeiteinheit, jede Zeit mindestens 1 Tick). SplitMix64 mit eigenen vektorisierten Funktionen für Logarithmus, Exponentialfunktion und Kosinus;
  je Zufalls-Seed, Wiederholung, Zweck und Station ein eigener Strom.
* **Vorgerechnet** (`generate_precomputed.py` → `precomputed.json`): 26 Fälle der vorab festgelegten Prüfungen mit den Zufalls-Seeds 101 und 202; dazu für alle 24 Reglerstände eine Kurve auf
  einem B-Raster bis 1000 mit dem Zufalls-Seed 101. Fünf Reglerstände gibt es nur dort. Live gerechnet wird nur das Ablaufbild.
* **Länge:** 50 Wiederholungen. Mit der mittleren Langzeit-Streuung V ist der Vorlauf max(20 000, 9409 · V, auf Zehntausend aufgerundet) Stücke, die Länge das Zehnfache.
* **Kleinstes B:** Verdoppeln und Halbieren, für alle B dieselben Zufallszahlen, Obergrenze 3000 (die Obergrenze selbst wird geprüft).
* **Genauigkeit:** An jedem berichteten kleinsten B ist der Standardfehler des Verlusts höchstens 10 % des Verlusts; sonst würde der Fall mit doppelter Länge neu gerechnet.
* **Vorab festgelegt:** Fälle, Kriterien, erlaubte Abweichungen und Zufalls-Seeds der Prüfungen standen vor dem ersten Lauf in `tests/hypothesen.py`. Die Kriterien der Presets
  (`tests/preset_kriterien.py`) wurden vor der Rechnung der Kurven aufgeschrieben, aber nach den Prüfläufen mit demselben Zufalls-Seed 101: Die entscheidenden Werte waren bis auf einen
  Vergleichswert bekannt. Sie sind keine unabhängige Abnahme. Ein Versionsverlauf, der die Reihenfolge belegt, existiert nicht.
* **Herkunft der Faustregel:** Die Faktoren 17 und 97 wurden in früheren Läufen mit einem anderen Zufallsgenerator gefunden (seltene lange Stillstände waren dort
  schon die Ausnahme). 9 der 12 Fälle mit unabhängigen Zeiten kamen dort in gleicher oder entsprechender Form vor, ebenso ähnliche Phasen- und Stillstandsfälle;
  die sieben Fälle zur Streuung V waren neu. Alle Zahlen hier sind mit dem Code dieser Demo neu gemessen.
* **V:** aus den Parametern gerechnet (unabhängig V = VK², Phasen VK² + δ² (1 − 2q) / q, AR(1) als Reihe), nicht aus den Läufen geschätzt.

## Befunde (gemessen, keine Behauptungen)

### Das Maß gegen die exakte Formel

Für exponentielle Zeiten ist der Wirkungsgrad genau (B + 2) / (B + 3). Alle vier Messungen liegen innerhalb von 3 Standardfehlern.

| Zufalls-Seed | B | gemessen | exakt | Abstand in Standardfehlern |
|---|---|---|---|---|
| 101 | 17 | 94,999 % | 95,000 % | 0,07 |
| 101 | 97 | 98,977 % | 99,000 % | 1,69 |
| 202 | 17 | 95,010 % | 95,000 % | 0,80 |
| 202 | 97 | 99,004 % | 99,000 % | 0,31 |

### Die letzten Prozent

Exakt für exponentielle Zeiten: 7 Plätze für 90 %, 17 für 95 %, 97 für 99 %. Gemessen für lognormal verteilte Zeiten (Zufalls-Seed 101 / 202; B für 99 % ungefähr):

| Beide Stationen | B für 90 % | B für 95 % | B für 99 % |
|---|---|---|---|
| lognormal, VK 0,25 | 1 / 1 | 1 / 1 | 6 / 6 |
| lognormal, VK 0,5 | 2 / 2 | 4 / 4 | 25 / 24 |
| lognormal, VK 0,75 | 4 / 4 | 9 / 10 | 55 / 54 |
| lognormal, VK 1 | 7 / 7 | 17 / 17 | 98 / 96 |
| lognormal, VK 1,5 | 15 / 15 | 37 / 37 | 216 / 217 |
| lognormal, VK 2 | 25 / 25 | 64 / 64 | 384 / 380 |

### Faustregel bei unabhängigen Zeiten (95 %)

Vorhersage B ≈ 17 · (VK1² + VK2²) / 2, erlaubt sind 2 Plätze oder 25 % der Vorhersage (der größere Wert). **12 von 12 Fällen liegen in beiden Zufalls-Seeds in der Toleranz.** Das prüft
nicht überall gleich viel: Bei 2 Fällen sagt die Regel nur rund 1 Platz voraus, dort wäre jedes B von 0 bis 3 durchgegangen. Ausnahme der Faustregel sind seltene lange Stillstände (weiter unten).

| Fall | Faustregel | erlaubt | gemessen (101 / 202) |
|---|---|---|---|
| Erlang, VK 0,5 | 4,2 | ± 2,0 | 4 / 4 |
| Erlang, VK 0,25 | 1,1 | ± 2,0 | 1 / 1 |
| exponentiell (VK 1) | 17,0 | ± 4,2 | 18 / 17 |
| lognormal, VK 0,25 | 1,1 | ± 2,0 | 1 / 1 |
| lognormal, VK 0,5 | 4,2 | ± 2,0 | 4 / 4 |
| lognormal, VK 1 | 17,0 | ± 4,2 | 17 / 17 |
| lognormal, VK 1,5 | 38,2 | ± 9,6 | 37 / 37 |
| lognormal, VK 0,75 | 9,6 | ± 2,4 | 9 / 10 |
| lognormal, VK 2 | 68,0 | ± 17,0 | 64 / 64 |
| Station 1 lognormal, VK 0,5; Station 2 lognormal, VK 1,5 | 21,2 | ± 5,3 | 20 / 20 |
| Station 1 exponentiell (VK 1); Station 2 Erlang, VK 0,25 | 9,0 | ± 2,3 | 9 / 9 |
| Station 1 Erlang, VK 0,25; Station 2 exponentiell (VK 1) | 9,0 | ± 2,3 | 9 / 9 |

**Halbe Streuung, ein Viertel Puffer:** In vier lognormalen Paaren (VK 0,25 und 0,5; 0,5 und 1; 0,75 und 1,5; 1 und 2) ist der Bedarf beim doppelten VK das 3,70- bis 4,25-Fache bei 95 %
und das 3,92- bis 4,17-Fache bei 99 % (beide Zufalls-Seeds; seltene lange Stillstände, die Ausnahme der Faustregel, gehören nicht dazu).

### Gleiche Streuung je Stück, anderer Bedarf

Sechs Linien mit demselben VK 0,5 je Stück (Zufalls-Seed 101 / 202; B für 99 % ungefähr):

| Beide Stationen | ohne Puffer | B für 90 % | B für 95 % | B für 99 % |
|---|---|---|---|---|
| lognormal, VK 0,5 | 79,3 % / 79,3 % | 2 / 2 | 4 / 4 | 25 / 24 |
| Phasen, VK 0,5, q = 0,2 | 78,3 % / 78,3 % | 4 / 4 | 11 / 11 | 70 / 71 |
| Phasen, VK 0,5, q = 0,05 | 78,3 % / 78,3 % | 15 / 15 | 45 / 46 | 287 / 293 |
| Phasen, VK 0,5, q = 0,02 | 78,3 % / 78,3 % | 35 / 35 | 115 / 114 | 727 / 752 |
| seltene Stillstände, VK 0,5, jede 50. Bearbeitung | 95,3 % / 95,3 % | 0 / 0 | 0 / 0 | 20 / 20 |
| seltene Stillstände, VK 0,5, jede 200. Bearbeitung | 97,6 % / 97,6 % | 0 / 0 | 0 / 0 | 15 / 15 |

* **Phasen** (vorab festgelegtes Kriterium: bei 95 % mindestens doppelt so viel Puffer wie unabhängig lognormal mit VK 0,5 und mindestens 3 Plätze mehr): erfüllt in 3 von 3 Fällen.
* Ohne Puffer liegen die drei Phasenfälle gleichauf (78,3 %). Das folgt aus der Rekursion: Bei B = 0 zählt nur die Verteilung je Stück, nicht die Reihenfolge. Die Lognormalverteilung liegt
  bei 79,3 %, weil ihre Verteilung je Stück eine andere ist.
* **Seltene Stillstände** (vorab festgelegtes Kriterium bei 95 %: mindestens doppelt oder höchstens halb so viel wie lognormal mit gleichem VK, mindestens 3 Plätze Unterschied): erfüllt in 3 von 4 Fällen.
  Die vier Fälle brauchen 0, 0, 9 und 0 statt 4, 4, 17 und 17 Plätze; die Ausnahme ist VK 1, jede 50. (9 gegen 17, mehr als die Hälfte). Beim Ziel 99 % ist der Abstand im Verhältnis viel kleiner (in Plätzen nicht überall): Sie brauchen
  60 bis 94 % des Puffers der Lognormalverteilung (beide Zufalls-Seeds). Ohne Puffer liegt ihr Wirkungsgrad schon bei 91,0 bis 97,6 %.

### Die Streuung über viele Stücke

Die Langzeit-Streuung V zählt mit, wie die Zeiten aufeinander folgen: Varianz einer Zeit plus zweimal die Summe ihrer Kovarianzen mit allen späteren Zeiten derselben Station. An sieben
gewählten neuen Fällen mit Phasen und AR(1), die vorab feststanden, liegt B ≈ 17 · V (95 %, erlaubt 2 Plätze oder 25 %) in 7 von 7 und B ≈ 97 · V (99 %, erlaubt 3 Plätze oder 15 %) in 7 von 7
Fällen in der Toleranz, in beiden Zufalls-Seeds; V ist das Mittel beider Stationen. **Ausnahme sind seltene lange Stillstände:** Ihre Zeiten sind unabhängig, dort ist V = VK², und von den vier
Stillstandsfällen liegt bei 95 % keiner und bei 99 % nur einer in der Toleranz.

| Fall (beide Stationen, wenn nicht anders genannt) | VK² | V | 17 · V | gemessen B95 | 97 · V | gemessen B99 |
|---|---|---|---|---|---|---|
| Phasen, VK 1, q = 0,02 | 1,00 | 8,68 | 147,6 | 132 / 132 | 842,0 | 812 / 837 |
| AR(1), VK 0,75, φ = 0,9 | 0,56 | 9,53 | 162,0 | 149 / 149 | 924,5 | 912 / 915 |
| AR(1), VK 0,5, φ = −0,3 | 0,25 | 0,15 | 2,6 | 3 / 3 | 14,7 | 15 / 15 |
| AR(1), VK 1, φ = −0,6 | 1,00 | 0,73 | 12,5 | 11 / 11 | 71,1 | 71 / 69 |
| Station 1 AR(1), VK 0,5, φ = 0,9; Station 2 Phasen, VK 0,5, q = 0,2 | 0,25 | 2,61 | 44,4 | 36 / 36 | 253,1 | 241 / 240 |
| Phasen, VK 1, q = 0,2 | 1,00 | 1,48 | 25,2 | 24 / 25 | 143,6 | 139 / 147 |
| AR(1), VK 0,5, φ = 0,6 | 0,25 | 0,95 | 16,1 | 14 / 14 | 92,0 | 90 / 91 |

* Bei 95 % liegt das gemessene B in 6 von 7 Fällen unter der Vorhersage, anteilig am weitesten im gemischten Fall (36 statt 44,4).
* Zur Einordnung, nicht vorab festgelegt: Mit VK² statt V läge von diesen 7 Fällen bei 95 % nur einer und bei 99 % keiner in der Toleranz.

### Reglerstände ohne vorab festgelegte Prüfung

Fünf Reglerstände gehören zu keiner vorab festgelegten Prüfung; gerechnet ist nur der Zufalls-Seed 101. Die Regel mit V liegt bei ihnen zu beiden Zielen in der Toleranz. Das ist eine Beobachtung;
bei seltenen langen Stillständen, der Ausnahme der Faustregel, gilt es nicht.

| Beide Stationen | V | 17 · V | gemessen B95 | 97 · V | gemessen B99 |
|---|---|---|---|---|---|
| Phasen, VK 1, q = 0,05 | 3,88 | 66,0 | 61 | 376,4 | 363 |
| AR(1), VK 0,5, φ = −0,6 | 0,11 | 1,9 | 2 | 10,7 | 11 |
| AR(1), VK 0,5, φ = 0,8 | 2,13 | 36,2 | 31 | 206,4 | 202 |
| AR(1), VK 0,5, φ = 0,95 | 9,21 | 156,6 | 133 | 893,7 | 868 |
| AR(1), VK 1, φ = 0,8 | 7,53 | 128,0 | 122 | 730,5 | 735 |

### Genauigkeit und Einschwingen

* In den 156 Schwellen der vorab festgelegten Prüfungen ist der Standardfehler des Verlusts höchstens 1,9 % des Verlusts, in den 72 Schwellen der Kurven höchstens 2,1 %; kein Lauf musste verlängert werden.
  70 der 156 und 35 der 72 Schwellen sind „knapp“ (weniger als 2 Standardfehler Abstand zum Ziel). B-Werte nahe 99 % sind deshalb als ungefähr zu lesen (in der App „≈“).
* Gegenrechnung zum Einschwingen: je Familie der Fall mit dem größten B für 99 %, mit doppeltem Vorlauf und doppelter Länge neu gesucht (beide Läufe teilen Zufallszahlen):

| Fall | Zufalls-Seed | B für 90 / 95 / 99 % | doppelt |
|---|---|---|---|
| exponentiell (VK 1) | 101 | 7 / 18 / 100 | 8 / 18 / 99 |
| lognormal, VK 2 | 101 | 25 / 64 / 384 | 25 / 64 / 376 |
| seltene Stillstände, VK 1, jede 50. Bearbeitung | 202 | 0 / 9 / 90 | 0 / 10 / 90 |
| Phasen, VK 1, q = 0,02 | 202 | 44 / 132 / 837 | 44 / 131 / 842 |
| AR(1), VK 0,75, φ = 0,9 | 202 | 54 / 149 / 915 | 54 / 150 / 928 |
| Station 1 AR(1), VK 0,5, φ = 0,9; Station 2 Phasen, VK 0,5, q = 0,2 | 101 | 11 / 36 / 241 | 11 / 37 / 241 |

### Presets

Alle fünf Kriterien sind erfüllt (die Werte waren beim Aufschreiben bis auf einen Vergleichswert bekannt) (Zufalls-Seed 101; das Ablaufbild jedes Presets benutzt den Zufalls-Seed 1).

| Preset | Beide Stationen | B | Wirkungsgrad |
|---|---|---|---|
| Die letzten Prozent | exponentiell (VK 1) | 17 | 95,0 % |
| Halbe Streuung | lognormal, VK 0,5 | 4 | 95,2 % |
| Gleiche Streuung, Phasen | Phasen, VK 0,5, q = 0,05 | 4 | 85,3 % |
| Seltene Stillstände | seltene Stillstände, VK 0,5, jede 50. Bearbeitung | 0 | 95,3 % |
| Im Wechsel | AR(1), VK 1, φ = −0,6 | 11 | 95,0 % |

Zu „Im Wechsel“: Unabhängig lognormal mit VK 1 schafft dieselbe Pufferzahl 93,2 %.

## Einordnung in die Theorie

* **Exponentialzeiten:** Verlust genau 1/(B+3). Die Stücke zwischen den Stationen bilden eine M/M/1/K-Kette mit K = B + 2 (eigene Herleitung; die Demo prüft sie gegen ihre Markov-Kette und die Simulation).
* **Ein Satz zum Hintergrund:** Für einen Lévy-Prozess mit Mittelwert null und endlicher Varianz, der zwischen zwei Schranken im Abstand b gespiegelt wird, ist die Verlustrate an einer Schranke
  für großes b asymptotisch Var X(1) / (2b) (Andersen, Asmussen, Glynn, Pihlsgård 2015, „Lévy Processes with Two-Sided Reflection“, Satz 12.1 a,
  [PDF](https://web.stanford.edu/~glynn/papers/2015/AndersenAsmussenGPihlsgard15.pdf)). Bei Exponentialzeiten passt der führende Term mit b = B + 2. Für andere Zeiten ist die Übertragung
  eine eigene Heuristik, keine Aussage des Satzes. Für bestimmte Verteilungen mit unendlicher Varianz fällt die Verlustrate nach Satz 12.1 b langsamer als 1/b.
* Die Heuristik macht plausibel, dass der Bedarf bei großem Puffer mit V wächst. **Die Faktoren 17 und 97 folgen daraus nicht.** Bei Exponentialzeiten (V = 1) sind es die exakten Werte aus 1/(B+3). Dass sie, mit V malgenommen, auch
  in anderen Fällen passen, ist nur an den genannten Fällen gemessen (Ausnahme der Faustregel: seltene lange Stillstände), weder bewiesen noch als Literaturregel belegt.

## Ehrliche Grenzen

* Gemessen sind zwei Stationen mit gleicher mittlerer Dauer, voneinander unabhängig, V von 0,06 bis 9,5 und kleinste B bis rund 930 (Kurven bis B = 1000). Darüber hinaus ist nichts gezeigt.
* Die Faustregel zielt auf Wirkungsgrade nahe 100 %. Für 90 % macht die Demo keine Vorhersage; bei sehr kleinem B prüft die erlaubte Abweichung wenig.
* Seltene lange Stillstände sind die benannte Ausnahme der Faustregel. Warum sie anders ausfallen, ist nicht untersucht.
* Welche Ursache die Abweichungen unterhalb der Vorhersage bei 95 % haben, ist nicht gemessen.
* Die Phasen und die Stillstände sind gewählte Formen. Andere Formen mit gleichem VK können andere Zahlen geben.
* Keine Kosten, keine Übertragung auf ein Terminal.

## Verifikation

* **Zweite Umsetzung** eines Helfers, der den Code nicht gesehen hat, nach schriftlicher Beschreibung (derselbe KI-Anbieter, keine menschliche Gegenprüfung): `tests/referenz/linie_blind.py` rechnet als
  Ereignissimulation. `tests/test_referenz_blind.py` vergleicht alle Zeitpunkte und Summen ganzzahlig ohne Toleranz, dazu die exakte Kette und die Langzeit-Streuung.
* **Orakel** (`tests/test_oracle_puffer_entkopplung.py`): die Markov-Kette gegen eine eigene, voll aufgestellte Kette mit anderem Zustandsraum und gegen die Formeln für Exponentialzeiten (auch mit
  ungleichen Mitteln); die Simulation gegen die Kette (Erlang, kleine B) und gegen die Formel; V für Phasen und AR(1) auf zweitem Rechenweg.
* **Mini-Instanzen:** drei Stücke von Hand (blockiert und wartend), Wirkungsgrad 2/3 von Hand; die Suche findet jede Schwelle bis zur Obergrenze selbst. Ein unabhängiger Prüfer kontrolliert jedes
  Ablaufbild auch in der App.
* **Zufall:** Gleichverteilung bitgleich zur skalaren Vorlage mit `decimal`, Logarithmus, Exponentialfunktion und Kosinus in den geprüften Stichproben höchstens 1 ulp daneben. Mittel und V jeder vorgerechneten Ziehung werden
  geprüft (V aus Blocksummen: höchstens max(5 %, 4 Standardabweichungen) neben der Rechnung, bei V unter 0,2 ein absoluter Abstand). Zuerst stand dort fest 5 %; die Schranke wurde nach dem ersten
  Lauf geändert, weil zwei Ströme bei 5,1 % lagen. Eine Gegenprobe mit 40 anderen Zufalls-Seeds (nicht im Test) streute wie theoretisch erwartet.
* **Vorgerechnete Datei:** Stimmigkeit aller Fälle und Kurven, Stichproben neu gerechnet.
* **Oberfläche:** AppTest für jedes Preset, jede der 24 Reglerwahlen über den Permalink, Parameter-Regler an ihren Rändern, ausgeblendete Regler, Layout und Footer. Ein Durchlauf im Browser ist nicht Teil der Suite.
* Die Suite sammelt 626 Tests.

### Zahl → Test

| Zahl in README oder App | Test |
|---|---|
| Maß gegen die Formel (Tabelle) | `test_claims.py::test_readme_masspruefung`, `test_precomputed.py::test_massprueung_in_der_datei` |
| 7 / 17 / 97 Plätze exakt | `test_claims.py::test_readme_letzte_prozent`, `test_verdicts.py::test_exaktes_b_von_hand` |
| Tabelle lognormal, B für 90 / 95 / 99 % | `test_claims.py::test_readme_letzte_prozent` |
| 12 von 12, Tabelle der unabhängigen Fälle, 2 Fälle um 1 Platz | `test_claims.py::test_readme_unabhaengige_faelle`, `test_regel_in_allen_faellen` |
| 3,70 bis 4,25 und 3,92 bis 4,17 | `test_claims.py::test_readme_halbe_streuung` |
| Tabelle gleicher VK, 3 von 3, 3 von 4, 60 bis 94 %, 91,0 bis 97,6 % | `test_claims.py::test_readme_gleiche_streuung`, `test_h2_phasen_drei_von_drei`, `test_h3_stillstaende_drei_von_vier` |
| Tabelle der sieben neuen Fälle, 7 von 7, keiner und einer von vier Stillstandsfällen, 6 von 7, VK² | `test_claims.py::test_readme_langzeit_streuung` |
| Tabelle der fünf übrigen Reglerstände | `test_claims.py::test_readme_uebrige_reglerstaende` |
| 156, 72, 70, 35, 1,9 %, 2,1 % | `test_claims.py::test_readme_genauigkeit` |
| Tabelle zum Einschwingen | `test_claims.py::test_readme_einschwingen` |
| Preset-Tabelle, 93,2 % | `test_claims.py::test_readme_presets`, `test_presets.py::test_abnahmekriterium` |
| V von 0,06 bis 9,5, kleinste B bis rund 930 | `test_claims.py::test_readme_gemessener_bereich` |
| „Ohne Puffer“ im anderen Sinn: halb so viel | `test_claims.py::test_andere_lesart_ohne_puffer` |
| 18 und 100 Plätze bei Exponentialzeiten, 94,999 % | `test_claims.py::test_exponentiell_gemessen_neben_exakt` |
| Abstand der beiden Zufalls-Seeds: 1 Platz (95 %), 25 Plätze und 5,8 % (99 %) | `test_claims.py::test_readme_genauigkeit` |
| Ohne Puffer zählt nur die Verteilung je Stück | `test_linie.py::test_ohne_puffer_ist_das_gedaechtnis_gleichgueltig` |
| Annahmentext (App und README wortgleich) | `test_claims.py::test_annahmen_wortgleich` |
| 9 der 12 unabhängigen Fälle in früheren Läufen | nicht im Test (Angabe aus den früheren Läufen) |
| 40 andere Zufalls-Seeds | nicht im Test (einmalige Gegenprobe beim Bau) |

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore`, `.streamlit/config.toml` | Ausschlüsse; keine Nutzungsstatistik |
| `app.py` | Streamlit-App |
| `modul_frisch.py` | lädt geänderte Hilfsmodule neu |
| `generate_precomputed.py`, `precomputed.json` | Vorrechnen und Ergebnis |
| `pfe_ablauf.py` | das live gerechnete Ablaufbild |
| `pfe_constants.py` | Schwellen, Regler, Presets, Farben, Annahmentext |
| `pfe_evaluation.py` | Regeln, Verdikte, Tabellen der Experimente |
| `pfe_faelle.py` | Fälle, Reglerstände, B-Raster |
| `pfe_kette.py` | exakte Markov-Kette für Erlang, Zweistationen-Formel |
| `pfe_langzeit.py` | Langzeit-Streuung V |
| `pfe_layout.py` | fester Kopf |
| `pfe_linie.py` | Rekursion, Wirkungsgrad, kleinstes B |
| `pfe_pdf_export.py` | PDF-Bericht |
| `pfe_presets.py` | Presets, Permalink, ausblendbare Regler |
| `pfe_pruefer.py` | unabhängiger Prüfer eines Verlaufs |
| `pfe_rng.py`, `pfe_zufall.py` | SplitMix64 (skalare Vorlage) und vektorisierte Ziehung |
| `pfe_visualization.py` | Plotly-Abbildungen mit gesperrten Achsen |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest |
| `tools/auswertung.py` | gibt die Prüfungen aus Datei und festgeschriebenen Regeln aus |
| `tests/` | Mini-Instanzen, Orakel, zweite Umsetzung, Aussagen, Presets, Oberfläche |

## Bewusst nicht umgesetzt

* Ungleiche Verteilungen an den Reglern: Sie kommen nur in den Experimenten 2 und 4 vor.
* Ungleiche mittlere Dauern, mehr als zwei Stationen, Seitentausch, andere Blockierarten, ein Vergleich verschiedener Hebel (ein Platz, weniger Streuung, schnellere Seite): Jedes braucht eigene Voraussetzungen und Messungen.
* Kosten und eine Empfehlung für eine Puffergröße.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Gerechnet und getestet mit Python 3.14; die CI-Datei nimmt Python 3.12.

Die vorgerechnete Datei neu erzeugen (6 Prozesse, beim Bau rund 13 Minuten): `python generate_precomputed.py`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Warteschlangentheorie: M/M/1 bis Surrogat](https://sebastianhanisch.net/konzepte-warteschlangentheorie.html).
