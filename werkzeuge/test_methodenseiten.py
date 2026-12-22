#!/usr/bin/env python3
"""Tests fuer methodenseiten.py: Pruefliste (mehrzeilige Punkte, Form der Ueberschrift).

Aufruf:  python3 werkzeuge/test_methodenseiten.py
Nur Standardbibliothek, synthetische Methode, kein Checkout von zfdw-ki-leitplanken noetig.
"""
import html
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
        woerter = "null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn".split()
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
        kurz, lang = "01 — Kurz", "07 — Verortung: welche von Formen, in der eine Vorgabe lebt"
        self.assertEqual(methodenseiten.seitentitel(kurz), kurz + " — Wirkarchitektur")
        self.assertEqual(methodenseiten.seitentitel(lang), lang)  # 60 Zeichen: bleibt ganz
        self.assertLessEqual(len(methodenseiten.seitentitel("x" * 42)), 60)
        # zu lang auch ohne Zusatz: Untertitel nach dem Doppelpunkt entfaellt, der Name bleibt
        zulang = "13 — Agentengedächtnis: Einträge sind Behauptungen mit Verfallsdatum"
        self.assertEqual(methodenseiten.seitentitel(zulang), "13 — Agentengedächtnis — Wirkarchitektur")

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


# ISO/IEC 42001 (U6). Unabhaengige zweite Liste der 38 Nummern aus Martins Arbeitsblatt (Stand
# 14.12.2026); die Generatortabelle muss genau diese Nummern tragen.
ISO_NUMMERN = frozenset("""
A.2.2 A.2.3 A.2.4 A.3.2 A.3.3 A.4.2 A.4.3 A.4.4 A.4.5 A.4.6 A.5.2 A.5.3 A.5.4 A.5.5
A.6.1.2 A.6.1.3 A.6.2.2 A.6.2.3 A.6.2.4 A.6.2.5 A.6.2.6 A.6.2.7 A.6.2.8 A.7.2 A.7.3 A.7.4
A.7.5 A.7.6 A.8.2 A.8.3 A.8.4 A.8.5 A.9.2 A.9.3 A.9.4 A.10.2 A.10.3 A.10.4""".split())
ISO_ZAEHLUNG = {"ja": 20, "teilweise": 17, "grenze": 1}
ISO_LEITSATZ = ("Wirkarchitektur zeigt mit Fundstellen, welche Controls aus Anhang A sie für "
                "Coding-Agenten operativ unterstützt, und benennt ebenso klar, was bei der "
                "Organisation bleibt.")
# Sprachregel (Strategiefeld): nie als Aussage ueber den Normbezug.
ISO_VERBOTEN = re.compile(r"erfüllt|konform|zertifiziert|exakt", re.IGNORECASE)
SITE = pathlib.Path(__file__).resolve().parent.parent


def iso_zeilen(text):
    """Bezugsblock je Seite: details (mit Zuordnung) oder einfache Zeile (ohne)."""
    return re.findall(r'<details class="klein">\s*<summary>Bezug zu ISO/IEC 42001: .*?</details>'
                      r'|<p class="klein">Bezug zu ISO/IEC 42001: .*?</p>', text, re.S)


def iso_summary(block):
    treffer = re.search(r"<summary>Bezug zu ISO/IEC 42001: (.*?)</summary>", block)
    return treffer.group(1) if treffer else ""


def iso_eintraege(block):
    """Listeneintraege (Control, teilweise, Kurzfassung als HTML-Text) im aufgeklappten Teil."""
    return re.findall(r"<li>(A\.\d+(?:\.\d+)+)( \(teilweise\))?: (.*?)</li>", block)


def startseiten_absatz():
    text = (SITE / "index.html").read_text(encoding="utf-8")
    treffer = re.findall(r'<p id="iso-42001">(.*?)</p>', text, re.S)
    return treffer


