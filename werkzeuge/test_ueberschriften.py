#!/usr/bin/env python3
"""Ueberschriften-Hierarchie aller HTML-Seiten pruefen.

Je Datei gilt: genau ein h1, keine andere Ueberschrift davor, und keine Stufe wird
uebersprungen (nach h2 darf h3 folgen, nicht h4; zurueck geht immer). Grund: Screenreader
navigieren ueber die Ueberschriften; eine Marke als h2 vor dem h1 oder ein Sprung von h1 auf
h3 macht die Gliederung falsch.

Aufruf:  python3 werkzeuge/test_ueberschriften.py          alle Seiten der Site
         python3 werkzeuge/test_ueberschriften.py DATEI…   nur diese Dateien (Rot-Beweis)
Nur Standardbibliothek.
"""
import html.parser
import pathlib
import sys
import unittest

SITE = pathlib.Path(__file__).resolve().parent.parent


class _Stufen(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.stufen = []

    def handle_starttag(self, tag, attrs):
        if len(tag) == 2 and tag[0] == "h" and tag[1] in "123456":
            self.stufen.append(int(tag[1]))


def stufen(text):
    p = _Stufen()
    p.feed(text)
    return p.stufen


def befunde(text):
    """Liste der Verstoesse, leer = in Ordnung."""
    s = stufen(text)
    if s.count(1) != 1:
        return [f"{s.count(1)} h1 statt genau einem"]
    fehler = []
    if s[0] != 1:
        fehler.append(f"h{s[0]} vor dem h1")
    for vor, nach in zip(s, s[1:]):
        if nach > vor + 1:
            fehler.append(f"Sprung von h{vor} auf h{nach}")
    return fehler


def seiten():
    return sorted(list(SITE.glob("*.html")) + list((SITE / "methode").glob("*.html")))


class Regel(unittest.TestCase):
    """Die Pruefung selbst muss rot werden koennen."""

    def test_richtig(self):
        self.assertEqual(befunde("<h1>a</h1><h2>b</h2><h3>c</h3><h2>d</h2>"), [])

    def test_marke_vor_h1(self):
        self.assertEqual(befunde("<h2>Impressum</h2><h1>a</h1>"), ["h2 vor dem h1"])

    def test_sprung(self):
        self.assertEqual(befunde("<h1>a</h1><h3>b</h3>"), ["Sprung von h1 auf h3"])

    def test_kein_oder_zwei_h1(self):
        self.assertEqual(befunde("<h2>a</h2>"), ["0 h1 statt genau einem"])
        self.assertEqual(befunde("<h1>a</h1><h1>b</h1>"), ["2 h1 statt genau einem"])

    def test_zurueck_ist_erlaubt(self):
        self.assertEqual(befunde("<h1>a</h1><h2>b</h2><h3>c</h3><h4>d</h4><h2>e</h2>"), [])


class Seiten(unittest.TestCase):
    def test_jede_seite(self):
        liste = [pathlib.Path(a) for a in DATEIEN] or seiten()
        self.assertGreater(len(liste), 0)
        for datei in liste:
            with self.subTest(datei=str(datei)):
                self.assertEqual(befunde(datei.read_text(encoding="utf-8")), [])


DATEIEN = []

if __name__ == "__main__":
    DATEIEN = [a for a in sys.argv[1:] if not a.startswith("-")]
    sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a.startswith("-")]
    unittest.main()
