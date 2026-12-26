#!/usr/bin/env python3
"""Tests fuer die Seite „Was wir nicht wissen“ (was-wir-nicht-wissen.html) und ihre Belege.

Aufruf:  python3 werkzeuge/test_offene_fragen.py
Nur Standardbibliothek, kein Checkout von zfdw-ki-leitplanken noetig.

Die Belege stehen in werkzeuge/belege.json, Liste „offene_fragen“. Ein Eintrag ist entweder
vollstaendig (dasselbe Schema wie unter „belege“, aber „frage“ 1-4 statt „methode“) oder ein
Verweis {"verweis": <id unter belege>, "frage": n}, damit derselbe Beleg nicht zweimal gepflegt wird.

Was geprueft wird:
- Daten: jeder Eintrag gueltig wie unter „belege“ (DOI oder arXiv-ID, Grenze, Fundstelle ...),
  jeder Verweis loest auf, Kennungen eindeutig, jede Frage 1-4 hat mindestens einen Beleg;
- Quellenangaben: jedes data-beleg auf der Seite hat einen Eintrag zu genau dieser Frage, jeder
  Eintrag steht genau einmal auf der Seite; der Text der Angabe ist genau „Autoren Jahr, Kennung“
  aus dem Eintrag, der Link zeigt auf dieselbe Kennung; keine Kennung ausserhalb einer Angabe;
- Aufbau: vier Fragen in Reihenfolge, je „Kurz“ (hoechstens zwei Saetze), „Belegt“, „Fehlt“,
  „Messen wollen wir“; Quellen nur unter „Belegt“. Frage 1 traegt statt „Messen wollen wir“
  als letzten Absatz genau einen ohne Kennzeichnung, mit dem Link auf /nachbesserungen;
  ihr Kurztext und dieser Absatz stehen woertlich so da, wie sie freigegeben sind;
- Umfang: hoechstens 700 Woerter im Hauptteil;
- Woerter: Verbotswoerter aus test_belege.py, keine direkte Anrede, keine Konformitaetswoerter.
Jede Regel hat eine Gegenprobe (Klasse Rotprobe), die zeigt, dass sie anschlaegt.
"""
import copy
import html
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import methodenseiten  # noqa: E402
from test_belege import fehler_eintrag, fehler_woerter  # noqa: E402
from test_nachbesserungen import SAETZE_OHNE_FREIGABE, abweichung, sichtbar  # noqa: E402

SITE = pathlib.Path(__file__).resolve().parent.parent
SEITE = SITE / "was-wir-nicht-wissen.html"
FRAGEN = (1, 2, 3, 4)
TEILE = ("Kurz:", "Belegt:", "Fehlt:", "Messen wollen wir:")
VERWEIS_FRAGE = "1"
VERWEIS = re.compile(r'<p>(?!\s*<strong>)(?:(?!</p>).)*<a href="/nachbesserungen">(?:(?!</p>).)*</p>\s*$', re.S)
# Freigegebener Wortlaut von Kurztext und Verweis der Frage 1, woertlich verglichen (Regel wie in
# test_nachbesserungen.py: jede Textaenderung braucht eine neue Freigabe).
FREIGABE_KURZ_1 = (
    "Kurz: Eine Messung dazu kennen wir nicht, auch keine eigene. Wir behalten die Freigabe vor dem Merge, "
    "behaupten aber keine Wirkung.")
FREIGABE_VERWEIS_1 = (
    "Eine Zählung über Titel und Zeilen trägt dafür nicht, siehe Wie oft bessern wir nach?. Belastbar ist, "
    "einzelne Fälle von Hand zu untersuchen.")
WORTE_MAX = 700
KURZ_SAETZE_MAX = 2
ANREDE = re.compile(r"\b(?:du|Du|dich|Dich|dir|Dir|dein\w*|Dein\w*|euch|Euch|euer|Euer|eure\w*|Eure\w*|Ihnen)\b"
                    r"|(?<![.!?:]\s)(?<![.!?:]\s\s)\b(?:Sie|Ihr\w*)\b")
