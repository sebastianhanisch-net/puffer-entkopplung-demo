"""Wie viel Puffer entkoppelt? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zwei Stationen hintereinander, beide mit Arbeit versorgt, dazwischen B Pufferplätze: Wie viele braucht es, damit sie sich
kaum noch gegenseitig aufhalten? Kurven und kleinste B sind vorgerechnet (precomputed.json), live gerechnet wird nur das
kurze Ablaufbild. Aufbau nach DEMO-PLAYBOOK.md (§2).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import json
from pathlib import Path

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pfe_ablauf as AB
import pfe_constants as C
import pfe_evaluation as E
import pfe_pdf_export
import pfe_visualization as V
from pfe_faelle import ALLE_FAELLE, KURVEN_SATZ
from pfe_layout import dunkles_design, kopf_css
from pfe_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke_widget,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wie viel Puffer entkoppelt? – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)       # wird nur gelesen; cache_data würde die Daten bei jedem Zugriff neu entpacken
def _daten():
    return json.loads((Path(__file__).resolve().parent / "precomputed.json").read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False, max_entries=32)
def _ablauf(name, seed, b):
    return AB.ablauf(ALLE_FAELLE[name], seed, b, C.ABLAUF_STUECKE)


def tausender(n):
    return f"{n:,}".replace(",", ".")


def zeige(verdikt):
    art, text = verdikt
    getattr(st, art)(text)


def parameter_regler(state_key, titel, optionen, anzeige, hilfe=None):
    """Ein Parameter-Regler, den es nur bei einer Verteilung gibt (Wert bleibt erhalten, siehe pfe_presets)."""
    seed_widget(state_key)
    st.selectbox(titel, list(optionen), format_func=anzeige, key=state_key, help=hilfe)
    merke_widget(state_key)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in pfe_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Wie viel Puffer entkoppelt?")
st.markdown(
    """
Zwei Stationen arbeiten hintereinander: Auf einem erfundenen Umschlaghof übergibt ein **Kran** an ein **Stapelgerät**,
dazwischen liegen **B Pufferplätze**. Station 1 hat immer ein nächstes Stück, Station 2 gibt
jedes fertige Stück sofort ab. **Wie viele Plätze braucht es, damit sie sich kaum noch
gegenseitig aufhalten?** Alle Anlagenwerte sind **Annahmen**.

Wer das Problem zuerst ohne Fachbegriffe verstehen will, öffnet „💬 In einfachen Worten“.

