"""Die vorgerechneten Fälle: je Fall die Beschreibung von Station 1 und Station 2 (siehe pfe_zufall).

Welche Fälle zu welcher Hypothese gehören, steht vorab festgeschrieben in tests/hypothesen.py; ein Test hält beide gleich."""


def _beide(art):
    return (art, art)


FAELLE = {
    "E4": _beide(("erlang", 4)),
    "E16": _beide(("erlang", 16)),
    "EXP": _beide(("erlang", 1)),
    "LN025": _beide(("lognormal", 0.25)),
    "LN05": _beide(("lognormal", 0.5)),
    "LN1": _beide(("lognormal", 1.0)),
    "LN15": _beide(("lognormal", 1.5)),
    "LN075": _beide(("lognormal", 0.75)),
    "LN2": _beide(("lognormal", 2.0)),
    "LN05_LN15": (("lognormal", 0.5), ("lognormal", 1.5)),
    "EXP_E16": (("erlang", 1), ("erlang", 16)),
    "E16_EXP": (("erlang", 16), ("erlang", 1)),
    "PH05_Q02": _beide(("phasen", 0.5, 0.2, 0.4)),
    "PH05_Q005": _beide(("phasen", 0.5, 0.05, 0.4)),
    "PH05_Q002": _beide(("phasen", 0.5, 0.02, 0.4)),
    "ST05_50": _beide(("stillstand", 0.5, 0.02)),
    "ST05_200": _beide(("stillstand", 0.5, 0.005)),
    "ST1_50": _beide(("stillstand", 1.0, 0.02)),
    "ST1_200": _beide(("stillstand", 1.0, 0.005)),
    "M1": _beide(("phasen", 1.0, 0.02, 0.4)),
    "M2": _beide(("ar1", 0.75, 0.9)),
    "M3": _beide(("ar1", 0.5, -0.3)),
    "M4": _beide(("ar1", 1.0, -0.6)),
    "M5": (("ar1", 0.5, 0.9), ("phasen", 0.5, 0.2, 0.4)),
    "M6": _beide(("phasen", 1.0, 0.2, 0.4)),
    "M7": _beide(("ar1", 0.5, 0.6)),
}


# ---------------------------------------------------------------------- Reglerstände der App (beide Stationen gleich)

# Fälle, die es nur als Reglerstand gibt; sie werden mit dem Zufalls-Seed 101 gerechnet und gehören zu keiner Hypothese.
ZUSATZ_FAELLE = {
    "PH1_Q005": _beide(("phasen", 1.0, 0.05, 0.4)),
    "AR05_N06": _beide(("ar1", 0.5, -0.6)),
    "AR05_P08": _beide(("ar1", 0.5, 0.8)),
    "AR05_P095": _beide(("ar1", 0.5, 0.95)),
    "AR1_P08": _beide(("ar1", 1.0, 0.8)),
}
ALLE_FAELLE = {**FAELLE, **ZUSATZ_FAELLE}

# Wahl in der Seitenleiste (Verteilung, Parameter ...) -> Fall
REGLER_ZUSTAENDE = {
    ("erlang", 1.0): "EXP", ("erlang", 0.5): "E4", ("erlang", 0.25): "E16",
    ("lognormal", 0.25): "LN025", ("lognormal", 0.5): "LN05", ("lognormal", 0.75): "LN075",
    ("lognormal", 1.0): "LN1", ("lognormal", 1.5): "LN15", ("lognormal", 2.0): "LN2",
    ("stillstand", 0.5, 50): "ST05_50", ("stillstand", 0.5, 200): "ST05_200",
    ("stillstand", 1.0, 50): "ST1_50", ("stillstand", 1.0, 200): "ST1_200",
    ("phasen", 0.5, 0.2): "PH05_Q02", ("phasen", 0.5, 0.05): "PH05_Q005", ("phasen", 0.5, 0.02): "PH05_Q002",
    ("phasen", 1.0, 0.2): "M6", ("phasen", 1.0, 0.05): "PH1_Q005", ("phasen", 1.0, 0.02): "M1",
    ("ar1", 0.5, -0.6): "AR05_N06", ("ar1", 0.5, 0.8): "AR05_P08", ("ar1", 0.5, 0.95): "AR05_P095",
    ("ar1", 1.0, -0.6): "M4", ("ar1", 1.0, 0.8): "AR1_P08",
}
KURVEN_SATZ = 101
# B-Raster der Kurve und des Reglers: bis 40 in Einerschritten, danach gestuft bis 1000
KURVEN_B = tuple(range(41)) + (45, 50, 55, 60, 70, 80, 90, 100, 120, 140, 160, 180, 200, 250, 300, 350, 400, 450, 500,
                               600, 700, 800, 900, 1000)
