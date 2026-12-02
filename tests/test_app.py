"""AppTest: Standard, jedes Preset, Permalink, jede Reglerwahl, jeder Regler an seinen Grenzen, Primäransicht und Experimente."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import pfe_constants as C
import pfe_evaluation as E
from conftest import ROOT
from pfe_faelle import REGLER_ZUSTAENDE

APP = str(ROOT / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
PARAMETER = {"erlang": ("evk_select",), "lognormal": ("lvk_select",), "stillstand": ("svk_select", "sjede_select"),
             "phasen": ("pvk_select", "pq_select"), "ar1": ("ar_select",)}
URL = {"evk_select": "evk", "lvk_select": "lvk", "svk_select": "svk", "sjede_select": "jede", "pvk_select": "pvk", "pq_select": "q",
       "ar_select": "ar"}


def pruefe(at):
    assert not at.exception, [str(e.value) for e in at.exception]
    assert not at.error, [e.value for e in at.error]           # insbesondere keine Meldung des Verlauf-Prüfers


def start(params=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    pruefe(at)
    return at


def metriken(at):
    return {m.label: m.value for m in at.metric}


def beschreibung(at):
    return next(c.value for c in at.caption if c.value.startswith("Beide Stationen: "))


def verdikte(at):
    return [el.value for art in (at.success, at.info, at.warning) for el in art]


def tabelle(at, spalte):
    for t in at.dataframe:
        if spalte in t.value.columns:
            return t.value.to_dict("records")
    raise AssertionError(f"Tabelle mit Spalte {spalte} fehlt")


def test_standard(daten):
    at = start()
    m = metriken(at)
    eintrag = daten["kurven"]["EXP"]
    p = E.punkt_bei(eintrag, 17)
    assert m["Wirkungsgrad"] == E.prozent(p["e"]) == "95,0 %"
    assert m["Station 1 blockiert"] == E.prozent(p["blockiert"]) and m["Station 2 wartet"] == E.prozent(p["wartet"])
    assert m["Mittlerer Bestand im Puffer"] == f"{E.zahl(p['bestand'])} Stück"
    assert m["Kleinstes B für 90 %"] == E.b_text(eintrag["schwellen"]["0.90"], 0.90)
    assert m["Kleinstes B für 99 %"].startswith("≈ ")
    assert beschreibung(at) == "Beide Stationen: exponentiell (VK 1). Puffer: 17 Plätze."
    assert E.verdict_regel("EXP", eintrag)[1] in verdikte(at)
    assert at.title[0].value == "🧩 Wie viel Puffer entkoppelt?"


def test_alle_experimente_zeigen_ihre_verdikte(daten):
    at = start()
    texte = verdikte(at)
    erwartet = [E.verdict_letzte_prozent(), E.verdict_unabhaengig(E.zeilen_unabhaengig(daten)),
                E.verdict_halbe_streuung(E.zeilen_halbe_streuung(daten)), E.verdict_gleicher_vk(daten), E.verdict_stillstaende(daten),
                E.verdict_langzeit(E.zeilen_langzeit(daten), daten), E.verdict_vk2(E.zeilen_langzeit(daten))]
    for _, text in erwartet:
        assert text in texte
    assert len(tabelle(at, "gemessen B95 (101 / 202)")) == 12
    assert len(tabelle(at, "ohne Puffer (101 / 202)")) == 6
    assert len(tabelle(at, "17 · V")) == 7
    assert len(tabelle(at, "Verhältnis")) == 8
    assert len(tabelle(at, "Urteil")) == 2
    assert [s.value for s in at.subheader] == [
        "🔬 Experiment 1: Die letzten Prozent sind teuer", "🔬 Experiment 2: Halbe Streuung, ein Viertel Puffer (unabhängige Zeiten)",
        "🔬 Experiment 3: Gleiche Streuung je Stück, anderer Bedarf", "🔬 Experiment 4: Die Streuung über viele Stücke"]
    assert [e.label for e in at.expander] == ["💬 In einfachen Worten", "So funktioniert die Linie",
                                              "⚠️ Annahmen, Grenzen und bekannte Probleme", "📐 Mathematische Formulierung"]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset(daten, name):
    at = start()
    at.sidebar.button(key=f"preset_{name}").click().run()
    pruefe(at)
    preset = C.PRESETS[name]
    s = E.Settings(**preset)
    assert metriken(at)["Wirkungsgrad"] == E.prozent(E.punkt_bei(daten["kurven"][E.zustand(s)], s.b)["e"])
    assert beschreibung(at) == f"Beide Stationen: {E.fall_text(E.zustand(s))}. Puffer: {E.plaetze(s.b)}."
    assert any("Zufalls-Seed 1." in c.value for c in at.caption)


@pytest.mark.parametrize("wahl", list(REGLER_ZUSTAENDE), ids=[REGLER_ZUSTAENDE[w] for w in REGLER_ZUSTAENDE])
def test_jede_reglerwahl_ueber_den_permalink(daten, wahl):
    verteilung, *werte = wahl
    if verteilung == "ar1":
        werte = [next(k for k, v in C.AR_WAHL.items() if v == tuple(werte))]
    params = {"art": verteilung, "b": "3", **{URL[k]: str(w) for k, w in zip(PARAMETER[verteilung], werte)}}
    at = start(params)
    name = REGLER_ZUSTAENDE[wahl]
    assert beschreibung(at) == f"Beide Stationen: {E.fall_text(name)}. Puffer: 3 Plätze."
    assert metriken(at)["Wirkungsgrad"] == E.prozent(E.punkt_bei(daten["kurven"][name], 3)["e"])
    assert E.verdict_regel(name, daten["kurven"][name])[1] in verdikte(at)


def test_permalink_rastet_ein_und_verwirft_unsinn():
    at = start({"art": "lognormal", "lvk": "7", "b": "9999", "seed": "-4"})
    assert beschreibung(at) == "Beide Stationen: lognormal, VK 0,5. Puffer: 1000 Plätze."
    assert at.sidebar.number_input(key="seed_input").value == 0
    at = start({"art": "unfug", "b": "abc"})
    assert beschreibung(at) == "Beide Stationen: exponentiell (VK 1). Puffer: 17 Plätze."


@pytest.mark.parametrize("verteilung", list(PARAMETER))
@pytest.mark.parametrize("rand", [0, -1], ids=["erste", "letzte"])
def test_jeder_parameter_an_seinen_raendern(verteilung, rand):
    at = start()
    at.sidebar.selectbox(key="verteilung_select").set_value(verteilung).run()
    pruefe(at)
    for key in PARAMETER[verteilung]:
        regler = at.sidebar.selectbox(key=key)
        optionen = {"evk_select": C.ERLANG_VK, "lvk_select": C.LOGNORMAL_VK, "svk_select": C.STILLSTAND_VK,
                    "sjede_select": C.STILLSTAND_JEDE, "pvk_select": C.PHASEN_VK, "pq_select": C.PHASEN_Q,
                    "ar_select": tuple(C.AR_WAHL)}[key]
        regler.set_value(optionen[rand]).run()
        pruefe(at)
    for b in (C.B_RASTER[0], C.B_RASTER[-1]):
        at.sidebar.select_slider(key="b_slider").set_value(b).run()
        pruefe(at)


@pytest.mark.parametrize("seed", [0, C.SEED_MAX])
def test_seed_wirkt_nur_auf_das_ablaufbild(seed):
    at = start()
    vorher = metriken(at)
    at.sidebar.number_input(key="seed_input").set_value(seed).run()
    pruefe(at)
    assert metriken(at) == vorher
    assert any(f"mit dem Zufalls-Seed {seed}." in c.value and "Nur dieses Bild hängt am Zufalls-Seed" in c.value for c in at.caption)


def test_wuerfelknopf_aendert_nur_den_seed():
    at = start()
    vorher = metriken(at)
    knopf = next(b for b in at.sidebar.button if b.label == "🎲 Neues Ablaufbild generieren")
    knopf.click().run()
    pruefe(at)
    assert metriken(at) == vorher


def test_pdf_knopf_ist_da():
    at = start()
    knoepfe = at.get("download_button")
    assert len(knoepfe) == 1 and knoepfe[0].proto.label == "📄 PDF-Bericht herunterladen"