KONFORMITAET = re.compile(r"\b(?:[Kk]onform\w*|Konformität\w*|[Zz]ertifi\w*|ISO|DIN|IEC|Norm|Normen|"
                          r"[Cc]ompliance|compliant|erfüll\w*|Erfüll\w*)\b")
KENNUNG = re.compile(r"\b(?:arXiv|doi):")
SECTION = re.compile(r'<section id="[^"]+" data-frage="(\d+)">(.*?)</section>', re.S)
ABSATZ = re.compile(r"<p><strong>([^<]+)</strong>(.*?)</p>", re.S)
ANGABE = re.compile(r'<span data-beleg="([^"]*)">(.*?)</span>', re.S)
LINK = re.compile(r'<a href="([^"]*)">([^<]*)</a>')


def text(fragment):
    """Sichtbarer Text eines HTML-Ausschnitts: Markup entfernt, Entities aufgeloest, Leerraum einfach."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def hauptteil(seite):
    treffer = re.findall(r"<main\b[^>]*>(.*?)</main>", seite, re.S)
    if len(treffer) != 1:
        raise AssertionError(f"{len(treffer)} main-Elemente statt eines")
    return treffer[0]


def eintraege(daten):
    """Die Eintraege der Liste offene_fragen, Verweise aufgeloest: Liste (frage, eintrag)."""
    belege = {b["id"]: b for b in daten["belege"]}
    aufgeloest = []
    for e in daten.get("offene_fragen", []):
        if "verweis" in e:
            ziel = belege.get(e["verweis"])
            if ziel is not None:
                aufgeloest.append((e.get("frage"), ziel))
        else:
            aufgeloest.append((e.get("frage"), e))
    return aufgeloest


def fehler_daten(daten):
    f = []
    liste = daten.get("offene_fragen")
    if not isinstance(liste, list) or not liste:
        return ["offene_fragen fehlt oder ist leer"]
    belege = {b["id"] for b in daten["belege"]}
    eigene = [e.get("id") for e in liste if "verweis" not in e]
    if len(eigene) != len(set(eigene)):
        f.append("doppelte id in offene_fragen")
    for i in sorted(set(eigene) & belege):
        f.append(f"{i}: id schon unter belege vergeben, als Verweis eintragen")
    gesehen = set()
    for e in liste:
        name = e.get("verweis") or e.get("id", "?")
        if e.get("frage") not in FRAGEN:
            f.append(f"{name}: Frage {e.get('frage')!r} nicht in {FRAGEN}")
        if "methode" in e:
            f.append(f"{name}: methode gehört nicht in offene_fragen")
        if "verweis" in e:
            if set(e) != {"verweis", "frage"}:
                f.append(f"{name}: Verweis mit weiteren Feldern {sorted(set(e) - {'verweis', 'frage'})}")
            if e["verweis"] not in belege:
                f.append(f"{name}: Verweis auf unbekannte id")
        else:
            f += fehler_eintrag(e)
        if (e.get("frage"), name) in gesehen:
            f.append(f"{name}: doppelt zu Frage {e.get('frage')}")
        gesehen.add((e.get("frage"), name))
    for nr in FRAGEN:
        if not any(e.get("frage") == nr for e in liste):
            f.append(f"Frage {nr}: kein Beleg")
    return f


def soll_angabe(b):
    """Erlaubte Fassungen (Text, Link) einer Quellenangabe: je vorhandene Kennung eine."""
    soll = []
    if b.get("arxiv"):
        soll.append((f'{b["autoren"]} {b["jahr"]}, arXiv:{b["arxiv"]}', f'https://arxiv.org/abs/{b["arxiv"]}'))
    if b.get("doi"):
        soll.append((f'{b["autoren"]} {b["jahr"]}, doi:{b["doi"]}', f'https://doi.org/{b["doi"]}'))
    return soll


def fehler_angaben(seite, daten):
    """AK2: jede Quellenangabe der Seite gegen ihren Eintrag, und umgekehrt."""
    f = []
    main = hauptteil(seite)
    erwartet = {(nr, b["id"]): b for nr, b in eintraege(daten)}
    gefunden = []
    for nr, inhalt in SECTION.findall(main):
        for kennung, angabe in ANGABE.findall(inhalt):
            gefunden.append((int(nr), kennung))
            b = erwartet.get((int(nr), kennung))
            if b is None:
                f.append(f"Frage {nr}: data-beleg {kennung!r} hat keinen Eintrag zu dieser Frage")
                continue
            links = LINK.findall(angabe)
            if len(links) != 1:
                f.append(f"{kennung}: {len(links)} Links statt eines")
                continue
            ist = (text(angabe), links[0][0])
            if ist not in soll_angabe(b):
                f.append(f"{kennung}: Angabe {ist!r} passt nicht zum Eintrag {soll_angabe(b)!r}")
            if text(links[0][1]) not in ist[0]:
                f.append(f"{kennung}: Linktext {links[0][1]!r} nicht die Kennung")
    alle = re.findall(r"data-beleg=", main)
    if len(alle) != len(gefunden):
        f.append(f"{len(alle) - len(gefunden)} data-beleg außerhalb einer Frage oder ohne span")
    for schluessel in erwartet:
        n = gefunden.count(schluessel)
        if n != 1:
            f.append(f"Frage {schluessel[0]}: {schluessel[1]} steht {n}-mal auf der Seite statt einmal")
    ohne = ANGABE.sub(" ", main)
    for m in KENNUNG.finditer(text(ohne)):
        f.append(f"Kennung außerhalb einer Quellenangabe: {text(ohne)[m.start():m.start() + 30]!r}")
    return f


def saetze(t):
    return [s for s in re.findall(r"[^.!?]+[.!?]+", t) if s.strip()]


def fehler_aufbau(seite):
    f = []
    main = hauptteil(seite)
    fragen = SECTION.findall(main)
    if [int(nr) for nr, _ in fragen] != list(FRAGEN):
        f.append(f"Fragen {[nr for nr, _ in fragen]} statt {list(FRAGEN)}")
    for nr, inhalt in fragen:
        if len(re.findall(r"<h2>", inhalt)) != 1:
            f.append(f"Frage {nr}: nicht genau eine h2")
        soll = TEILE
        if nr == VERWEIS_FRAGE:
            soll = TEILE[:-1]
            kurz = " ".join(sichtbar(m.group(0)) for m in ABSATZ.finditer(inhalt) if m.group(1) == "Kurz:")
            f += abweichung(f"Frage {nr}: Kurztext", kurz, FREIGABE_KURZ_1)
            verweis = VERWEIS.search(inhalt)
            if verweis:
                f += abweichung(f"Frage {nr}: Verweis", sichtbar(verweis.group(0)), FREIGABE_VERWEIS_1)
            inhalt, n = VERWEIS.subn("", inhalt)
            if n != 1:
                f.append(f"Frage {nr}: letzter Absatz ist kein Verweis auf /nachbesserungen")
        teile = ABSATZ.findall(inhalt)
        if tuple(t for t, _ in teile) != soll:
            f.append(f"Frage {nr}: Teile {[t for t, _ in teile]} statt {list(soll)}")
        if len(re.findall(r"<p\b", inhalt)) != len(teile):
            f.append(f"Frage {nr}: Absatz ohne Teil-Kennzeichnung")
        for titel, rumpf in teile:
            if titel == "Kurz:" and len(saetze(text(rumpf))) > KURZ_SAETZE_MAX:
                f.append(f"Frage {nr}: Kurz hat {len(saetze(text(rumpf)))} Sätze, höchstens {KURZ_SAETZE_MAX}")
            if titel == "Belegt:" and not ANGABE.search(rumpf):
                f.append(f"Frage {nr}: Belegt ohne Quellenangabe")
            if titel != "Belegt:" and "data-beleg" in rumpf:
                f.append(f"Frage {nr}: Quellenangabe unter {titel}")
    return f


def fehler_umfang(seite):
    n = len(text(hauptteil(seite)).split())
    return [f"{n} Wörter im Hauptteil, höchstens {WORTE_MAX}"] if n > WORTE_MAX else []


def fehler_sprache(seite):
    t = text(hauptteil(seite))
    f = [f"Verbotswort: {w}" for w in fehler_woerter(hauptteil(seite))]
    f += [f"direkte Anrede: {m.group(0)}" for m in ANREDE.finditer(t)]
    f += [f"Konformitätswort: {m.group(0)}" for m in KONFORMITAET.finditer(t)]
    return f


class Daten(unittest.TestCase):
    def test_offene_fragen_gueltig(self):
        self.assertEqual(fehler_daten(methodenseiten.lade_belege()), [])


class Seite(unittest.TestCase):
    def setUp(self):
        self.seite = SEITE.read_text(encoding="utf-8")
        self.daten = methodenseiten.lade_belege()

    def test_quellenangaben_gegen_belege(self):
        self.assertEqual(fehler_angaben(self.seite, self.daten), [])

    def test_aufbau(self):
        self.assertEqual(fehler_aufbau(self.seite), [])

    def test_umfang(self):
        self.assertEqual(fehler_umfang(self.seite), [])

    def test_sprache(self):
        self.assertEqual(fehler_sprache(self.seite), [])

    def test_genau_ein_h1(self):
        self.assertEqual(len(re.findall(r"<h1\b", self.seite)), 1)


class Rotprobe(unittest.TestCase):
    """Gegenproben: jede Regel schlaegt auf eine kaputte Seite oder einen kaputten Eintrag an."""

    def setUp(self):
        self.seite = SEITE.read_text(encoding="utf-8")
        self.daten = methodenseiten.lade_belege()

    def tausche(self, alt, neu, anzahl=1):
        self.assertIn(alt, self.seite, "Vorbedingung: Stelle steht auf der Seite")
        return self.seite.replace(alt, neu, anzahl)

    def angabe(self, kennung):
        m = re.search(rf'<span data-beleg="{kennung}">.*?</span>', self.seite, re.S)
        self.assertIsNotNone(m, f"Vorbedingung: Angabe {kennung} steht auf der Seite")
        assert m is not None
        return m.group(0)

    def eigener(self, d, i):
        return next(e for e in d["offene_fragen"] if e.get("id") == i)

    def test_gute_seite_ist_gruen(self):
        self.assertEqual(fehler_angaben(self.seite, self.daten), [])
        self.assertEqual(fehler_aufbau(self.seite), [])
        self.assertEqual(fehler_sprache(self.seite), [])

    # Daten
    def test_eintrag_ohne_kennung_oder_grenze(self):
        d = copy.deepcopy(self.daten)
        e = self.eigener(d, "xia-review-wartung")
        e.pop("arxiv")
        self.assertTrue(any("weder DOI noch arXiv" in x for x in fehler_daten(d)))
        d = copy.deepcopy(self.daten)
        self.eigener(d, "xia-review-wartung")["grenze"] = " "
        self.assertTrue(any("grenze leer" in x for x in fehler_daten(d)))

    def test_verweis_auf_unbekannte_id(self):
        d = copy.deepcopy(self.daten)
        next(e for e in d["offene_fragen"] if "verweis" in e)["verweis"] = "gibt-es-nicht"
        self.assertTrue(any("unbekannte id" in x for x in fehler_daten(d)))

    def test_verweis_mit_kopierten_feldern(self):
        d = copy.deepcopy(self.daten)
        next(e for e in d["offene_fragen"] if "verweis" in e)["aussage"] = "kopiert"
        self.assertTrue(any("weiteren Feldern" in x for x in fehler_daten(d)))

    def test_kopie_statt_verweis(self):
        d = copy.deepcopy(self.daten)
        kopie = dict(copy.deepcopy(next(b for b in d["belege"] if b["id"] == "ye-sabotage")), frage=1)
        kopie.pop("methode")
        d["offene_fragen"].append(kopie)
        self.assertTrue(any("schon unter belege" in x for x in fehler_daten(d)))

    def test_frage_unbekannt_oder_leer(self):
        d = copy.deepcopy(self.daten)
        for e in d["offene_fragen"]:
            if e["frage"] == 4:
                e["frage"] = 5
        fehler = fehler_daten(d)
        self.assertTrue(any("nicht in" in x for x in fehler))
        self.assertTrue(any("Frage 4: kein Beleg" in x for x in fehler))

    # Quellenangaben (AK2)
    def test_unbekannte_id_auf_der_seite(self):
        kaputt = self.tausche('data-beleg="xia-review-wartung"', 'data-beleg="xia-review"')
        self.assertTrue(any("keinen Eintrag" in x for x in fehler_angaben(kaputt, self.daten)))

    def test_eintrag_fehlt_in_belege(self):
        d = copy.deepcopy(self.daten)
        d["offene_fragen"] = [e for e in d["offene_fragen"] if e.get("id") != "liu-schad-skills"]
        self.assertTrue(any("liu-schad-skills" in x and "keinen Eintrag" in x
                            for x in fehler_angaben(self.seite, d)))

    def test_abweichender_eintrag(self):
        for feld, wert in (("autoren", "Xia u. a."), ("jahr", 2025), ("arxiv", "2607.09903")):
            d = copy.deepcopy(self.daten)
            self.eigener(d, "xia-review-wartung")[feld] = wert
            with self.subTest(feld=feld):
                self.assertTrue(any("passt nicht" in x for x in fehler_angaben(self.seite, d)))

    def test_abweichender_seitentext(self):
        for alt, neu in (("Hamza, Siemon und Awan 2026", "Hamza u. a. 2026"),
                         ("Ye u. a. 2026, ", "Ye u. a. 2025, "),
                         ('href="https://arxiv.org/abs/2606.05647"', 'href="https://arxiv.org/abs/2606.05646"'),
                         (">arXiv:2602.06547</a>", ">arXiv:2602.06548</a>")):
            with self.subTest(alt=alt):
                self.assertTrue(fehler_angaben(self.tausche(alt, neu), self.daten))

    def test_angabe_in_falscher_frage(self):
        # Ye steht unter Frage 1; dieselbe Angabe unter Frage 2 hat dort keinen Eintrag.
        ye = self.angabe("ye-sabotage")
        kaputt = self.tausche("weil sie in jeder Sitzung mitlaufen", "weil sie (" + ye + ") in jeder Sitzung mitlaufen")
        self.assertTrue(fehler_angaben(kaputt, self.daten))

    def test_angabe_fehlt_auf_der_seite(self):
        kaputt = re.sub(r'<span data-beleg="zhang-regelzahl">(.*?)</span>', r"\1", self.seite, flags=re.S)
        fehler = fehler_angaben(kaputt, self.daten)
        self.assertTrue(any("zhang-regelzahl" in x and "0-mal" in x for x in fehler), fehler)
        self.assertTrue(any("außerhalb einer Quellenangabe" in x for x in fehler), fehler)

    def test_kennung_ohne_angabe(self):
        kaputt = self.tausche("kein Ursachennachweis.", "kein Ursachennachweis (arXiv:2601.00001).")
        self.assertTrue(any("außerhalb" in x for x in fehler_angaben(kaputt, self.daten)))

    # Aufbau
    def test_teil_fehlt_oder_vertauscht(self):
        kaputt = re.sub(r"\s*<p><strong>Fehlt:</strong>[^<]*</p>", "", self.seite, count=1)
        self.assertTrue(any("Teile" in x for x in fehler_aufbau(kaputt)))
        kaputt = self.seite.replace("<strong>Fehlt:</strong>", "<strong>Offen:</strong>", 1)
        self.assertTrue(any("Teile" in x for x in fehler_aufbau(kaputt)))

    def test_verweis_nur_bei_frage_1(self):
        verweis = VERWEIS.search(SECTION.findall(hauptteil(self.seite))[0][1]).group(0).strip()
        # Mit Link wie im frueheren Absatz: Auch dann ist die Ankuendigung kein Verweis.
        messen = ('<p><strong>Messen wollen wir:</strong> die Quote. Eine erste Gesamtzahl steht unter '
                  '<a href="/nachbesserungen">Wie oft bessern wir nach?</a>.</p>')
        # Frage 1: Verweis fehlt, Ankuendigung kehrt zurueck, Link fehlt, zweiter Absatz ohne Kennzeichnung.
        for neu in ("", messen, verweis.replace("/nachbesserungen", "/"), "<p>Text.</p>\n  " + verweis):
            with self.subTest(neu=neu):
                self.assertTrue(any("Frage 1" in x for x in fehler_aufbau(self.tausche(verweis, neu))))
        # Fragen 2 bis 4: Der Verweis ersetzt „Messen wollen wir“ dort nicht.
        absaetze = re.findall(r"<p><strong>Messen wollen wir:</strong>.*?</p>", self.seite, re.S)
        self.assertEqual(len(absaetze), 3)
        for nr, absatz in enumerate(absaetze, 2):
            with self.subTest(frage=nr):
                fehler = fehler_aufbau(self.tausche(absatz, verweis))
                self.assertTrue(any(f"Frage {nr}: Teile" in x for x in fehler), fehler)

    def test_frage_1_jede_aenderung_am_freigegebenen_text(self):
        verweis = VERWEIS.search(SECTION.findall(hauptteil(self.seite))[0][1]).group(0).strip()
        link = '<a href="/nachbesserungen">Wie oft bessern wir nach?</a>'
        kurz, ende = "behaupten aber keine Wirkung.", "einzelne Fälle von Hand zu untersuchen."
        for alt, neu, stelle in (
                [(ende, f"{ende} {satz}", "Verweis") for satz in SAETZE_OHNE_FREIGABE]
                + [(kurz, f"{kurz} {satz}", "Kurztext") for satz in SAETZE_OHNE_FREIGABE]
                + [(kurz, "behaupten aber keine Wirkung, bis ein eigener Vergleich vorliegt.", "Kurztext"),
                   (verweis, "<p>wie viele unserer Änderungen innerhalb einer festen Frist nachgebessert werden, "
                             f"getrennt nach Prüfweg. Eine erste Gesamtzahl steht unter {link}.</p>", "Verweis"),
                   (" Belastbar ist, " + ende, "", "Verweis")]):
            with self.subTest(neu=neu):
                fehler = fehler_aufbau(self.tausche(alt, neu))
                soll = f"Frage 1: {stelle} weicht vom freigegebenen Wortlaut ab"
                self.assertTrue(any(x.startswith(soll) for x in fehler), fehler)

    def test_kurz_mit_drei_saetzen(self):
        kaputt = self.tausche("Wir nennen deshalb keine.", "Wir nennen deshalb keine. Noch ein Satz.")
        self.assertTrue(any("Kurz hat 3" in x for x in fehler_aufbau(kaputt)))

    def test_quelle_unter_fehlt(self):
        ye = self.angabe("ye-sabotage")
        kaputt = self.tausche("Folgefehler verringert.", f"Folgefehler verringert ({ye}).")
        self.assertTrue(any("Quellenangabe unter Fehlt" in x for x in fehler_aufbau(kaputt)))

    def test_frage_fehlt(self):
        kaputt = re.sub(r'<section id="skills".*?</section>', "", self.seite, flags=re.S)
        self.assertTrue(any("Fragen" in x for x in fehler_aufbau(kaputt)))

    # Umfang
    def test_mehr_als_700_woerter(self):
        n = len(text(hauptteil(self.seite)).split())
        kaputt = self.tausche("</main>", "<p>" + "Wort " * (WORTE_MAX - n + 1) + "</p></main>")
        self.assertEqual(fehler_umfang(self.seite), [])
        self.assertTrue(fehler_umfang(kaputt))

    # Sprache
    def test_anrede_verbotswort_konformitaet(self):
        for satz in ("Wenn Sie prüfen, sehen Sie mehr.", "Prüfe deine Datei.", "Das hilft euch.",
                     "Das ist garantiert so.", "Die Prüfung ist konform.", "Das erfüllt ISO 42001.",
                     "Wir sind zertifiziert."):
            kaputt = self.tausche("Wir nennen deshalb keine.", "Wir nennen deshalb keine. " + satz)
            with self.subTest(satz=satz):
                self.assertTrue(fehler_sprache(kaputt))
        # „Sie“ am Satzanfang ist dritte Person, Wortteile sind erlaubt.
        kaputt = self.tausche("Wir nennen deshalb keine.", "Wir nennen deshalb keine. Sie fehlen. Sicherheitsprüfung, Normalfall.")
        self.assertEqual(fehler_sprache(kaputt), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
