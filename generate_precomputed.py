"""Rechnet die Fälle vor und schreibt precomputed.json.

Aufruf (voller Pfad zum Python des Test-venv, OMP_NUM_THREADS=1):
    generate_precomputed.py --mass            nur die Prüfung des Maßes (exponentiell, B = 17 und 97), ohne Datei
    generate_precomputed.py                   alles: alle Fälle in beiden Sätzen, Prüfung des Maßes, Einschwingen, Kurven
    generate_precomputed.py --nur-kurven      nur die Kurven je Reglerstand neu rechnen und in die vorhandene Datei einsetzen
    generate_precomputed.py --nur M1,M2       nur diese Fälle neu rechnen und in die vorhandene Datei einsetzen

Je Fall und Satz: Vorlauf und Länge aus der Langzeit-Streuung, kleinstes B für 90, 95 und 99 % mit denselben
Zufallszahlen für alle B. Ist an einer Schwelle der Standardfehler des Verlusts größer als 10 % des Verlusts, wird
der ganze Fall mit doppeltem Vorlauf und doppelter Länge neu gerechnet.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import pfe_constants as C            # noqa: E402
import pfe_evaluation as ev          # noqa: E402
import pfe_langzeit as lz            # noqa: E402
import pfe_linie as linie            # noqa: E402
import pfe_zufall as zufall          # noqa: E402
from pfe_faelle import ALLE_FAELLE, FAELLE, KURVEN_B, KURVEN_SATZ, REGLER_ZUSTAENDE  # noqa: E402

DATEI = Path(__file__).resolve().parent / "precomputed.json"
PROZESSE = 6
DOPPELUNGEN_MAX = 3
BLOCKLAENGE_V = 2000


def ziehe_fall(fall: tuple, satz: int, n: int, wiederholungen: int):
    return (zufall.ziehe(fall[0], satz, 1, n, wiederholungen), zufall.ziehe(fall[1], satz, 2, n, wiederholungen))


def punkt(s1, s2, b: int, w: int) -> dict:
    """Wirkungsgrad mit Standardfehler und die drei Kennzahlen der Primäransicht für ein B."""
    f = linie.fenster(s1, s2, b, w)
    e, se = linie.mittel_und_fehler(f.wirkungsgrad())
    return {"e": e, "se": se, "blockiert": float(f.blockiert_anteil().mean()), "wartet": float(f.wartet_anteil().mean()),
            "bestand": float(f.bestand().mean())}


def erzeuger_kennzahlen(zeiten, art) -> dict:
    """Kontrolle der Ziehung: Mittel, VK und V (aus Blocksummen) neben der Rechnung aus den Parametern."""
    x = zeiten / zufall.TICKS
    return {"mittel": float(x.mean()), "vk": float(x.std() / x.mean()), "v_rechnung": lz.langzeit_v(art),
            "v_bloecke": lz.v_aus_bloecken(x, BLOCKLAENGE_V)}


def suche(s1, s2, w: int, ziele=C.ZIELE) -> tuple[dict, dict]:
    """(Schwellen je Ziel, alle ausgewerteten Punkte je B)."""
    punkte: dict[int, dict] = {}

    def wert(b: int) -> float:
        if b not in punkte:
            punkte[b] = punkt(s1, s2, b, w)
        return punkte[b]["e"]

    schwellen = {}
    for ziel in ziele:
        try:
            b = linie.kleinstes_b(wert, ziel, C.OBERGRENZE_B)
        except linie.UeberDerGrenze:
            schwellen[f"{ziel:.2f}"] = None
            continue
        p = punkte[b]
        eintrag = {"b": b, "e": p["e"], "se": p["se"], "verlust": 1.0 - p["e"],
                   "genau": ev.genau_genug(1.0 - p["e"], p["se"])}
        if b > 0:
            wert(b - 1)
            eintrag["e_davor"], eintrag["se_davor"] = punkte[b - 1]["e"], punkte[b - 1]["se"]
        knapp = p["e"] - ziel < 2 * p["se"] or (b > 0 and ziel - punkte[b - 1]["e"] < 2 * punkte[b - 1]["se"])
        eintrag["knapp"] = bool(knapp)
        schwellen[f"{ziel:.2f}"] = eintrag
    return schwellen, punkte


def monoton(punkte: dict) -> bool:
    reihe = [punkte[b]["e"] for b in sorted(punkte)]
    return all(y2 >= y1 - 1e-12 for y1, y2 in zip(reihe, reihe[1:]))


def rechne(auftrag: tuple) -> dict:
    """Ein Fall in einem Satz. `fest` = Faktor auf Vorlauf und Länge, ohne automatische Verlängerung (None = Regel)."""
    name, satz, fest = auftrag
    beginn = time.time()
    fall = ALLE_FAELLE[name]
    v = lz.v_mittel(fall)
    w0, n0 = ev.vorlauf_laenge(v)
    faktor = fest or 1
    verworfen = []
    for _ in range(DOPPELUNGEN_MAX + 1):
        w, n = faktor * w0, faktor * n0
        s1, s2 = ziehe_fall(fall, satz, n, C.WIEDERHOLUNGEN)
        schwellen, punkte = suche(s1, s2, w)
        zusatz = {}
        if name == "EXP":
            for b in C.MASSPRUEFUNG_B:
                if b not in punkte:
                    punkte[b] = punkt(s1, s2, b, w)
        ungenau = [z for z, s in schwellen.items() if s is not None and not s["genau"]]
        if fest or not ungenau:
            break
        verworfen.append({"w": w, "n": n, "ungenau": ungenau,
                          "schwellen": {z: None if s is None else s["b"] for z, s in schwellen.items()}})
        faktor *= 2
    zusatz["erzeuger"] = [erzeuger_kennzahlen(s, art) for s, art in zip((s1, s2), fall)]
    return {"fall": name, "satz": satz, "v": v, "vk2": lz.vk2_mittel(fall), "w": w, "n": n,
            "wiederholungen": C.WIEDERHOLUNGEN, "schwellen": schwellen, "verworfen": verworfen,
            "punkte": {str(b): punkte[b] for b in sorted(punkte)}, "monoton": monoton(punkte),
            "sekunden": time.time() - beginn, **zusatz}


def masspruefung_zeilen(ergebnisse: dict) -> list[dict]:
    from pfe_kette import formel_exponentiell
    zeilen = []
    for satz in C.SAETZE:
        e = ergebnisse["EXP"][str(satz)]
        for b in C.MASSPRUEFUNG_B:
            p = e["punkte"][str(b)]
            exakt = formel_exponentiell(b)
            zeilen.append({"satz": satz, "b": b, "e": p["e"], "se": p["se"], "exakt": exakt,
                           "abstand_in_se": (p["e"] - exakt) / p["se"], "passt": ev.mass_passt(p["e"], p["se"], exakt),
                           "w": e["w"], "n": e["n"]})
    return zeilen


def nur_mass() -> bool:
    from pfe_kette import formel_exponentiell
    gut = True
    w, n = ev.vorlauf_laenge(1.0)
    for satz in C.SAETZE:
        s1, s2 = ziehe_fall(FAELLE["EXP"], satz, n, C.WIEDERHOLUNGEN)
        for b in C.MASSPRUEFUNG_B:
            p = punkt(s1, s2, b, w)
            exakt = formel_exponentiell(b)
            ok = ev.mass_passt(p["e"], p["se"], exakt)
            gut &= ok
            print(f"Satz {satz}  B = {b:3d}: E = {p['e']:.6f}  SE = {p['se']:.6f}  exakt = {exakt:.6f}  "
                  f"Abstand {p['e'] - exakt:+.6f} = {(p['e'] - exakt) / p['se']:+.2f} SE  {'passt' if ok else 'PASST NICHT'}"
                  f"  (W = {w}, N = {n})", flush=True)
    print("Maßprüfung:", "bestanden" if gut else "NICHT BESTANDEN")
    return gut


def einschwingen_auftraege(ergebnisse: dict, familien: dict) -> list[tuple]:
    """Je Familie der Fall und Satz mit dem größten B99; dort mit doppeltem Vorlauf und doppelter Länge neu suchen."""
    aus = []
    for familie, namen in familien.items():
        kandidaten = []
        for name in namen:
            for satz in C.SAETZE:
                s = ergebnisse[name][str(satz)]["schwellen"]["0.99"]
                kandidaten.append((C.OBERGRENZE_B + 1 if s is None else s["b"], name, satz))
        _, name, satz = max(kandidaten, key=lambda k: (k[0], k[1], -k[2]))
        faktor = ergebnisse[name][str(satz)]["w"] // ev.vorlauf_laenge(ergebnisse[name][str(satz)]["v"])[0]
        aus.append((familie, name, satz, 2 * faktor))
    return aus


def pruefe_einschwingen(auftrag: tuple) -> dict:
    familie, name, satz, faktor = auftrag
    r = rechne((name, satz, faktor))
    return {"familie": familie, "ergebnis": r}


KURVEN_FELDER = ("e", "se", "blockiert", "wartet", "bestand")


def rechne_kurve(name: str) -> dict:
    """Ein Reglerstand mit Zufalls-Seed 101: Schwellen wie bei den Fällen, dazu der Wirkungsgrad auf dem festen B-Raster
    (mit denselben Zufallszahlen und derselben Länge)."""
    beginn = time.time()
    fall = ALLE_FAELLE[name]
    v = lz.v_mittel(fall)
    w0, n0 = ev.vorlauf_laenge(v)
    faktor, verworfen = 1, []
    for _ in range(DOPPELUNGEN_MAX + 1):
        w, n = faktor * w0, faktor * n0
        s1, s2 = ziehe_fall(fall, KURVEN_SATZ, n, C.WIEDERHOLUNGEN)
        schwellen, punkte = suche(s1, s2, w)
        ungenau = [z for z, s in schwellen.items() if s is not None and not s["genau"]]
        if not ungenau:
            break
        verworfen.append({"w": w, "n": n, "ungenau": ungenau})
        faktor *= 2
    for b in KURVEN_B:
        if b not in punkte:
            punkte[b] = punkt(s1, s2, b, w)
    kurve = {"b": list(KURVEN_B), **{f: [punkte[b][f] for b in KURVEN_B] for f in KURVEN_FELDER}}
    return {"fall": name, "satz": KURVEN_SATZ, "v": v, "vk2": lz.vk2_mittel(fall), "w": w, "n": n,
            "wiederholungen": C.WIEDERHOLUNGEN, "schwellen": schwellen, "verworfen": verworfen, "kurve": kurve,
            "monoton": monoton(punkte),
            "erzeuger": [erzeuger_kennzahlen(s, art) for s, art in zip((s1, s2), fall)], "sekunden": time.time() - beginn}


def rechne_alle_kurven() -> dict:
    namen = list(REGLER_ZUSTAENDE.values())
    reihenfolge = sorted(namen, key=lambda n: -lz.v_mittel(ALLE_FAELLE[n]))
    ergebnisse = {}
    with mp.Pool(PROZESSE, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(rechne_kurve, reihenfolge, chunksize=1):
            s = {z: None if x is None else x["b"] for z, x in r["schwellen"].items()}
            print(f"Kurve {r['fall']:10s}: B = {s}  W = {r['w']}  N = {r['n']}  Verlängerungen {len(r['verworfen'])}  "
                  f"{r.pop('sekunden'):.0f} s", flush=True)
            ergebnisse[r["fall"]] = r
    return {n: ergebnisse[n] for n in namen}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mass", action="store_true")
    ap.add_argument("--nur", default="")
    ap.add_argument("--ohne-einschwingen", action="store_true")
    ap.add_argument("--nur-kurven", action="store_true")
    args = ap.parse_args()
    if args.mass:
        raise SystemExit(0 if nur_mass() else 1)
    if args.nur_kurven:
        beginn = time.time()
        daten = json.loads(DATEI.read_text(encoding="utf-8"))
        daten["kurven"] = rechne_alle_kurven()
        schreibe(daten)
        print(f"Fertig nach {time.time() - beginn:.0f} s")
        return

    import importlib.util
    pfad = Path(__file__).resolve().parent / "tests" / "hypothesen.py"
    spec = importlib.util.spec_from_file_location("hypothesen", pfad)
    hyp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hyp)

    beginn = time.time()
    namen = [x for x in args.nur.split(",") if x] or list(FAELLE)
    alt = json.loads(DATEI.read_text(encoding="utf-8")) if args.nur else {"faelle": {}}
    auftraege = [(name, satz, None) for name in namen for satz in C.SAETZE]
    # die langen Läufe zuerst, damit sich die Prozesse gleichmäßig füllen
    auftraege.sort(key=lambda a: -lz.v_mittel(FAELLE[a[0]]))
    ergebnisse = alt["faelle"]
    with mp.Pool(PROZESSE, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(rechne, auftraege, chunksize=1):
            ergebnisse.setdefault(r["fall"], {})[str(r["satz"])] = r
            s = {z: None if x is None else x["b"] for z, x in r["schwellen"].items()}
            print(f"{r['fall']:10s} Satz {r['satz']}: B = {s}  W = {r['w']}  N = {r['n']}  Verlängerungen "
                  f"{len(r['verworfen'])}  {r['sekunden']:.0f} s", flush=True)
    sekunden = [r["sekunden"] for je in ergebnisse.values() for r in je.values()]
    for je in ergebnisse.values():
        for r in je.values():
            r.pop("sekunden", None)                   # Laufzeiten gehören nicht in die Datei
    daten = {"saetze": list(C.SAETZE), "wiederholungen": C.WIEDERHOLUNGEN,
             "faelle": {name: {str(s): ergebnisse[name][str(s)] for s in C.SAETZE} for name in FAELLE if name in ergebnisse}}
    daten["masspruefung"] = masspruefung_zeilen(daten["faelle"])
    schreibe(daten)
    print(f"Fälle fertig nach {time.time() - beginn:.0f} s (Summe der Rechenzeiten {sum(sekunden):.0f} s)", flush=True)

    if args.ohne_einschwingen:
        daten["einschwingen"] = alt.get("einschwingen", [])
    else:
        paare = einschwingen_auftraege(daten["faelle"], hyp.FAMILIEN)
        daten["einschwingen"] = []
        for paar in paare:                            # nacheinander: doppelte Länge braucht viel Speicher
            r = pruefe_einschwingen(paar)
            r["ergebnis"].pop("sekunden", None)
            daten["einschwingen"].append(r)
            s = {z: None if x is None else x["b"] for z, x in r["ergebnis"]["schwellen"].items()}
            print(f"Einschwingen {r['familie']:12s} {r['ergebnis']['fall']:10s} Satz {r['ergebnis']['satz']}: B = {s}", flush=True)
    if args.nur:
        daten["kurven"] = alt.get("kurven", {})
    else:
        print(f"Einschwingen fertig nach {time.time() - beginn:.0f} s", flush=True)
        daten["kurven"] = rechne_alle_kurven()
    schreibe(daten)
    print(f"Fertig nach {time.time() - beginn:.0f} s")


def schreibe(daten: dict) -> None:
    DATEI.write_text(json.dumps(daten, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
