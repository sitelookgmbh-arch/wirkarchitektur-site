#!/usr/bin/env python3
"""Merge-Sperre fuer Platzhalter: Kein Stand mit offener Platzhalter-Marke darf nach main.

Ein Platzhalter traegt einen HTML-Kommentar, der mit „PLATZHALTER“ markiert ist (z. B.
<!-- WER-PLATZHALTER: … -->), dazu sichtbaren Text in eckigen Klammern „[Platzhalter: …]“.
Dieser Test ist rot, solange eine HTML-Seite der Site eines von beidem enthaelt. Er gehoert
in die CI, damit ein Merge mit Platzhalter auffaellt; rot ist er bewusst, bis der fehlende
Text da ist.

Aufruf:  python3 werkzeuge/test_merge_bereit.py
"""
import pathlib
import re
import unittest

SITE = pathlib.Path(__file__).resolve().parent.parent
MARKE = re.compile(r"<!--[^>]*PLATZHALTER|\[Platzhalter:", re.I)


def platzhalter(text):
    return [m.group(0) for m in MARKE.finditer(text)]


class MergeBereit(unittest.TestCase):
    def test_kein_platzhalter(self):
        for seite in sorted(SITE.rglob("*.html")):
            with self.subTest(str(seite.relative_to(SITE))):
                self.assertEqual(platzhalter(seite.read_text(encoding="utf-8")), [],
                                 "Platzhalter steht noch auf der Seite — nicht mergen")

    def test_rot_beweis(self):
        self.assertTrue(platzhalter("<!-- WER-PLATZHALTER: fehlt -->"))
        self.assertTrue(platzhalter("<p>[Platzhalter: Stationen]</p>"))
        self.assertFalse(platzhalter("<p>Platzhalter im Fließtext ohne Marke</p>"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
