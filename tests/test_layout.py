"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden sichtbaren Regler mit dem Preset). Die Tests stellen
sicher, dass JEDER Regler der Seitenleiste in SETTING_SPECS steht und dass jede Änderung die Markierung aufhebt."""

import pytest
from streamlit.testing.v1 import AppTest

import pfe_constants as C
import pfe_presets as P
from conftest import ROOT

APP = str(ROOT / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _markiert(at) -> list:
    return [name for name, typ in _typen(at).items() if typ == "primary"]


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert _markiert(_app()) == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _markiert(at) == [name]
    at.run()
    assert _markiert(at) == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    schluessel = set()
    for verteilung in C.VERTEILUNGEN:
        at.sidebar.selectbox(key="verteilung_select").set_value(verteilung).run()
        schluessel |= {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert schluessel == set(P.SETTING_SPECS)


def _preset_mit(state_key):
    """Ein Preset, bei dem dieser Regler sichtbar ist."""
    art = P.SICHTBAR_BEI.get(state_key)
    return next(n for n, p in C.PRESETS.items() if art is None or p["verteilung"] == art)


ANDERS = {"verteilung_select": "lognormal", "evk_select": 0.25, "lvk_select": 2.0, "svk_select": 1.0, "sjede_select": 200,
          "pvk_select": 1.0, "pq_select": 0.2, "ar_select": "05_p095", "b_slider": 33, "seed_input": 77}
ART = {"b_slider": "select_slider", "seed_input": "number_input"}


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    name = _preset_mit(state_key)
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _markiert(at) == [name]
    getattr(at.sidebar, ART.get(state_key, "selectbox"))(key=state_key).set_value(ANDERS[state_key]).run()
    assert not at.exception and _markiert(at) == []
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _markiert(at) == [name]
