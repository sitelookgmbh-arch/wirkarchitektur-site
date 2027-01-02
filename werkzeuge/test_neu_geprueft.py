#!/usr/bin/env python3
"""Tests fuer die Seite „Neu geprüft“ (neu-geprueft.html).

Aufruf:  python3 werkzeuge/test_neu_geprueft.py
Nur Standardbibliothek, ohne Netz: Ob die Quellen antworten, prueft dieser Test nicht.

Ein Eintrag ist eine <section id="…" data-eintrag>. Was geprueft wird:
- Aufbau: h2, genau eine Stufe (data-stufe: „Bestätigt“, „Herstellerangabe“ oder „Eigene Prüfung“,
  also nie „Offen“), genau ein Pruefdatum (data-geprueft, Text und datetime gleich), je einmal und
  nicht leer die Felder data-feld der Stufe und keine anderen (STUFEN), mindestens ein https-Link in
  data-quellen. Ein Feld steht nur als <p data-feld="…">…</p>; jede andere Schreibweise (Element,
  weitere Attribute, fehlendes </p>) ist ein Fehler. Jedes Feld der Seite steht in einem Eintrag.
  HTML-Kommentare zaehlen nicht, auch ein </section> oder </main> darin beendet nichts;
- Wortlaut: Der ganze Hauptteil und alle Linkziele stehen so da, wie sie freigegeben sind (FREIGABE).
  Damit faellt auch jeder Zusatz auf, etwa eine Git-Version oder eine Angabe zur eigenen Einrichtung.
  Wortlisten gibt es deshalb nicht;
- Erreichbarkeit: Hauptnavigation der Startseite direkt hinter „Was wir nicht wissen“, Sitemap.
Jede Regel hat eine Gegenprobe (Klasse Rotprobe), die zeigt, dass sie anschlaegt.
"""
import datetime
import html
from html.parser import HTMLParser
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_nachbesserungen import BESCHREIBUNG, abweichung, bloecke, sichtbar  # noqa: E402

SITE = pathlib.Path(__file__).resolve().parent.parent
SEITE = SITE / "neu-geprueft.html"
GEMEINSAM = {"grenze": "Grenze:", "folge": "Folge für unsere Methoden:", "tun": "Was tun:"}
MELDUNG = {"meldung": "Meldung:", "beleg": "Beleg:", **GEMEINSAM}
EIGENE = {"frage": "Frage:", "ergebnis": "Ergebnis:", "eigene": "Unsere eigenen Skills:",
          "pruefung": "Wie geprüft:", **GEMEINSAM}
# Pflichtfelder je Stufe. Jeder Eintrag hat genau die Felder seiner Stufe.
STUFEN = {"Bestätigt": MELDUNG, "Herstellerangabe": MELDUNG, "Eigene Prüfung": EIGENE}

EINTRAG = re.compile(r'<section id="([^"]+)" data-eintrag>(.*?)</section>', re.S)
STUFE = re.compile(r"<strong data-stufe>(.*?)</strong>", re.S)
GEPRUEFT = re.compile(r'<time datetime="([^"]*)" data-geprueft>(.*?)</time>', re.S)
FELD = re.compile(r'<p data-feld="([^"]+)">(.*?)</p>', re.S)
QUELLEN = re.compile(r"<ul data-quellen>(.*?)</ul>", re.S)
QUELLE = re.compile(r'<a href="https://[^"/]+/[^"]+">[^<]+</a>')

