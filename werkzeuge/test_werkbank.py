#!/usr/bin/env python3
"""Rot-Beweis für werkbank-check.py: grün gegen einen passenden Dateibaum, rot bei jeder Lücke.

Der Dateibaum ist eine Attrappe ohne Git (werkbank-check.py liest dann das Dateisystem); er bildet
den Stand von zfdw-ki-leitplanken nach, den index.html beschreibt. Jede Mutation entspricht einer
Drift, die der Abgleich fangen soll.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SITE = Path(__file__).resolve().parents[1]
CHECK = SITE / 'werkzeuge' / 'werkbank-check.py'


def baum(wurzel, seite):
    """Attrappe, die genau zur Seite passt."""
    pfade = set(re.findall(r'data-pfad="([^"]+)"', seite))
    pfade |= {f'methode/0{n}_m{n}.md' for n in range(2, 7)}  # Methoden ohne eigene Zeile
    zahl = {'zwölf': 12, 'fünf': 5, 'vier': 4}
    for art in ('vorlagen', 'commands'):
        wort = re.search(rf'data-anzahl="{art}">([^<\s]+)', seite)[1].strip().lower()
        pfade |= {f'{art}/datei{i}.md' for i in range(zahl[wort])} | {f'{art}/README.md'}
    pfade |= {'methode/README.md', 'hooks/tests/test-guard.sh', 'werkzeuge/tests/x.sh'}
    for pfad in pfade:
        ziel = wurzel / pfad
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text('x\n')


class WerkbankCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / 'leitplanken'
        self.seite = (SITE / 'index.html').read_text(encoding='utf-8')
        baum(self.repo, self.seite)

    def lauf(self, seite=None):
        html = Path(self.tmp.name) / 'index.html'
        html.write_text(seite if seite is not None else self.seite, encoding='utf-8')
        return subprocess.run([sys.executable, str(CHECK), str(self.repo), '--html', str(html)],
                              capture_output=True, text=True)

    def test_passender_baum_ist_gruen(self):
        aus = self.lauf()
        self.assertEqual(aus.returncode, 0, aus.stdout + aus.stderr)

    def test_neues_skript_ohne_zeile_ist_rot(self):
        for pfad in ('werkzeuge/neu.sh', 'hooks/neu.sh'):
            with self.subTest(pfad=pfad):
                (self.repo / pfad).write_text('x\n')
                aus = self.lauf()
                self.assertEqual(aus.returncode, 1)
                self.assertIn(f'fehlt auf der Seite: {pfad}', aus.stdout)
                (self.repo / pfad).unlink()

    def test_neue_methode_ist_rot(self):
        (self.repo / 'methode/13_neu.md').write_text('x\n')
        aus = self.lauf()
        self.assertEqual(aus.returncode, 1)
        self.assertIn('fehlt auf der Seite: methode/13_neu.md', aus.stdout)
        self.assertIn('Umfangszeile methode', aus.stdout)

    def test_entfernte_zeile_ist_rot(self):
        # Stand 24b129b: Methode 11 und 12 fehlten auf der Seite.
        seite = re.sub(r'\s*<tr data-pfad="methode/11_[^"]+">.*?</tr>', '', self.seite, flags=re.S)
        aus = self.lauf(seite)
        self.assertEqual(aus.returncode, 1)
        self.assertIn('fehlt auf der Seite: methode/11_Nahtstellen-Register.md', aus.stdout)

    def test_fehlende_zeile_methode_12_ist_rot(self):
        # Zeile auf der Seite entfernt, Datei im Repo vorhanden (nicht nur Datei aus der Attrappe).
        seite = re.sub(r'\s*<tr data-pfad="methode/12_[^"]+">.*?</tr>', '', self.seite, flags=re.S)
        self.assertNotEqual(seite, self.seite)
        aus = self.lauf(seite)
        self.assertEqual(aus.returncode, 1)
        self.assertIn('fehlt auf der Seite: methode/12_Lernschleife.md', aus.stdout)

    def test_verschwundene_datei_ist_rot(self):
        (self.repo / 'werkzeuge/changelog-sammeln.sh').unlink()
        aus = self.lauf()
        self.assertEqual(aus.returncode, 1)
        self.assertIn('nicht im Repo: werkzeuge/changelog-sammeln.sh', aus.stdout)

    def test_falsche_anzahl_ist_rot(self):
        # Stand vor diesem Abgleich: „vier Vorlagen“, im Repo fünf.
        seite = self.seite.replace('data-anzahl="vorlagen">fünf ', 'data-anzahl="vorlagen">vier ')
        aus = self.lauf(seite)
        self.assertEqual(aus.returncode, 1)
        self.assertIn('Umfangszeile vorlagen: Seite „vier“, Repo 5', aus.stdout)

    def test_fehlende_umfangszeile_ist_rot(self):
        seite = self.seite.replace('data-anzahl="commands"', 'data-x="commands"')
        aus = self.lauf(seite)
        self.assertEqual(aus.returncode, 1)
        self.assertIn('data-anzahl="commands" 0-mal', aus.stdout)

    def test_ohne_repo_keine_aussage(self):
        aus = subprocess.run([sys.executable, str(CHECK), str(Path(self.tmp.name) / 'fehlt')],
                             capture_output=True, text=True)
        self.assertEqual(aus.returncode, 2)


if __name__ == '__main__':
    unittest.main()
