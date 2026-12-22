#!/usr/bin/env python3
"""Tests fuer die fremden Belege je Methodenseite (werkzeuge/belege.json, Sprint 03 B1).

Aufruf:  python3 werkzeuge/test_belege.py
Laeuft in der CI mit den Generator-Tests (test_methodenseiten.py importiert diese Klassen).
Nur Standardbibliothek, kein Checkout von zfdw-ki-leitplanken noetig.

Was geprueft wird:
- jeder Eintrag: DOI oder arXiv-ID im gueltigen Format, Einstufung R3 oder R2, erste
  Veroeffentlichung ab 2025-10, Kernaussage, Grenze und Fundstelle nicht leer;
- jede Methode 01-13 hat entweder Belege oder steht begruendet unter „ohne_beleg“, nie beides;
- jede Seite mit Belegen traegt den Abschnitt vor „Im Volltext“, jede ohne traegt ihn nicht;
- hoechstens vier Belege je Seite, R3 zuerst;
- Drift: der Abschnitt in der Seite ist genau das, was der Generator aus belege.json erzeugt;
- Verbotswoerter im Abschnitt; erlaubt nur im gerenderten Originalzitat (q.zitat-original) des
  eigenen Eintrags, dessen Inhalt genau dessen „zitat_original“ sein muss (B1, Fixrunde 2);
- Widerspruchsregel: hoechstens ein Widerspruch je Hauptbeleg, darf R1 sein, zaehlt nicht zu
  den vier Belegen und steht im Listenpunkt seines Hauptbelegs (B2).
Jede Regel hat eine Gegenprobe (Klasse Rotprobe), die zeigt, dass sie anschlaegt.
"""
import copy
import datetime
import html
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import methodenseiten  # noqa: E402

SITE = pathlib.Path(__file__).resolve().parent.parent
METHODEN = [f"{i:02d}" for i in range(1, 14)]
DOI = re.compile(r"^10\.\d{4,9}/\S+$")
# Neues arXiv-Schema (seit 2015): JJMM.NNNNN, fuenf Ziffern nach dem Punkt.
ARXIV = re.compile(r"^\d{4}\.\d{5}$")
GRENZE_DATUM = datetime.date(2025, 10, 1)
VERBOTEN = re.compile(r"\b(beweist|garantiert|immer|nie|sicher|konform|zertifiziert|erfüllt)\b",
                      re.IGNORECASE)
ABSCHNITT = re.compile(r"<section>\s*<h2>" + re.escape(methodenseiten.BELEGE_TITEL)
                       + r"</h2>.*?</section>\n", re.S)


def seite(nr):
    treffer = sorted((SITE / "methode").glob(f"{nr}-*.html"))
    if len(treffer) != 1:
        raise AssertionError(f"Methode {nr}: {len(treffer)} Seiten statt einer")
    return treffer[0]


def fehler_eintrag(b, widerspruch=False):
    """Fehlerliste fuer einen Eintrag (oder einen Widerspruch zu einem Eintrag)."""
    f = []
    name = b.get("id", "?")
    if not b.get("doi") and not b.get("arxiv"):
        f.append(f"{name}: weder DOI noch arXiv-ID")
    if b.get("doi") and not DOI.match(b["doi"]):
        f.append(f"{name}: DOI ungültig: {b['doi']}")
    if b.get("arxiv") and not ARXIV.match(b["arxiv"]):
        f.append(f"{name}: arXiv-ID ungültig: {b['arxiv']}")
    erlaubt = ("R3", "R2", "R1") if widerspruch else ("R3", "R2")
    if b.get("einstufung") not in erlaubt:
        f.append(f"{name}: Einstufung {b.get('einstufung')!r} nicht in {erlaubt}")
    # B3: echtes Kalenderdatum JJJJ-MM-TT, nicht nur das Muster.
    try:
        erst = datetime.date.fromisoformat(str(b.get("erstfassung", "")))
    except ValueError:
        f.append(f"{name}: Erstfassung fehlt oder ist kein gültiges Datum JJJJ-MM-TT")
    else:
        if erst < GRENZE_DATUM:
            f.append(f"{name}: Erstfassung {b['erstfassung']} vor 2025-10-01")
    z = b.get("zitat_original")
    if z is not None and not (isinstance(z, dict) and str(z.get("text", "")).strip()
                              and str(z.get("fundstelle", "")).strip()):
        f.append(f"{name}: zitat_original braucht text und fundstelle")
    for feld in ("autoren", "titel", "ort", "aussage", "grenze", "fundstelle"):
        if not str(b.get(feld, "")).strip():
            f.append(f"{name}: Feld {feld} leer")
    if not isinstance(b.get("jahr"), int):
        f.append(f"{name}: jahr ist keine Zahl")
    return f


