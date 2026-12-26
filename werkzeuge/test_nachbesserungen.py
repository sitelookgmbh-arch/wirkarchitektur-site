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
- Messskript: genau ein Link, er zeigt auf den festen Commit COMMIT, und die Datei gibt es dort
  (braucht die Historie des Checkouts);
- Wortlaut: Der ganze Hauptteil steht woertlich so da, wie er freigegeben ist (FREIGABE), Zahlen
  eingeschlossen. Kommentare zaehlen nicht als Text. Die Beschreibungen im Kopf gleichen der
  Unterzeile;
- Markup: Im Hauptteil und an seinen Vorfahren (html, body) stehen nur Elemente und Attribute der
  Positivlisten ELEMENTE, ATTRIBUTE und VORFAHREN. Versteckte Elemente (hidden, style, aria-hidden)
  und Text in Attributen (value, aria-label, title, alt …) sind damit ein Fehler;
- Erreichbarkeit: Link aus Frage 1 auf „Was wir nicht wissen“, Eintrag in der Sitemap, kein
  Eintrag in Hauptnavigation oder Fusszeile irgendeiner Seite;
- Woerter: Verbotswoerter aus test_belege.py.
Jede Regel hat eine Gegenprobe (Klasse Rotprobe), die zeigt, dass sie anschlaegt.