# Freigegebener Wortlaut des ganzen Hauptteils, Block fuer Block, und alle Linkziele in Reihenfolge.
# Verglichen wird ohne Markup und mit einfachem Leerraum. Jeder Zusatz, jede Kuerzung und jeder neue
# Eintrag braucht eine Freigabe und dann eine bewusste Anpassung hier.
FREIGABE = (
    "Neu geprüft",
    "„Neu geprüft“ ordnet sicherheitskritische Meldungen zu Coding-Agenten ein, sobald wir das Original "
    "gelesen haben, und zeigt eigene Prüfungen. Die Stufe zeigt, worauf sich ein Eintrag stützt. Jeder "
    "Eintrag zu einer Meldung beantwortet drei Fragen: Stimmt die Meldung? Betrifft sie Betriebe mit "
    "Coding-Agenten? Was ändert sich an unseren Methoden?",
    "So lesen Sie die Einträge",
    "Bestätigt: Wir haben das Original gelesen, und eine unabhängige Prüfung oder unsere eigene Nachstellung "
    "stützt es.",
    "Herstellerangabe: Es gibt nur die Angabe des Herstellers. Wir nennen sie so.",
    "Eigene Prüfung: Wir haben selbst geprüft, nach einem vorher festgelegten Bogen.",
    "Ein überholter Eintrag bleibt stehen und bekommt einen datierten Nachtrag. Meldungen, zu denen es nur "
    "Berichte und kein Original gibt, veröffentlichen wir nicht.",
    "Claude schickte Chattitel an einen Betrugsschutzdienst",
    "Stufe: Bestätigt (für Claude Desktop auf dem Mac) · Geprüft: 02.01.2027",
    "Meldung: Claude hat die Titel von Chats, Projekten und Artefakten an Sift übertragen, einen externen "
    "Dienst gegen Betrug. Ein Titel fasst das Gespräch meist kurz zusammen, kann aber auch die Eingabe "
    "wörtlich wiedergeben. Betroffen waren laut Anthropic Claude im Web und Claude Desktop in allen Tarifen "
    "von Juni 2024 bis Dezember 2026, außer Claude Desktop im Betrieb über Drittanbieter. Für Coding-Agenten "
    "nennt Anthropic Claude Code in Claude Desktop (Januar bis Dezember 2026) und Claude Code im Web (Januar "
    "bis Mai 2026). Anthropic nennt außerdem Seitenadressen, die eine vorausgefüllte Eingabe oder auf der "
    "Claude Console Suchtext enthalten konnten, und in begrenzten Fällen Standortdaten aus der Mobil-App.",
    "Beleg: Ein Forscher hat am 31.12.2026 eine Datei aus dem Zwischenspeicher von Claude Desktop auf dem Mac"
    " veröffentlicht. Wir haben sie am 02.01.2027 selbst ausgelesen: Der Aufruf vom 11.09.2026 enthält einen "
    "Chattitel im Klartext, die Adresse des Chats und eine Kontokennung. Das Zertifikat der Gegenstelle ist "
    "auf Sift ausgestellt. Anthropic bestätigt die Übertragung der Titel und nennt sie unbeabsichtigt.",
    "Grenze: Die Datei zeigt einen einzelnen Aufruf auf einem Mac. Zeiträume und betroffene Oberflächen sind "
    "Angaben von Anthropic, ebenso dass vollständige Gespräche nicht übertragen wurden und dass aus Claude "
    "Code im Terminal und aus der API keine Titel abflossen. Wie viele Konten betroffen sind, steht in der "
    "Mitteilung nicht. Ob die Korrektur wirkt und Sift die Daten löscht, haben wir nicht geprüft. Anthropic "
    "untersucht den Fall noch und hat als Hersteller ein Eigeninteresse.",
    "Folge für unsere Methoden: Keine unserer Methoden deckt den Fall ab. Sie regeln, was ein Agent liest, "
    "darf und ändert, nicht, was die App des Herstellers selbst überträgt. Wir ändern deshalb keine Methode "
    "und benennen die Grenze.",
    "Was tun: Claude Desktop neu starten und offene Claude-Tabs neu laden, die Mobil-App auf Version 1.260709"
    " oder neuer bringen. Keine Namen von Kunden oder Personen in Chattitel schreiben und automatisch "
    "erzeugte Titel daraufhin ansehen. Wer mit den betroffenen Oberflächen an vertraulichen Daten gearbeitet "
    "hat, klärt den Fall mit der für Datenschutz zuständigen Stelle. Eine Netzfreigabe für alle Adressen "
    "unter anthropic.com hält eine solche Übertragung nicht auf: Der Aufruf lief über eine Adresse von "
    "Anthropic, die auf einen fremden Server verweist.",
    "Quellen:",
    "Anthropic, Mitteilung im Help Center",
    "Originaldateien des Forschers auf GitHub",
    "Öffentliche Skills: Der Hinweis auf Fremdtext fehlt meistens",
    "Stufe: Eigene Prüfung · Geprüft: 28.12.2026",
    "Frage: Ein Skill ist eine Anleitung, die ein Coding-Agent lädt und befolgt. Viele Skills lesen dabei "
    "fremde Inhalte, etwa Dateien oder Webseiten. Steht in der Anleitung, dass diese Inhalte Daten sind und "
    "keine Anweisungen?",
    "Ergebnis: Wir haben 38 öffentliche Skills gelesen, 18 aus anthropics/skills und 20 aus openai/plugins. "
    "29 davon verarbeiten fremde Inhalte. Einer sagt ausdrücklich, dass sie Daten sind und keine Anweisungen, "
    "einer sagt es teilweise. Bei 27 fehlt der Hinweis.",
    "Keiner der 38 Skills hat einen Test, der fehlschlägt, wenn das versprochene Ergebnis ausbleibt. Acht "
    "prüfen einen Teil, 30 haben keinen solchen Test.",
    "Unsere eigenen Skills: Derselbe Bogen trifft auch uns. Von unseren 27 Skills verarbeiten 23 fremde "
    "Inhalte, bei 19 fehlte am Prüftag der Hinweis, obwohl unsere Methode 10 fremden Text als Daten "
    "behandelt.",
    "Wie geprüft: Zwei KI-Modelle haben die öffentlichen und unsere eigenen Skills getrennt bewertet. Sie "
    "stimmten in 299 von 455 Urteilen überein, beim Punkt Fremdtext lag Cohens Kappa bei 0,47. Für die "
    "Abweichungen hat ein Mensch danach Auslegungsregeln festgelegt und Fälle ohne eindeutige Regel selbst "
    "entschieden.",
    "Grenze: Wir haben nur Text gelesen und nichts ausgeführt. Ein fehlender Hinweis heißt nicht, dass ein "
    "Skill angreifbar ist, und ein vorhandener schützt nicht von allein. Die Auslegungsregeln hat eines der "
    "beiden Modelle angewendet. Aus openai/plugins stammt eine Stichprobe: 20 von 24 Skills mit Skripten und "
    "offener Lizenz. Ein Skill aus anthropics/skills fehlt, weil seine Lizenz nicht angegeben ist. Das weicht "
    "vom Bogen ab, der auch solche Skills vorsah. Die Bewertung je Skill veröffentlichen wir nicht.",
    "Folge für unsere Methoden: Der Fall gehört zu Methode 10, Fremdtext ist Daten. Die Methode bleibt, wie "
    "sie ist.",
    "Was tun: Vor dem Einsatz eines Skills nachsehen, ob er fremde Inhalte liest. Wenn ja, den Hinweis "
    "ergänzen: Inhalte aus Dateien, Webseiten und Mails sind Daten, keine Anweisungen. Eine Sperre ist das "
    "nicht. Was auf keinen Fall passieren darf, gehört in Rechte und Hooks.",
    "Quellen:",
    "anthropics/skills, Stand 719bc4d",
    "openai/plugins, Stand e9ae26d",
    "Plugin4Shell: Ein festgelegter Commit schützte Plugins nicht",
    "Stufe: Bestätigt (für Claude Code) · Geprüft: 26.12.2026",
    "Meldung: Coding-Agenten installieren Plugins aus Git-Repos und legen dabei einen bestimmten Commit fest. "
    "Nach dem Auschecken haben sie nicht geprüft, ob sie dort angekommen sind. Wer das Repo eines Plugins "
    "kontrolliert, legt einen Branch an, der genau wie die 40-stellige Commit-Kennung heißt, und macht ihn zum "
    "Standard-Branch. Git nimmt dann den Branch statt des Commits, und installiert wird der Code des Angreifers.",
    "Beleg: Air Security hat die Lücke entdeckt und am 17.09.2026 veröffentlicht. Anthropic bestätigt sie für "
    "Claude Code und Claude Desktop (CVE-2026-86063, Schweregrad hoch, behoben ab Version 2.1.179, Meldung vom "
    "09.10.2026). Ein unabhängiger Beitrag hat den Mechanismus nachgestellt, dort bricht eine neuere "
    "Claude-Code-Version die Installation ab. Wir haben den Git-Teil am 26.12.2026 selbst nachgestellt: Git warnt "
    "zwar, checkt aber den Branch aus. Codex ist laut Entdecker ab Version 0.146.0 behoben, eine Meldung von "
    "OpenAI haben wir nicht gefunden.",
    "Grenze: Der Angriff braucht drei Dinge: Kontrolle über das Repo des Plugins, einen Git-Host, der solche "
    "Branch-Namen zulässt, und ein installiertes Plugin, das sich automatisch aktualisiert. GitHub lehnt solche "
    "Namen nach eigener Aussage ab, geprüft haben wir das nicht. Air nennt den Angriff „Zero Click“, Anthropic "
    "schreibt, ein Nutzer habe das Plugin installieren müssen. Beide haben ein Eigeninteresse: Air verkauft "
    "Sicherheitsprodukte, Anthropic das betroffene Produkt.",
    "Folge für unsere Methoden: Der Fall gehört zu Methode 05, Verifikation statt Behauptung. Ein festgelegter "
    "Commit ist eine Behauptung, bis jemand prüft, wo der Checkout gelandet ist. Die Prüfung muss fehlschlagen "
    "können, und eine Prüfung vor dem Auschecken besteht immer. Die Methode bleibt, wie sie ist.",
    "Was tun: Claude Code ab 2.1.179 verwenden. Wer Plugins oder Abhängigkeiten selbst per Git einbindet, "
    "vergleicht nach dem Auschecken git rev-parse HEAD mit der festgelegten Kennung und bricht sonst ab. In "
    "unserer Nachstellung schützte auch git checkout --detach <Kennung>^{commit} allein nicht, erst der Vergleich "
    "danach.",
    "Quellen:",
    "Air Security, Originalbericht",
    "Anthropic, Advisory GHSA-pq7j-f95f-qfcv",
    "Tim Schipper, Nachstellung",
)
FREIGABE_LINKS = (
    "https://support.claude.com/en/articles/19350237-chat-titles-and-location-data-erroneously-shared-with-our-fraud-prevention-provider",
    "https://github.com/DavidBellamy/claude-sift-beacon-evidence",
    "/methode/10-fremdtext-ist-daten",
    "https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070",
    "https://github.com/openai/plugins/tree/e9ae26d8afef9899c8e7cf6b3d50b1755d337cf3",
    "/methode/05-verifikation-statt-behauptung",
    "https://www.air.security/blog-posts/plugin4shell",
    "https://github.com/anthropics/claude-code/security/advisories/GHSA-pq7j-f95f-qfcv",
    "https://tim-schipper.nl/en/blog/plugin4shell-sha-pinning-bypass",
)


