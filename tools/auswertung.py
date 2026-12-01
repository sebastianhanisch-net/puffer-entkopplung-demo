"""Liest precomputed.json und die vorab festgeschriebenen Regeln und gibt die Tabellen und Urteile aus (ändert nichts)."""

import importlib.util
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import pfe_constants as C            # noqa: E402
import pfe_evaluation as ev          # noqa: E402

spec = importlib.util.spec_from_file_location("hypothesen", WURZEL / "tests" / "hypothesen.py")
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)
D = json.loads((WURZEL / "precomputed.json").read_text(encoding="utf-8"))
SATZ = [str(s) for s in C.SAETZE]


def fall(name, satz):
    return D["faelle"][name][satz]


def b(name, satz, ziel):
    s = fall(name, satz)["schwellen"][f"{ziel:.2f}"]
    return None if s is None else s["b"]


def zelle(name, satz, ziel):
    s = fall(name, satz)["schwellen"][f"{ziel:.2f}"]
    return "> 3000" if s is None else f"{s['b']}{'*' if s['knapp'] else ''}"


def paar(name, ziel):
    return " / ".join(zelle(name, s, ziel) for s in SATZ)


def regel_tabelle(namen, ziel, titel):
    print(f"\n### {titel}\n")
    print("| Fall | V (Mittel) | Vorhersage | erlaubt ± | gemessen Satz 101 | Satz 202 | Urteil 101 | 202 |")
    print("|---|---|---|---|---|---|---|---|")
    gut = {s: True for s in SATZ}
    zahl = {s: 0 for s in SATZ}
    for name in namen:
        v = fall(name, SATZ[0])["v"]
        soll = ev.vorhersage(v, ziel)
        urteile = []
        for s in SATZ:
            ok = ev.passt(b(name, s, ziel), soll, ziel)
            gut[s] &= ok
            zahl[s] += ok
            urteile.append("passt" if ok else "**verfehlt**")
        print(f"| {name} | {v:.3f} | {soll:.1f} | {ev.erlaubte_abweichung(soll, ziel):.1f} | {zelle(name, SATZ[0], ziel)} | "
              f"{zelle(name, SATZ[1], ziel)} | {urteile[0]} | {urteile[1]} |")
    for s in SATZ:
        print(f"\nSatz {s}: {zahl[s]} von {len(namen)} in der Toleranz -> {'erfüllt' if gut[s] else 'verfehlt'}")
    return all(gut.values())


def bruch_tabelle(paare, regel, mindestens, titel):
    print(f"\n### {titel}\n")
    print("| Fall | Vergleich | B95 Satz 101 (Vergleich) | Satz 202 (Vergleich) | Kriterium 101 | 202 |")
    print("|---|---|---|---|---|---|")
    zahl = {s: 0 for s in SATZ}
    for name, ref in paare:
        urteile = []
        for s in SATZ:
            ok = regel(b(name, s, 0.95), b(ref, s, 0.95))
            zahl[s] += ok
            urteile.append("erfüllt" if ok else "nicht erfüllt")
        print(f"| {name} | {ref} | {b(name, SATZ[0], 0.95)} ({b(ref, SATZ[0], 0.95)}) | {b(name, SATZ[1], 0.95)} "
              f"({b(ref, SATZ[1], 0.95)}) | {urteile[0]} | {urteile[1]} |")
    for s in SATZ:
        print(f"\nSatz {s}: {zahl[s]} von {len(paare)} (nötig {mindestens})")
    return all(z >= mindestens for z in zahl.values())


