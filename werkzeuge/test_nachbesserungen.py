#!/usr/bin/env python3
"""Tests fuer die Seite „Wie oft bessern wir nach?“ (nachbesserungen.html).

Aufruf:  python3 werkzeuge/test_nachbesserungen.py
Nur Standardbibliothek. Der Link auf das Messskript wird gegen einen Checkout von
zfdw-ki-leitplanken geprueft: Umgebungsvariable LEITPLANKEN, sonst ../zfdw-ki-leitplanken neben
der Site (in CI: main). Fehlt der Checkout, wird nur dieser eine Test uebersprungen.

Was geprueft wird:
- Tabelle: jede Zeile „a von n“ ergibt den Anteil daneben, auf eine Nachkommastelle gerundet;
- Spanne „x bis y %“ im Kurztext: x und y sind die ganzzahligen Teile des kleinsten und des
  groessten Anteils der Tabelle;
- Nenner: jede Zahl mit data-nenner und jeder Nenner der Tabelle ist dieselbe Zahl;
- Messskript: genau ein Link, er zeigt auf zfdw-ki-leitplanken/blob/main/<pfad>, und <pfad> ist
  eine Datei im Checkout;
- Erreichbarkeit: Link aus Frage 1 auf „Was wir nicht wissen“, Eintrag in der Sitemap, kein
  Eintrag in Hauptnavigation oder Fusszeile irgendeiner Seite;
- Woerter: Verbotswoerter aus test_belege.py.
Jede Regel hat eine Gegenprobe (Klasse Rotprobe), die zeigt, dass sie anschlaegt.
"""
import os
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_belege import fehler_woerter  # noqa: E402

SITE = pathlib.Path(__file__).resolve().parent.parent
SEITE = SITE / "nachbesserungen.html"
FRAGEN = SITE / "was-wir-nicht-wissen.html"
LEITPLANKEN = pathlib.Path(os.environ.get("LEITPLANKEN", SITE.parent / "zfdw-ki-leitplanken"))
SKRIPT_PRAEFIX = "https://github.com/sitelookgmbh-arch/zfdw-ki-leitplanken/blob/main/"
PFAD = "/nachbesserungen"

ANZAHL = re.compile(r"<td[^>]*data-anzahl[^>]*>\s*(\d+) von (\d+)\s*</td>")
ANTEIL = re.compile(r"<td[^>]*data-anteil[^>]*>\s*(\d+),(\d) %\s*</td>")
SPANNE = re.compile(r"<span data-spanne>(\d+) bis (\d+) %</span>")
NENNER = re.compile(r"<span data-nenner>(\d+)</span>")
SKRIPT = re.compile(r'<a href="([^"]*)" data-skript>')


def fehler_zahlen(seite):
    f = []
    anzahlen = [(int(a), int(n)) for a, n in ANZAHL.findall(seite)]
    anteile = [float(f"{g}.{k}") for g, k in ANTEIL.findall(seite)]
    if not anzahlen or len(anzahlen) != len(anteile):
        return [f"{len(anzahlen)} Anzahlen, {len(anteile)} Anteile"]
    for (a, n), p in zip(anzahlen, anteile):
        if round(100 * a / n, 1) != p:
            f.append(f"{a} von {n} ergibt {100 * a / n:.2f} %, nicht {p}")
    spannen = SPANNE.findall(seite)
    if len(spannen) != 1:
        f.append(f"{len(spannen)} Spannen statt einer")
    else:
        von, bis = map(int, spannen[0])
        if (von, bis) != (int(min(anteile)), int(max(anteile))):
            f.append(f"Spanne {von} bis {bis} passt nicht zu {min(anteile)} bis {max(anteile)}")
    nenner = {int(n) for n in NENNER.findall(seite)} | {n for _, n in anzahlen}
    if len(nenner) != 1:
        f.append(f"verschiedene Nenner: {sorted(nenner)}")
    return f


def fehler_skript(seite, repo):
    links = SKRIPT.findall(seite)
    if len(links) != 1:
        return [f"{len(links)} Links auf das Messskript statt eines"]
    if not links[0].startswith(SKRIPT_PRAEFIX):
        return [f"Link zeigt nicht auf leitplanken main: {links[0]}"]
    pfad = links[0][len(SKRIPT_PRAEFIX):]
    if not (repo / pfad).is_file():
        return [f"{pfad} fehlt in {repo}"]
    return []


def navigation_und_fuss(seite):
    teile = re.findall(r"<header\b.*?</header>|<footer\b.*?</footer>", seite, re.S)
    return "".join(teile)


