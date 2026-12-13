#!/usr/bin/env python3
"""Tests fuer methodenseiten.py: Pruefliste (mehrzeilige Punkte, Form der Ueberschrift).

Aufruf:  python3 werkzeuge/test_methodenseiten.py
Nur Standardbibliothek, synthetische Methode, kein Checkout von zfdw-ki-leitplanken noetig.
"""
import pathlib
import re
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import methodenseiten  # noqa: E402

KOPF = """# 99 — Beispielmethode

> **Kurz:** Eine Methode nur für den Test.

## Das Problem

Ein Absatz.

"""


def methode(pruefen_block, ueberschrift="## Prüfen"):
    with tempfile.TemporaryDirectory() as d:
        datei = pathlib.Path(d) / "99_Beispiel.md"
        datei.write_text(KOPF + ueberschrift + "\n" + pruefen_block, encoding="utf-8")
        return datei.name, methodenseiten.lies_methode(datei)


def lies(pruefen_block, ueberschrift="## Prüfen"):
    return methode(pruefen_block, ueberschrift)[1]["pruefen"]


class Methodenzahl(unittest.TestCase):
    def test_startseite_entspricht_erzeugten_methodenseiten(self):
        site = pathlib.Path(__file__).resolve().parent.parent
        anzahl = len(list((site / "methode").glob("[0-9][0-9]-*.html")))
        self.assertGreater(anzahl, 0)
        woerter = "null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf".split()
        text = (site / "index.html").read_text(encoding="utf-8")
        for muster in (r"(\w+) Methodentexte", r"Alle (\w+) Methoden im Überblick"):
            with self.subTest(muster=muster):
                treffer = re.findall(muster, text)
                self.assertEqual(len(treffer), 1)
                wort = treffer[0].lower()
                zahl = int(wort) if wort.isdecimal() else woerter.index(wort)
                self.assertEqual(zahl, anzahl)


class Pruefliste(unittest.TestCase):
    def test_einzeilige_punkte(self):
        self.assertEqual(lies("\n- [ ] Erster Punkt.\n- [ ] Zweiter Punkt.\n"),
                         ["Erster Punkt.", "Zweiter Punkt."])

    def test_mehrzeiliger_punkt_vollstaendig(self):
        block = ("\n- [ ] Kann man nach dem Lesen **einer** Datei sagen, wozu es da ist — ohne den\n"
                 "      Code zu öffnen?\n"
                 "- [ ] Danach ein einzeiliger Punkt.\n")
        self.assertEqual(lies(block), [
            "Kann man nach dem Lesen **einer** Datei sagen, wozu es da ist — ohne den Code zu öffnen?",
            "Danach ein einzeiliger Punkt.",
        ])

    def test_drei_zeilen_und_tab(self):
        block = "\n- [ ] eins\n  zwei\n\tdrei\n"
        self.assertEqual(lies(block), ["eins zwei drei"])

    def test_leerzeile_und_trenner_beenden_den_punkt(self):
        block = ("\n- [ ] Letzter Punkt, der hier\n      endet.\n\n---\n\n"
                 "**Herleitung.** Ein Absatz, der nicht in die Liste gehört.\n")
        self.assertEqual(lies(block), ["Letzter Punkt, der hier endet."])

    def test_eingerueckter_text_ohne_punkt_davor_wird_nicht_angehaengt(self):
        block = "\n    eingerückt, aber kein Punkt davor\n- [ ] Einziger Punkt.\n"
        self.assertEqual(lies(block), ["Einziger Punkt."])

    def test_verschachtelte_liste_bricht_ab(self):
        block = "\n- [ ] Oberpunkt\n  - Unterpunkt\n"
        with self.assertRaises(SystemExit) as fehler:
            lies(block)
        self.assertIn("verschachtelte Liste", str(fehler.exception.code))

    def test_html_zeigt_den_ganzen_punkt(self):
        punkte = lies("\n- [ ] Anfang des Punkts —\n      Ende des Punkts?\n")
        html = methodenseiten.inline(punkte[0])
        self.assertIn("Anfang des Punkts — Ende des Punkts?", html)



class Ueberschrift(unittest.TestCase):
    LANGFORM = "## Prüfen, ob es eingehalten wurde"
    BLOCK = "\n- [ ] Erster Punkt.\n- [ ] Zweiter Punkt.\n\n## Verwandt\n\n- [ ] kein Prüfpunkt mehr\n"

    def test_langform_wird_erkannt(self):
        self.assertEqual(lies(self.BLOCK, self.LANGFORM), ["Erster Punkt.", "Zweiter Punkt."])

    def test_wort_mit_praefix_ist_keine_pruefliste(self):
        self.assertEqual(lies(self.BLOCK, "## Prüfenswerte Fälle"), [])

    def test_langform_steht_als_pruefliste_nicht_in_der_abschnittsliste(self):
        name, m = methode(self.BLOCK, self.LANGFORM)
        _, seite = methodenseiten.methodenseite(
            "99", 99, {"frage": "Frage?", "satz": "Satz."}, m, pathlib.Path(name),
            "2026-01-01", None, None)
        self.assertIn("<h2>Prüfliste</h2>", seite)
        self.assertIn("<li>Erster Punkt.</li>", seite)
        self.assertNotIn("#prüfen-ob-es-eingehalten-wurde", seite)
        self.assertIn("#verwandt", seite)



class Paket1(unittest.TestCase):
    """Typografie, Titel und Description (wirkarchitektur Paket 1)."""

    def test_deutsche_anfuehrung_wird_geschlossen(self):
        self.assertEqual(methodenseiten.inline('Wann ist „fertig" belegt?'), "Wann ist „fertig“ belegt?")

    def test_code_bleibt_gerade(self):
        self.assertIn("<code>git commit -m &quot;a&quot;</code>",
                      methodenseiten.inline('Mit `git commit -m "a"` und „b"'))
        self.assertIn("„b“", methodenseiten.inline('Mit `git commit -m "a"` und „b"'))
        self.assertEqual(methodenseiten.beschreibung('„a" und `„b"`'), '„a“ und „b"')

    def test_titel_hoechstens_60_zeichen(self):
        kurz, lang = "01 — Kurz", "07 — Verortung: welche von fünf Formen, in der eine Vorgabe lebt"
        self.assertEqual(methodenseiten.seitentitel(kurz), kurz + " — Wirkarchitektur")
        self.assertEqual(methodenseiten.seitentitel(lang), lang)
        self.assertLessEqual(len(methodenseiten.seitentitel("x" * 42)), 60)

    def test_titel_der_erzeugten_seiten(self):
        site = pathlib.Path(__file__).resolve().parent.parent
        for datei in (site / "methode").glob("*.html"):
            with self.subTest(datei=datei.name):
                titel = re.search(r"<title>(.*?)</title>", datei.read_text(encoding="utf-8")).group(1)
                self.assertLessEqual(len(titel), 60)

    def test_description_ganze_saetze(self):
        text = "Erster Satz ist da. " + "Zweiter Satz ist viel länger " * 8 + "und endet."
        self.assertEqual(methodenseiten.beschreibung(text), "Erster Satz ist da.")
        self.assertEqual(methodenseiten.beschreibung("Kurz."), "Kurz.")
        lang = "Wort " * 60
        self.assertTrue(methodenseiten.beschreibung(lang).endswith(" …"))
        self.assertLessEqual(len(methodenseiten.beschreibung(lang)), 155)


if __name__ == "__main__":
    unittest.main(verbosity=2)
