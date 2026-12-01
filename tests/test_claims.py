"""Jede Zahl aus README und App wird hier aus precomputed.json bzw. dem Kern neu gebildet. Die Zeilen der README-Tabellen
werden erzeugt und im Text gesucht. Dazu der Stand der vorab festgeschriebenen Hypothesen (tests/hypothesen.py)."""

import re
import subprocess
import sys

import hypothesen as H
import numpy as np
import pytest

import pfe_constants as C
import pfe_evaluation as ev
import pfe_linie
from conftest import ROOT
from pfe_faelle import FAELLE, REGLER_ZUSTAENDE, ZUSATZ_FAELLE

README = (ROOT / "README.md").read_text(encoding="utf-8")
FLACH = re.sub(r"\s+", " ", README)


def steht(*saetze):
    for satz in saetze:
        assert re.sub(r"\s+", " ", satz) in FLACH, satz


def zeile(*zellen):
    steht("| " + " | ".join(str(z) for z in zellen) + " |")


def b(daten, name, satz, ziel):
    return ev.b_von(daten, name, satz, ziel)


def v(daten, name):
    return daten["faelle"][name][str(H.SAETZE[0])]["v"]


# ---------------------------------------------------------------------- Stand der vorab festgeschriebenen Hypothesen


@pytest.mark.parametrize("satz", H.SAETZE)
@pytest.mark.parametrize("namen,ziel", [(H.H1_FAELLE, 0.95), (H.L_FAELLE, 0.99), (H.L_FAELLE, 0.95)], ids=["H1", "L1", "L2"])
def test_regel_in_allen_faellen(daten, namen, ziel, satz):
    verfehlt = [(n, b(daten, n, satz, ziel), ev.vorhersage(v(daten, n), ziel)) for n in namen
                if not ev.passt(b(daten, n, satz, ziel), ev.vorhersage(v(daten, n), ziel), ziel)]
    assert not verfehlt


@pytest.mark.parametrize("satz", H.SAETZE)
def test_h2_phasen_drei_von_drei(daten, satz):
    treffer = [ev.viel_mehr(b(daten, n, satz, 0.95), b(daten, r, satz, 0.95)) for n, r in H.H2_PAARE]
    assert treffer == [True, True, True] and sum(treffer) >= H.H2_MINDESTENS


@pytest.mark.parametrize("satz", H.SAETZE)
def test_h3_stillstaende_drei_von_vier(daten, satz):
    """Ausnahme: VK 1 bei jeder 50. Bearbeitung (B95 9 gegen 17, mehr als die Hälfte)."""
    treffer = {}
    for n, r in H.H3_PAARE:
        x, y = b(daten, n, satz, 0.95), b(daten, r, satz, 0.95)
        treffer[n] = ev.viel_mehr(x, y) or ev.viel_weniger(x, y)
    assert treffer == {"ST05_50": True, "ST05_200": True, "ST1_50": False, "ST1_200": True}
    assert sum(treffer.values()) >= H.H3_MINDESTENS


def test_app_listen_entsprechen_den_hypothesen():
    assert C.VORAB_UNABHAENGIG == H.H1_FAELLE and C.VORAB_LANGZEIT == H.L_FAELLE
    assert C.STILLSTAENDE == H.H3_PAARE


@pytest.mark.parametrize("satz", H.SAETZE)
def test_stillstaende_gegen_die_faustregel_je_ziel(daten, satz):
    """Selbst nachgezählt: bei 95 % verfehlt 17 V alle vier, bei 99 % verfehlt 97 V drei von vier (nur VK 1, jede 50., passt)."""
    treffer = {z: [n for n, _ in C.STILLSTAENDE if ev.passt(b(daten, n, satz, z), ev.vorhersage(v(daten, n), z), z)]
               for z in (0.95, 0.99)}
    assert treffer == {0.95: [], 0.99: ["ST1_50"]}
    assert ev.regel_treffer_stillstaende(daten, 0.95) == [0, 0] and ev.regel_treffer_stillstaende(daten, 0.99) == [1, 1]


# ---------------------------------------------------------------------- README


def test_readme_masspruefung(daten):
    for z in daten["masspruefung"]:
        zeile(z["satz"], z["b"], f"{ev.zahl(100 * z['e'], 3)} %", f"{ev.zahl(100 * z['exakt'], 3)} %", ev.zahl(abs(z["abstand_in_se"]), 2))
        assert abs(z["abstand_in_se"]) <= 3


def test_readme_letzte_prozent(daten):
    assert [ev.exaktes_b_exponentiell(p) for p in (90, 95, 99)] == [7, 17, 97]
    steht("7 Plätze für 90 %, 17 für 95 %, 97 für 99 %")
    for z in ev.zeilen_letzte_prozent(daten):
        zeile(z["fall"], z["0.90"], z["0.95"], z["0.99"])