def main():
    print("## Maßprüfung\n")
    print("| Satz | B | E | Standardfehler | (B+2)/(B+3) | Abstand in SE |")
    print("|---|---|---|---|---|---|")
    for z in D["masspruefung"]:
        print(f"| {z['satz']} | {z['b']} | {z['e']:.6f} | {z['se']:.6f} | {z['exakt']:.6f} | {z['abstand_in_se']:+.2f} |")

    print("\n## Alle Fälle: kleinstes B (Satz 101 / Satz 202), * = weniger als 2 SE von der Schwelle\n")
    print("| Fall | VK² | V | ohne Puffer | B90 | B95 | B99 | W | N |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name in D["faelle"]:
        e = fall(name, SATZ[0])
        ohne = " / ".join(f"{100 * fall(name, s)['punkte']['0']['e']:.1f} %" for s in SATZ)
        print(f"| {name} | {e['vk2']:.3f} | {e['v']:.3f} | {ohne} | {paar(name, 0.9)} | {paar(name, 0.95)} | {paar(name, 0.99)} | "
              f"{e['w']} | {e['n']} |")

    stand = {}
    stand["H1"] = regel_tabelle(H.H1_FAELLE, 0.95, "H1: Faustregel bei 95 %, unabhängige Zeiten")
    stand["H2"] = bruch_tabelle(H.H2_PAARE, ev.viel_mehr, H.H2_MINDESTENS, "H2: Phasen (95 %)")
    stand["H3"] = bruch_tabelle(H.H3_PAARE, lambda x, r: ev.viel_mehr(x, r) or ev.viel_weniger(x, r), H.H3_MINDESTENS,
                                "H3: seltene Stillstände (95 %)")
    stand["L1"] = regel_tabelle(H.L_FAELLE, 0.99, "L1: Langzeit-Streuung bei 99 %")
    stand["L2"] = regel_tabelle(H.L_FAELLE, 0.95, "L2: Langzeit-Streuung bei 95 %")
    print("\n## Stand (gilt nur, wenn in beiden Sätzen erfüllt)\n")
    for k, v in stand.items():
        print(f"* {k}: {'erfüllt' if v else 'NICHT erfüllt'}")

    print("\n## Nur berichtet: Regel mit V an allen Fällen (99 %) und mit VK² an den L-Fällen\n")
    for s in SATZ:
        namen = list(D["faelle"])
        for ziel in (0.95, 0.99):
            ok = [n for n in namen if ev.passt(b(n, s, ziel), ev.vorhersage(fall(n, s)["v"], ziel), ziel)]
            print(f"Satz {s}, {ziel:.0%}: mit V {len(ok)} von {len(namen)}; verfehlt: "
                  f"{', '.join(f'{n} ({b(n, s, ziel)} statt {ev.vorhersage(fall(n, s)['v'], ziel):.1f})' for n in namen if n not in ok)}")
            mit = [n for n in H.L_FAELLE if ev.passt(b(n, s, ziel), ev.vorhersage(fall(n, s)["vk2"], ziel), ziel)]
            print(f"Satz {s}, {ziel:.0%}: L-Fälle mit VK² statt V: {len(mit)} von {len(H.L_FAELLE)} ({', '.join(mit)})")

    print("\n## Genauigkeit\n")
    alle = [(n, s, z, x) for n in D["faelle"] for s in SATZ for z, x in fall(n, s)["schwellen"].items() if x is not None]
    schlechtester = max(alle, key=lambda a: a[3]["se"] / a[3]["verlust"])
    print(f"Schwellen: {len(alle)}; größter Anteil SE/Verlust {schlechtester[3]['se'] / schlechtester[3]['verlust']:.3f} "
          f"({schlechtester[0]}, Satz {schlechtester[1]}, Ziel {schlechtester[2]})")
    verl = [(n, s, fall(n, s)["verworfen"]) for n in D["faelle"] for s in SATZ if fall(n, s)["verworfen"]]
    print(f"Verlängerte Läufe: {len(verl)}")
    for n, s, v in verl:
        print(f"  {n} Satz {s}: {v}")
    print(f"Monoton in B (alle ausgewerteten Punkte): {all(fall(n, s)['monoton'] for n in D['faelle'] for s in SATZ)}")

    print("\n## Ziehung über die volle Länge (größte Abweichungen)\n")
    erz = [(n, s, i + 1, k) for n in D["faelle"] for s in SATZ for i, k in enumerate(fall(n, s)["erzeuger"])]
    m = max(erz, key=lambda a: abs(a[3]["mittel"] - 1))
    print(f"Mittel: {m[3]['mittel']:.5f} ({m[0]}, Satz {m[1]}, Station {m[2]})")
    gross = max((a for a in erz if a[3]["v_rechnung"] >= 0.2),
                key=lambda a: abs(a[3]["v_bloecke"] / a[3]["v_rechnung"] - 1))
    print(f"V relativ (V >= 0,2): Blöcke {gross[3]['v_bloecke']:.4f} gegen {gross[3]['v_rechnung']:.4f} "
          f"({gross[0]}, Satz {gross[1]}, Station {gross[2]})")
    klein = [a for a in erz if a[3]["v_rechnung"] < 0.2]
    if klein:
        k = max(klein, key=lambda a: abs(a[3]["v_bloecke"] - a[3]["v_rechnung"]))
        print(f"V absolut (V < 0,2): Blöcke {k[3]['v_bloecke']:.4f} gegen {k[3]['v_rechnung']:.4f} ({k[0]}, Satz {k[1]})")

    print("\n## Einschwingen: doppelter Vorlauf und doppelte Länge, neu gesucht\n")
    print("| Familie | Fall, Satz | B90 / B95 / B99 vorher | doppelt | Verlust bei B99(vorher): vorher | doppelt (SE) |")
    print("|---|---|---|---|---|---|")
    for e in D["einschwingen"]:
        neu = e["ergebnis"]
        alt = fall(neu["fall"], str(neu["satz"]))
        vorher = " / ".join(str(alt["schwellen"][f"{z:.2f}"]["b"]) for z in C.ZIELE)
        doppelt = " / ".join(str(neu["schwellen"][f"{z:.2f}"]["b"]) for z in C.ZIELE)
        b99 = str(alt["schwellen"]["0.99"]["b"])
        p_alt = alt["punkte"][b99]
        p_neu = neu["punkte"].get(b99)
        if p_neu is None:
            import generate_precomputed as G
            from pfe_faelle import FAELLE
            s1, s2 = G.ziehe_fall(FAELLE[neu["fall"]], neu["satz"], neu["n"], C.WIEDERHOLUNGEN)
            p_neu = G.punkt(s1, s2, int(b99), neu["w"])
        print(f"| {e['familie']} | {neu['fall']}, {neu['satz']} | {vorher} | {doppelt} | {100 * (1 - p_alt['e']):.4f} % "
              f"({100 * p_alt['se']:.4f}) | {100 * (1 - p_neu['e']):.4f} % ({100 * p_neu['se']:.4f}) |")


if __name__ == "__main__":
    main()
