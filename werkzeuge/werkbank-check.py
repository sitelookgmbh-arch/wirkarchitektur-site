#!/usr/bin/env python3
"""werkbank-check.py — Werkbank auf index.html gegen den Dateibaum von zfdw-ki-leitplanken.

Die Werkbank-Tabelle nennt, was das Methoden-Repo anbietet. Ohne Abgleich fehlen neue Dateien
still (Stand 24b129b: Methode 11, 12 und changelog-sammeln.sh fehlten). Geprüft wird:

  - Jedes Skript unter werkzeuge/*.sh und hooks/*.sh und jede Methode ab 07
    (methode/NN_*.md, NN >= 07) hat eine Zeile mit data-pfad="<pfad>".
  - Jeder data-pfad der Seite existiert im Repo.
  - Die Zahlwörter in der Umfangszeile (data-anzahl="methode|vorlagen|commands") stimmen mit
    methode/NN_*.md, vorlagen/* und commands/* (ohne README.md) überein.

Aufruf:  werkzeuge/werkbank-check.py [PFAD-ZUM-METHODEN-REPO] [--html DATEI]
         Standard: ../zfdw-ki-leitplanken
Rückgabe: 0 = stimmt, 1 = Abweichung, 2 = Messung nicht möglich.
"""
import os
from pathlib import Path
import re
import subprocess
import sys

ZAHLWORT = {'eins': 1, 'ein': 1, 'eine': 1, 'zwei': 2, 'drei': 3, 'vier': 4, 'fünf': 5, 'sechs': 6,
            'sieben': 7, 'acht': 8, 'neun': 9, 'zehn': 10, 'elf': 11, 'zwölf': 12, 'dreizehn': 13,
            'vierzehn': 14, 'fünfzehn': 15, 'sechzehn': 16, 'siebzehn': 17, 'achtzehn': 18,
            'neunzehn': 19, 'zwanzig': 20}
METHODEN_VOLL_AB = 7


def dateien(repo):
    """Versionierte Dateien (git ls-tree am HEAD); ohne Git der Dateibaum."""
    if (repo / '.git').exists():
        aus = subprocess.run(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only', 'HEAD'],
                             capture_output=True, text=True)
        if aus.returncode:
            raise RuntimeError('git ls-tree fehlgeschlagen: ' + aus.stderr.strip())
        return set(aus.stdout.splitlines())
    return {str(p.relative_to(repo)) for p in repo.rglob('*') if p.is_file()}


def pruefen(repo, html):
    baum = dateien(repo)
    seite = html.read_text(encoding='utf-8')
    fehler = []
    pfade = set(re.findall(r'data-pfad="([^"]+)"', seite))
    soll = {d for d in baum if re.fullmatch(r'(werkzeuge|hooks)/[^/]+\.sh', d)}
    soll |= {d for d in baum
             if (m := re.fullmatch(r'methode/(\d\d)_[^/]+\.md', d)) and int(m[1]) >= METHODEN_VOLL_AB}
    for pfad in sorted(soll - pfade):
        fehler.append(f'fehlt auf der Seite: {pfad}')
    for pfad in sorted(pfade - baum):
        fehler.append(f'nicht im Repo: {pfad}')
    ist = {
        'methode': len([d for d in baum if re.fullmatch(r'methode/\d\d_[^/]+\.md', d)]),
        'vorlagen': len([d for d in baum if re.fullmatch(r'vorlagen/[^/]+', d) and not d.endswith('/README.md')]),
        'commands': len([d for d in baum if re.fullmatch(r'commands/[^/]+', d) and not d.endswith('/README.md')]),
    }
    for art, zahl in ist.items():
        treffer = re.findall(rf'data-anzahl="{art}">([^<\s]+)', seite)
        if len(treffer) != 1:
            fehler.append(f'Umfangszeile: data-anzahl="{art}" {len(treffer)}-mal statt einmal')
            continue
        wort = treffer[0].strip().lower()
        if ZAHLWORT.get(wort) != zahl:
            fehler.append(f'Umfangszeile {art}: Seite „{treffer[0].strip()}“, Repo {zahl}')
    return fehler, len(soll), ist


def main(argv):
    site = Path(__file__).resolve().parents[1]
    html = site / 'index.html'
    repo = None
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == '--html':
            html = Path(args.pop(0))
        else:
            repo = Path(arg)
    repo = repo or site.parent / 'zfdw-ki-leitplanken'
    if not repo.is_dir():
        print(f'Abbruch: kein Methoden-Repo unter {repo}', file=sys.stderr)
        return 2
    try:
        fehler, soll, ist = pruefen(repo.resolve(), html)
    except (OSError, RuntimeError) as exc:
        print(f'Abbruch: {exc}', file=sys.stderr)
        return 2
    for zeile in fehler:
        print('  FALSCH  ' + zeile)
    if fehler:
        return 1
    print(f'Werkbank passt zum Repo ({soll} Pfade mit eigener Zeile; Methoden {ist["methode"]}, '
          f'Vorlagen {ist["vorlagen"]}, Commands {ist["commands"]}).')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