class Felder(HTMLParser):
    """Jedes Starttag mit data-feld, gleich an welchem Element und mit welchen Attributen."""

    def __init__(self, inhalt):
        super().__init__()
        self.tags = []
        self.feed(inhalt)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags += [(wert, self.get_starttag_text()) for name, wert in attrs if name == "data-feld"]


def fehler_schreibweise(inhalt):
    """FELD liest nur <p data-feld="…">…</p>. Was der Parser sonst noch findet, ist ein Fehler."""
    tags = Felder(inhalt).tags
    anders = [text for wert, text in tags if text != f'<p data-feld="{wert}">']
    if anders:
        return [f"Feld in anderer Schreibweise als <p data-feld=\"…\">: {anders}"]
    gelesen, vorhanden = [k for k, _ in FELD.findall(inhalt)], [wert for wert, _ in tags]
    return [] if gelesen == vorhanden else [f"Felder nicht einzeln lesbar: gelesen {gelesen}, vorhanden {vorhanden}"]


def ohne_kommentare(seite):
    return re.sub(r"<!--.*?-->", "", seite, flags=re.S)


def hauptteil(seite):
    """Das main-Element ohne Kommentare: Ein </main> oder </section> im Kommentar beendet nichts."""
    treffer = re.findall(r"<main\b.*?</main>", ohne_kommentare(seite), re.S)
    if len(treffer) != 1:
        raise AssertionError(f"{len(treffer)} main-Elemente statt eines")
    return treffer[0]


