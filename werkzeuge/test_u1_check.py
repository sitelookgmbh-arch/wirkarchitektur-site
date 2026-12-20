#!/usr/bin/env python3
"""Rot-Beweis fuer werkzeuge/u1-check.py mit einem kuenstlichen Methoden-Repo.

Jeder Fall veraendert eine Kopie der Seite oder des Berichts und muss rot werden; die
unveraenderte Kopie muss gruen sein. Nur Standardbibliothek und git.

Aufruf:  python3 werkzeuge/test_u1_check.py
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

SITE = pathlib.Path(__file__).resolve().parent.parent
CHECK = SITE / "werkzeuge" / "u1-check.py"
U1 = "untersuchungen/u1-guard-haertung"
GITENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
              GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@example.invalid",
              GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@example.invalid")

AUSWERTUNG = """# U1 Auswertung
runden = 18
befunde = 72
kappa_k1_k8 = 0.74
runden_mit_positivliste = C2 C3 C4
mutantenkurve = Basis:17+0 A4:24+0 A5:19+0 Merge#26:48+5
gegenfall_A6-C1_@aaa = Exit 0 (ok, git: gestagt)
gegenfall_A6-C2_@aaa = Exit 0 (ok, git: gestagt)
"""
BERICHT = "Schwellen: unter 0,667 verwerfen, ab 0,8 zuverlaessig.\n"
SEITE = """<html><body><section id="u1" data-u1-stand="{stand}">
<p>Wir haben <span data-u1="runden">18</span> Runden mit <span data-u1="befunde">72</span>
Befunden, κ = <span data-u1="kappa_k1_k8">0,74</span>, in
<span data-u1="runden_mit_positivliste#">3</span> Runden. K1∪K3 und A5 sind Bezeichner,
<code>61081a3</code> ein Commit. Schwelle <span data-u1-bericht="0,667">0,667</span>.
Exit <span data-u1="gegenfall_A6-*_@aaa:exit">0</span>; Kurve
<span data-u1="mutantenkurve@anfang">17</span> bis <span data-u1="mutantenkurve@ende">48 + 5</span>,
bei A5 <span data-u1="mutantenkurve@A4">24</span> auf <span data-u1="mutantenkurve@A5">19</span>.</p>
</section></body></html>
"""


def git(*args, cwd):
    r = subprocess.run(["git", *args], cwd=cwd, env=GITENV, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class U1Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.repo = base / "leitplanken"
        self.repo.mkdir()
        git("init", "-q", "-b", "main", cwd=self.repo)
        (self.repo / "README.md").write_text("basis\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-qm", "basis", cwd=self.repo)
        git("switch", "-q", "-c", "feat/u1", cwd=self.repo)
        self.schreibe(AUSWERTUNG, BERICHT)
        self.stand = git("rev-parse", "HEAD", cwd=self.repo)
        self.html = base / "index.html"
        self.html.write_text(SEITE.format(stand=self.stand), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def schreibe(self, auswertung, bericht):
        d = self.repo / U1 / "ergebnisse"
        d.mkdir(parents=True, exist_ok=True)
        (d / "auswertung.txt").write_text(auswertung, encoding="utf-8")
        (self.repo / U1 / "README.md").write_text(bericht, encoding="utf-8")
        git("add", "-A", cwd=self.repo)
        git("commit", "-qm", "u1", cwd=self.repo)

    def lauf(self, *extra, html=None):
        return subprocess.run([sys.executable, str(CHECK), str(self.repo), "--html", str(html or self.html), *extra],
                              capture_output=True, text=True)

    def seite(self, alt, neu):
        t = self.html.read_text(encoding="utf-8")
        self.assertIn(alt, t)
        p = self.html.with_name("rot.html")
        p.write_text(t.replace(alt, neu, 1), encoding="utf-8")
        return p

    def test_gruen(self):
        r = self.lauf()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_rot_bei_falschem_wert(self):
        faelle = {
            "Zahl": ('data-u1="befunde">72<', 'data-u1="befunde">73<'),
            "Komma": ('data-u1="kappa_k1_k8">0,74<', 'data-u1="kappa_k1_k8">0,75<'),
            "Anzahl": ('data-u1="runden_mit_positivliste#">3<', 'data-u1="runden_mit_positivliste#">7<'),
            "Exit": ('_@aaa:exit">0<', '_@aaa:exit">2<'),
            "Kurve Ende": ('mutantenkurve@ende">48 + 5<', 'mutantenkurve@ende">48 + 6<'),
            "Kurve Punkt": ('mutantenkurve@A5">19<', 'mutantenkurve@A5">24<'),
            "unbekannter Schluessel": ('data-u1="runden"', 'data-u1="runden_gibt_es_nicht"'),
            "Berichtstext": ('data-u1-bericht="0,667">0,667<', 'data-u1-bericht="0,666">0,666<'),
        }
        for name, (alt, neu) in faelle.items():
            with self.subTest(name):
                r = self.lauf(html=self.seite(alt, neu))
                self.assertEqual(r.returncode, 1, r.stdout)

    def test_rot_bei_zahl_ohne_pruefung(self):
        r = self.lauf(html=self.seite("Befunden,", "Befunden (davon 5 neu),"))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("Zahl ohne Pruefung", r.stdout)

    def test_rot_bei_uneinheitlichen_gegenfaellen(self):
        self.schreibe(AUSWERTUNG.replace("C2_@aaa = Exit 0", "C2_@aaa = Exit 2"), BERICHT)
        stand = git("rev-parse", "HEAD", cwd=self.repo)
        r = self.lauf(html=self.seite(self.stand, stand))
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_abbruch_ohne_stand_oder_bericht(self):
        r = self.lauf(html=self.seite(self.stand, "0" * 40))
        self.assertEqual(r.returncode, 2, r.stdout)
        r = self.lauf(html=self.seite(f' data-u1-stand="{self.stand}"', ""))
        self.assertEqual(r.returncode, 2, r.stdout)

    def test_auf_main_erst_nach_merge(self):
        r = self.lauf("--auf-main")
        self.assertEqual(r.returncode, 1, r.stdout)
        git("switch", "-q", "main", cwd=self.repo)
        git("merge", "-q", "--ff-only", "feat/u1", cwd=self.repo)
        r = self.lauf("--auf-main")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_leerelemente_beenden_den_abschnitt_nicht(self):
        # B2: <br> (auch <br/>, <img>) im Abschnitt; danach ein Abschnitt mit fremden Zahlen.
        t = self.html.read_text(encoding="utf-8")
        for leer in ("<br>", "<br/>", '<img alt="">'):
            with self.subTest(leer):
                p = self.html.with_name("leer.html")
                p.write_text(t.replace("<p>Wir haben", f"<p>Nachweis{leer}Wir haben", 1)
                             .replace("</section></body>", "</section><section><p>Seit 2026 sind es 99 Fälle.</p></section></body>"),
                             encoding="utf-8")
                r = self.lauf(html=p)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("99", zahlenzeilen(r.stdout))

    def test_ausgelassene_endtags_und_verschachtelte_section(self):
        # Fixrunde 2: Die Grenze von #u1 bestimmen nur section-Tags. Danach ein Abschnitt mit einer
        # fremden Zahl, die nicht erfasst werden darf.
        t = self.html.read_text(encoding="utf-8")
        folge = "</section><section><p>Seit 2026 sind es 99 Fälle.</p></section></body>"
        faelle = {
            "offenes p": ("</section></body>", "<p>Nachsatz ohne Ende" + folge),
            "offenes li": ("</section></body>", "<ul><li>Punkt ohne Ende</ul>" + folge.replace("</section><section>", "</section><section>", 1)),
            "offenes li vor Ende": ("</section></body>", "<ul><li>Punkt ohne Ende" + folge),
            "verschachtelte section": ("</section></body>", "<section><p>innen</p></section>" + folge),
        }
        for name, (alt, neu) in faelle.items():
            with self.subTest(name):
                p = self.html.with_name("grenze.html")
                p.write_text(t.replace(alt, neu, 1), encoding="utf-8")
                r = self.lauf(html=p)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertNotIn("99", zahlenzeilen(r.stdout))

    def test_kennung_in_der_kopfzeile_ist_kein_treffer(self):
        # Die Kopfzeile nennt die Commit-Kennung des Test-Repos; sie ist zufaellig und darf
        # die Pruefung auf fremde Zahlen nicht ausloesen. Fest vorgegeben, nicht vom Zufall abhaengig.
        kopf = "U1-Zahlen auf leer.html gegen zfdw-ki-leitplanken @ b899548:\n"
        zeilen = "  ok      befunde                                    72\n"
        self.assertIn("99", kopf + zeilen, "Probe wertlos: Kennung ohne 99")
        self.assertNotIn("99", zahlenzeilen(kopf + zeilen))
        # Gegenprobe: Eine 99 in einer Zahlenzeile bleibt ein Treffer.
        self.assertIn("99", zahlenzeilen(kopf + "  FALSCH  Zahl ohne Pruefung im Abschnitt: 99\n"))
        self.assertIn("99", zahlenzeilen(kopf + "  ok      befunde                                    99\n"))

    def test_graft_aus_der_umgebung_wirkt_nicht(self):
        # B1: GIT_GRAFT_FILE haengt den Stand unter main; --auf-main muss trotzdem nein sagen.
        git("switch", "-q", "main", cwd=self.repo)
        (self.repo / "anderes").write_text("x\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-qm", "main weiter", cwd=self.repo)
        kopf = git("rev-parse", "HEAD", cwd=self.repo)
        eltern = git("rev-parse", "HEAD~1", cwd=self.repo)
        graft = pathlib.Path(self.tmp.name) / "grafts"
        graft.write_text(f"{kopf} {eltern} {self.stand}\n")
        probe = subprocess.run(["git", "-C", str(self.repo), "merge-base", "--is-ancestor", self.stand, "main"],
                               env=dict(GITENV, GIT_GRAFT_FILE=str(graft)), capture_output=True)
        self.assertEqual(probe.returncode, 0, "Graft wirkt in git nicht: Probe wertlos")
        r = subprocess.run([sys.executable, str(CHECK), str(self.repo), "--html", str(self.html), "--auf-main"],
                           capture_output=True, text=True, env=dict(os.environ, GIT_GRAFT_FILE=str(graft)))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("liegt auf main: nein", r.stdout)

    def test_umgeschriebene_abstammung_wird_abgewiesen(self):
        # B1: info/grafts oder refs/replace im Repo -> Abbruch mit Meldung (Rueckgabe 2).
        grafts = self.repo / ".git" / "info" / "grafts"
        grafts.parent.mkdir(exist_ok=True)
        grafts.write_text(f"{self.stand}\n")
        r = self.lauf("--auf-main")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("Graft-Datei", r.stdout)
        grafts.unlink()
        basis = git("rev-parse", "main", cwd=self.repo)
        git("update-ref", f"refs/replace/{basis}", self.stand, cwd=self.repo)
        r = self.lauf("--auf-main")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("refs/replace", r.stdout)

    def test_echte_seite_hat_markierte_u1_zahlen(self):
        text = (SITE / "index.html").read_text(encoding="utf-8")
        abschnitt = re.search(r'<section id="u1".*?</section>', text, re.S)
        self.assertIsNotNone(abschnitt)
        self.assertGreaterEqual(abschnitt.group(0).count("data-u1="), 10)

    def test_klonblock_und_links_auf_dem_u1_stand(self):
        """Der Wiederholungsblock checkt genau data-u1-stand aus; Repo-Links in #u1 zeigen dorthin."""
        text = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertEqual(stand_abweichungen(text), [])
        # Rot-Beweis an derselben Seite: anderer Checkout-SHA, fehlender Checkout, alter Link.
        stand = re.search(r'data-u1-stand="([0-9a-f]{40})"', text).group(1)
        anders = "0" * 40
        self.assertTrue(stand_abweichungen(text.replace(f"git checkout {stand}", f"git checkout {anders}")))
        self.assertTrue(stand_abweichungen(re.sub(r"\$ git checkout [0-9a-f]{40}\n", "", text)))
        self.assertTrue(stand_abweichungen(text.replace(f"/tree/{stand}/", f"/tree/{anders}/", 1)))

    def test_einstieg_ohne_einzigen_teil(self):
        text = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("einzige Teil", text)