class Iso42001(unittest.TestCase):
    def seiten(self):
        seiten = sorted((SITE / "methode").glob("[0-9][0-9]-*.html"))
        self.assertEqual(len(seiten), 13)
        return seiten

    def test_tabelle_traegt_genau_die_38_nummern_und_die_zaehlung(self):
        self.assertEqual(set(methodenseiten.ISO42001), ISO_NUMMERN)
        zaehlung = {}
        for bezug, _, _ in methodenseiten.ISO42001.values():
            zaehlung[bezug] = zaehlung.get(bezug, 0) + 1
        self.assertEqual(zaehlung, ISO_ZAEHLUNG)

    def test_jede_methodenseite_genau_eine_bezugszeile(self):
        for seite in self.seiten():
            with self.subTest(seite=seite.name):
                self.assertEqual(len(iso_zeilen(seite.read_text(encoding="utf-8"))), 1)
        self.assertEqual(iso_zeilen((SITE / "methode" / "index.html").read_text(encoding="utf-8")), [])

    def test_nummern_gueltig_und_nur_mit_fundstelle_in_dieser_methode(self):
        gesehen = set()
        for seite in self.seiten():
            nr = seite.name[:2]
            zeile = iso_zeilen(seite.read_text(encoding="utf-8"))[0]
            summary = iso_summary(zeile)
            nummern = re.findall(r"(A\.\d+(?:\.\d+)+)( \(teilweise\))?", summary)
            with self.subTest(seite=seite.name):
                # Summary und aufgeklappte Liste nennen dieselben Controls in derselben Form.
                self.assertEqual([(c, t) for c, t, _ in iso_eintraege(zeile)], nummern)
                for control, teilweise in nummern:
                    self.assertIn(control, ISO_NUMMERN)
                    bezug, _, fundstellen = methodenseiten.ISO42001[control]
                    self.assertIn(nr, fundstellen, f"{control} ohne Fundstelle in Methode {nr}")
                    self.assertNotEqual(bezug, "grenze")
                    self.assertEqual(bool(teilweise), bezug == "teilweise")
                    gesehen.add(control)
                erwartet = sorted((c for c, v in methodenseiten.ISO42001.items() if nr in v[2]),
                                  key=methodenseiten.iso_schluessel)
                self.assertEqual([c for c, _ in nummern], erwartet, "Reihenfolge wie im Anhang, keine fehlt")
                if not erwartet:
                    self.assertIn(methodenseiten.ISO_OHNE_ZUORDNUNG, zeile)
        # A.5.5 (Grenze) und die beiden ohne Fundstelle in einer Methode stehen auf keiner Seite.
        self.assertEqual(ISO_NUMMERN - gesehen, {"A.5.5", "A.7.2", "A.8.3"})

    def test_kurzfassungen_aufklappbar_ohne_title(self):
        # B1 (Codex-Pruefung #26): Kurzfassungen per details/summary, tastatur- und touchbedienbar,
        # kein title mehr. Je Seite ausser 02 genau ein details mit summary; 96 Eintraege insgesamt,
        # jeder mit der Kurzfassung aus der Tabelle.
        gesamt = 0
        for seite in self.seiten():
            text = seite.read_text(encoding="utf-8")
            block = iso_zeilen(text)[0]
            with self.subTest(seite=seite.name):
                self.assertNotIn("title=", block)
                self.assertNotRegex(text, r'<span title="[^"]*">A\.\d')
                # ohne belegte Zuordnung (02, 13) gibt es nichts aufzuklappen
                if methodenseiten.ISO_OHNE_ZUORDNUNG in block:
                    self.assertNotIn("<details", block)
                    continue
                self.assertEqual(text.count('<details class="klein">'), 1)
                self.assertEqual(block.count("<summary>"), 1)
                eintraege = iso_eintraege(block)
                erwartet = [c for c, v in methodenseiten.ISO42001.items() if seite.name[:2] in v[2]]
                self.assertEqual(len(eintraege), len(erwartet))
                for control, _, kurz in eintraege:
                    self.assertEqual(html.unescape(kurz), methodenseiten.ISO42001[control][1])
                self.assertIn('<a href="/#iso-42001">was bei der Organisation bleibt</a>', block)
                gesamt += len(eintraege)
        self.assertEqual(gesamt, sum(len(v[2]) for v in methodenseiten.ISO42001.values()))
        self.assertEqual(gesamt, 96)

    def test_kurzfassung_wird_im_listentext_maskiert(self):
        # AK2: Anfuehrungszeichen, &, < und > kommen als Text an, nicht als Markup.
        alt = methodenseiten.ISO42001
        try:
            methodenseiten.ISO42001 = {"A.9.9": ("teilweise", 'Er sagte "x" & <b>y</b> > z', {"03": []})}
            block = methodenseiten.iso_zeile("03")
        finally:
            methodenseiten.ISO42001 = alt
        self.assertIn("<li>A.9.9 (teilweise): Er sagte &quot;x&quot; &amp; &lt;b&gt;y&lt;/b&gt; &gt; z</li>", block)
        self.assertNotIn("<b>", block)
        eintrag = iso_eintraege(block)[0]
        self.assertEqual(html.unescape(eintrag[2]), 'Er sagte "x" & <b>y</b> > z')

    def test_methode_02_ohne_belegte_zuordnung(self):
        text = (SITE / "methode" / "02-schichten-anweisung-hook-skill.html").read_text(encoding="utf-8")
        self.assertIn("Bezug zu ISO/IEC 42001: derzeit ohne belegte Zuordnung", text)

    def test_startseite_leitsatz_grenze_herkunft_zaehlung(self):
        absatz = startseiten_absatz()
        self.assertEqual(len(absatz), 1)
        text = " ".join(absatz[0].split())
        self.assertIn(ISO_LEITSATZ, text)
        self.assertIn("Anhang A richtet sich an die Organisation", text)
        self.assertIn("gesellschaftliche Auswirkungen (A.5.5)", text)
        self.assertIn("Eigene Zuordnung, Stand 14.12.2026", text)
        z = ISO_ZAEHLUNG
        self.assertIn(f"{len(ISO_NUMMERN)} Controls zugeordnet, davon {z['ja']} mit direktem Bezug, "
                      f"{z['teilweise']} teilweise, {z['grenze']} als Grenze", text)
        # Die Startseite listet keine Nummern ausser der Grenze A.5.5 (PM-Entscheidung E3/E4).
        self.assertEqual(re.findall(r"A\.\d+\.\d+(?:\.\d+)?", text), ["A.5.5"])

    def test_sprachregel_im_bezugskontext(self):
        texte = [z for s in self.seiten() for z in iso_zeilen(s.read_text(encoding="utf-8"))]
        texte += startseiten_absatz()
        texte += [kurz for _, kurz, _ in methodenseiten.ISO42001.values()]
        for text in texte:
            with self.subTest(text=text[:60]):
                self.assertIsNone(ISO_VERBOTEN.search(text))

    def test_sprachregel_erkennt_verbotene_woerter(self):
        # Gegenprobe: das Muster schlaegt auf jede Form an, auch gross geschrieben.
        for wort in ("erfüllt", "Konform", "ZERTIFIZIERT", "exakt"):
            self.assertIsNotNone(ISO_VERBOTEN.search(f"Wirkarchitektur ist {wort}"))

    def test_fundstellenpruefung_wird_rot(self):
        # Synthetisches Methoden-Repo: jede Fehlerart einzeln, dazu der gruene Fall.
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d)
            (repo / "methode").mkdir()
            (repo / "methode" / "03_Beispiel.md").write_text("Zeile eins\nRegeln altern mit dem Modell\n",
                                                             encoding="utf-8")
            (repo / "hooks").mkdir()
            (repo / "hooks" / "skript.sh").write_text("#!/bin/sh\n", encoding="utf-8")
            faelle = {
                "gruen": ("methode/03_Beispiel.md", "2", "Regeln altern", 0),
                "datei fehlt": ("methode/03_Fehlt.md", "1", "x", 1),
                "ausserhalb": ("methode/03_Beispiel.md", "5", "x", 1),
                "verschoben": ("methode/03_Beispiel.md", "1", "Regeln altern", 1),
                "andere Methode": ("methode/04_Beispiel.md", None, None, 2),
                "datei ohne zeile": ("hooks/skript.sh", None, None, 0),
            }
            alt = methodenseiten.ISO42001
            try:
                for name, (pfad, zeilen, wort, erwartet) in faelle.items():
                    with self.subTest(fall=name):
                        methodenseiten.ISO42001 = {"A.9.9": ("ja", "Test", {"03": [(pfad, zeilen, wort)]})}
                        self.assertEqual(len(methodenseiten.iso_fundstellen_pruefen(repo)), erwartet,
                                         methodenseiten.iso_fundstellen_pruefen(repo))
            finally:
                methodenseiten.ISO42001 = alt

    @unittest.skipUnless((SITE.parent / "zfdw-ki-leitplanken" / "methode").is_dir(),
                         "kein Checkout von zfdw-ki-leitplanken neben der Site (in CI vorhanden)")
    def test_fundstellen_gegen_leitplanken(self):
        self.assertEqual(methodenseiten.iso_fundstellen_pruefen(SITE.parent / "zfdw-ki-leitplanken"), [])