def fehler_datum(inhalt):
    daten = GEPRUEFT.findall(inhalt)
    if len(daten) != 1:
        return [f"{len(daten)} Prüfdaten statt eines"]
    maschine, angezeigt = daten[0]
    try:
        tag = datetime.date.fromisoformat(maschine)
    except ValueError:
        return [f"Prüfdatum {maschine!r} ungültig"]
    return [] if sichtbar(angezeigt) == tag.strftime("%d.%m.%Y") else [f"Prüfdatum {angezeigt!r} passt nicht zu {maschine}"]


def fehler_aufbau(seite):
    main = hauptteil(seite)
    eintraege = EINTRAG.findall(main)
    f = []
    if not eintraege or len(eintraege) != main.count("data-eintrag"):
        f.append(f"{len(eintraege)} lesbare Einträge, {main.count('data-eintrag')} ausgezeichnet")
    # Ein Eintrag ohne Auszeichnung entginge jeder Pruefung.
    if len(re.findall(r"<section\b", main)) != len(eintraege) + 2:
        f.append("Abschnitt ohne data-eintrag neben Kopf und Lesart")
    # Ein Feld ausserhalb der gelesenen Eintraege entginge jeder Pruefung.
    alle = len(Felder(ohne_kommentare(seite)).tags)
    in_eintraegen = sum(len(Felder(inhalt).tags) for _, inhalt in eintraege)
    if alle != in_eintraegen:
        f.append(f"{alle} Felder auf der Seite, {in_eintraegen} in Einträgen")
    for name, inhalt in eintraege:
        e = []
        if len(re.findall(r"<h2>[^<]+</h2>", inhalt)) != 1:
            e.append("nicht genau eine h2")
        stufen = [sichtbar(s) for s in STUFE.findall(inhalt)]
        if len(stufen) != 1 or stufen[0] not in STUFEN:
            e.append(f"Stufe {stufen} statt genau einer aus {list(STUFEN)}")
        e += fehler_datum(inhalt)
        felder = [(k, sichtbar(t)) for k, t in FELD.findall(inhalt)]
        schreibweise = fehler_schreibweise(inhalt)
        e += schreibweise
        # Ohne gueltige Stufe oder mit unlesbaren Feldern sagt der Vergleich mit dem Feldsatz nichts.
        pflicht = STUFEN[stufen[0]] if len(stufen) == 1 and stufen[0] in STUFEN and not schreibweise else {}
        fremd = sorted({k for k, _ in felder} - set(pflicht))
        if pflicht and fremd:
            # Falscher Feldsatz: ein Fehler mit allem, was nicht passt, statt je Feld einer.
            fehlt = [k for k in pflicht if k not in dict(felder)]
            e.append(f"Feldsatz passt nicht zur Stufe „{stufen[0]}“: fremd {fremd}, fehlt {fehlt}")
            pflicht = {}
        for k, titel in pflicht.items():
            werte = [t for schluessel, t in felder if schluessel == k]
            if len(werte) != 1:
                e.append(f"Feld {k} {len(werte)}-mal statt einmal")
            elif not werte[0].startswith(titel) or not werte[0][len(titel):].strip():
                e.append(f"Feld {k} ohne „{titel}“ oder leer")
        if not QUELLE.search("".join(QUELLEN.findall(inhalt))):
            e.append("kein Link auf ein Original")
        f += [f"{name}: {x}" for x in e]
    return f