Grenzen: Der Test liest das HTML, er stellt die Seite nicht dar. Was ein Stylesheet versteckt oder
per content ergaenzt, sieht er nicht, ebenso Text ausserhalb des Hauptteils (Kopf- und Fusszeile).
"""
import html
from html.parser import HTMLParser
import os
import pathlib
import re
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_belege import fehler_woerter  # noqa: E402

SITE = pathlib.Path(__file__).resolve().parent.parent
SEITE = SITE / "nachbesserungen.html"
FRAGEN = SITE / "was-wir-nicht-wissen.html"
LEITPLANKEN = pathlib.Path(os.environ.get("LEITPLANKEN", SITE.parent / "zfdw-ki-leitplanken"))
SKRIPT_PRAEFIX = "https://github.com/sitelookgmbh-arch/zfdw-ki-leitplanken/blob/"
PFAD = "/nachbesserungen"

ANZAHL = re.compile(r"<td[^>]*data-anzahl[^>]*>\s*(\d+) von (\d+)\s*</td>")
ANTEIL = re.compile(r"<td[^>]*data-anteil[^>]*>\s*(\d+),(\d) %\s*</td>")
SPANNE = re.compile(r"<span data-spanne>(\d+) bis (\d+) %</span>")
NENNER = re.compile(r"<span data-nenner>(\d+)</span>")
# Freigegebener Text, den der Leser nicht sieht, waere ein stiller Wegfall; Text in einem Attribut
# waere eine Ergaenzung am Vergleich vorbei. Erlaubt ist deshalb nur, was hier steht. Texttragende
# Attribute kommen im Hauptteil nicht vor; ein neues braucht Freigabe und einen Eintrag.
ELEMENTE = {"main", "section", "div", "h1", "h2", "p", "ul", "li", "strong", "em", "span", "code", "a",
            "table", "thead", "tbody", "tr", "th", "td"}
ATTRIBUTE = {"id", "class", "href", "scope", "data-kurz", "data-nenner", "data-spanne", "data-zaehlung",
             "data-anzahl", "data-anteil", "data-skript"}
VORFAHREN = {"html": {"lang"}, "body": set()}
OHNE_ENDE = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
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
COMMIT = "3619159313be79fcbc873fb01e4fb74f3128634d"
BESCHREIBUNG = re.compile(r'<meta (?:name="description"|property="og:description") content="([^"]*)"')
BLOCK = re.compile(r"</?(?:p|ul|ol|li|div|section|h\d|table|tr|td|th|br|blockquote|pre)\b[^>]*>")

# Freigegebener Wortlaut des ganzen Hauptteils, Block fuer Block, Zahlen eingeschlossen. Verglichen
# wird ohne Markup und mit einfachem Leerraum. Jede Aenderung am Text, auch eine Kuerzung oder
# Verneinung, braucht eine neue Freigabe und dann eine bewusste Anpassung hier. Eine Wortliste fuer
# verbotene Ankuendigungen gibt es nicht: Sie liess sich mit anderer Satzstellung umgehen.
FREIGABE = (
    "Wie oft bessern wir nach?",
    "Eine Zahl aus unserem eigenen Betrieb und warum sie nicht trägt.",
    "Kurz: Von 472 Änderungen in einem unserer Repos zählt unser Skript 17 bis 21 % als nachgebessert. Eine "
    "Gegenprobe von Hand hat gezeigt, dass das Skript die tatsächlichen Nachbesserungen nicht zuverlässig "
    "erfasst. Als Kennzahl und für Vergleiche taugt die Zahl deshalb nicht, und wir erheben sie nicht weiter.",
    "Was wir gezählt haben",
    "Grundlage ist ein internes Repo mit Betriebswerkzeugen, an dem KI-Agenten mitschreiben. Gezählt sind alle "
    "472 Änderungen, die vom 4. Juni bis 14. November 2026 übernommen wurden. Eine Änderung gilt als "
    "nachgebessert, wenn eine spätere Korrektur innerhalb von 30 Tagen mindestens eine ihrer Zeilen ändert oder "
    "löscht.",
    "Warum eine Spanne",
    "Das Ergebnis hängt daran, was als Korrektur zählt:",
    "Als Korrektur zählt",
    "Nachgebessert",
    "Anteil",
    "Der Titel weist sie als Korrektur aus",
    "81 von 472",
    "17,2 %",
    "Zusätzlich: Der Branch heißt fix/…",
    "100 von 472",
    "21,2 %",
    "In zwei Stichproben zu je zehn Änderungen haben wir die weitere Zählung von Hand geprüft, einmal mit 30 und "
    "einmal mit 90 Tagen Frist. Sie stimmte jeweils in neun Fällen. Die beiden anderen hatte sie wegen des "
    "Branch-Namens zu Unrecht mitgezählt. Geprüft hatten wir dabei nur Änderungen, die das Skript gezählt hatte, "
    "nicht die übrigen.",
    "Was die Zahl nicht sagt",
    "Sie zählt Nachbesserungen, keine Fehler. Geplante Folgearbeiten können enthalten sein. Korrekturen vor der "
    "Übernahme fehlen, ebenso solche, die nur Zeilen ergänzen.",
    "Sie beantwortet nicht, ob eine menschliche Freigabe Folgefehler senkt. Dafür bräuchte es eine "
    "Vergleichsgruppe.",
    "Sie gilt für ein Repo in einem Betrieb. Auf andere lässt sie sich nicht übertragen.",
    "Was die Gegenprobe ergab",
    "Bevor wir unsere Zahl mit anderen Repos vergleichen, haben wir die Regel festgelegt: Trifft das Skript in "
    "zehn gezählten oder in zehn nicht gezählten Änderungen weniger als achtmal das, was eine Prüfung von Hand "
    "ergibt, veröffentlichen wir keine Quote. Von Hand beurteilt haben zwei KI-Modelle unabhängig voneinander, "
    "bei Abweichungen hat ein Mensch entschieden. Das Ergebnis der Stichprobe sah erst danach jemand.",
    "In unserem Repo: Von zehn Änderungen, die das Skript nicht zählt, waren fünf in der Sache nachgebessert. Die"
    " Korrektur ergänzte nur Zeilen oder trug keinen Korrekturtitel. Unsere Zahl unterschätzt also eher.",
    "In einem öffentlichen Vergleichsrepo: Von zehn Änderungen, die das Skript zählt, hatten vier keinen Mangel, "
    "den die spätere Korrektur behob. Eine weitere ließ sich nicht beurteilen.",
    "Beide Repos verfehlen die Regel, und zwar in entgegengesetzter Richtung. Ein Vergleich der Quoten wäre also "
    "ein Vergleich verschiedener Dinge. Wir haben die Quoten der Vergleichsrepos deshalb nicht angesehen und "
    "messen nicht weiter.",
    "Was bleibt: Wie oft wir nachbessern, lässt sich mit Titeln und Zeilen nicht verlässlich zählen. Belastbar "
    "ist, einzelne Fälle von Hand zu untersuchen und festzuhalten, wo eine Kontrolle versagt hat. Das tun wir "
    "weiter.",
    "Nachmessen",
    "Das Repo ist nicht öffentlich, unser Ergebnis lässt sich also von außen nicht nachprüfen. Das Messskript ist"
    " öffentlich und läuft mit Git und GitHub auch auf anderen Repos. Stand der Messung ist der 14. Dezember "
    "2026.",
)
FREIGABE_LEAD = FREIGABE[1]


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


class Markup(HTMLParser):
    """Sammelt in funde, was im Hauptteil oder an seinen Vorfahren nicht freigegeben ist.

    HTMLParser liefert Element- und Attributnamen klein geschrieben, auch bei HIDDEN oder STYLE.
    """

    def __init__(self):
        super().__init__()
        self.offen, self.funde = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            for name, namen in self.offen:
                self.pruefen(name, namen, name in VORFAHREN, VORFAHREN.get(name, set()))
        if tag == "main" or any(name == "main" for name, _ in self.offen):
            self.pruefen(tag, [n for n, _ in attrs], tag in ELEMENTE, ATTRIBUTE)
            # Nur der Tabellenkopf ist fuer Vorleser da und auf dem Bildschirm unsichtbar.
            if tag != "thead" and "nur-vorlesen" in (dict(attrs).get("class") or "").split():
                self.funde.append(f"<{tag} class=nur-vorlesen>")
        if tag not in OHNE_ENDE:
            self.offen.append((tag, [n for n, _ in attrs]))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)  # "/" schliesst in HTML nichts: <div hidden/> bleibt offen

    def handle_endtag(self, tag):
        for n in range(len(self.offen) - 1, -1, -1):
            if self.offen[n][0] == tag:
                del self.offen[n:]
                return

    def pruefen(self, tag, namen, element_erlaubt, attribute):
        if not element_erlaubt:
            self.funde.append(f"<{tag}>")
        self.funde += [f"<{tag} {n}>" for n in namen if n not in attribute]


def fehler_markup(seite):
    parser = Markup()
    parser.feed(seite)
    parser.close()
    return [f"Nicht freigegebenes Markup am Hauptteil: {parser.funde}"] if parser.funde else []


def fehler_wortlaut(seite):
    main = hauptteil(seite)
    f = abweichung("Hauptteil", bloecke(main), FREIGABE) + fehler_markup(seite)
    beschreibungen = [html.unescape(b) for b in BESCHREIBUNG.findall(seite)]
    if len(beschreibungen) != 2:
        f.append(f"{len(beschreibungen)} Beschreibungen statt zwei")
    for b in beschreibungen:
        f += abweichung("Beschreibung", b, FREIGABE_LEAD)
    return f


def fehler_skript(seite, repo):
    links = SKRIPT.findall(seite)
    if len(links) != 1:
        return [f"{len(links)} Links auf das Messskript statt eines"]
    if not links[0].startswith(f"{SKRIPT_PRAEFIX}{COMMIT}/"):
        return [f"Link zeigt nicht auf den Mess-Commit: {links[0]}"]
    pfad = links[0][len(f"{SKRIPT_PRAEFIX}{COMMIT}/"):]
    if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{COMMIT}:{pfad}"], capture_output=True).returncode:
        return [f"{pfad} fehlt am Commit {COMMIT} in {repo}"]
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
    # Kommentare zuerst entfernen: Ein auskommentierter Satz ist auf der Seite nicht zu sehen.
    treffer = re.findall(r"<main\b.*?</main>", re.sub(r"<!--.*?-->", "", seite, flags=re.S), re.S)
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

    def test_wortlaut(self):
        self.assertEqual(fehler_wortlaut(self.seite), [])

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

    def rot(self, seite, erwartet="Hauptteil weicht vom freigegebenen Wortlaut ab"):
        fehler = fehler_wortlaut(seite)
        self.assertEqual(len(fehler), 1, fehler)
        self.assertIn(erwartet, fehler[0])
        print(f"  rot   {fehler[0][:150]}")

    def test_jeder_block_fehlt_oder_ist_ergaenzt(self):
        """Fuer jeden freigegebenen Block: Er fehlt, oder dahinter steht einer mehr."""
        for n, block in enumerate(FREIGABE):
            with self.subTest(block=block[:40]):
                self.assertEqual(len(abweichung("x", FREIGABE[:n] + FREIGABE[n + 1:], FREIGABE)), 1)
                self.assertEqual(len(abweichung("x", FREIGABE[:n + 1] + ("Neu.",) + FREIGABE[n + 1:], FREIGABE)), 1)

    def test_abschnitt_fehlt_oder_ist_leer(self):
        for muster, neu in ((r'<section id="gegenprobe">.*?</section>', ""),
                            (r"(<h2>" + GEGENPROBE + r"</h2>).*?</section>", r"\1</section>")):
            with self.subTest(neu=neu):
                seite, n = re.subn(muster, neu, self.seite, flags=re.S)
                self.assertEqual(n, 1)
                self.rot(seite)

    def test_satz_ergaenzt_geaendert_oder_weg(self):
        ende = "Das tun wir weiter."
        for alt, neu in (
                [(ende, satz) for satz in SAETZE_OHNE_FREIGABE]
                + [(ende, f"{ende} {satz}") for satz in SAETZE_OHNE_FREIGABE]
                + [(" " + ende, ""),
                   (ende + "</p>", ende + "</p>\n    <p>Neuer Absatz.</p>"),
                   ("</main>", "Loser Text.</main>"),
                   ("Auf andere lässt sie sich nicht übertragen.", "Auf andere lässt sie sich übertragen."),
                   (" Dafür bräuchte es eine Vergleichsgruppe.", ""),
                   ("Der Titel weist sie als Korrektur aus", "Der Titel nennt eine Korrektur"),
                   ("Das Repo ist nicht öffentlich,", "Das Repo ist öffentlich,"),
                   ("Als Korrektur zählt</th>", "Als Fehler zählt</th>"),
                   ("und wir erheben sie nicht weiter.", "und wir erheben sie bald neu."),
                   ("gezählt hatte, nicht die übrigen.", "gezählt hatte. Die übrigen folgen.")]):
            with self.subTest(neu=neu):
                self.rot(self.ersetzt(alt, neu))

    def test_zahl_geaendert(self):
        for alt, neu in (("17 bis 21 %", "18 bis 21 %"), ("alle <span data-nenner>472", "alle <span data-nenner>473"),
                         ("81 von 472", "82 von 472"), ("21,2 %", "21,3 %"), ("vom 4. Juni", "vom 5. Juni"),
                         ("innerhalb von 30 Tagen", "innerhalb von 60 Tagen"), ("jeweils in neun Fällen", "jeweils in zehn Fällen"),
                         ("waren fünf in der Sache", "waren neun in der Sache"),
                         ("hatten vier keinen Mangel", "hatten fünf keinen Mangel"), ("14. Dezember 2026", "15. Dezember 2026")):
            with self.subTest(neu=neu):
                self.rot(self.ersetzt(alt, neu))

    def test_unsichtbarer_text(self):
        satz = "<p>Das Ergebnis hängt daran, was als Korrektur zählt:</p>"
        self.rot(self.ersetzt(satz, f"<!-- {satz} -->"))
        for neu in (satz.replace("<p>", "<p hidden>"), satz.replace("<p>", '<p style="display:none">'),
                    satz.replace("<p>", '<p aria-hidden="true">'), satz.replace("<p>", '<p class="nur-vorlesen">'),
                    f"<template>{satz}</template>"):
            with self.subTest(neu=neu):
                self.rot(self.ersetzt(satz, neu), "Nicht freigegebenes Markup")
        self.assertEqual(fehler_wortlaut(self.ersetzt(satz, satz + "<!-- Notiz für uns -->")), [])

    def test_markup_am_hauptteil_und_an_vorfahren(self):
        main, body, h1 = '<main id="inhalt">', "<body>", "<h1>Wie oft"
        for alt, neu in ((main, '<main id="inhalt" HIDDEN>'), (main, '<main id="inhalt" STYLE="display:none">'),
                         (main, '<main id="inhalt" style="visibility:hidden">'), (main, '<main id="inhalt" Aria-Hidden="true">'),
                         (main, '<main id="inhalt" class="nur-vorlesen">'), (main, "<div hidden>" + main),
                         (main, "<div hidden/>" + main), (body, "<body hidden>"), (body, '<body style="display:none">'),
                         ('<html lang="de">', '<html lang="de" aria-hidden="true">'),
                         ("</main>", '<input value="Neuer Satz."></main>'), ("</main>", '<img alt="Neuer Satz." src="/x.png"></main>'),
                         (h1, '<h1 aria-label="Anderer Titel">Wie oft'), (h1, '<h1 title="Neuer Satz.">Wie oft'),
                         (h1, '<h1 placeholder="Neuer Satz.">Wie oft'), (h1, '<h1 content="Neuer Satz.">Wie oft')):
            with self.subTest(neu=neu):
                self.rot(self.ersetzt(alt, neu), "Nicht freigegebenes Markup")

    def test_beschreibung_geaendert(self):
        self.rot(self.ersetzt(f'name="description" content="{FREIGABE_LEAD}', 'name="description" content="Eine erste Zahl.'),
                 "Beschreibung weicht")

    def test_leerraum_und_markup_sind_frei(self):
        seite = self.ersetzt("Das tun wir weiter.", "Das  tun\n      <em>wir</em> weiter.")
        self.assertEqual(fehler_wortlaut(seite), [])

    def test_skript_fehlt_im_repo(self):
        with __import__("tempfile").TemporaryDirectory() as d:
            self.assertTrue(fehler_skript(self.seite, pathlib.Path(d)))

    def test_skript_auf_anderem_stand(self):
        for ziel in ("main", COMMIT[:-1] + "0"):
            with self.subTest(ziel=ziel):
                fehler = fehler_skript(self.ersetzt(f"/blob/{COMMIT}/", f"/blob/{ziel}/"), SITE)
                self.assertEqual(len(fehler), 1, fehler)
                self.assertIn("nicht auf den Mess-Commit", fehler[0])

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
