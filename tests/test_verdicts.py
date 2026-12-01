"""Verdikte und Darstellung an von Hand gesetzten Werten: jeder Zweig, jede Grenze."""

import pytest

import pfe_constants as C
import pfe_evaluation as E
from pfe_faelle import ALLE_FAELLE, REGLER_ZUSTAENDE


def eintrag(v, b95, b99, knapp95=False, e0=0.7):
    def s(b, knapp):
        return None if b is None else {"b": b, "knapp": knapp}
    return {"v": v, "schwellen": {"0.90": s(2, False), "0.95": s(b95, knapp95), "0.99": s(b99, False)},
            "kurve": {"b": [0], "e": [e0], "se": [0.0], "blockiert": [0.0], "wartet": [0.0], "bestand": [0.0]}}


def test_beide_ziele_passen():
    kind, text = E.verdict_regel("LN1", eintrag(1.0, 17, 98))
    assert kind == "success"
    assert "bei 95 % gemessen 17, Faustregel 17,0 (erlaubt ± 4,2): **passt**" in text
    assert "bei 99 % gemessen ≈ 98, Faustregel 97,0 (erlaubt ± 14,5" in text
    assert "vorab festgelegten Prüffällen" in text and E.AUSNAHME in text


@pytest.mark.parametrize("b95,b99", [(23, 97), (17, 120), (None, 97)])
def test_ein_ziel_verfehlt(b95, b99):
    kind, text = E.verdict_regel("PH05_Q02", eintrag(1.0, b95, b99))
    assert kind == "warning" and "**nicht** bei beiden Zielen" in text and "**passt nicht**" in text
    assert "Ursache dafür ist nicht gemessen" in text and "kein vorab festgelegter Prüffall" in text and E.AUSNAHME in text


def test_stillstaende_sind_die_ausnahme_auch_wenn_alles_passt():
    kind, text = E.verdict_regel("ST1_50", eintrag(1.0, 17, 97, e0=0.91))
    assert kind == "warning" and text.startswith("**Seltene lange Stillstände sind eine Ausnahme der Faustregel**")
    assert "Ohne Puffer liegt der Wirkungsgrad hier schon bei 91,0 %" in text


def test_kleine_vorhersage_ab_der_grenze():
    wenig = "prüft hier wenig"
    assert wenig in E.verdict_regel("E16", eintrag(0.0625, 1, 6))[1]
    assert wenig in E.verdict_regel("AR05_N06", eintrag(2.99 / 17, 2, 17))[1]
    assert wenig not in E.verdict_regel("LN05", eintrag(3.0 / 17, 3, 17))[1]          # genau 3 Plätze: nicht mehr klein


@pytest.mark.parametrize("name,stand", [("EXP", "vorab_unabhaengig"), ("LN05_LN15", "vorab_unabhaengig"), ("M6", "vorab_langzeit"),
                                        ("M1", "vorab_langzeit"), ("PH05_Q005", "gezeigt"), ("PH1_Q005", "gezeigt"),
                                        ("AR1_P08", "gezeigt"), ("ST05_50", "ausnahme")])
def test_pruefstand(name, stand):
    assert E.pruefstand(name) == stand


def test_b_text_mit_ungefaehrzeichen():
    assert E.b_text({"b": 4, "knapp": False}, 0.95) == "4"
    assert E.b_text({"b": 4, "knapp": True}, 0.95) == "≈ 4"
    assert E.b_text({"b": 97, "knapp": False}, 0.99) == "≈ 97"
    assert E.b_text(None, 0.95) == f"über {C.OBERGRENZE_B}"


def test_zahlen_mit_komma():
    assert E.zahl(4.25) == "4,2" and E.zahl(0.5, 2) == "0,50" and E.prozent(0.9512) == "95,1 %"
    assert E.kurz(0.5) == "0,5" and E.kurz(-0.6) == "−0,6" and E.kurz(1.0) == "1" and E.kurz(0.02) == "0,02"
    assert E.spanne([4, 4]) == "4" and E.spanne([45, 46]) == "45 bis 46"


def test_beschreibungen_aller_arten():
    assert E.art_text(("erlang", 1)) == "exponentiell (VK 1)"
    assert E.art_text(("erlang", 4)) == "Erlang, VK 0,5" and E.art_text(("erlang", 16)) == "Erlang, VK 0,25"
    assert E.art_text(("lognormal", 1.5)) == "lognormal, VK 1,5"
    assert E.art_text(("stillstand", 0.5, 0.005)) == "seltene Stillstände, VK 0,5, jede 200. Bearbeitung"
    assert E.art_text(("phasen", 1.0, 0.02, 0.4)) == "Phasen, VK 1, q = 0,02"
    assert E.art_text(("ar1", 0.5, -0.6)) == "AR(1), VK 0,5, φ = −0,6"
    with pytest.raises(ValueError):
        E.art_text(("x", 1))
    assert E.fall_text("LN05") == "lognormal, VK 0,5"
    assert E.fall_text("LN05_LN15") == "Station 1 lognormal, VK 0,5; Station 2 lognormal, VK 1,5"
    assert len({E.fall_text(n) for n in ALLE_FAELLE}) == len(ALLE_FAELLE)


def test_exaktes_b_von_hand():
    """(B+2)/(B+3) >= 0,9 ab B = 7 (9/10), >= 0,95 ab 17 (19/20), >= 0,99 ab 97 (99/100): jeweils genau erreicht."""
    assert [E.exaktes_b_exponentiell(p) for p in (66, 75, 90, 95, 99)] == [0, 1, 7, 17, 97]
    kind, text = E.verdict_letzte_prozent()
    assert kind == "info" and "7 Plätze für 90 %, 17 für 95 %, 97 für 99 %" in text and "kommen 80 Plätze dazu" in text


def test_experiment_2_wird_zur_warnung_wenn_ein_fall_nicht_passt(daten):
    zeilen = E.zeilen_unabhaengig(daten)
    assert E.verdict_unabhaengig(zeilen)[0] == "success"
    zeilen[3] = {**zeilen[3], "passt": [True, False]}
    kind, text = E.verdict_unabhaengig(zeilen)
    assert kind == "warning" and "12 von 12 (Zufalls-Seed 101) und 11 von 12 (Zufalls-Seed 202)" in text and E.AUSNAHME in text


def test_experiment_4_wird_zur_warnung_wenn_ein_fall_nicht_passt(daten):
    zeilen = E.zeilen_langzeit(daten)
    assert E.verdict_langzeit(zeilen, daten)[0] == "success"
    zeilen[0] = {**zeilen[0], 0.99: {**zeilen[0][0.99], "passt": [False, True]}}
    kind, text = E.verdict_langzeit(zeilen, daten)
    assert kind == "warning" and "bei 99 % 6 von 7 und 7 von 7" in text


@pytest.mark.parametrize("name", list(REGLER_ZUSTAENDE.values()))
def test_jeder_reglerstand_hat_ein_verdikt_mit_ausnahme_oder_als_ausnahme(daten, name):
    kind, text = E.verdict_regel(name, daten["kurven"][name])
    assert kind in ("success", "warning") and "Stillstände" in text