def fehler_erreichbar(seiten, fragen, sitemap):
    f = []
    frage1 = re.search(r'<section id="[^"]+" data-frage="1">(.*?)</section>', fragen, re.S)
    if not frage1 or f'<a href="{PFAD}">' not in frage1.group(1):
        f.append("kein Link aus Frage 1 auf „Was wir nicht wissen“")
    if f"<loc>https://wirkarchitektur.de{PFAD}</loc>" not in sitemap:
        f.append("kein Eintrag in der Sitemap")
    for name, inhalt in sorted(seiten.items()):
        if f'href="{PFAD}"' in navigation_und_fuss(inhalt):
            f.append(f"{name}: Link in Hauptnavigation oder Fusszeile")
    return f


def hauptteil(seite):
    treffer = re.findall(r"<main\b.*?</main>", seite, re.S)
    if len(treffer) != 1:
        raise AssertionError(f"{len(treffer)} main-Elemente statt eines")
    return treffer[0]


def handgeschriebene_seiten():
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(SITE.glob("*.html"))}


class Seite(unittest.TestCase):
    def setUp(self):
        self.seite = SEITE.read_text(encoding="utf-8")

    def test_zahlen(self):
        self.assertEqual(fehler_zahlen(self.seite), [])

    @unittest.skipUnless((LEITPLANKEN / "werkzeuge").is_dir(),
                         "kein Checkout von zfdw-ki-leitplanken (in CI vorhanden)")
    def test_messskript_existiert(self):
        self.assertEqual(fehler_skript(self.seite, LEITPLANKEN), [])

    def test_erreichbar(self):
        self.assertEqual(fehler_erreichbar(handgeschriebene_seiten(),
                                           FRAGEN.read_text(encoding="utf-8"),
                                           (SITE / "sitemap.xml").read_text(encoding="utf-8")), [])

    def test_woerter(self):
        self.assertEqual(fehler_woerter(hauptteil(self.seite)), [])


class Rotprobe(unittest.TestCase):
    def setUp(self):
        self.seite = SEITE.read_text(encoding="utf-8")

    def ersetzt(self, alt, neu):
        self.assertEqual(self.seite.count(alt), 1, alt)
        return self.seite.replace(alt, neu)

    def test_falscher_anteil(self):
        self.assertTrue(fehler_zahlen(self.ersetzt("17,2 %</td>", "17,3 %</td>")))

    def test_falsche_spanne(self):
        self.assertTrue(fehler_zahlen(self.ersetzt("17 bis 21 %", "18 bis 21 %")))

    def test_falscher_nenner_im_text(self):
        alt = "alle <span data-nenner>472</span>"
        self.assertTrue(fehler_zahlen(self.ersetzt(alt, alt.replace("472", "473"))))

    def test_zeile_ohne_anteil(self):
        self.assertTrue(fehler_zahlen(self.ersetzt('<td class="wb-lic" data-anteil>21,2 %</td>', "<td>21,2 %</td>")))

    def test_skript_fehlt_im_repo(self):
        with __import__("tempfile").TemporaryDirectory() as d:
            self.assertTrue(fehler_skript(self.seite, pathlib.Path(d)))

    def test_skript_auf_anderem_branch(self):
        seite = self.seite.replace(SKRIPT_PRAEFIX, SKRIPT_PRAEFIX.replace("/main/", "/dev/"))
        self.assertTrue(fehler_skript(seite, SITE))

    def test_link_in_fusszeile(self):
        seiten = handgeschriebene_seiten()
        seiten["index.html"] = seiten["index.html"].replace(
            "</footer>", f'<a href="{PFAD}">Nachbesserungen</a></footer>')
        fragen = FRAGEN.read_text(encoding="utf-8")
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        self.assertTrue(fehler_erreichbar(seiten, fragen, sitemap))

    def test_link_aus_frage_1_fehlt(self):
        fragen = FRAGEN.read_text(encoding="utf-8").replace(f'<a href="{PFAD}">', "<a>")
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        self.assertTrue(fehler_erreichbar(handgeschriebene_seiten(), fragen, sitemap))

    def test_sitemap_ohne_eintrag(self):
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8").replace(PFAD + "<", "/x<")
        self.assertTrue(fehler_erreichbar(handgeschriebene_seiten(),
                                          FRAGEN.read_text(encoding="utf-8"), sitemap))

    def test_verbotswort(self):
        seite = self.ersetzt("Auf andere lässt sie sich nicht übertragen.",
                             "Auf andere lässt sie sich nie übertragen.")
        self.assertEqual(fehler_woerter(hauptteil(seite)), ["nie"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
