"""Die vorgerechnete Datei: Vollständigkeit, innere Stimmigkeit und eine Stichprobe, neu gerechnet."""

import json
from pathlib import Path

import pytest

import generate_precomputed as G
import pfe_constants as C
import pfe_evaluation as ev
import pfe_langzeit as lz
from pfe_faelle import ALLE_FAELLE, FAELLE, KURVEN_B, KURVEN_SATZ, REGLER_ZUSTAENDE

DATEN = json.loads((Path(__file__).resolve().parent.parent / "precomputed.json").read_text(encoding="utf-8"))
ALLE = [(name, satz) for name in FAELLE for satz in C.SAETZE]


def eintrag(name, satz):
    return DATEN["faelle"][name][str(satz)]


def test_alle_faelle_in_beiden_saetzen():
    assert list(DATEN["faelle"]) == list(FAELLE)
    assert all(sorted(DATEN["faelle"][n]) == sorted(str(s) for s in C.SAETZE) for n in FAELLE)
    assert DATEN["saetze"] == list(C.SAETZE) and DATEN["wiederholungen"] == C.WIEDERHOLUNGEN


@pytest.mark.parametrize("name,satz", ALLE)
def test_schwellen_laenge_und_genauigkeit(name, satz):
    e = eintrag(name, satz)
    assert e["v"] == pytest.approx(lz.v_mittel(FAELLE[name]), rel=1e-12)
    w0, n0 = ev.vorlauf_laenge(e["v"])
    faktor = 2 ** len(e["verworfen"])                       # jede Verlängerung verdoppelt Vorlauf und Länge
    assert (e["w"], e["n"]) == (faktor * w0, faktor * n0)
    for ziel in C.ZIELE:
        s = e["schwellen"][f"{ziel:.2f}"]
        assert s is not None, "Ziel über der Obergrenze"
        punkt = e["punkte"][str(s["b"])]
        assert punkt["e"] == s["e"] >= ziel
        if s["b"] > 0:
            assert e["punkte"][str(s["b"] - 1)]["e"] < ziel
        assert s["genau"] and s["se"] <= C.SE_ANTEIL_MAX * s["verlust"]
    assert e["monoton"] and G.monoton({int(b): p for b, p in e["punkte"].items()})


@pytest.mark.parametrize("name,satz", ALLE)
def test_ziehung_ueber_die_volle_laenge(name, satz):
    """Mittel auf 1 %; V aus Blocksummen höchstens max(5 %, 4 Standardabweichungen der Schätzung) neben der Rechnung
    (bei V unter 0,2 höchstens 0,01). Standardabweichung der Blockschätzung: sqrt(2 / (Blöcke - 1)), bei 200 000 Stücken
    und 50 Wiederholungen 2,0 %.

    Geändert am 2026-12-01 nach dem ersten Lauf: zuerst stand hier fest 5 % (2,5 Standardabweichungen). Zwei Ströme
    (Satz 101: exponentiell Station 1, Stillstände Station 2) lagen bei 5,1 %. Gegenprobe mit 40 anderen Seeds:
    Verhältnis im Mittel 1,003 (Standardfehler 0,003), Standardabweichung 0,020, kein Wert über 5 %. Diese Probe ist eine
    Selbstprüfung der Ziehung und kein Kriterium einer Hypothese."""
    e = eintrag(name, satz)
    bloecke = e["n"] // G.BLOCKLAENGE_V * e["wiederholungen"]
    for k in e["erzeuger"]:
        assert k["mittel"] == pytest.approx(1.0, abs=0.01)
        v = k["v_rechnung"]
        assert abs(k["v_bloecke"] - v) <= (0.01 if v < 0.2 else max(0.05, 4 * (2 / (bloecke - 1)) ** 0.5) * v)


def test_massprueung_in_der_datei():
    zeilen = DATEN["masspruefung"]
    assert [(z["satz"], z["b"]) for z in zeilen] == [(s, b) for s in C.SAETZE for b in C.MASSPRUEFUNG_B]
    for z in zeilen:
        assert z["exakt"] == pytest.approx((z["b"] + 2) / (z["b"] + 3), rel=1e-15)
        assert z["passt"] and abs(z["e"] - z["exakt"]) <= 3 * z["se"]


def test_einschwingen_je_familie_mit_doppelter_laenge():
    import hypothesen as H
    assert [e["familie"] for e in DATEN["einschwingen"]] == list(H.FAMILIEN)
    for eint in DATEN["einschwingen"]:
        neu = eint["ergebnis"]
        alt = eintrag(neu["fall"], neu["satz"])
        assert (neu["w"], neu["n"]) == (2 * alt["w"], 2 * alt["n"])
        groesstes = max(eintrag(n, s)["schwellen"]["0.99"]["b"] for n in H.FAMILIEN[eint["familie"]] for s in C.SAETZE)
        assert alt["schwellen"]["0.99"]["b"] == groesstes


STICHPROBE = [("EXP", 101), ("EXP", 202), ("LN05", 101), ("E4", 202), ("ST05_50", 101), ("PH05_Q02", 202), ("M3", 101),
              ("M4", 202), ("EXP_E16", 101)]


