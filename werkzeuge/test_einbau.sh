#!/usr/bin/env bash
# test_einbau.sh — Den Einbaublock der Startseite ausfuehren, statt ihn nur zu lesen
#
# Der Block steht nur in index.html und wird von dort gezogen, nicht abgeschrieben. Er laeuft in
# Wegwerf-Ordnern, unter bash und so, wie er eingefuegt wird: im interaktiven zsh, das "#"
# NICHT als Kommentar liest. Ersetzt werden nur drei Dinge: der Ordner /tmp/leitplanken,
# git clone (kopiert den Checkout) und brew (schreibt seine Argumente auf).
#
# Geprueft wird: leeres Projekt (alles angelegt), jede Zieldatei schon vorhanden (keine veraendert,
# jede gemeldet), teilweise vorhanden (Rest angelegt, toter Symlink bleibt), Projektordner fehlt und
# Klon scheitert (nichts angelegt).
#
# Aufruf:  werkzeuge/test_einbau.sh [--html DATEI] [PFAD-ZUM-METHODEN-REPO]
# Rueckgabe: 0 = alles stimmt, 1 = Abweichung, 2 = Pruefung nicht moeglich.

set -uo pipefail
site="$(cd "$(dirname "$0")/.." && pwd)"
html="$site/index.html" methoden="$site/../zfdw-ki-leitplanken"
while [ $# -gt 0 ]; do
  case "$1" in
    --html) html="$2"; shift 2 ;;
    *)      methoden="$1"; shift ;;
  esac
done
abbruch() { echo "Abbruch: $1" >&2; exit 2; }
[ -f "$methoden/hooks/settings.json.vorlage" ] || abbruch "kein Methoden-Repo unter $methoden"
command -v zsh >/dev/null || abbruch "zsh fehlt"
methoden="$(cd "$methoden" && pwd)"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fehler=0

python3 - "$html" "$tmp/leitplanken" > "$tmp/block" <<'PY' || abbruch "Einbaublock nicht eindeutig gefunden"
import html, re, sys
bloecke = [b for b in re.findall(r"<pre><code>(.*?)</code></pre>", open(sys.argv[1], encoding="utf-8").read(), re.S)
           if b.startswith("L=/tmp/leitplanken\n")]
if len(bloecke) != 1:
    sys.exit(1)
print(html.unescape(bloecke[0]).replace("L=/tmp/leitplanken\n", f"L={sys.argv[2]}\n"))
PY

mkdir "$tmp/bin"
cat > "$tmp/bin/git" <<EOF
#!/bin/sh
[ "\$1" = clone ] || exit 97
[ -e "\$3" ] && { echo "fatal: destination path '\$3' already exists" >&2; exit 128; }
mkdir -p "\$3" && cp -R "$methoden/hooks" "\$3/hooks"
EOF
cat > "$tmp/bin/brew" <<EOF
#!/bin/sh
echo "\$*" >> "$tmp/brew"
EOF
chmod +x "$tmp/bin/git" "$tmp/bin/brew"

# Quelle im Methoden-Repo und Ziel im Projekt
ziele="guard-geschuetzte-daten.sh .claude/hooks/guard-geschuetzte-daten.sh
stop-git-status.sh .claude/hooks/stop-git-status.sh
settings.json.vorlage .claude/settings.json
geschuetzte-pfade.vorlage .claude/geschuetzte-pfade
pre-commit.vorlage .git/hooks/pre-commit
pre-merge-commit.vorlage .git/hooks/pre-merge-commit
gitleaks.toml.vorlage .gitleaks.toml"