def test_readme_unabhaengige_faelle(daten):
    zeilen = ev.zeilen_unabhaengig(daten)
    for z in zeilen:
        zeile(z["fall"], ev.zahl(z["vorhersage"]), f"± {ev.zahl(z['erlaubt'])}", f"{z['gemessen'][0]} / {z['gemessen'][1]}")
    assert len(zeilen) == 12 and all(all(z["passt"]) for z in zeilen)
    assert sum(z["vorhersage"] < 2 for z in zeilen) == 2
    steht("**12 von 12 Fällen liegen in beiden Zufalls-Seeds in der Toleranz.**",
          "Bei 2 Fällen sagt die Regel nur rund 1 Platz voraus, dort wäre jedes B von 0 bis 3 durchgegangen.")
    for z in (z for z in zeilen if z["vorhersage"] < 2):
        assert [k for k in range(8) if ev.passt(k, z["vorhersage"], 0.95)] == [0, 1, 2, 3]


def test_readme_halbe_streuung(daten):
    zeilen = ev.zeilen_halbe_streuung(daten)
    grenzen = {z: [x for zl in zeilen if zl["ziel"] == z for x in zl["verhaeltnis"]] for z in (0.95, 0.99)}
    texte = {z: (ev.zahl(min(w), 2), ev.zahl(max(w), 2)) for z, w in grenzen.items()}
    assert texte == {0.95: ("3,70", "4,25"), 0.99: ("3,92", "4,17")}
    steht("das 3,70- bis 4,25-Fache bei 95 %", "und das 3,92- bis 4,17-Fache bei 99 %",
          "(VK 0,25 und 0,5; 0,5 und 1; 0,75 und 1,5; 1 und 2)")
    assert [(ev.art_text(FAELLE[a][0]), ev.art_text(FAELLE[c][0])) for a, c in C.HALBE_PAARE] == [
        (f"lognormal, VK {x}", f"lognormal, VK {y}") for x, y in (("0,25", "0,5"), ("0,5", "1"), ("0,75", "1,5"), ("1", "2"))]


def test_readme_gleiche_streuung(daten):
    for z in ev.zeilen_gleicher_vk(daten):
        zeile(z["fall"], " / ".join(ev.prozent(x) for x in z["ohne"]), z["0.90"], z["0.95"], z["0.99"])
    assert {ev.variationskoeffizient_text(n) for n in C.GLEICHER_VK} == {"0,5"}
    still = [[b(daten, n, s, 0.95) for n, _ in C.STILLSTAENDE] for s in C.SAETZE]
    vergleich = [[b(daten, r, s, 0.95) for _, r in C.STILLSTAENDE] for s in C.SAETZE]
    assert still == [[0, 0, 9, 0]] * 2 and vergleich == [[4, 4, 17, 17]] * 2
    anteile = ev.stillstand_anteile(daten)
    assert (round(100 * min(anteile)), round(100 * max(anteile))) == (60, 94)
    ohne = [daten["faelle"][n][str(s)]["punkte"]["0"]["e"] for n, _ in C.STILLSTAENDE for s in C.SAETZE]
    assert ev.prozent_spanne(ohne) == "91,0 bis 97,6 %"
    phasen = [daten["faelle"][n][str(s)]["punkte"]["0"]["e"] for n in C.GLEICHER_VK[1:4] for s in C.SAETZE]
    assert ev.prozent_spanne(phasen) == "78,3 %"
    steht("erfüllt in 3 von 3 Fällen", "erfüllt in 3 von 4 Fällen", "brauchen 0, 0, 9 und 0 statt 4, 4, 17 und 17 Plätze",
          "60 bis 94 % des Puffers der Lognormalverteilung", "91,0 bis 97,6 %", "drei Phasenfälle gleichauf (78,3 %)", "bei 79,3 %")