class Beispiele(unittest.TestCase):
    """Zeile „Ausgefülltes Beispiel ansehen“ unter dem Volltext-Link, nur wo BEISPIELE sie nennt."""

    def test_nur_methode_01_traegt_die_zeile(self):
        ziel = methodenseiten.GITHUB + "beispiele/"
        for seite in sorted((SITE / "methode").glob("[0-9][0-9]-*.html")):
            with self.subTest(seite=seite.name):
                anzahl = seite.read_text(encoding="utf-8").count(ziel)
                self.assertEqual(anzahl, 1 if seite.name.startswith("01-") else 0)

    def test_zeile_steht_unter_dem_volltext_link(self):
        seite = (SITE / "methode" / "01-sprintplan-und-write-scope.html").read_text(encoding="utf-8")
        volltext = seite.index("Volltext lesen: methode/01_")
        beispiel = seite.index("Ausgefülltes Beispiel ansehen (frei erfunden)</a>")
        iso = seite.index("Bezug zu ISO/IEC 42001")
        self.assertLess(volltext, beispiel)
        self.assertLess(beispiel, iso)

    def test_pruefung_wird_rot(self):
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d)
            (repo / "beispiele").mkdir()
            (repo / "beispiele" / "da.md").write_text("x\n", encoding="utf-8")
            faelle = {
                "gruen": ("beispiele/da.md", 0),
                "datei fehlt": ("beispiele/fehlt.md", 1),
                "falscher ordner": ("methode/da.md", 1),
            }
            alt = methodenseiten.BEISPIELE
            try:
                for name, (pfad, erwartet) in faelle.items():
                    with self.subTest(fall=name):
                        methodenseiten.BEISPIELE = {"01": (pfad, "Beispiel")}
                        self.assertEqual(len(methodenseiten.beispiele_pruefen(repo)), erwartet)
            finally:
                methodenseiten.BEISPIELE = alt

    @unittest.skipUnless((SITE.parent / "zfdw-ki-leitplanken" / "beispiele").is_dir(),
                         "kein Checkout von zfdw-ki-leitplanken neben der Site (in CI vorhanden)")
    def test_beispiele_gegen_leitplanken(self):
        self.assertEqual(methodenseiten.beispiele_pruefen(SITE.parent / "zfdw-ki-leitplanken"), [])


