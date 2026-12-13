#!/usr/bin/env python3
"""U1-Zahlen der Startseite gegen den Bericht im Methoden-Repo pruefen.

Der Abschnitt <section id="u1" data-u1-stand="SHA"> nennt Zahlen aus der Untersuchung U1 in
zfdw-ki-leitplanken. Jede Zahl steht in einem Element mit
  data-u1="SCHLUESSEL"        Wert aus ergebnisse/auswertung.txt am Stand SHA, oder
  data-u1-bericht="TEXT"      Text, der woertlich im Bericht (README.md) am Stand SHA steht.
Ziffern im Abschnitt ausserhalb solcher Elemente, ausserhalb von <code> und ausserhalb von
Bezeichnern (K1, A5, K1∪K3, K4–K7, U1) sind ein Fehler: Jede Zahl braucht ihre Pruefung.
Grenzen: Attributwerte (alt, title, value) und Text in <code> prueft das Werkzeug nicht;
data-u1-bericht belegt nur, dass der Text irgendwo im Bericht steht, nicht an welcher Stelle.

Schluessel-Formen fuer data-u1:
  name           Wert der Zeile "name = wert" ("0.74" gilt als "0,74")
  name#          Anzahl der durch Leerzeichen getrennten Eintraege des Werts
  name:exit      die Zahl aus "Exit N ..."; * im Namen: alle passenden Zeilen muessen gleich sein
  mutantenkurve@anfang | @ende | @PUNKT
                 Guard-Mutanten am ersten Punkt, "G + W" am letzten Punkt, Guard-Mutanten an PUNKT

Aufruf:  python3 werkzeuge/u1-check.py [PFAD-ZUM-METHODEN-REPO] [--html DATEI] [--auf-main]
         Standard: ../zfdw-ki-leitplanken
  --auf-main   zusaetzlich verlangen, dass der Stand auf origin/main (bzw. main) liegt
Rueckgabe: 0 = alles stimmt, 1 = Abweichung, 2 = Messung nicht moeglich.
"""
import fnmatch
import html.parser
import os
import pathlib
import re
import subprocess
import sys

SITE = pathlib.Path(__file__).resolve().parent.parent
U1 = "untersuchungen/u1-guard-haertung"
BEZEICHNER = re.compile(r"K\d(?:[–-]K\d)?|K1∪K3|\b[ABC]\d(?:[–-][ABC]\d)?\b|\bU1\b")


# HTML-Leerelemente haben kein Ende-Tag; sie duerfen die Tiefe nicht veraendern (sonst endet #u1 nie).
LEER = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
        "source", "track", "wbr"}


class Abschnitt(html.parser.HTMLParser):
    """Sammelt im Abschnitt #u1: Stand, markierte Zahlen und freien Text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tiefe = 0          # >0: innerhalb von section#u1
        self.stand = None
        self.marken = []        # (art, schluessel, text)
        self.offen = []         # Stapel offener Marken: [art, schluessel, text, tiefe]
        self.code = 0
        self.frei = []
        # Grenze von #u1: nur Tags mit dem Namen des oeffnenden Elements zaehlen (verschachtelte
        # section mit). Ausgelassene Endtags (p, li, td …) und Leerelemente verschieben sie nicht.
        self.name = None
        self.gleich = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.tiefe == 0:
            if tag == "section" and a.get("id") == "u1":
                self.tiefe = 1
                self.name, self.gleich = tag, 1
                self.stand = a.get("data-u1-stand")
            return
        if tag in LEER:
            return
        if tag == self.name:
            self.gleich += 1
        self.tiefe += 1
        if tag == "code":
            self.code += 1
        if "data-u1" in a:
            self.offen.append(["data-u1", a["data-u1"], "", self.tiefe])
        elif "data-u1-bericht" in a:
            self.offen.append(["data-u1-bericht", a["data-u1-bericht"], "", self.tiefe])

    def handle_startendtag(self, tag, attrs):
        # <x/>: Leerelemente zaehlen nicht, andere wie Start + Ende.
        self.handle_starttag(tag, attrs)
        if tag not in LEER:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.tiefe == 0 or tag in LEER:
            return
        if tag == self.name:
            self.gleich -= 1
            if self.gleich == 0:
                # Ende von #u1, gleich wie viele innere Tags offen geblieben sind.
                self.tiefe, self.offen, self.code = 0, [], 0
                return
        if self.offen and self.offen[-1][3] == self.tiefe:
            art, schluessel, text, _ = self.offen.pop()
            self.marken.append((art, schluessel, " ".join(text.split())))
        if tag == "code":
            self.code -= 1
        self.tiefe -= 1

    def handle_data(self, data):
        if self.tiefe == 0:
            return
        if self.offen:
            self.offen[-1][2] += data
        elif not self.code:
            self.frei.append(data)


def git(repo, *args):
    """Git im Methoden-Repo mit bereinigter Umgebung: Kein GIT_* aus dem Aufrufer (z. B.
    GIT_GRAFT_FILE, GIT_DIR, GIT_OBJECT_DIRECTORY) lenkt Abstammung oder Inhalte um; Ersatzobjekte
    (refs/replace) gelten nicht."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    return subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                          capture_output=True, text=True, env=env)