def test_readme_langzeit_streuung(daten):
    zeilen = ev.zeilen_langzeit(daten)
    for z in zeilen:
        zeile(z["fall"], ev.zahl(z["vk2"], 2), ev.zahl(z["v"], 2), ev.zahl(z[0.95]["vorhersage"]),
              " / ".join(map(str, z[0.95]["gemessen"])), ev.zahl(z[0.99]["vorhersage"]), " / ".join(map(str, z[0.99]["gemessen"])))
    assert len(zeilen) == 7 and all(all(z[ziel]["passt"]) for z in zeilen for ziel in (0.95, 0.99))
    assert {ev.ALLE_FAELLE[n][0][0] for n in C.VORAB_LANGZEIT} == {"phasen", "ar1"}
    unter = [sum(z[0.95]["gemessen"][i] < z[0.95]["vorhersage"] for z in zeilen) for i in (0, 1)]
    assert unter == [6, 6]
    abstand = {z["name"]: min(g / z[0.95]["vorhersage"] for g in z[0.95]["gemessen"]) for z in zeilen}
    assert min(abstand, key=abstand.get) == "M5"
    vk2 = {ziel: [sum(z[ziel]["passt_vk2"][i] for z in zeilen) for i in (0, 1)] for ziel in (0.95, 0.99)}
    assert vk2 == {0.95: [1, 1], 0.99: [0, 0]}
    steht("in 7 von 7 und B ≈ 97 · V", "von den vier Stillstandsfällen liegt bei 95 % keiner und bei 99 % nur einer in der Toleranz",
          "in 6 von 7 Fällen unter der Vorhersage, anteilig am weitesten im gemischten Fall (36 statt 44,4)",
          "bei 95 % nur einer und bei 99 % keiner in der Toleranz", "bei 99 % nur einer von vier (ein weiterer verfehlt die Toleranz um weniger als einen Platz)")


def test_readme_uebrige_reglerstaende(daten):
    namen = [n for n in REGLER_ZUSTAENDE.values() if ev.pruefstand(n) == "gezeigt" and n in ZUSATZ_FAELLE]
    assert namen == list(ZUSATZ_FAELLE)
    for n in namen:
        k = daten["kurven"][n]
        z95, z99 = ev.regel_zeilen(k)
        assert z95["passt"] and z99["passt"]
        zeile(ev.fall_text(n), ev.zahl(k["v"], 2), ev.zahl(z95["vorhersage"]), z95["schwelle"]["b"], ev.zahl(z99["vorhersage"]),
              z99["schwelle"]["b"])
    steht("Fünf Reglerstände gehören zu keiner vorab festgelegten Prüfung")
    verfehlt = [n for n, k in daten["kurven"].items() if not all(z["passt"] for z in ev.regel_zeilen(k))]
    assert verfehlt == ["ST05_50", "ST05_200", "ST1_50", "ST1_200"]


def schwellen(bereiche):
    return [s for eintrag in bereiche for s in eintrag["schwellen"].values()]


def test_readme_genauigkeit(daten):
    faelle = schwellen(e for je in daten["faelle"].values() for e in je.values())
    kurven = schwellen(daten["kurven"].values())
    assert (len(faelle), sum(s["knapp"] for s in faelle)) == (156, 70)
    assert (len(kurven), sum(s["knapp"] for s in kurven)) == (72, 35)
    assert ev.zahl(100 * max(s["se"] / s["verlust"] for s in faelle)) == "1,9"
    assert ev.zahl(100 * max(s["se"] / s["verlust"] for s in kurven)) == "2,1"
    assert not any(e["verworfen"] for je in daten["faelle"].values() for e in je.values())
    assert not any(e["verworfen"] for e in daten["kurven"].values())
    steht("In den 156 Schwellen", "höchstens 1,9 %", "in den 72 Schwellen der Kurven höchstens 2,1 %",
          "70 der 156 und 35 der 72 Schwellen", "In 70 von 156 Schwellen")
    paare = {z: [(daten["faelle"][n]["101"]["schwellen"][z]["b"], daten["faelle"][n]["202"]["schwellen"][z]["b"]) for n in FAELLE]
             for z in ("0.95", "0.99")}
    assert max(abs(x - y) for x, y in paare["0.95"]) == 1
    assert max(abs(x - y) for x, y in paare["0.99"]) == 25
    assert ev.zahl(100 * max(abs(x - y) / min(x, y) for x, y in paare["0.99"])) == "5,8"
    steht("beim Ziel 95 % höchstens 1 Platz auseinander, beim Ziel 99 % bis zu 25 Plätze und bis zu 5,8 %")


def test_readme_einschwingen(daten):
    for e in daten["einschwingen"]:
        neu = e["ergebnis"]
        alt = daten["faelle"][neu["fall"]][str(neu["satz"])]
        tripel = [" / ".join(str(x["schwellen"][f"{z:.2f}"]["b"]) for z in C.ZIELE) for x in (alt, neu)]
        zeile(ev.fall_text(neu["fall"]), neu["satz"], *tripel)
    assert len(daten["einschwingen"]) == 6


def test_readme_presets(daten):
    for name, preset in C.PRESETS.items():
        s = ev.Settings(**preset)
        fall = ev.zustand(s)
        zeile(name, ev.fall_text(fall), s.b, ev.prozent(ev.punkt_bei(daten["kurven"][fall], s.b)["e"]))
    assert ev.prozent(ev.punkt_bei(daten["kurven"]["LN1"], 11)["e"]) == "93,2 %"
    steht("schafft dieselbe Pufferzahl 93,2 %", "Alle fünf Kriterien sind erfüllt (die Werte waren beim Aufschreiben bis auf einen Vergleichswert bekannt)")