melde() {  # Bezeichnung, Abweichungen (leer = ok)
  if [ -z "$2" ]; then printf '  ok    %s\n' "$1"
  else printf '  FEHL  %s:%s\n' "$1" "$2"; fehler=1; fi
}
neues_projekt() { rm -rf "$tmp/arbeit" "$tmp/leitplanken" "$tmp/brew"; mkdir -p "$tmp/arbeit/dein-repo/.git/hooks"; }
einbau() {  # Shell; fuehrt den Block im Ordner ueber dein-repo aus
  case "$1" in
    bash) (cd "$tmp/arbeit" && PATH="$tmp/bin:$PATH" bash) ;;
    zsh)  (cd "$tmp/arbeit" && PATH="$tmp/bin:$PATH" zsh -f -i) ;;
  esac < "$tmp/block" > "$tmp/aus" 2>&1
}
gleich_vorlage() { cmp -s "$methoden/hooks/$1" "$tmp/arbeit/dein-repo/$2"; }

for shell in bash zsh; do
  echo "Einbaublock unter $shell:"

  neues_projekt; einbau "$shell"; ab=""
  while read -r quelle ziel; do
    gleich_vorlage "$quelle" "$ziel" || ab="$ab $ziel fehlt;"
    case "$ziel" in
      *.sh|.git/*) [ -x "$tmp/arbeit/dein-repo/$ziel" ] || ab="$ab $ziel nicht ausfuehrbar;" ;;
    esac
  done <<< "$ziele"
  grep -q "VORHANDEN, nicht kopiert: [.]" "$tmp/aus" && ab="$ab meldet vorhandene Datei;"
  [ "$(cat "$tmp/brew" 2>/dev/null)" = "install gitleaks" ] || ab="$ab brew bekommt \"$(cat "$tmp/brew" 2>/dev/null)\";"
  grep -qE 'command not found|parse error|syntax error' "$tmp/aus" && ab="$ab Fehlermeldung der Shell;"
  melde "leeres Projekt: alles angelegt, keine Fehlermeldung" "$ab"

  neues_projekt; mkdir -p "$tmp/arbeit/dein-repo/.claude/hooks"; ab=""
  while read -r _ ziel; do echo "eigener Inhalt $ziel" > "$tmp/arbeit/dein-repo/$ziel"; done <<< "$ziele"
  einbau "$shell"
  while read -r _ ziel; do
    [ "$(cat "$tmp/arbeit/dein-repo/$ziel")" = "eigener Inhalt $ziel" ] || ab="$ab $ziel ueberschrieben;"
    grep -qF "VORHANDEN, nicht kopiert: $ziel" "$tmp/aus" || ab="$ab $ziel nicht gemeldet;"
  done <<< "$ziele"
  melde "vorhandene Dateien: keine veraendert, jede gemeldet" "$ab"

  neues_projekt; mkdir -p "$tmp/arbeit/dein-repo/.claude"; ab=""
  echo "eigen" > "$tmp/arbeit/dein-repo/.claude/settings.json"
  ln -s "$tmp/arbeit/fremdes-ziel" "$tmp/arbeit/dein-repo/.gitleaks.toml"
  einbau "$shell"
  while read -r quelle ziel; do
    case "$ziel" in
      .claude/settings.json) [ "$(cat "$tmp/arbeit/dein-repo/$ziel")" = eigen ] || ab="$ab $ziel ueberschrieben;" ;;
      .gitleaks.toml) [ -e "$tmp/arbeit/fremdes-ziel" ] && ab="$ab durch den Symlink geschrieben;" ;;
      *) gleich_vorlage "$quelle" "$ziel" || ab="$ab $ziel fehlt;" ;;
    esac
  done <<< "$ziele"
  melde "teilweise vorhanden: nur Fehlendes angelegt" "$ab"

  neues_projekt; rm -rf "$tmp/arbeit/dein-repo"; einbau "$shell"
  melde "Projektordner fehlt: nichts angelegt" "$(ls -A "$tmp/arbeit")"

  neues_projekt; mkdir "$tmp/leitplanken"; cp -R "$methoden/hooks" "$tmp/leitplanken/"; einbau "$shell"
  melde "Klon scheitert (alter Ordner liegt da): nichts angelegt" "$(cd "$tmp/arbeit/dein-repo" && find . -type f)"
done
exit $fehler
