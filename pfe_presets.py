"""Permalink (Begrenzen und Einrasten), Presets, aktives Preset, die ausblendbaren Parameter-Regler und Zufalls-Seed-Button."""

import random
from dataclasses import dataclass

import streamlit as st

import pfe_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None
    rastet_ein: bool = False          # ein Wert zwischen den Optionen rastet auf die nächste ein


SETTING_SPECS = {
    "verteilung_select": SettingSpec("art", str, C.DEFAULT_VERTEILUNG, options=tuple(C.VERTEILUNGEN)),
    "evk_select": SettingSpec("evk", float, C.DEFAULT_EVK, options=C.ERLANG_VK),
    "lvk_select": SettingSpec("lvk", float, C.DEFAULT_LVK, options=C.LOGNORMAL_VK),
    "svk_select": SettingSpec("svk", float, C.DEFAULT_SVK, options=C.STILLSTAND_VK),
    "sjede_select": SettingSpec("jede", int, C.DEFAULT_SJEDE, options=C.STILLSTAND_JEDE),
    "pvk_select": SettingSpec("pvk", float, C.DEFAULT_PVK, options=C.PHASEN_VK),
    "pq_select": SettingSpec("q", float, C.DEFAULT_PQ, options=C.PHASEN_Q),
    "ar_select": SettingSpec("ar", str, C.DEFAULT_AR, options=tuple(C.AR_WAHL)),
    "b_slider": SettingSpec("b", int, C.DEFAULT_B, C.B_RASTER[0], C.B_RASTER[-1], options=C.B_RASTER, rastet_ein=True),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"verteilung": "verteilung_select", "evk": "evk_select", "lvk": "lvk_select", "svk": "svk_select", "sjede": "sjede_select",
               "pvk": "pvk_select", "pq": "pq_select", "ar": "ar_select", "b": "b_slider", "seed": "seed_input"}

# Parameter-Regler gibt es nur bei ihrer Verteilung. Ihr Wert wird unter einem zweiten Schlüssel aufbewahrt, solange sie nicht
# gezeichnet werden.
SICHTBAR_BEI = {"evk_select": "erlang", "lvk_select": "lognormal", "svk_select": "stillstand", "sjede_select": "stillstand",
                "pvk_select": "phasen", "pq_select": "phasen", "ar_select": "ar1"}
AUSBLENDBAR = {key: f"_kept_{key}" for key in SICHTBAR_BEI}


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def gueltig(spec, value):
    """Wert aus der Adresszeile einpassen: einrasten, begrenzen bzw. auf eine erlaubte Auswahl prüfen; None, wenn unbrauchbar."""
    try:
        value = spec.caster(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if spec.rastet_ein:
        return min(spec.options, key=lambda o: (abs(o - value), o))
    if spec.options is not None:
        return value if value in spec.options else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def wert(state_key):
    """Der geltende Wert eines Reglers, auch wenn er gerade nicht gezeichnet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in AUSBLENDBAR:
        return st.session_state.get(state_key, st.session_state.get(AUSBLENDBAR[state_key], spec.default))
    return st.session_state.get(state_key, spec.default)


def sichtbar(state_key, verteilung) -> bool:
    return SICHTBAR_BEI.get(state_key, verteilung) == verteilung


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key in AUSBLENDBAR:
            continue                      # nie in einem Lauf schreiben, in dem der Regler nicht gezeichnet wird
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Unmittelbar vor dem Zeichnen eines ausblendbaren Reglers: den aufbewahrten Wert einsetzen."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(AUSBLENDBAR[state_key], SETTING_SPECS[state_key].default)


def merke_widget(state_key):
    """Nach dem Zeichnen: den Wert für die Zeit ohne Regler aufbewahren."""
    st.session_state[AUSBLENDBAR[state_key]] = st.session_state[state_key]


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die erlaubten Werte eingepasst."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = gueltig(spec, qp[spec.url_param])
            if value is None:
                continue
            st.session_state[AUSBLENDBAR.get(state_key, state_key)] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(verteilung):
    """Die Adresszeile spiegelt die geltende Konfiguration; Parameter anderer Verteilungen stehen nicht darin."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            if sichtbar(state_key, verteilung):
                st.query_params[spec.url_param] = str(wert(state_key))
            elif spec.url_param in st.query_params:
                del st.query_params[spec.url_param]
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        value = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)
        if state_key in AUSBLENDBAR:
            st.session_state.pop(state_key, None)
            st.session_state[AUSBLENDBAR[state_key]] = value
        else:
            st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte genau den geltenden Einstellungen entsprechen, sonst None.

    Parameter anderer Verteilungen zählen nicht."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    verteilung = wert("verteilung_select")
    for name, preset in C.PRESETS.items():
        if all(wert(state_key) == preset.get(preset_key_of[state_key], spec.default)
               for state_key, spec in SETTING_SPECS.items() if sichtbar(state_key, verteilung)):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""),
                  key=f"preset_{name}", type="primary" if aktiv == name else "secondary")


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
