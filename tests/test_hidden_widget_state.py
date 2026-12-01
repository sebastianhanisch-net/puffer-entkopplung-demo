"""Die ausblendbaren Parameter-Regler: Nach dem Wiedereinblenden zeigt jeder den Wert, mit dem die App rechnet."""

from streamlit.testing.v1 import AppTest

from conftest import ROOT

APP = str(ROOT / "app.py")


def start(params=None):
    at = AppTest.from_file(APP, default_timeout=300)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception
    return at


def beschreibung(at):
    return next(c.value for c in at.caption if c.value.startswith("Beide Stationen: "))


def art(at, wert):
    at.sidebar.selectbox(key="verteilung_select").set_value(wert).run()
    assert not at.exception


def test_wert_bleibt_ueber_das_ausblenden_erhalten():
    at = start()
    art(at, "phasen")
    at.sidebar.selectbox(key="pq_select").set_value(0.02).run()
    at.sidebar.selectbox(key="pvk_select").set_value(1.0).run()
    art(at, "lognormal")
    at.sidebar.selectbox(key="lvk_select").set_value(2.0).run()
    assert beschreibung(at).startswith("Beide Stationen: lognormal, VK 2.")
    art(at, "phasen")
    assert at.sidebar.selectbox(key="pq_select").value == 0.02 and at.sidebar.selectbox(key="pvk_select").value == 1.0
    assert beschreibung(at).startswith("Beide Stationen: Phasen, VK 1, q = 0,02.")
    art(at, "lognormal")
    assert at.sidebar.selectbox(key="lvk_select").value == 2.0 and "VK 2." in beschreibung(at)


def test_preset_setzt_auch_die_verborgenen_regler_zurueck():
    at = start()
    art(at, "phasen")
    at.sidebar.selectbox(key="pq_select").set_value(0.2).run()
    art(at, "erlang")
    at.sidebar.button(key="preset_Halbe Streuung").click().run()
    assert not at.exception and beschreibung(at).startswith("Beide Stationen: lognormal, VK 0,5.")
    art(at, "phasen")
    assert at.sidebar.selectbox(key="pq_select").value == 0.05 and "q = 0,05" in beschreibung(at)


def test_preset_waehrend_der_regler_sichtbar_ist():
    at = start()
    art(at, "phasen")
    at.sidebar.selectbox(key="pq_select").set_value(0.2).run()
    at.sidebar.button(key="preset_Gleiche Streuung, Phasen").click().run()
    assert at.sidebar.selectbox(key="pq_select").value == 0.05 and "q = 0,05" in beschreibung(at)


def test_permalink_mit_parametern():
    at = start({"art": "stillstand", "svk": "1.0", "jede": "200", "b": "5"})
    assert at.sidebar.selectbox(key="svk_select").value == 1.0 and at.sidebar.selectbox(key="sjede_select").value == 200
    assert beschreibung(at).startswith("Beide Stationen: seltene Stillstände, VK 1, jede 200. Bearbeitung.")


def test_permalink_mit_parameter_einer_anderen_verteilung():
    at = start({"art": "lognormal", "q": "0.02"})
    art(at, "phasen")
    wert = at.sidebar.selectbox(key="pq_select").value
    assert wert == 0.02 and "q = 0,02" in beschreibung(at)


def test_adresszeile_spiegelt_nur_die_sichtbaren_regler():
    at = start()
    assert set(at.query_params) == {"art", "evk", "b", "seed"}
    art(at, "phasen")
    assert set(at.query_params) == {"art", "pvk", "q", "b", "seed"}
