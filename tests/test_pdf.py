"""PDF-Bericht: entsteht für jeden Reglerstand, und Zeichen außerhalb der Kernschrift werden ersetzt."""

import pytest

import pfe_evaluation as E
import pfe_pdf_export as P
from pfe_faelle import REGLER_ZUSTAENDE


def test_pdf_text_ersetzt_zeichen_ausserhalb_der_kernschrift():
    assert P.pdf_text("≈ 97 – „ja“ φ = −0,6 € **fett** B ≈ 17 · V") == 'ca. 97 - "ja" phi = -0,6 EUR fett B ca. 17 * V'
    assert P.pdf_text("Stillstände, Maß, Über") == "Stillstände, Maß, Über"


@pytest.mark.parametrize("name", list(REGLER_ZUSTAENDE.values()))
def test_bericht_fuer_jeden_reglerstand_ohne_ersatzzeichen(daten, name):
    eintrag = daten["kurven"][name]
    texte = [E.fall_text(name), E.verdict_regel(name, eintrag)[1], E.satz_gewaehltes_b(3, E.punkt_bei(eintrag, 3)), P.HINWEIS]
    for text in texte:
        assert "?" not in P.pdf_text(text), text
    pdf = P.bericht("Wie viel Puffer entkoppelt?", [("Bearbeitungszeiten", texte[0])], [("Wirkungsgrad", "95,0 %")],
                    [("99 %", "≈ 97")], texte[1:])
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000