def umgeschrieben(repo):
    """Grund, wenn das Repo Abstammung umschreibt (info/grafts, refs/replace); sonst None.
    GIT_NO_REPLACE_OBJECTS schaltet Grafts nicht ab (gemessen mit git 2.50), deshalb abweisen."""
    pfad = git(repo, "rev-parse", "--git-path", "info/grafts")
    if pfad.returncode:
        return "Git-Verzeichnis nicht lesbar"
    grafts = pathlib.Path(pfad.stdout.strip())
    if not grafts.is_absolute():
        grafts = pathlib.Path(repo) / grafts
    if grafts.exists():
        return f"Graft-Datei vorhanden ({grafts})"
    ersatz = git(repo, "for-each-ref", "--count=1", "--format=%(refname)", "refs/replace/")
    if ersatz.returncode or ersatz.stdout.strip():
        return "Ersatzobjekte (refs/replace) vorhanden"
    return None


def git_show(repo, stand, pfad):
    r = git(repo, "show", f"{stand}:{pfad}")
    return r.stdout if r.returncode == 0 else None


def kennzahlen(text):
    werte = {}
    for z in text.splitlines():
        if " = " in z and not z.startswith("#"):
            k, v = z.split(" = ", 1)
            werte[k] = v
    return werte


def de(x):
    return x.replace(".", ",")


def soll(schluessel, k):
    """Sollwert fuer einen data-u1-Schluessel; None = Schluessel unbekannt."""
    if schluessel.startswith("mutantenkurve@"):
        punkte = [p.split(":", 1) for p in k.get("mutantenkurve", "").split()]
        if not punkte:
            return None
        wo = schluessel.split("@", 1)[1]
        if wo == "anfang":
            return punkte[0][1].split("+")[0]
        if wo == "ende":
            g, w = punkte[-1][1].split("+")
            return f"{g} + {w}"
        treffer = [w for p, w in punkte if p == wo]
        return treffer[0].split("+")[0] if treffer else None
    if schluessel.endswith("#"):
        v = k.get(schluessel[:-1])
        return None if v is None else str(len(v.split()))
    if schluessel.endswith(":exit"):
        muster = schluessel[:-5]
        werte = {re.match(r"Exit (\d+)", v).group(1) for n, v in k.items()
                 if fnmatch.fnmatchcase(n, muster) and re.match(r"Exit \d+", v)}
        if len(werte) != 1:
            return None if not werte else f"uneinheitlich {sorted(werte)}"
        return werte.pop()
    v = k.get(schluessel)
    return None if v is None else de(v)


def auf_main(repo, stand):
    for ref in ("origin/main", "main"):
        if git(repo, "rev-parse", "--verify", "-q", ref).returncode == 0:
            return git(repo, "merge-base", "--is-ancestor", stand, ref).returncode == 0, ref
    return False, "(kein main)"


def main(argv):
    repo, html, main_pflicht = None, SITE / "index.html", False
    args = argv[1:]
    while args:
        a = args.pop(0)
        if a == "--html":
            html = pathlib.Path(args.pop(0))
        elif a == "--auf-main":
            main_pflicht = True
        else:
            repo = pathlib.Path(a)
    repo = repo or SITE.parent / "zfdw-ki-leitplanken"

    p = Abschnitt()
    p.feed(html.read_text(encoding="utf-8"))
    if not p.stand or not re.fullmatch(r"[0-9a-f]{40}", p.stand):
        print("Abbruch: section#u1 mit data-u1-stand (40 Hex) fehlt.")
        return 2
    grund = umgeschrieben(repo)
    if grund:
        print(f"Abbruch: Methoden-Repo {repo} schreibt Abstammung um: {grund}.")
        return 2
    auswertung = git_show(repo, p.stand, f"{U1}/ergebnisse/auswertung.txt")
    bericht = git_show(repo, p.stand, f"{U1}/README.md")
    if auswertung is None or bericht is None:
        print(f"Abbruch: Stand {p.stand[:7]} oder U1-Bericht im Methoden-Repo {repo} nicht lesbar.")
        return 2
    k = kennzahlen(auswertung)
    bericht_flach = " ".join(bericht.split())
    fehler = 0
    print(f"U1-Zahlen auf {html.name} gegen zfdw-ki-leitplanken @ {p.stand[:7]}:")
    if not p.marken:
        print("  FALSCH  keine markierte Zahl im Abschnitt")
        fehler = 1
    for art, schluessel, text in p.marken:
        if art == "data-u1":
            s = soll(schluessel, k)
            ok = s is not None and text == s
            zeile = f"Seite: {text}, Auswertung: {s if s is not None else '(Schluessel fehlt)'}"
        else:
            ok = text == schluessel and schluessel in bericht_flach
            zeile = f"Seite: {text}, im Bericht: {'ja' if schluessel in bericht_flach else 'nein'}"
        print(f"  {'ok    ' if ok else 'FALSCH'}  {schluessel:<42} {text if ok else zeile}")
        fehler |= 0 if ok else 1
    frei = BEZEICHNER.sub("", " ".join(p.frei))
    ungeprueft = re.findall(r"\S*\d\S*", frei)
    for z in ungeprueft:
        print(f"  FALSCH  Zahl ohne Pruefung im Abschnitt: {z}")
        fehler = 1
    if main_pflicht:
        drauf, ref = auf_main(repo, p.stand)
        print(f"  {'ok    ' if drauf else 'FALSCH'}  Stand {p.stand[:7]} liegt auf {ref}" + ("" if drauf else ": nein"))
        fehler |= 0 if drauf else 1
    return fehler


if __name__ == "__main__":
    sys.exit(main(sys.argv))
