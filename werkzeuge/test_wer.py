#!/usr/bin/env python3
"""Abschnitt „Wer“ der Startseite: feste Elemente und keine Behauptung von Unabhaengigkeit.

Der Abschnitt nennt die sitelook GmbH, die Kategorie „offene Prüfwerkstatt“ und das
Eigeninteresse (Leistungen rund um KI-Coding-Agenten werden verkauft, „wirtschaftliches Interesse“ im Wortlaut von
Martins Text vom 13.12.). Die Personenstärke bleibt draussen: kein „Ein-Personen“ und keine
Personenzahl („zwei Personen“, „3 Mitarbeitende“) im Abschnitt.
„Unabhängig“ darf die Werkstatt nirgends heissen: weder im Abschnitt „Wer“ noch in einem Satz der
Site, der von der Werkstatt spricht.

Aufruf:  python3 werkzeuge/test_wer.py
"""
import pathlib
import re
import unittest

SITE = pathlib.Path(__file__).resolve().parent.parent
PFLICHT = [
    "offene Prüfwerkstatt der sitelook GmbH",
    "Wir verkaufen Leistungen rund um KI-Coding-Agenten",
    "wirtschaftliches Interesse",
    "kontrollierten Einsatz von KI-Coding-Agenten",
]

PERSONENZAHL = re.compile(
    r"\b(?:ein|eine|einer|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|\d+)[\s-]*"
    r"(?:Personen|Person|Mitarbeiter(?:innen)?|Mitarbeitende[n]?|Köpfe|Kopf|Leute|Menschen|Mensch)", re.I)


def flach(text):
    return " ".join(re.sub(r"<[^>]+>", " ", text).split())


def werkstatt_unabhaengig(text):
    """Saetze, die von der Werkstatt sprechen und „unabhängig“ enthalten.

    Kopfzeile, Hauptteil und Fusszeile getrennt: Die Kopfzeile („Werkstatt der sitelook GmbH“) endet
    ohne Satzzeichen und verschmolz sonst mit dem ersten Satz des Hauptteils.
    """
    return [satz for teil in re.split(r"</?(?:header|main|footer)\b[^>]*>", text)
            for satz in re.split(r"(?<=[.!?])\s+", flach(teil))
            if re.search(r"werkstatt", satz, re.I) and re.search(r"unabhängig", satz, re.I)]


def abschnitt(text, ident):
    m = re.search(rf'<section id="{ident}".*?</section>', text, re.S)
    return m.group(0) if m else ""


def befunde(text):
    """Liste der Verstoesse fuer eine HTML-Seite; leer = in Ordnung."""
    fehler = []
    wer = flach(abschnitt(text, "wer"))
    if not wer:
        return ["Abschnitt #wer fehlt"]
    for p in PFLICHT:
        if p not in wer:
            fehler.append(f"#wer: fehlt „{p}“")
    if re.search(r"unabhängig", wer, re.I):
        fehler.append("#wer: „unabhängig“")
    if PERSONENZAHL.search(wer):
        fehler.append(f"#wer: Personenstärke („{PERSONENZAHL.search(wer).group(0)}“)")
    return fehler + [f"Satz über die Werkstatt mit „unabhängig“: {s[:80]}" for s in werkstatt_unabhaengig(text)]


class Wer(unittest.TestCase):
    def test_seiten(self):
        for seite in sorted(SITE.glob("*.html")):
            with self.subTest(seite.name):
                text = seite.read_text(encoding="utf-8")
                if seite.name == "index.html":
                    self.assertEqual(befunde(text), [])
                else:
                    self.assertEqual(werkstatt_unabhaengig(text), [])

    def test_kopf_haupt_und_fussteil_getrennt(self):
        seite = ("<header>{}</header><main><h1>Titel</h1><p>{}</p></main><footer>{}</footer>").format
        kopf = "Werkstatt der sitelook GmbH"
        self.assertEqual(werkstatt_unabhaengig(seite(kopf, "Wir haben es unabhängig bestätigt.", "")), [])
        for name, t in {
            "Hauptteil": seite(kopf, "Eine unabhängige Werkstatt.", ""),
            "Hauptteil ohne Satzzeichen": seite(kopf, "Eine unabhängige Werkstatt", ""),
            "Kopfzeile": seite("Unabhängige " + kopf, "Text.", ""),
            "Fusszeile": seite(kopf, "Text.", "Unabhängige Werkstatt"),
        }.items():
            with self.subTest(name):
                self.assertEqual(len(werkstatt_unabhaengig(t)), 1)

    def test_rot_beweis(self):
        text = (SITE / "index.html").read_text(encoding="utf-8")
        faelle = {
            "unabhängig im Abschnitt": text.replace("ist die <strong>offene", "ist die unabhängige, <strong>offene", 1),
            "unabhängige Werkstatt anderswo": text.replace("</main>", "<p>Eine unabhängige Werkstatt.</p></main>", 1),
            "Kategorie fehlt": text.replace("offene Prüfwerkstatt der", "Prüfwerkstatt der", 1),
            "Eigeninteresse fehlt": text.replace("Wir verkaufen Leistungen rund um KI-Coding-Agenten", "", 1),
            "Personenstärke genannt": text.replace("ist die <strong>offene", "ist die Ein-Personen-Werkstatt, die <strong>offene", 1),
            "Personenzahl genannt": text.replace("Dieses Interesse legen wir offen.", "Dieses Interesse legen wir offen. Wir sind drei Personen.", 1),
            "Mitarbeitende gezählt": text.replace("Dieses Interesse legen wir offen.", "Dieses Interesse legen wir offen. Hier arbeiten 2 Mitarbeitende.", 1),
        }
        for name, t in faelle.items():
            with self.subTest(name):
                self.assertNotEqual(t, text, "Rot-Fall greift nicht")
                self.assertNotEqual(befunde(t), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