def fehler_daten(daten):
    f = []
    ids = [b.get("id") for b in daten["belege"]]
    if len(ids) != len(set(ids)):
        f.append("doppelte id")
    for b in daten["belege"]:
        if b.get("methode") not in METHODEN:
            f.append(f"{b.get('id')}: Methode {b.get('methode')!r} unbekannt")
        f += fehler_eintrag(b)
        w = b.get("widerspruch")
        if w is not None:
            # B2: hoechstens ein Widerspruch je Hauptbeleg, als Objekt; kein Widerspruch im Widerspruch.
            if not isinstance(w, dict):
                f.append(f"{b.get('id')}: höchstens ein Widerspruch je Hauptbeleg (Objekt, keine Liste)")
            else:
                f += fehler_eintrag(w, widerspruch=True)
                if "widerspruch" in w:
                    f.append(f"{b.get('id')}: Widerspruch mit eigenem Widerspruch")
    mit = {b["methode"] for b in daten["belege"]}
    ohne = set(daten.get("ohne_beleg", {}))
    for nr in METHODEN:
        if nr in mit and nr in ohne:
            f.append(f"Methode {nr}: Belege und ohne_beleg zugleich")
        if nr not in mit and nr not in ohne:
            f.append(f"Methode {nr}: weder Belege noch ohne_beleg")
        if nr in ohne and not str(daten["ohne_beleg"][nr]).strip():
            f.append(f"Methode {nr}: ohne_beleg ohne Begründung")
        if len([b for b in daten["belege"] if b["methode"] == nr]) > methodenseiten.BELEGE_MAX:
            f.append(f"Methode {nr}: mehr als {methodenseiten.BELEGE_MAX} Belege")
    return f