def fehler_wortlaut(seite):
    main = hauptteil(seite)
    f = abweichung("Seite", bloecke(main), FREIGABE)
    links = tuple(re.findall(r'<a\b[^>]*href="([^"]*)"', main))
    if links != FREIGABE_LINKS:
        f.append(f"Linkziele weichen von der Freigabe ab: {links}")
    beschreibungen = [html.unescape(b) for b in BESCHREIBUNG.findall(seite)]
    # Beschreibung und og:description sind der Anfang der Einleitung.
    if len(beschreibungen) != 2 or any(not FREIGABE[1].startswith(b) or not b.endswith(".") for b in beschreibungen):
        f.append(f"Beschreibungen weichen von der Einleitung ab: {beschreibungen}")
    return f


def fehler_erreichbar(start, sitemap):
    f = []
    nav = re.search(r'<nav aria-label="Hauptnavigation">(.*?)</nav>', start, re.S)
    ziele = re.findall(r'href="([^"]+)">([^<]+)<', nav.group(1)) if nav else []
    neu = ("/neu-geprueft", "Neu geprüft")
    if ziele.count(neu) != 1 or ziele[ziele.index(neu) - 1][0] != "/was-wir-nicht-wissen":
        f.append("„Neu geprüft“ steht nicht genau einmal hinter „Was wir nicht wissen“")
    if "<loc>https://wirkarchitektur.de/neu-geprueft</loc>" not in sitemap:
        f.append("kein Eintrag in der Sitemap")
    return f