Weiter unten: der Abschnitt **❓ Wie viel Puffer braucht diese Linie?**, vier **🔬 Experimente**, **🚧 Wo die Annahmen enden**,
der Ausklapper **⚠️ Annahmen, Grenzen und bekannte Probleme** und die **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/puffer-entkopplung-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Zwei Stationen arbeiten auf einem erfundenen Umschlaghof hintereinander: Ein Kran übergibt an ein Stapelgerät, dazwischen liegen Pufferplätze. Schwanken die Arbeitszeiten, hält die gerade langsamere Station die andere auf. Die Demo fragt, wie viele Plätze nötig sind, damit sich beide kaum noch aufhalten, und zeigt, dass die letzten Prozent besonders viel Platz kosten. Sie zeigt auch, dass nicht nur zählt, wie stark die einzelnen Zeiten schwanken, sondern auch, in welcher Reihenfolge sie kommen. Die Faustregel „halbe Streuung, ein Viertel Puffer“ ist nur gemessen und gilt für unabhängige Zeiten. Seltene lange Stillstände sind eine Ausnahme von ihr. Alle Werte sind angenommen, und nichts davon ist auf ein Terminal übertragen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/puffer-entkopplung-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Linie", expanded=True):
    st.markdown(
        """
1. **Station 1 (Kran)** bearbeitet ein Stück nach dem anderen. Ein fertiges Stück gibt sie weiter, sobald ein Pufferplatz oder
   Station 2 frei ist. Bis dahin behält sie es und ist **blockiert** (Blockieren nach der Bedienung).
2. **Station 2 (Stapelgerät)** nimmt das nächste Stück. Ist keines da, **wartet** sie.
3. **B zählt nur die Plätze zwischen den Stationen.** **B = 0 heißt Übergabe von Hand zu Hand: Beide dürfen vorher
   gleichzeitig arbeiten.** „Ohne Puffer“ kann man auch anders verstehen (Station 1 beginnt erst, wenn Station 2 frei ist);
   dann arbeiten die Stationen nur nacheinander und schaffen halb so viel wie jede allein. Das ist hier nicht gemeint.
4. **Wirkungsgrad:** Durchsatz der Linie geteilt durch den Mittelwert dessen, was die beiden Stationen im selben Zeitfenster
   einzeln schaffen. Auf lange Sicht hieße 100 %: Keine Station hält die andere auf.
"""
    )
    st.markdown(
        """
| Verteilung am Regler | Was sie bedeutet | Parameter |
|---|---|---|
| Erlang | Zeit als Summe aus 1, 4 oder 16 exponentiell verteilten Schritten mit gleichem Mittel; ein Schritt ist die Exponentialverteilung | VK 1, 0,5 oder 0,25 |
| Lognormal | rechtsschiefe, unabhängige Zeiten | VK 0,25 bis 2 |
| Seltene lange Stillstände | fester Anteil; selten kommt in derselben Bearbeitung ein langer Stillstand dazu | VK 0,5 oder 1; im Mittel jede 50. oder 200. Bearbeitung |
| Phasen | schnelle und langsame Abschnitte (mittlere Dauer 0,6 und 1,4) mit Rauschen darin | VK 0,5 oder 1; q = Wechselwahrscheinlichkeit je Stück (kleines q = lange Phasen) |
| Gleitende Korrelation (AR(1)) | jede Zeit hängt an der vorigen: bei φ > 0 folgt auf lang eher lang, bei φ < 0 auf lang eher kurz | VK und φ |

**VK** (Variationskoeffizient) ist die Standardabweichung geteilt durch den Mittelwert, hier je Stück. Alle Zeiten haben im
Mittel die Dauer 1.
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Bearbeitungszeiten (beide Stationen gleich)**")
    verteilung = st.selectbox("Verteilung", list(C.VERTEILUNGEN), format_func=C.VERTEILUNGEN.get, key="verteilung_select")
    if verteilung == "erlang":
        parameter_regler("evk_select", "VK je Stück", C.ERLANG_VK, E.kurz)
    elif verteilung == "lognormal":
        parameter_regler("lvk_select", "VK je Stück", C.LOGNORMAL_VK, E.kurz)
    elif verteilung == "stillstand":
        parameter_regler("svk_select", "VK je Stück", C.STILLSTAND_VK, E.kurz)
        parameter_regler("sjede_select", "Häufigkeit", C.STILLSTAND_JEDE, lambda n: f"im Mittel jede {n}. Bearbeitung")
    elif verteilung == "phasen":
        parameter_regler("pvk_select", "VK je Stück", C.PHASEN_VK, E.kurz)
        parameter_regler("pq_select", "Phasenlänge", C.PHASEN_Q, C.PHASEN_NAMEN.get,
                         "q ist die Wahrscheinlichkeit je Stück, dass die Phase wechselt.")
    else:
        parameter_regler("ar_select", "VK und Korrelation φ", C.AR_WAHL,
                         lambda k: f"VK {E.kurz(C.AR_WAHL[k][0])}, φ = {E.kurz(C.AR_WAHL[k][1])}")
    st.markdown("**Puffer**")
    b = st.select_slider("Pufferplätze B", options=list(C.B_RASTER), key="b_slider",
                         help="Plätze zwischen den Stationen: bis 40 in Einerschritten, danach in Stufen bis 1000.")
    st.markdown("**Ablaufbild**")
    seed = st.number_input("Zufalls-Seed (nur Ablaufbild)", *bounds("seed_input"), key="seed_input", step=1,
                           help="Wirkt nur auf das live gerechnete Ablaufbild. Kennzahlen, Kurven und kleinste B sind vorgerechnet.")
    st.button("🎲 Neues Ablaufbild generieren", width="stretch", on_click=randomize_seed)

sync_query_params(verteilung)
settings = E.Settings(verteilung=verteilung, evk=wert("evk_select"), lvk=wert("lvk_select"), svk=wert("svk_select"),
                      sjede=wert("sjede_select"), pvk=wert("pvk_select"), pq=wert("pq_select"), ar=wert("ar_select"),
                      b=int(b), seed=int(seed))

daten = _daten()
name = E.zustand(settings)
eintrag = daten["kurven"][name]
p = E.punkt_bei(eintrag, settings.b)
beschreibung = E.fall_text(name)
laenge = (f"{eintrag['wiederholungen']} Wiederholungen mit je {tausender(eintrag['n'])} Stücken, die ersten "
          f"{tausender(eintrag['w'])} als Vorlauf verworfen, Zufalls-Seed {KURVEN_SATZ}")

# --- Primäransicht -------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🎯 Die gewählte Linie")
st.caption(f"Beide Stationen: {beschreibung}. Puffer: {E.plaetze(settings.b)}.")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Wirkungsgrad", E.prozent(p["e"]))
m2.metric("Station 1 blockiert", E.prozent(p["blockiert"]), help="Anteil der Zeit, in der Station 1 ein fertiges Stück nicht loswird.")
m3.metric("Station 2 wartet", E.prozent(p["wartet"]), help="Anteil der Zeit, in der Station 2 kein Stück hat.")
m4.metric("Mittlerer Bestand im Puffer", f"{E.zahl(p['bestand'])} Stück")
st.markdown(E.satz_gewaehltes_b(settings.b, p))
st.caption(f"Kennzahlen aus dem vorgerechneten langen Lauf, nicht aus dem Bild darunter: {laenge}. Standardfehler des "
           f"Wirkungsgrads: {E.zahl(100 * p['se'], 2)} Prozentpunkte.")

st.markdown(f"#### Ablaufbild: die ersten {C.ABLAUF_STUECKE} Stücke")
st.caption(f"Ein Beispiel zum Ansehen, live gerechnet mit dem Zufalls-Seed {settings.seed}. **Nur dieses Bild hängt am "
           "Zufalls-Seed** der Seitenleiste; Kennzahlen, Kurven und kleinste B nicht. Es beginnt mit leerem Puffer und endet, "
           "wenn das letzte gezeigte Stück Station 1 verlässt; Station 2 hat dann noch nicht alle bearbeitet.")
bild = _ablauf(name, settings.seed, settings.b)
if bild.verletzungen:
    st.error("Der Prüfer meldet im Ablaufbild: " + "; ".join(bild.verletzungen[:3]) + ". Das Bild ist nicht verlässlich.")
st.plotly_chart(V.build_ablauf(bild), width="stretch", key="ablauf_chart")

st.markdown("#### Wirkungsgrad je Pufferzahl")
st.plotly_chart(V.build_kurve(eintrag["kurve"], settings.b, p["e"], eintrag["schwellen"]), width="stretch", key="kurve_chart")
st.caption("Rauten: je Ziel (Höhe: 90, 95, 99 %) das kleinste ganze B, das es erreicht (waagerechte Lage). Wo ein kleines B "
           "das Ziel schon deutlich übertrifft, liegt die Kurve darüber. Roter Punkt: das gewählte B. Die B-Achse ist gestaucht.")


@st.cache_data(show_spinner=False, max_entries=64)
def _pdf(einstellungen, kennzahlen, schwellen, absaetze):
    return pfe_pdf_export.bericht("Wie viel Puffer entkoppelt?", einstellungen, kennzahlen, schwellen, absaetze)


regel = E.regel_zeilen(eintrag)
schwellen_texte = []
for ziel in C.ZIELE:
    schwellen_texte.append((f"{E.zahl(100 * ziel, 0)} %", E.b_text(E.schwelle(eintrag, ziel), ziel)))
pdf_bytes = _pdf(
    (("Bearbeitungszeiten (beide Stationen)", beschreibung), ("Pufferplätze B", str(settings.b)), ("Vorgerechneter Lauf", laenge)),
    (("Wirkungsgrad", E.prozent(p["e"])), ("Station 1 blockiert", E.prozent(p["blockiert"])), ("Station 2 wartet", E.prozent(p["wartet"])),
     ("Mittlerer Bestand im Puffer", f"{E.zahl(p['bestand'])} Stück")),
    tuple(schwellen_texte), (E.satz_gewaehltes_b(settings.b, p), E.verdict_regel(name, eintrag)[1]))
st.download_button("📄 PDF-Bericht herunterladen", pdf_bytes, file_name="puffer-bericht.pdf", mime="application/pdf",
                   key="pdf_download")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------
st.markdown("## ❓ Wie viel Puffer braucht diese Linie?")
for spalte, ziel in zip(st.columns(3), C.ZIELE):
    spalte.metric(f"Kleinstes B für {E.zahl(100 * ziel, 0)} %", E.b_text(E.schwelle(eintrag, ziel), ziel))
st.dataframe([{"Ziel": f"{E.zahl(100 * z['ziel'], 0)} %", "gemessen (Plätze)": E.b_text(z["schwelle"], z["ziel"]),
               "Faustregel (Plätze)": E.zahl(z["vorhersage"]), "erlaubte Abweichung": f"± {E.zahl(z['erlaubt'])}",
               "Urteil": "passt" if z["passt"] else "passt nicht"} for z in regel], hide_index=True, width="stretch")
st.caption(f"Faustregel: B ≈ 17 · V für 95 % und 97 · V für 99 %, V = Langzeit-Streuung je Stück (hier {E.zahl(eintrag['v'], 2)}; "
           f"VK² je Stück: {E.zahl(eintrag['vk2'], 2)}). Sie ist eine Messung an diesem Modell, für 90 % gibt es keine. "
           f"{E.AUSNAHME} „≈“: Nahe 99 % ist die Kurve flach, und bei „knappen“ Schwellen liegt der Wirkungsgrad weniger als zwei "
           "Standardfehler vom Ziel; diese B sind nur ungefähr bestimmt.")
zeige(E.verdict_regel(name, eintrag))
if name == "EXP":
    st.caption(E.satz_exakt_exponentiell(eintrag))

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------
st.subheader("🔬 Experiment 1: Die letzten Prozent sind teuer")
st.caption("Für exponentielle Zeiten ist der Wirkungsgrad genau (B + 2) / (B + 3); die Kurve ist gerechnet, nicht simuliert. "
           "Die Tabelle darunter zeigt dieselben Ziele für lognormal verteilte Zeiten (gemessen, Zufalls-Seed 101 / 202).")
st.plotly_chart(V.build_exakt(), width="stretch", key="exp1_chart")
zeige(E.verdict_letzte_prozent())
st.dataframe([{"Beide Stationen": z["fall"], "B für 90 %": z["0.90"], "B für 95 %": z["0.95"], "B für 99 % (≈)": z["0.99"]}
              for z in E.zeilen_letzte_prozent(daten)], hide_index=True, width="stretch")

st.subheader("🔬 Experiment 2: Halbe Streuung, ein Viertel Puffer (unabhängige Zeiten)")
st.caption("Unabhängige Zeiten, auch mit ungleichen Seiten (nur hier und in Experiment 4). Faustregel für 95 %: "
           f"B ≈ 17 · (VK₁² + VK₂²) / 2. {E.AUSNAHME} Die Fälle, die Regel und die erlaubte Abweichung standen vor den Läufen fest.")
zeilen2 = E.zeilen_unabhaengig(daten)
st.dataframe([{"Fall": z["fall"], "Faustregel": E.zahl(z["vorhersage"]), "erlaubt ±": E.zahl(z["erlaubt"]),
               "gemessen B95 (101 / 202)": " / ".join(str(g) for g in z["gemessen"]),
               "in der Toleranz": "ja / ja" if all(z["passt"]) else " / ".join("ja" if ok else "nein" for ok in z["passt"])}
              for z in zeilen2], hide_index=True, width="stretch")
zeige(E.verdict_unabhaengig(zeilen2))
paare = E.zeilen_halbe_streuung(daten)
st.dataframe([{"Ziel": f"{E.zahl(100 * z['ziel'], 0)} %", "halber VK": E.fall_text(z["klein"]), "B (101 / 202)": z["b_klein"],
               "doppelter VK": E.fall_text(z["gross"]), "B beim doppelten VK": z["b_gross"],
               "Verhältnis": " / ".join(E.zahl(x, 2) for x in z["verhaeltnis"])} for z in paare], hide_index=True, width="stretch")
zeige(E.verdict_halbe_streuung(paare))

st.subheader("🔬 Experiment 3: Gleiche Streuung je Stück, anderer Bedarf")
st.caption("Sechs Linien, alle mit VK 0,5 je Stück: unabhängig lognormal, Phasen in drei Längen, seltene Stillstände in zwei "
           "Häufigkeiten (gestrichelt). Kurven mit dem Zufalls-Seed 101, Tabelle mit beiden.")
st.plotly_chart(V.build_vergleich([(E.fall_text(n), daten["kurven"][n]["kurve"]) for n in C.GLEICHER_VK]), width="stretch",
                key="exp3_chart")
st.dataframe([{"Beide Stationen": z["fall"], "ohne Puffer (101 / 202)": " / ".join(E.prozent(x) for x in z["ohne"]),
               "B für 90 %": z["0.90"], "B für 95 %": z["0.95"], "B für 99 % (≈)": z["0.99"]}
              for z in E.zeilen_gleicher_vk(daten)], hide_index=True, width="stretch")
zeige(E.verdict_gleicher_vk(daten))
zeige(E.verdict_stillstaende(daten))

st.subheader("🔬 Experiment 4: Die Streuung über viele Stücke")
st.markdown(
    "Bei Phasen und Korrelation hängt der Bedarf auch an der Reihenfolge der Zeiten, und die sieht der VK je Stück nicht. Die "
    "**Langzeit-Streuung V** zählt mit, wie "
    "die Zeiten aufeinander folgen: Varianz einer Zeit plus zweimal die Summe ihrer Kovarianzen mit allen späteren Zeiten "
    "derselben Station. Bei unabhängigen Zeiten ist V = VK². V wird hier **aus den Parametern gerechnet**, nicht aus den Läufen "
    f"geschätzt. Geprüft wird B ≈ 17 · V (95 %) und B ≈ 97 · V (99 %), mit V als Mittel beider Stationen. {E.AUSNAHME}")
zeilen4 = E.zeilen_langzeit(daten)
st.dataframe([{"Fall": z["fall"], "VK²": E.zahl(z["vk2"], 2), "V": E.zahl(z["v"], 2), "17 · V": E.zahl(z[0.95]["vorhersage"]),
               "gemessen B95 (101 / 202)": " / ".join(str(g) for g in z[0.95]["gemessen"]),
               "97 · V": E.zahl(z[0.99]["vorhersage"]),
               "gemessen B99 ≈ (101 / 202)": " / ".join(str(g) for g in z[0.99]["gemessen"])} for z in zeilen4],
             hide_index=True, width="stretch")
zeige(E.verdict_langzeit(zeilen4, daten))
zeige(E.verdict_vk2(zeilen4))

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------
st.markdown("## 🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was außerhalb gilt |
|---|---|
| Nur zwei Stationen | Mehrere Stationen und die Verteilung des Puffers sind hier nicht betrachtet. Netze mit mehreren Stationen zeigt [Jackson-Netze](https://sebastianhanisch-jackson-network-demo.streamlit.app/). |
| Station 1 hat immer Nachschub, Station 2 gibt jedes Stück sofort ab | Mit Ankünften und Warten auf Aufträge ist die Frage eine andere; die Streuung an einer Station mit Ankünften zeigt [M/G/1 und Kingman](https://sebastianhanisch-mg1-kingman-demo.streamlit.app/). |
| Stationen voneinander unabhängig | Hängen die Zeiten beider Stationen zusammen, ist nichts gesagt. |
| Gleiche mittlere Dauer | Ungleiche mittlere Dauern sind nicht vermessen; die Faustregel ist dafür nicht gedacht. |
| Blockieren nach der Bedienung | Andere Blockierarten zeigt [Verklemmung I](https://sebastianhanisch-verklemmung-demo.streamlit.app/) im Reiter „Blockierarten“ (dort für exponentielle Dauern). |
| Stillstände je Bearbeitung | Ausfälle nach Uhrzeit oder Arbeitszeit mit Reparatur sind nicht modelliert; an einer Station zeigt das [Die unterbrochene Uhr](https://sebastianhanisch-unterbrochene-uhr-demo.streamlit.app/). |
| Keine Kosten | Welcher Puffer sich lohnt, entscheidet diese Demo nicht. |
| Erfundener Umschlaghof | Nichts hier ist auf ein Terminal übertragen. |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(C.ANNAHMEN_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/puffer-entkopplung-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Bearbeitungszeiten beider Stationen und die Zahl $B$ der Pufferplätze. Gesucht sind der Wirkungsgrad der Linie und das kleinste $B$, das ein Ziel erreicht.

| Symbol | Bedeutung |
|---|---|
| $S_1(n)$, $S_2(n)$ | Bearbeitungszeit von Stück $n$ an Station 1 bzw. 2 (Mittel 1) |
| $D_1(n)$ | Zeitpunkt, zu dem Stück $n$ Station 1 verlässt |
| $D_2(n)$ | Zeitpunkt, zu dem Station 2 mit Stück $n$ fertig ist |
| $B$ | Pufferplätze zwischen den Stationen |
| $N$, $W$ | Zahl der Stücke und Vorlauf |
| $X$, $X_1$, $X_2$ | Durchsatz der Linie und der Stationen einzeln im Messfenster |
| $E$ | Wirkungsgrad |
| $V_1$, $V_2$ | Langzeit-Streuung je Stück von Station 1 bzw. 2 |
| $\mathrm{VK}$ | Variationskoeffizient der Zeit je Stück |
| $q$, $\delta$ | Phasen: Wechselwahrscheinlichkeit je Stück und Abstand der Phasenmittel vom Mittel 1 |
| $\varphi$ | Koeffizient der gleitenden Korrelation (AR(1)) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/puffer-entkopplung-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        """
**Rekursion** (Werte mit negativem Index sind 0):
"""
    )
    st.markdown(r"$$D_1(n) = \max\bigl(D_1(n-1) + S_1(n),\; D_2(n-B-1)\bigr)$$")
    st.markdown(r"$$D_2(n) = \max\bigl(D_2(n-1),\; D_1(n)\bigr) + S_2(n)$$")
    st.markdown("**Wirkungsgrad** über die Stücke W bis N − 1 (je Wiederholung, dann gemittelt):")
    st.markdown(r"$$X = \frac{N - W}{D_2(N-1) - D_2(W-1)}, \qquad X_i = \frac{N - W}{\sum_{n=W}^{N-1} S_i(n)}$$")
    st.markdown(r"$$E = \frac{X}{(X_1 + X_2)/2}$$")
    st.markdown("**Exponentialzeiten** (Mittel 1 an beiden Stationen; Stücke zwischen den Stationen als M/M/1/K-Kette mit "
                "K = B + 2): Der Verlust ist genau")
    st.markdown(r"$$1 - E = \frac{1}{B + 3}$$")
    st.markdown("**Langzeit-Streuung** einer Station (Zeiten mit Mittel 1; bei unabhängigen Zeiten bleibt nur die Varianz):")
    st.markdown(r"$$V = \operatorname{Var} S + 2 \sum_{k=1}^{\infty} \operatorname{Cov}\bigl(S(n), S(n+k)\bigr)$$")
    st.markdown("Phasen: V = VK² + δ² (1 − 2q) / q mit δ = 0,4. AR(1): Die Kovarianz im Abstand k ist exp(v φᵏ) − 1 mit "
                "v = ln(1 + VK²).")
    st.markdown(f"**Faustregel** (gemessen, kein mathematischer Satz). {E.AUSNAHME}")
    st.markdown(r"$$B_{95} \approx 17 \cdot \frac{V_1 + V_2}{2}, \qquad B_{99} \approx 97 \cdot \frac{V_1 + V_2}{2}$$")
    st.markdown(
        "**Was dahinter an Theorie liegt:** Für einen Lévy-Prozess mit Mittelwert null und endlicher Varianz, der zwischen zwei "
        "Schranken im Abstand b gespiegelt wird, ist die Verlustrate an einer Schranke für großes b ungefähr Var X(1) / (2b) "
        "([Andersen, Asmussen, Glynn und Pihlsgård 2015](https://web.stanford.edu/~glynn/papers/2015/AndersenAsmussenGPihlsgard15.pdf), "
        "Satz 12.1 a); auf diese Linie lässt sich das bei Exponentialzeiten im führenden Term anwenden, sonst nur als Heuristik, die "
        "plausibel macht, dass der Bedarf bei großem Puffer mit V wächst, nicht aber die Faktoren 17 und 97. Bei Exponentialzeiten "
        "sind das die exakten Werte aus 1/(B+3); dass sie mit V auch sonst passen, ist nur gemessen (Ausnahme der Faustregel: "
        "seltene lange Stillstände).")
    st.markdown("**Verfahren:** Zeiten in ganzen Ticks (1 000 000 je Zeiteinheit), Zufall mit SplitMix64; das kleinste B durch "
                "Verdoppeln und Halbieren mit denselben Zufallszahlen für alle B.")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Warteschlangentheorie: M/M/1 bis Surrogat](https://sebastianhanisch.net/konzepte-warteschlangentheorie.html)."
)