def fehler_woerter(text):
    """Verbotswoerter in einem Text ohne jede Ausnahme (Markup entfernt, Entities aufgeloest)."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return sorted({m.group(0) for m in VERBOTEN.finditer(text)})


ZITAT = re.compile(r'<q class="' + methodenseiten.ZITAT_KLASSE + r'">(.*?)</q>', re.S)


def fehler_abschnitt(abschnitt, eintraege):
    """Verbotswoerter im Abschnitt einer Seite, die Ausnahme an die Stelle gebunden (Fixrunde 2).

    eintraege: die Belege dieser Seite in Seitenreihenfolge (methodenseiten.belege_fuer). Je
    Listenpunkt darf hoechstens ein q.zitat-original stehen, und nur, wenn der Eintrag ein
    zitat_original hat; sein Inhalt muss genau dessen Text sein. Nur dieses Element ist von der
    Wortpruefung ausgenommen. Einleitung, Aussage, Grenze, Quelle und Widerspruch werden geprueft.

    Struktur (Rework #27): Der Generator schreibt genau eine Liste mit genau einem <li> ohne
    Attribute je Beleg, ohne Verschachtelung. Jede andere Listenstruktur wird abgewiesen, sonst
    koennte ein inneres </li> einen Listenpunkt vorzeitig beenden (Codex P09/P10/P25)."""
    f = []
    alle_li = len(re.findall(r"<li\b", abschnitt))
    nackte_li = len(re.findall(r"<li>", abschnitt))
    listen = len(re.findall(r"<(?:ul|ol)\b", abschnitt))
    if listen != 1:
        f.append(f"{listen} Listen statt genau einer")
    if alle_li != len(eintraege):
        f.append(f"{alle_li} <li> im Abschnitt, {len(eintraege)} Belege")
    if nackte_li != alle_li:
        f.append(f"{alle_li - nackte_li} <li> mit Attributen")
    punkte = re.findall(r"<li>(.*?)</li>", abschnitt, re.S)
    for i, punkt in enumerate(punkte, 1):
        if re.search(r"<(?:ul|ol|li)\b", punkt):
            f.append(f"Listenpunkt {i} enthält eine Liste oder einen weiteren Listenpunkt")
    if len(punkte) != len(eintraege):
        f.append(f"{len(punkte)} Listenpunkte, {len(eintraege)} Belege")
    ausserhalb = re.sub(r"<li>.*?</li>", " ", abschnitt, flags=re.S)
    f += [f"außerhalb der Listenpunkte: {w}" for w in fehler_woerter(ausserhalb)]
    for b, punkt in zip(eintraege, punkte):
        gefunden = ZITAT.findall(punkt)
        soll = [methodenseiten.zitat_html(b["zitat_original"]["text"])] if b.get("zitat_original") else []
        if gefunden != soll:
            f.append(f"{b['id']}: Originalzitat {gefunden!r} passt nicht zu zitat_original {soll!r}")
        f += [f"{b['id']}: {w}" for w in fehler_woerter(ZITAT.sub(" ", punkt))]
    return f


class Daten(unittest.TestCase):
    def setUp(self):
        self.daten = methodenseiten.lade_belege()

    def test_eintraege_vollstaendig_und_gueltig(self):
        self.assertEqual(fehler_daten(self.daten), [])

    def test_mindestens_ein_beleg(self):
        self.assertGreater(len(self.daten["belege"]), 0)

    def test_stand_und_einleitung(self):
        self.assertRegex(self.daten["stand"], r"^\d{2}\.\d{2}\.\d{4}$")
        self.assertTrue(self.daten["einleitung"].strip())


class Seiten(unittest.TestCase):
    def setUp(self):
        self.daten = methodenseiten.lade_belege()

    def test_abschnitt_genau_auf_seiten_mit_belegen(self):
        for nr in METHODEN:
            text = seite(nr).read_text(encoding="utf-8")
            erwartet = bool(methodenseiten.belege_fuer(nr, self.daten))
            with self.subTest(methode=nr):
                self.assertEqual(len(ABSCHNITT.findall(text)), 1 if erwartet else 0)

    def test_abschnitt_steht_vor_im_volltext(self):
        for nr in METHODEN:
            text = seite(nr).read_text(encoding="utf-8")
            if not methodenseiten.belege_fuer(nr, self.daten):
                continue
            with self.subTest(methode=nr):
                self.assertLess(text.index(f"<h2>{methodenseiten.BELEGE_TITEL}</h2>"),
                                text.index("<h2>Im Volltext</h2>"))

    def test_drift_generator_gegen_html(self):
        for nr in METHODEN:
            text = seite(nr).read_text(encoding="utf-8")
            erzeugt = methodenseiten.belege_abschnitt(nr, self.daten)
            with self.subTest(methode=nr):
                if erzeugt:
                    self.assertIn(erzeugt, text, "Seite neu erzeugen: werkzeuge/methodenseiten.py")
                else:
                    self.assertNotIn(methodenseiten.BELEGE_TITEL, text)

    def test_r3_zuerst(self):
        for nr in METHODEN:
            stufen = [b["einstufung"] for b in methodenseiten.belege_fuer(nr, self.daten)]
            with self.subTest(methode=nr):
                self.assertEqual(stufen, sorted(stufen, key=lambda s: s != "R3"))

    def test_jeder_beleg_mit_link_auf_der_seite(self):
        for b in self.daten["belege"]:
            text = seite(b["methode"]).read_text(encoding="utf-8")
            ziel = (f'https://doi.org/{b["doi"]}' if b.get("doi")
                    else f'https://arxiv.org/abs/{b["arxiv"]}')
            with self.subTest(beleg=b["id"]):
                self.assertIn(f'href="{ziel}"', text)

    def test_verbotswoerter_im_abschnitt(self):
        for nr in METHODEN:
            for abschnitt in ABSCHNITT.findall(seite(nr).read_text(encoding="utf-8")):
                with self.subTest(methode=nr):
                    self.assertEqual(fehler_abschnitt(abschnitt, methodenseiten.belege_fuer(nr, self.daten)), [])

    def test_widerspruch_im_listenpunkt_seines_hauptbelegs(self):
        # B2: je Hauptbeleg genau ein Listenpunkt; der Widerspruch hat keinen eigenen.
        for nr in METHODEN:
            eintraege = methodenseiten.belege_fuer(nr, self.daten)
            if not eintraege:
                continue
            abschnitt = ABSCHNITT.findall(seite(nr).read_text(encoding="utf-8"))[0]
            punkte = re.findall(r"<li>.*?</li>", abschnitt, re.S)
            with self.subTest(methode=nr):
                self.assertEqual(len(punkte), len(eintraege))
                for b, punkt in zip(eintraege, punkte):
                    hat = bool(b.get("widerspruch"))
                    self.assertEqual(punkt.count("<strong>Widerspruch:</strong>"), 1 if hat else 0)


class Rotprobe(unittest.TestCase):
    """Gegenproben: jede Regel schlaegt auf einen kaputten Eintrag an."""

    def setUp(self):
        self.daten = methodenseiten.lade_belege()
        self.gut = copy.deepcopy(self.daten["belege"][0])

    def kaputt(self, **aenderung):
        b = copy.deepcopy(self.gut)
        for k, v in aenderung.items():
            if v is None:
                b.pop(k, None)
            else:
                b[k] = v
        return fehler_eintrag(b)

    def test_guter_eintrag_ist_gruen(self):
        self.assertEqual(fehler_eintrag(self.gut), [])

    def test_ohne_doi_und_arxiv(self):
        self.assertTrue(self.kaputt(doi=None, arxiv=None))

    def test_ungueltige_kennungen(self):
        self.assertTrue(self.kaputt(doi="doi.org/10.1/x"))
        self.assertTrue(self.kaputt(doi=None, arxiv="arXiv:2510.20270"))
        self.assertTrue(self.kaputt(doi=None, arxiv="2510.2027"))

    def test_leere_grenze_und_fundstelle(self):
        self.assertTrue(self.kaputt(grenze=" "))
        self.assertTrue(self.kaputt(fundstelle=""))

    def test_einstufung_r1_nur_im_widerspruch(self):
        self.assertTrue(self.kaputt(einstufung="R1"))
        b = copy.deepcopy(self.gut)
        b["einstufung"] = "R1"
        self.assertEqual(fehler_eintrag(b, widerspruch=True), [])

    def test_erstfassung_vor_oktober_2025(self):
        self.assertTrue(self.kaputt(erstfassung="2025-09-30"))
        self.assertTrue(self.kaputt(erstfassung="2025-10"))
        self.assertTrue(self.kaputt(erstfassung="2025"))
        self.assertEqual(self.kaputt(erstfassung="2025-10-01"), [])

    def test_m3_ungueltiges_datum(self):
        # Gegenprobe M3 (Codex-Pruefung #27, B3): Muster passt, Datum gibt es nicht.
        self.assertTrue(self.kaputt(erstfassung="2025-13-40"))
        self.assertTrue(self.kaputt(erstfassung="2026-02-30"))

    def test_methode_doppelt_oder_vergessen(self):
        d = copy.deepcopy(self.daten)
        nr = d["belege"][0]["methode"]
        d["ohne_beleg"][nr] = "Grund"
        self.assertTrue(any("zugleich" in x for x in fehler_daten(d)))
        d = copy.deepcopy(self.daten)
        frei = next(iter(d["ohne_beleg"]))
        del d["ohne_beleg"][frei]
        self.assertTrue(any("weder Belege" in x for x in fehler_daten(d)))

    def test_mehr_als_vier_je_seite(self):
        d = copy.deepcopy(self.daten)
        for i in range(methodenseiten.BELEGE_MAX + 1):
            b = copy.deepcopy(self.gut)
            b["id"] = f"zusatz-{i}"
            d["belege"].append(b)
        self.assertTrue(any("mehr als" in x for x in fehler_daten(d)))
        with self.assertRaises(SystemExit):
            methodenseiten.belege_abschnitt(self.gut["methode"], d)

    def test_r3_wird_vorgezogen(self):
        d = {"belege": [dict(self.gut, id="a", einstufung="R2"), dict(self.gut, id="b", einstufung="R3")]}
        self.assertEqual([b["id"] for b in methodenseiten.belege_fuer(self.gut["methode"], d)], ["b", "a"])

    def test_verbotswoerter_schlagen_an(self):
        for satz in ("Das beweist es.", "Es ist nie so.", "Das ist sicher.", "Immer gleich.",
                     "garantiert", "konform", "zertifiziert", "Erfüllt."):
            with self.subTest(satz=satz):
                self.assertTrue(fehler_woerter(f"<li>{satz}</li>"))
        # Wortteile sind erlaubt.
        self.assertEqual(fehler_woerter("<li>Sicherheitshinweise, unsicher, Linie</li>"), [])

    def test_m2_anfuehrungszeichen_sind_keine_ausnahme(self):
        # Gegenprobe M2 (Codex-Pruefung #27, B1).
        self.assertTrue(fehler_woerter("<li>Das ist „garantiert“ wirksam.</li>"))
        self.assertTrue(fehler_woerter("<li>Die Autoren schreiben „nie“.</li>"))

    def test_zitat_original_erlaubt_nur_seinen_wortlaut(self):
        d = copy.deepcopy(self.daten)
        nr = self.gut["methode"]
        b = next(x for x in d["belege"] if x["id"] == self.gut["id"])
        b["zitat_original"] = {"text": "never zero, but nie ganz", "fundstelle": "S. 1"}
        abschnitt = methodenseiten.belege_abschnitt(nr, d)
        self.assertIn('Im Original (S. 1): <q class="zitat-original">never zero, but nie ganz</q>', abschnitt)
        self.assertEqual(fehler_abschnitt(abschnitt, methodenseiten.belege_fuer(nr, d)), [])
        # Dasselbe Wort ausserhalb des Zitats bleibt verboten.
        b["aussage"] += " Das wirkt nie."
        self.assertTrue(fehler_abschnitt(methodenseiten.belege_abschnitt(nr, d), methodenseiten.belege_fuer(nr, d)))
        self.assertTrue(self.kaputt(zitat_original={"text": "x"}))

    def zweiter_beleg(self, d, nr):
        """Ein Hauptbeleg der Seite nr, der nicht der erste ist (Vorgabe Fixrunde 2)."""
        eintraege = methodenseiten.belege_fuer(nr, d)
        self.assertGreaterEqual(len(eintraege), 2, f"Methode {nr} braucht zwei Belege")
        return next(x for x in d["belege"] if x["id"] == eintraege[1]["id"])

    def test_f1_zitat_gibt_aussage_desselben_belegs_nicht_frei(self):
        # Gegenprobe Codex F1 an einem Beleg, der nicht der erste ist.
        d = copy.deepcopy(self.daten)
        b = self.zweiter_beleg(d, "01")
        b["zitat_original"] = {"text": "garantiert", "fundstelle": "S. 1"}
        self.assertEqual(fehler_abschnitt(methodenseiten.belege_abschnitt("01", d),
                                          methodenseiten.belege_fuer("01", d)), [])
        b["aussage"] += " Das wirkt garantiert."
        fehler = fehler_abschnitt(methodenseiten.belege_abschnitt("01", d), methodenseiten.belege_fuer("01", d))
        self.assertTrue(any(b["id"] in x and "garantiert" in x for x in fehler), fehler)

    def test_f1_zitat_gibt_fremde_seite_nicht_frei(self):
        # Zitat mit Verbotswort auf Methode 01, dasselbe Wort im Fliesstext auf Methode 02.
        d = copy.deepcopy(self.daten)
        self.zweiter_beleg(d, "01")["zitat_original"] = {"text": "garantiert", "fundstelle": "S. 1"}
        fremd = self.zweiter_beleg(d, "02")
        fremd["grenze"] += " Das gilt garantiert."
        fehler = fehler_abschnitt(methodenseiten.belege_abschnitt("02", d), methodenseiten.belege_fuer("02", d))
        self.assertTrue(any(fremd["id"] in x and "garantiert" in x for x in fehler), fehler)

    def abschnitt_mit_zitat(self):
        """Methode 01, zweiter Beleg (caid-worktrees) mit Originalzitat „garantiert“."""
        d = copy.deepcopy(self.daten)
        self.zweiter_beleg(d, "01")["zitat_original"] = {"text": "garantiert", "fundstelle": "S. 1"}
        return methodenseiten.belege_abschnitt("01", d), methodenseiten.belege_fuer("01", d)

    def test_p09_zitat_in_unterliste(self):
        abschnitt, eintraege = self.abschnitt_mit_zitat()
        q = '<q class="zitat-original">garantiert</q>'
        self.assertEqual(fehler_abschnitt(abschnitt, eintraege), [], "Vorbedingung: regulär grün")
        verschachtelt = abschnitt.replace(q, f"<ul><li>{q}</li></ul>", 1)
        self.assertNotEqual(verschachtelt, abschnitt)
        self.assertTrue(fehler_abschnitt(verschachtelt, eintraege))

    def test_p10_zitat_in_unterliste_mit_attribut(self):
        abschnitt, eintraege = self.abschnitt_mit_zitat()
        q = '<q class="zitat-original">garantiert</q>'
        verschachtelt = abschnitt.replace(q, f'<ul><li class="fremd">{q}</li></ul>', 1)
        fehler = fehler_abschnitt(verschachtelt, eintraege)
        self.assertTrue(any("<li>" in x or "Attribut" in x or "Liste" in x for x in fehler), fehler)

    def test_p25_vierter_listenpunkt_durch_verschachtelung(self):
        abschnitt, eintraege = self.abschnitt_mit_zitat()
        self.assertEqual(len(eintraege), 3)
        q = '<q class="zitat-original">garantiert</q>'
        verschachtelt = abschnitt.replace(q, f"{q}<ul><li>Das wirkt garantiert.</li></ul>", 1)
        fehler = fehler_abschnitt(verschachtelt, eintraege)
        self.assertIn("4 <li> im Abschnitt, 3 Belege", fehler)

    def test_p08_zusaetzlicher_listenpunkt(self):
        abschnitt, eintraege = self.abschnitt_mit_zitat()
        mehr = abschnitt.replace("</ul>", "  <li>Das wirkt garantiert.</li>\n    </ul>", 1)
        fehler = fehler_abschnitt(mehr, eintraege)
        self.assertTrue(any("4" in x and "3 Belege" in x for x in fehler), fehler)

    def test_p21_widerspruch_und_zitat_erlaubt(self):
        # Methode 03: Hauptbeleg mit Widerspruch und erlaubtem Originalzitat bleibt gruen.
        d = copy.deepcopy(self.daten)
        mit = next(x for x in d["belege"] if x.get("widerspruch") and x["methode"] == "03")
        mit["zitat_original"] = {"text": "garantiert", "fundstelle": "S. 3"}
        self.assertEqual(fehler_abschnitt(methodenseiten.belege_abschnitt("03", d),
                                          methodenseiten.belege_fuer("03", d)), [])

    def test_zitat_element_muss_zum_eintrag_passen(self):
        # Sonst waere das Element selbst die Luecke: q.zitat-original ohne oder mit fremdem Text.
        d = copy.deepcopy(self.daten)
        nr = "03"
        abschnitt = methodenseiten.belege_abschnitt(nr, d)
        eingeschleust = abschnitt.replace("</li>", ' <q class="zitat-original">garantiert</q></li>', 1)
        self.assertTrue(any("Originalzitat" in x for x in fehler_abschnitt(eingeschleust, methodenseiten.belege_fuer(nr, d))))
        b = self.zweiter_beleg(d, nr)
        b["zitat_original"] = {"text": "nie", "fundstelle": "S. 2"}
        anders = methodenseiten.belege_abschnitt(nr, d).replace(
            '<q class="zitat-original">nie</q>', '<q class="zitat-original">nie und garantiert</q>')
        self.assertTrue(any("Originalzitat" in x for x in fehler_abschnitt(anders, methodenseiten.belege_fuer(nr, d))))

    def test_b2_widerspruchsregel(self):
        d = copy.deepcopy(self.daten)
        mit = next(x for x in d["belege"] if x.get("widerspruch"))
        w = mit["widerspruch"]
        self.assertEqual(w["einstufung"], "R1", "Vorbedingung: R1-Widerspruch vorhanden")
        self.assertEqual(fehler_daten(d), [])
        mit["widerspruch"] = [w, w]
        self.assertTrue(any("höchstens ein Widerspruch" in x for x in fehler_daten(d)))
        mit["widerspruch"] = dict(w, widerspruch=dict(w))
        self.assertTrue(any("eigenem Widerspruch" in x for x in fehler_daten(d)))
        # Ein Widerspruch zaehlt nicht zu den vier Belegen: vier Hauptbelege mit Widerspruch gehen.
        d = copy.deepcopy(self.daten)
        nr = mit["methode"]
        vorhanden = [x for x in d["belege"] if x["methode"] == nr]
        for i in range(methodenseiten.BELEGE_MAX - len(vorhanden)):
            d["belege"].append(dict(copy.deepcopy(mit), id=f"zusatz-{i}"))
        self.assertEqual([x for x in fehler_daten(d) if "mehr als" in x], [])
        self.assertEqual(methodenseiten.belege_abschnitt(nr, d).count("<li>"), methodenseiten.BELEGE_MAX)

    def test_drift_wird_erkannt(self):
        d = copy.deepcopy(self.daten)
        nr = d["belege"][0]["methode"]
        d["belege"][0]["grenze"] += " Geändert."
        text = seite(nr).read_text(encoding="utf-8")
        self.assertNotIn(methodenseiten.belege_abschnitt(nr, d), text)

    def test_text_wird_maskiert(self):
        d = {"stand": "01.01.2026", "einleitung": "E <b>", "belege": [
            dict(self.gut, aussage='A & <i>"x"</i>', grenze="G > H", widerspruch=None)]}
        d["belege"][0].pop("widerspruch")
        abschnitt = methodenseiten.belege_abschnitt(self.gut["methode"], d)
        self.assertNotIn("<i>", abschnitt)
        self.assertNotIn("<b>", abschnitt)
        self.assertIn("A &amp; &lt;i&gt;", abschnitt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
