"""Presets: Vollständigkeit, gültige Werte, Standard = erstes Preset, und die vorab festgelegten Abnahmekriterien."""

import preset_kriterien as K
import pytest

import pfe_constants as C
import pfe_evaluation as E
import pfe_presets as P


def einstellungen(preset) -> E.Settings:
    return E.Settings(**preset)


def test_jedes_preset_hat_eine_hilfe_und_nur_bekannte_schluessel():
    assert list(C.PRESETS) == list(C.PRESET_HELP) == list(K.PRESETS)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_werte_sind_erlaubt():
    for preset in C.PRESETS.values():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            assert P.gueltig(spec, value) == value, (key, value)


def test_jedes_preset_setzt_die_parameter_seiner_verteilung():
    for preset in C.PRESETS.values():
        verteilung = preset["verteilung"]
        for state_key, art in P.SICHTBAR_BEI.items():
            schluessel = next(k for k, s in P.PRESET_KEYS.items() if s == state_key)
            assert (schluessel in preset) == (art == verteilung)


def test_standard_ist_das_erste_preset():
    assert einstellungen(next(iter(C.PRESETS.values()))) == E.Settings()


def test_setting_specs_decken_jeden_preset_schluessel_ab():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert set(P.SICHTBAR_BEI) == set(P.AUSBLENDBAR)


def test_alle_ablaufbilder_der_presets_haben_denselben_vorab_gewaehlten_seed():
    assert {p["seed"] for p in C.PRESETS.values()} == {K.SEED_ABLAUFBILD}


def test_presets_zeigen_den_fall_der_kriterien():
    for name, preset in C.PRESETS.items():
        s = einstellungen(preset)
        assert (E.zustand(s), s.b) == (K.PRESETS[name]["zustand"], K.PRESETS[name]["b"]), name


@pytest.mark.parametrize("name", list(K.PRESETS))
def test_abnahmekriterium(daten, name):
    k = K.PRESETS[name]
    eintrag = daten["kurven"][k["zustand"]]
    assert eintrag["satz"] == K.SATZ
    e = E.punkt_bei(eintrag, k["b"])["e"]
    if "e_min" in k:
        assert e >= k["e_min"], e
    if "e_max" in k:
        assert e <= k["e_max"], e
    if "e_unter" in k:
        assert e < k["e_unter"], e
    if "b99_mindestens_mal_b95" in k:
        assert eintrag["schwellen"]["0.99"]["b"] >= k["b99_mindestens_mal_b95"] * eintrag["schwellen"]["0.95"]["b"]
    if "vergleich" in k:
        vergleich = E.punkt_bei(daten["kurven"][k["vergleich"]], k["b"])["e"]
        assert e - vergleich >= k["vergleich_mindestens_darunter"], (e, vergleich)


def test_gueltig_rastet_b_ein_und_weist_unbekanntes_ab():
    spec = P.SETTING_SPECS["b_slider"]
    assert [P.gueltig(spec, x) for x in ("-5", "17", "42", "43", "47", "999999", "0")] == [0, 17, 40, 45, 45, 1000, 0]
    for falsch in ("x", "", "inf"):
        assert P.gueltig(spec, falsch) is None
    assert P.gueltig(P.SETTING_SPECS["lvk_select"], "0.3") is None
    assert P.gueltig(P.SETTING_SPECS["lvk_select"], "1.5") == 1.5
    assert P.gueltig(P.SETTING_SPECS["verteilung_select"], "gamma") is None
    assert P.gueltig(P.SETTING_SPECS["seed_input"], "-3") == 0
    assert P.gueltig(P.SETTING_SPECS["seed_input"], "12345678") == C.SEED_MAX