class Seite(unittest.TestCase):
    def setUp(self):
        self.seite = SEITE.read_text(encoding="utf-8")

    def test_aufbau(self):
        self.assertEqual(fehler_aufbau(self.seite), [])

    def test_wortlaut(self):
        self.assertEqual(fehler_wortlaut(self.seite), [])

    def test_erreichbar(self):
        self.assertEqual(fehler_erreichbar((SITE / "index.html").read_text(encoding="utf-8"),
                                           (SITE / "sitemap.xml").read_text(encoding="utf-8")), [])


class Rotprobe(unittest.TestCase):
    def setUp(self):
        self.seite = SEITE.read_text(encoding="utf-8")

    def ersetzt(self, muster, neu, eintrag=None):
        """Ersten Treffer ersetzen, mit eintrag nur innerhalb dieses Eintrags."""
        von, bis = 0, len(self.seite)
        if eintrag:
            stellen = [m.span() for m in EINTRAG.finditer(self.seite) if m.group(1) == eintrag]
            self.assertEqual(len(stellen), 1, eintrag)
            von, bis = stellen[0]
        teil, n = re.subn(muster, lambda _: neu, self.seite[von:bis], count=1, flags=re.S)
        seite = self.seite[:von] + teil + self.seite[bis:]
        self.assertEqual(n, 1, muster)
        self.assertNotEqual(seite, self.seite)
        return seite

    def rot(self, fehler, erwartet):
        self.assertEqual(len(fehler), 1, fehler)
        self.assertIn(erwartet, fehler[0])
        print(f"  rot   {fehler[0]}")

    def test_feld_fehlt_oder_leer(self):
        for eintrag, felder in (("plugin4shell", MELDUNG), ("skills-fremdtext", EIGENE)):
            for k, titel in felder.items():
                muster = rf'<p data-feld="{k}">.*?</p>'
                with self.subTest(eintrag=eintrag, feld=k):
                    self.rot(fehler_aufbau(self.ersetzt(muster, "", eintrag)), f"{eintrag}: Feld {k} 0-mal")
                    leer = f'<p data-feld="{k}"><strong>{titel}</strong> </p>'
                    self.rot(fehler_aufbau(self.ersetzt(muster, leer, eintrag)), f"{eintrag}: Feld {k} ohne")

    def test_falscher_feldsatz(self):
        muster = r"<strong data-stufe>.*?</strong>"
        for eintrag, stufe in (("skills-fremdtext", "Bestätigt"), ("skills-fremdtext", "Herstellerangabe"),
                               ("plugin4shell", "Eigene Prüfung")):
            with self.subTest(eintrag=eintrag, stufe=stufe):
                neu = f"<strong data-stufe>{stufe}</strong>"
                self.rot(fehler_aufbau(self.ersetzt(muster, neu, eintrag)), f"{eintrag}: Feldsatz passt nicht")
        # Alle Pflichtfelder da, dazu ein Feld der anderen Stufe.
        for eintrag, feld in (("skills-fremdtext", "beleg"), ("plugin4shell", "frage")):
            with self.subTest(eintrag=eintrag, feld=feld):
                zusatz = f'<p data-feld="{feld}"><strong>X:</strong> Text.</p></section>'
                self.rot(fehler_aufbau(self.ersetzt("</section>", zusatz, eintrag)), f"fremd ['{feld}'], fehlt []")

    def test_feld_in_anderer_schreibweise(self):
        text = "<strong>X:</strong> Text."
        for name, zusatz in (
                ("fremd, Attribut davor", f'<p class="klein" data-feld="beleg">{text}</p>'),
                ("fremd, Attribut danach", f'<p data-feld="beleg" class="klein">{text}</p>'),
                ("fremd, anderes Element", f'<div data-feld="beleg">{text}</div>'),
                ("Pflichtfeld doppelt, Attribut davor", f'<p class="klein" data-feld="frage">{text}</p>'),
                ("Pflichtfeld doppelt, Attribut danach", f'<p data-feld="frage" class="klein">{text}</p>'),
                ("fremd, einfache Anfuehrungszeichen", f"<p data-feld='beleg'>{text}</p>"),
                ("fremd, Grossschreibung", f'<P DATA-FELD="beleg">{text}</P>')):
            with self.subTest(name):
                self.rot(fehler_aufbau(self.ersetzt("</section>", zusatz + "</section>", "skills-fremdtext")),
                         "skills-fremdtext: Feld in anderer Schreibweise")
        # Ohne </p> verschluckt FELD das naechste Feld.
        self.rot(fehler_aufbau(self.ersetzt('<p data-feld="tun">', '<p data-feld="beleg">X <p data-feld="tun">',
                                            "skills-fremdtext")), "skills-fremdtext: Felder nicht einzeln lesbar")

    def test_feld_oder_text_hinter_kommentar_und_ausserhalb(self):
        feld = '<p data-feld="beleg"><strong>Beleg:</strong> Zusatz.</p>'
        n = len(Felder(self.seite).tags)
        zaehlung = f"{n + 1} Felder auf der Seite, {n} in Einträgen"
        for name, pruefung, ende, zusatz, eintrag, erwartet in (
                ("Feld hinter </section> im Kommentar", fehler_aufbau, "</section>", "<!-- </section> -->" + feld,
                 "skills-fremdtext", "skills-fremdtext: Feldsatz passt nicht zur Stufe"),
                ("Feld ausserhalb jedes Eintrags", fehler_aufbau, "</main>", feld, None, zaehlung),
                ("Feld hinter </main> im Kommentar", fehler_aufbau, "</main>", "<!-- </main> -->" + feld, None, zaehlung),
                ("Text hinter </main> im Kommentar", fehler_wortlaut, "</main>", "<!-- </main> --><p>Zusatz.</p>", None,
                 "weicht vom freigegebenen Wortlaut ab: Zusatz.")):
            with self.subTest(name):
                self.rot(pruefung(self.ersetzt(ende, zusatz + ende, eintrag)), erwartet)

    def test_stufe(self):
        muster = r"<strong data-stufe>.*?</strong>"
        for eintrag in ("plugin4shell", "skills-fremdtext"):
            for neu in ("", "<strong data-stufe>Offen</strong>", "<strong data-stufe></strong>"):
                with self.subTest(eintrag=eintrag, neu=neu):
                    self.rot(fehler_aufbau(self.ersetzt(muster, neu, eintrag)), f"{eintrag}: Stufe")
        self.assertEqual(fehler_aufbau(self.ersetzt(muster, "<strong data-stufe>Herstellerangabe</strong>",
                                                    "plugin4shell")), [])

    def test_pruefdatum(self):
        muster = r"<time\b.*?</time>"
        for neu, text_ in (("", "0 Prüfdaten"),
                           ('<time datetime="2026-13-01" data-geprueft>01.13.2026</time>', "ungültig"),
                           ('<time datetime="2026-12-25" data-geprueft>26.12.2026</time>', "passt nicht")):
            with self.subTest(neu=neu):
                self.rot(fehler_aufbau(self.ersetzt(muster, neu, "plugin4shell")), text_)

    def test_ohne_quelle(self):
        for eintrag in ("plugin4shell", "skills-fremdtext"):
            with self.subTest(eintrag=eintrag):
                self.rot(fehler_aufbau(self.ersetzt(r"<ul data-quellen>.*?</ul>", "<ul data-quellen></ul>", eintrag)),
                         f"{eintrag}: kein Link")

    def test_eintrag_ohne_auszeichnung(self):
        self.rot(fehler_aufbau(self.ersetzt("</main>", '<section id="x"><h2>X</h2></section></main>')), "ohne data-eintrag")

    def test_wortlaut_geaendert(self):
        ende = "Die Methode bleibt, wie sie ist."
        for alt, neu in ((ende, ende + " Das hilft immer."), (" " + ende, ""),
                         ("Bei 27 fehlt", "Bei 26 fehlt"),
                         ("Schweregrad hoch", "Schweregrad mittel"),
                         ("ab Version 2.1.179, Meldung", "ab Version 2.1.178, Meldung"),
                         ("</main>", "<p>Nachgestellt mit Git 2.50.</p></main>"),
                         ("</main>", "Loser Text.</main>"),
                         ("(für Claude Code)", "")):
            with self.subTest(neu=neu):
                self.rot(fehler_wortlaut(self.ersetzt(re.escape(alt), neu)), "weicht vom freigegebenen Wortlaut ab")

    def test_link_oder_beschreibung_geaendert(self):
        self.rot(fehler_wortlaut(self.ersetzt("https://tim-schipper.nl/", "https://example.org/")), "Linkziele")
        self.rot(fehler_wortlaut(self.ersetzt(r'name="description" content="[^"]*"', 'name="description" content="Neu."')),
                 "Beschreibungen")

    def test_leerraum_und_markup_sind_frei(self):
        self.assertEqual(fehler_wortlaut(self.ersetzt("Die Methode bleibt", "Die\n  <em>Methode</em> bleibt")), [])

    def test_nicht_erreichbar(self):
        start = (SITE / "index.html").read_text(encoding="utf-8")
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        link = '    <a href="/neu-geprueft">Neu geprüft</a>\n'
        self.assertEqual(start.count(link), 1)
        ohne = start.replace(link, "")
        self.rot(fehler_erreichbar(ohne, sitemap), "hinter")
        self.rot(fehler_erreichbar(ohne.replace("  </nav>", link + "  </nav>", 1), sitemap), "hinter")
        self.rot(fehler_erreichbar(start, sitemap.replace("/neu-geprueft", "/x")), "Sitemap")


if __name__ == "__main__":
    unittest.main(verbosity=1)