def test_readme_gemessener_bereich(daten):
    vs = [e["v"] for je in daten["faelle"].values() for e in je.values()] + [e["v"] for e in daten["kurven"].values()]
    assert (ev.zahl(min(vs), 2), ev.zahl(max(vs), 1)) == ("0,06", "9,5")
    groesstes = max([s["b"] for s in schwellen(e for je in daten["faelle"].values() for e in je.values())]
                    + [s["b"] for s in schwellen(e["ergebnis"] for e in daten["einschwingen"])])
    assert 920 <= groesstes < 935
    steht("V von 0,06 bis 9,5 und kleinste B bis rund 930 (Kurven bis B = 1000)")


def test_exponentiell_gemessen_neben_exakt(daten):
    e = daten["kurven"]["EXP"]
    assert (e["schwellen"]["0.95"]["b"], e["schwellen"]["0.99"]["b"]) == (18, 100)
    assert ev.prozent(ev.punkt_bei(e, 17)["e"], 3) == "94,999 %"
    steht("gemessen wurden mit dem Zufalls-Seed 101 18 und 100 Plätze")
    satz = ev.satz_exakt_exponentiell(e)
    assert "95 % genau bei B = 17 und 99 % genau bei B = 97" in satz and "(18 bzw. 100; bei B = 17 gemessen 94,999 %)" in satz


def test_andere_lesart_ohne_puffer():
    """Beginnt Station 1 erst, wenn Station 2 frei ist (und ohne Pufferplatz), laufen alle Bearbeitungen nacheinander:
    Das Stück n endet nach der Summe aller bisherigen Zeiten. Bei gleichen Mitteln ist das halb so viel wie eine Station allein."""
    zufall = np.random.RandomState(3)                       # nur Testeingaben
    s1, s2 = zufall.randint(1, 100, 4000), zufall.randint(1, 100, 4000)
    frei2 = 0
    for a, c in zip(s1.tolist(), s2.tolist()):
        frei2 = (frei2 + a) + c                             # Station 1 beginnt bei frei2, dann rechnet Station 2
    assert frei2 == int(s1.sum() + s2.sum())
    durchsatz = len(s1) / frei2
    einzeln = (len(s1) / s1.sum() + len(s2) / s2.sum()) / 2
    assert durchsatz / einzeln == pytest.approx(0.5, abs=0.001)
    hier = pfe_linie.fenster(s1.astype(np.int64), s2.astype(np.int64), 0, 100).wirkungsgrad()[0]
    assert hier > 0.7                                       # die Lesart der Demo schafft deutlich mehr


def test_annahmen_wortgleich():
    assert C.ANNAHMEN_MARKDOWN in README


def test_annahmentext_nennt_die_gezaehlten_zahlen():
    assert (len(C.VORAB_UNABHAENGIG), len(C.VORAB_LANGZEIT), C.WIEDERHOLUNGEN, C.ABLAUF_STUECKE) == (12, 7, 50, 60)
    for teil in ("an 12 Fällen", "an 7 gewählten neuen Fällen", "aus 50 Wiederholungen", "die ersten 60 Stücke"):
        assert teil in C.ANNAHMEN_MARKDOWN


def test_wo_die_faustregel_in_der_readme_steht_steht_die_ausnahme_im_selben_abschnitt():
    """Jeder Abschnitt (zwischen zwei Überschriften), der die Faktoren 17 oder 97 der Regel nennt, nennt die Ausnahme."""
    for abschnitt in re.split(r"\n#{2,3} ", README):
        if re.search(r"(17|97) ·|Faustregel B|Faktoren 17 und 97", abschnitt) and "| Zahl in README" not in abschnitt:
            assert "Stillst" in abschnitt, abschnitt[:80]


def test_readme_nennt_die_testzahl():
    aus = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")],
                         capture_output=True, text=True, encoding="utf-8", cwd=ROOT, stdin=subprocess.DEVNULL, check=True).stdout
    anzahl = int(re.search(r"(\d+) tests? collected", aus).group(1))
    steht(f"Die Suite sammelt {anzahl} Tests.")


def test_dateistruktur_nennt_jedes_modul():
    for pfad in list(ROOT.glob("*.py")) + list((ROOT / "tools").glob("*.py")):
        assert pfad.name in README, pfad.name


def test_keine_planungsbegriffe_in_app_und_readme():
    texte = [README] + [p.read_text(encoding="utf-8") for p in ROOT.glob("*.py")]
    for text in texte:
        for wort in ("Vormessung", "Abschnitt A", "Abschnitt B", "Phase 0", "H1:", "L1:", "L2:", "TO" + "DO", "Saatwert"):
            assert wort not in text, wort
