"""Kurzer PDF-Bericht zur gewählten Linie (fpdf2, Kernschrift Helvetica: Umlaute gehen, Gedankenstrich und Eurozeichen nicht)."""

from fpdf import FPDF

ERSATZ = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "€": "EUR", "→": "->", "≥": ">=", "≤": "<=", "≈": "ca.", " ": " ",
          "…": "...", "φ": "phi", "·": "*"}
HINWEIS = ("Alle Anlagenwerte sind Annahmen, an keinem Betrieb gemessen. Die Zahlen gelten für dieses Modell mit zwei Stationen: "
           "Station 1 hat immer Nachschub, Station 2 gibt jedes Stück sofort ab.")


def pdf_text(text: str) -> str:
    """Auf den Zeichenvorrat der Kernschrift bringen und Markdown-Sterne entfernen."""
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def bericht(titel, einstellungen, kennzahlen, schwellen, absaetze) -> bytes:
    """`einstellungen`, `kennzahlen`, `schwellen`: Listen von (Name, Wert); `absaetze`: Texte."""
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def zeile(text, groesse=10, fett=False, hoehe=5.5):
        pdf.set_font("Helvetica", "B" if fett else "", groesse)
        pdf.multi_cell(0, hoehe, pdf_text(text), new_x="LMARGIN", new_y="NEXT")

    zeile(titel, 15, True, 8)
    for kopf, paare in (("Einstellungen", einstellungen), ("Beim gewählten B", kennzahlen), ("Kleinstes B je Ziel", schwellen)):
        pdf.ln(2)
        zeile(kopf, 12, True, 7)
        for name, wert in paare:
            zeile(f"{name}: {wert}")
    pdf.ln(2)
    for text in absaetze:
        zeile(text)
        pdf.ln(1)
    pdf.ln(3)
    zeile(HINWEIS, 9)
    return bytes(pdf.output())