def zahlenzeilen(ausgabe):
    """Die Zahlenzeilen der Ausgabe von u1-check.py, ohne die Kopfzeile mit der Commit-Kennung.

    Zahlenzeilen sind eingerueckt; die Kopfzeile „U1-Zahlen auf … @ <Kennung>:“ nicht. Die
    eingerueckte Zeile „Stand <Kennung> liegt auf …“ (nur mit --auf-main) zaehlt ebenfalls nicht.
    """
    return "\n".join(z for z in ausgabe.splitlines()
                     if z.startswith("  ") and not re.match(r"\s+\S+\s+Stand [0-9a-f]{7} liegt auf ", z))


def stand_abweichungen(text):
    """Abweichungen zwischen data-u1-stand, git checkout im Klonblock und Repo-Links in #u1."""
    abschnitt = re.search(r'<section id="u1" data-u1-stand="([0-9a-f]{40})".*?</section>', text, re.S)
    if not abschnitt:
        return ["section#u1 mit data-u1-stand fehlt"]
    stand, body = abschnitt.group(1), abschnitt.group(0)
    fehler = []
    checkouts = re.findall(r"git checkout ([0-9a-f]{7,40})", body)
    if checkouts != [stand]:
        fehler.append(f"Klonblock: git checkout {checkouts} statt [{stand}]")
    for sha in re.findall(r"zfdw-ki-leitplanken/(?:tree|blob)/([0-9a-f]{7,40})/", body):
        if sha != stand:
            fehler.append(f"Link auf {sha} statt {stand}")
    return fehler


if __name__ == "__main__":
    unittest.main(verbosity=2)