@pytest.mark.parametrize("name,satz", STICHPROBE)
def test_stichprobe_neu_gerechnet(name, satz):
    """An der 95-%-Schwelle neu gezogen und gerechnet. Zeiten und Rekursion sind ganzzahlig und plattformfest; nur die
    Mittelwerte sind Gleitkommasummen, daher ein enges Band statt Bitgleichheit."""
    e = eintrag(name, satz)
    s1, s2 = G.ziehe_fall(FAELLE[name], satz, e["n"], C.WIEDERHOLUNGEN)
    b = e["schwellen"]["0.95"]["b"]
    neu = G.punkt(s1, s2, b, e["w"])
    for feld, wert in e["punkte"][str(b)].items():
        assert neu[feld] == pytest.approx(wert, rel=1e-9, abs=1e-12), feld


def test_suche_findet_die_gespeicherten_schwellen_wieder():
    """Eine vollständige Suche neu: derselbe Weg, dieselben Schwellen."""
    e = eintrag("LN05", 101)
    s1, s2 = G.ziehe_fall(FAELLE["LN05"], 101, e["n"], C.WIEDERHOLUNGEN)
    schwellen, _ = G.suche(s1, s2, e["w"])
    assert {z: s["b"] for z, s in schwellen.items()} == {z: s["b"] for z, s in e["schwellen"].items()}


# ---------------------------------------------------------------------- Kurven je Reglerstand (Zufalls-Seed 101)


def test_eine_kurve_je_reglerstand():
    assert list(DATEN["kurven"]) == list(REGLER_ZUSTAENDE.values())


@pytest.mark.parametrize("name", list(REGLER_ZUSTAENDE.values()))
def test_kurve_ist_stimmig(name):
    k = DATEN["kurven"][name]
    assert k["satz"] == KURVEN_SATZ and k["v"] == pytest.approx(lz.v_mittel(ALLE_FAELLE[name]), rel=1e-12)
    w0, n0 = ev.vorlauf_laenge(k["v"])
    faktor = 2 ** len(k["verworfen"])
    assert (k["w"], k["n"]) == (faktor * w0, faktor * n0)
    kurve = k["kurve"]
    assert kurve["b"] == list(KURVEN_B) and all(len(kurve[f]) == len(KURVEN_B) for f in G.KURVEN_FELDER)
    assert all(y >= x - 1e-12 for x, y in zip(kurve["e"], kurve["e"][1:])) and k["monoton"]
    assert all(0 < e <= 1.01 for e in kurve["e"]) and all(0 <= x < 1 for f in ("blockiert", "wartet") for x in kurve[f])
    assert all(0 <= bestand <= b + 1e-9 for b, bestand in zip(kurve["b"], kurve["bestand"]))
    for ziel in C.ZIELE:
        s = k["schwellen"][f"{ziel:.2f}"]
        assert s is not None and s["e"] >= ziel and s["genau"] and s["se"] <= C.SE_ANTEIL_MAX * s["verlust"]
        for b, e in zip(kurve["b"], kurve["e"]):                  # das Raster widerspricht dem kleinsten B nicht
            assert (e >= ziel) == (b >= s["b"]), (ziel, b)
    for g in k["erzeuger"]:
        bloecke = k["n"] // G.BLOCKLAENGE_V * k["wiederholungen"]
        assert g["mittel"] == pytest.approx(1.0, abs=0.01)
        v = g["v_rechnung"]
        assert abs(g["v_bloecke"] - v) <= (0.012 if v < 0.2 else max(0.05, 4 * (2 / (bloecke - 1)) ** 0.5) * v)


@pytest.mark.parametrize("name", [n for n in REGLER_ZUSTAENDE.values() if n in FAELLE])
def test_kurve_gleicht_dem_fall_mit_demselben_seed(name):
    """Zwei getrennte Rechnungen mit denselben Zufallszahlen: gleiche Schwellen, gleiche Werte an gemeinsamen B."""
    k, e = DATEN["kurven"][name], eintrag(name, KURVEN_SATZ)
    assert k["schwellen"] == e["schwellen"]
    for b, p in e["punkte"].items():
        if int(b) in KURVEN_B:
            assert k["kurve"]["e"][KURVEN_B.index(int(b))] == p["e"]


@pytest.mark.parametrize("name,b", [("EXP", 17), ("LN05", 4), ("AR05_N06", 0), ("ST05_50", 0)])
def test_stichprobe_kurve_neu_gerechnet(name, b):
    k = DATEN["kurven"][name]
    s1, s2 = G.ziehe_fall(ALLE_FAELLE[name], KURVEN_SATZ, k["n"], C.WIEDERHOLUNGEN)
    neu = G.punkt(s1, s2, b, k["w"])
    i = KURVEN_B.index(b)
    for feld in G.KURVEN_FELDER:
        assert neu[feld] == pytest.approx(k["kurve"][feld][i], rel=1e-9, abs=1e-12), feld