def fallkarte(methoden):
    zeile = ", ".join(f"[{nr} X](../../methode/{nr}_X.md)" for nr in methoden)
    return f"# PF\n\n| Feld | Wert |\n|---|---|\n| Methode(n) | {zeile} |\n"


class Praxisfaelle(unittest.TestCase):
    """Abschnitt „Praxisfälle“ auf der Übersicht, Zeile auf den Methodenseiten 04 und 05."""

    def test_uebersicht_traegt_den_abschnitt_vor_der_reihenfolge(self):
        seite = (SITE / "methode" / "index.html").read_text(encoding="utf-8")
        tabelle = seite.index("<h2>Übersicht</h2>")
        abschnitt = seite.index("<h2>Praxisfälle</h2>")
        reihenfolge = seite.index("<h2>Reihenfolge</h2>")
        self.assertLess(tabelle, abschnitt)
        self.assertLess(abschnitt, reihenfolge)
        teil = seite[abschnitt:reihenfolge]
        self.assertIn(html.escape(methodenseiten.PRAXISFAELLE_EINLEITUNG), teil)
        for kennung, pfad, text, _ in methodenseiten.PRAXISFAELLE:
            with self.subTest(fall=kennung):
                self.assertIn(f'<li><a href="{methodenseiten.GITHUB}{pfad}">{kennung}: {text}</a></li>', teil)
        self.assertIn(f'<a href="{methodenseiten.GITHUB}praxisfaelle/README.md">Alle Praxisfälle im Repo</a>', teil)

    def test_einleitung_nennt_die_richtige_anzahl(self):
        zahlwort = {1: "Ein", 2: "Zwei", 3: "Drei", 4: "Vier", 5: "Fünf"}
        self.assertTrue(methodenseiten.PRAXISFAELLE_EINLEITUNG.startswith(
            zahlwort[len(methodenseiten.PRAXISFAELLE)] + " "))

    def test_nur_methoden_04_und_05_tragen_die_zeile(self):
        erwartet = {"04": ["PF-01"], "05": ["PF-01", "PF-05", "PF-25"]}
        for seite in sorted((SITE / "methode").glob("[0-9][0-9]-*.html")):
            nr = seite.name[:2]
            with self.subTest(seite=seite.name):
                text = seite.read_text(encoding="utf-8")
                gefunden = re.findall(r'praxisfaelle/pf-\d\d-[^"]+">(PF-\d\d):', text)
                self.assertEqual(gefunden, erwartet.get(nr, []))
                if nr == "04":
                    self.assertIn("<p>Praxisfall zu dieser Methode: <a", text)
                if nr == "05":
                    self.assertIn("<p>Praxisfälle zu dieser Methode: <a", text)

    def test_zeile_steht_unter_dem_volltext_link(self):
        seite = (SITE / "methode" / "05-verifikation-statt-behauptung.html").read_text(encoding="utf-8")
        volltext = seite.index("Volltext lesen: methode/05_")
        praxis = seite.index("Praxisfälle zu dieser Methode:")
        iso = seite.index("Bezug zu ISO/IEC 42001")
        self.assertLess(volltext, praxis)
        self.assertLess(praxis, iso)

    def test_pruefung_wird_rot(self):
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d)
            (repo / "praxisfaelle" / "pf-99").mkdir(parents=True)
            (repo / "praxisfaelle" / "README.md").write_text("x\n", encoding="utf-8")
            (repo / "praxisfaelle" / "pf-99" / "README.md").write_text(fallkarte(["04", "05"]), encoding="utf-8")
            (repo / "praxisfaelle" / "pf-98.md").write_text("# PF ohne Feld\n", encoding="utf-8")
            faelle = {
                "gruen": ("praxisfaelle/pf-99/README.md", ("04", "05"), 0),
                "fall fehlt": ("praxisfaelle/pf-00/README.md", ("05",), 1),
                "methode passt nicht": ("praxisfaelle/pf-99/README.md", ("05", "06"), 1),
                "feld fehlt": ("praxisfaelle/pf-98.md", ("05",), 1),
                "falscher ordner": ("beispiele/pf-99/README.md", ("05",), 1),
            }
            alt = methodenseiten.PRAXISFAELLE
            try:
                for name, (pfad, methoden, erwartet) in faelle.items():
                    with self.subTest(fall=name):
                        methodenseiten.PRAXISFAELLE = [("PF-99", pfad, "Text", methoden)]
                        self.assertEqual(len(methodenseiten.praxisfaelle_pruefen(repo)), erwartet)
            finally:
                methodenseiten.PRAXISFAELLE = alt

    def test_pruefung_wird_rot_ohne_uebersicht_im_repo(self):
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d)
            (repo / "praxisfaelle" / "pf-99").mkdir(parents=True)
            (repo / "praxisfaelle" / "pf-99" / "README.md").write_text(fallkarte(["05"]), encoding="utf-8")
            alt = methodenseiten.PRAXISFAELLE
            try:
                methodenseiten.PRAXISFAELLE = [("PF-99", "praxisfaelle/pf-99/README.md", "Text", ("05",))]
                self.assertEqual(methodenseiten.praxisfaelle_pruefen(repo), ["praxisfaelle/README.md fehlt"])
            finally:
                methodenseiten.PRAXISFAELLE = alt

    @unittest.skipUnless((SITE.parent / "zfdw-ki-leitplanken" / "praxisfaelle").is_dir(),
                         "kein Checkout von zfdw-ki-leitplanken mit praxisfaelle/ neben der Site (in CI vorhanden)")
    def test_praxisfaelle_gegen_leitplanken(self):
        self.assertEqual(methodenseiten.praxisfaelle_pruefen(SITE.parent / "zfdw-ki-leitplanken"), [])


# Belege je Methode (Sprint 03, B1): eigene Datei, laeuft hier mit, damit die CI sie ohne
# zusaetzlichen Schritt ausfuehrt.
from test_belege import Daten, Rotprobe, Seiten  # noqa: E402,F401


if __name__ == "__main__":
    unittest.main(verbosity=2)
