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
- Gegenprobe: genau ein Abschnitt „Was die Gegenprobe ergab“, direkt vor „Nachmessen“. Er, der
  Kurztext, die Unterzeile, die Beschreibungen und der Satz zu den Stichproben stehen woertlich so da, wie
  sie freigegeben sind (FREIGABE_…);
- Erreichbarkeit: Link aus Frage 1 auf „Was wir nicht wissen“, Eintrag in der Sitemap, kein
  Eintrag in Hauptnavigation oder Fusszeile irgendeiner Seite;
- Woerter: Verbotswoerter aus test_belege.py.
Jede Regel hat eine Gegenprobe (Klasse Rotprobe), die zeigt, dass sie anschlaegt.
"""
import html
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


GEGENPROBE = "Was die Gegenprobe ergab"
KURZ = re.compile(r"<p data-kurz>(.*?)</p>", re.S)
LEAD = re.compile(r'<p class="lead">(.*?)</p>', re.S)
BESCHREIBUNG = re.compile(r'<meta (?:name="description"|property="og:description") content="([^"]*)"')
BLOCK = re.compile(r"</?(?:p|ul|ol|li|div|section|h\d|table|tr|td|th|br|blockquote|pre)\b[^>]*>")

# Freigegebener Wortlaut (Positivliste). Die Seite wird woertlich verglichen, ohne Markup und mit
# einfachem Leerraum. Jede Aenderung am Text braucht eine neue Freigabe und dann eine bewusste
# Anpassung hier, auch eine Kuerzung oder Verneinung. Eine Wortliste fuer verbotene
# Ankuendigungen gibt es nicht: Sie liess sich mit anderer Satzstellung oder Zeichensetzung umgehen.
FREIGABE_LEAD = "Eine Zahl aus unserem eigenen Betrieb und warum sie nicht trägt."
FREIGABE_KURZ = (
    "Kurz: Von 472 Änderungen in einem unserer Repos zählt unser Skript 17 bis 21 % als nachgebessert. Eine "
    "Gegenprobe von Hand hat gezeigt, dass das Skript die tatsächlichen Nachbesserungen nicht zuverlässig "
    "erfasst. Als Kennzahl und für Vergleiche taugt die Zahl deshalb nicht, und wir erheben sie nicht weiter.")
FREIGABE_SPANNE_ENDE = (
    "Geprüft hatten wir dabei nur Änderungen, die das Skript gezählt hatte, nicht die übrigen.")
FREIGABE_GEGENPROBE = (
    GEGENPROBE,
    "Bevor wir unsere Zahl mit anderen Repos vergleichen, haben wir die Regel festgelegt: Trifft das Skript in "
    "zehn gezählten oder in zehn nicht gezählten Änderungen weniger als achtmal das, was eine Prüfung von Hand "
    "ergibt, veröffentlichen wir keine Quote. Von Hand beurteilt haben zwei KI-Modelle unabhängig voneinander, "
    "bei Abweichungen hat ein Mensch entschieden. Das Ergebnis der Stichprobe sah erst danach jemand.",
    "In unserem Repo: Von zehn Änderungen, die das Skript nicht zählt, waren fünf in der Sache nachgebessert. Die "
    "Korrektur ergänzte nur Zeilen oder trug keinen Korrekturtitel. Unsere Zahl unterschätzt also eher.",
    "In einem öffentlichen Vergleichsrepo: Von zehn Änderungen, die das Skript zählt, hatten vier keinen Mangel, "
    "den die spätere Korrektur behob. Eine weitere ließ sich nicht beurteilen.",
    "Beide Repos verfehlen die Regel, und zwar in entgegengesetzter Richtung. Ein Vergleich der Quoten wäre also "
    "ein Vergleich verschiedener Dinge. Wir haben die Quoten der Vergleichsrepos deshalb nicht angesehen und "
    "messen nicht weiter.",
    "Was bleibt: Wie oft wir nachbessern, lässt sich mit Titeln und Zeilen nicht verlässlich zählen. Belastbar "
    "ist, einzelne Fälle von Hand zu untersuchen und festzuhalten, wo eine Kontrolle versagt hat. Das tun wir "
    "weiter.",
)


def sichtbar(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragment)).split())


def bloecke(fragment):
    """Sichtbarer Text je Block (Absatz, Listenpunkt, Ueberschrift); auch loser Text zaehlt."""
    return tuple(b for b in map(sichtbar, BLOCK.split(fragment)) if b)


def abweichung(stelle, ist, soll):
    """Woertlicher Vergleich mit dem freigegebenen Text; ist und soll sind Texte oder Bloecke."""
    if ist == soll:
        return []
    if isinstance(ist, tuple):
        # Der erste Block, der abweicht, fehlt oder zu viel ist.
        ist = next((b for b, s in zip(ist + ("(fehlt)",), soll + (None,)) if b != s), "(zusätzlicher Text)")
    return [f"{stelle} weicht vom freigegebenen Wortlaut ab: {ist}"]


def fehler_gegenprobe(seite):
    f = []
    main = hauptteil(seite)
    titel = re.findall(r"(<h2>(.*?)</h2>.*?)</section>", main, re.S)
    namen = [t for _, t in titel]
    if namen.count(GEGENPROBE) != 1:
        f.append(f"{namen.count(GEGENPROBE)} Abschnitte „{GEGENPROBE}“ statt eines")
    else:
        if namen[namen.index(GEGENPROBE) + 1:] != ["Nachmessen"]:
            f.append("Gegenprobe steht nicht direkt vor „Nachmessen“")
        abschnitt = re.search(r'<section id="gegenprobe">(.*?)</section>', main, re.S)
        f += abweichung("Gegenprobe", bloecke(abschnitt.group(1)) if abschnitt else (), FREIGABE_GEGENPROBE)
    for name, muster, soll in (("Kurztext", KURZ, FREIGABE_KURZ), ("Unterzeile", LEAD, FREIGABE_LEAD)):
        treffer = muster.findall(main)
        if len(treffer) != 1:
            f.append(f"{len(treffer)} Stellen „{name}“ statt einer")
        else:
            f += abweichung(name, sichtbar(treffer[0]), soll)
    beschreibungen = [html.unescape(b) for b in BESCHREIBUNG.findall(seite)]
    if len(beschreibungen) != 2:
        f.append(f"{len(beschreibungen)} Beschreibungen statt zwei")
    for b in beschreibungen:
        f += abweichung("Beschreibung", b, FREIGABE_LEAD)
    if sum(b.endswith(FREIGABE_SPANNE_ENDE) for b in bloecke(main)) != 1:
        f.append("Satz zu den Stichproben am Ende von „Warum eine Spanne“ weicht vom freigegebenen Wortlaut ab")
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


# Gegenproben, die eine Wortliste zum Teil durchliess. Die letzten drei sind Verneinungen: Auch sie
# brauchen eine Freigabe.
SAETZE_OHNE_FREIGABE = (
    "Wir werden die Nachbesserungsquote weiter erheben.",
    "Wir planen: die Quote erneut zu erheben.",
    "Die Quote wird ab Januar monatlich erhoben.",
    "Wir planen das. Die Quote erheben wir jeden Monat.",
    "Ab Januar erfassen wir die Nachbesserungsquote monatlich.",
    "Wir haben beschlossen, dass wir die Quote monatlich erheben werden.",
    "Wir wollen die Quote nicht weiter erheben.",
    "Ein Vergleich ist nicht geplant.",
    "Eine Schutzquote folgt daraus nicht.",
)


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

    def test_gegenprobe(self):
        self.assertEqual(fehler_gegenprobe(self.seite), [])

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

    def test_gegenprobe_fehlt(self):
        seite = re.sub(r'<section id="gegenprobe">.*?</section>\s*', "", self.seite, flags=re.S)
        self.assertNotEqual(seite, self.seite)
        self.assertEqual(fehler_gegenprobe(seite), [f"0 Abschnitte „{GEGENPROBE}“ statt eines"])

    def test_gegenprobe_leer(self):
        seite = re.sub(r"(<h2>" + GEGENPROBE + r"</h2>).*?</section>", r"\1</section>", self.seite, flags=re.S)
        fehler = fehler_gegenprobe(seite)
        self.assertEqual(len(fehler), 1, fehler)
        self.assertIn("Gegenprobe weicht vom freigegebenen Wortlaut ab", fehler[0])

    def test_alter_kurzsatz(self):
        alt = ('<p data-kurz><strong>Kurz:</strong> Von <span data-nenner>472</span> Änderungen in einem unserer '
               'Repos wurden <span data-spanne>17 bis 21 %</span> innerhalb von 30 Tagen nachgebessert. Ob das '
               'viel oder wenig ist, wissen wir nicht, denn uns fehlt ein Vergleich.</p>')
        seite, n = KURZ.subn(lambda _: alt, self.seite)
        self.assertEqual(n, 1)
        fehler = fehler_gegenprobe(seite)
        self.assertEqual(len(fehler), 1, fehler)
        self.assertIn("Kurztext weicht vom freigegebenen Wortlaut ab", fehler[0])

    def test_jede_aenderung_an_der_gegenprobe(self):
        ende = "Das tun wir weiter."
        for alt, neu in (
                [(ende, satz) for satz in SAETZE_OHNE_FREIGABE]
                + [(ende, f"{ende} {satz}") for satz in SAETZE_OHNE_FREIGABE]
                + [("waren fünf in der Sache", "waren neun in der Sache"),
                   ("hatten vier keinen Mangel", "hatten fünf keinen Mangel"),
                   ("Eine weitere ließ sich", "Zwei weitere ließen sich"),
                   ("Von zehn Änderungen, die das Skript nicht zählt", "Von zwölf Änderungen, die das Skript nicht zählt"),
                   ("Von zehn Änderungen, die das Skript zählt", "Von zwölf Änderungen, die das Skript zählt"),
                   (" " + ende, ""),
                   (ende + "</p>", ende + "</p>\n    <p>Neuer Absatz.</p>"),
                   (ende + "</p>", ende + "</p>\n    Loser Text."),
                   ("    <p>Beide Repos verfehlen", "    <p>Neuer Absatz.</p>\n    <p>Beide Repos verfehlen")]):
            with self.subTest(neu=neu):
                fehler = fehler_gegenprobe(self.ersetzt(alt, neu))
                self.assertEqual(len(fehler), 1, fehler)
                self.assertIn("Gegenprobe weicht vom freigegebenen Wortlaut ab", fehler[0])

    def test_uebrige_freigegebene_stellen(self):
        for alt, neu, stelle in (
                ("und wir erheben sie nicht weiter.", "und wir erheben sie bald neu.", "Kurztext"),
                (f'<p class="lead">{FREIGABE_LEAD}', '<p class="lead">Eine erste Zahl.', "Unterzeile"),
                (f'name="description" content="{FREIGABE_LEAD}', 'name="description" content="Eine erste Zahl.', "Beschreibung"),
                ("gezählt hatte, nicht die übrigen.", "gezählt hatte. Die übrigen folgen.", "Satz zu den Stichproben")):
            with self.subTest(stelle=stelle):
                fehler = fehler_gegenprobe(self.ersetzt(alt, neu))
                self.assertEqual(len(fehler), 1, fehler)
                self.assertTrue(fehler[0].startswith(stelle), fehler)

    def test_leerraum_und_markup_sind_frei(self):
        seite = self.ersetzt("Das tun wir weiter.", "Das  tun\n      <em>wir</em> weiter.")
        self.assertEqual(fehler_gegenprobe(seite), [])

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
