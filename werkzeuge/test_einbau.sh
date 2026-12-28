#!/usr/bin/env bash
# test_einbau.sh — Den Einbaublock der Startseite ausfuehren, statt ihn nur zu lesen
#
# Der Block steht nur in index.html und wird von dort gezogen, nicht abgeschrieben. Er laeuft in
# Wegwerf-Ordnern mit umask 077, unter bash und so, wie er eingefuegt wird: im interaktiven zsh,
# das "#" NICHT als Kommentar liest. Ersetzt sind nur git clone (kopiert den Checkout; lehnt wie
# das echte einen gefuellten Ordner ab) und brew (schreibt seine Argumente auf).
#
# Geprueft wird:
#   - leeres Projekt: alles angelegt, Rechte genau 755 bzw. 644, Status 0;
#   - vorhandene Dateien, gueltige und tote Symlinks: Bytes, Rechte und Linkziel unveraendert,
#     jede gemeldet;
#   - zweiter Lauf: ergaenzt eine geloeschte Datei, laesst und meldet den Rest;
#   - zweimal in dieselbe Shell eingefuegt: der zweite Lauf meldet alles, Status 0;
#   - Klon, cd, mkdir oder eine Kopie scheitert: Meldung, Status ungleich 0, kein brew;
#   - brew scheitert: Status 0 und Hinweis, denn der Einbau selbst ist vollstaendig;
#   - nach jedem dieser Laeufe ist der Klonordner weg (eigenes TMPDIR).
# Danach Gegenproben: veraenderte Bloecke, die der Test ablehnen muss.
#
# Aufruf:  werkzeuge/test_einbau.sh [--html DATEI] [PFAD-ZUM-METHODEN-REPO]
#          Mit --html nur die Pruefung dieser Datei, ohne Gegenproben.
# Rueckgabe: 0 = alles stimmt, 1 = Abweichung, 2 = Pruefung nicht moeglich.

set -uo pipefail
site="$(cd "$(dirname "$0")/.." && pwd)"
html="$site/index.html" methoden="$site/../zfdw-ki-leitplanken" gegenproben=1
while [ $# -gt 0 ]; do
  case "$1" in
    --html) html="$2"; gegenproben=0; shift 2 ;;
    *)      methoden="$1"; shift ;;
  esac
done
abbruch() { echo "Abbruch: $1" >&2; exit 2; }
[ -f "$methoden/hooks/settings.json.vorlage" ] || abbruch "kein Methoden-Repo unter $methoden"
command -v zsh >/dev/null || abbruch "zsh fehlt"
methoden="$(cd "$methoden" && pwd)"
# Ohne Vorlage beachtet mktemp auf macOS TMPDIR nicht.
tmp=$(mktemp -d "${TMPDIR:-/tmp}/test-einbau.XXXXXX"); trap 'aufraeumen; rm -rf "$tmp"' EXIT
fehler=0

# Aeltere Fassungen klonten nach /tmp/leitplanken; der Test schreibt dort nicht hin.
python3 - "$html" "$tmp/leitplanken" > "$tmp/block" <<'PY' || abbruch "Einbaublock nicht eindeutig gefunden"
import html, re, sys
bloecke = [b for b in re.findall(r"<pre[^>]*><code>(.*?)</code></pre>", open(sys.argv[1], encoding="utf-8").read(), re.S)
           if "git clone " in b and "settings.json.vorlage" in b]
if len(bloecke) != 1:
    sys.exit(1)
print(html.unescape(bloecke[0]).replace("/tmp/leitplanken", sys.argv[2]))
PY

mkdir "$tmp/bin"
cat > "$tmp/bin/git" <<EOF
#!/bin/sh
[ "\$1" = clone ] || exit 97
echo "\$3" >> "$tmp/klone"
[ -e "$tmp/klon-scheitert" ] && { echo "fatal: unable to access" >&2; exit 128; }
[ -n "\$(ls -A "\$3" 2>/dev/null)" ] && { echo "fatal: destination path '\$3' already exists" >&2; exit 128; }
mkdir -p "\$3" && cp -R "$methoden/hooks" "\$3/hooks"
EOF
cat > "$tmp/bin/brew" <<EOF
#!/bin/sh
echo "\$*" >> "$tmp/brew"
[ ! -e "$tmp/brew-scheitert" ]
EOF
chmod +x "$tmp/bin/git" "$tmp/bin/brew"

# Quelle im Methoden-Repo, Ziel im Projekt, Rechte
ziele="guard-geschuetzte-daten.sh .claude/hooks/guard-geschuetzte-daten.sh 755
stop-git-status.sh .claude/hooks/stop-git-status.sh 755
settings.json.vorlage .claude/settings.json 644
geschuetzte-pfade.vorlage .claude/geschuetzte-pfade 644
pre-commit.vorlage .git/hooks/pre-commit 755
pre-merge-commit.vorlage .git/hooks/pre-merge-commit 755
gitleaks.toml.vorlage .gitleaks.toml 644"
p="$tmp/arbeit/dein-repo"

melde() {  # Bezeichnung, Abweichungen (leer = ok)
  if [ -z "$2" ]; then printf '  ok    %s\n' "$1"
  else printf '  FEHL  %s:%s\n' "$1" "$(echo "$2" | tr '\n' ' ')"; fehler=1; fi
}
aufraeumen() {  # die Ordner, in die der Block geklont hat
  [ -f "$tmp/klone" ] && while read -r ordner; do rm -rf "$ordner"; done < "$tmp/klone"
  rm -f "$tmp/klone"
}
neues_projekt() {
  aufraeumen; rm -rf "$tmp/arbeit" "$tmp/leitplanken" "$tmp/brew" "$tmp/klon-scheitert" "$tmp/brew-scheitert" "$tmp/fremd" "$tmp/tmpdir"
  mkdir -p "$p/.git/hooks" "$tmp/fremd" "$tmp/tmpdir"
}
einbau() {  # Shell, Anzahl (1); gibt den Block so oft in EINE Shell im Ordner ueber dein-repo, Status in $status
  rm -f "$tmp/brew"
  for _ in $(seq "${2:-1}"); do cat "$tmp/block"; done > "$tmp/eingabe"
  case "$1" in
    bash) (umask 077; cd "$tmp/arbeit" && TMPDIR="$tmp/tmpdir" PATH="$tmp/bin:$PATH" bash) ;;
    zsh)  (umask 077; cd "$tmp/arbeit" && TMPDIR="$tmp/tmpdir" PATH="$tmp/bin:$PATH" zsh -f -i) ;;
  esac < "$tmp/eingabe" > "$tmp/aus" 2>&1
  status=$?
}
klon_weg() {  # gibt Abweichungen aus; prueft auch, dass ueberhaupt im eigenen TMPDIR geklont wurde
  [ -s "$tmp/klone" ] || { echo " kein Klonversuch;"; return; }
  while read -r ordner; do
    case "$ordner" in "$tmp/tmpdir/"*) ;; *) echo " Klon ausserhalb von TMPDIR;" ;; esac
    [ ! -e "$ordner" ] || echo " Klonordner bleibt liegen;"
  done < "$tmp/klone"
  [ -z "$(ls -A "$tmp/tmpdir")" ] || echo " TMPDIR nicht leer;"
}
rechte() { stat -c %a "$1" 2>/dev/null || stat -f %Lp "$1"; }  # GNU, sonst BSD
# Ohne Zeilenanfang: zsh schreibt seine Eingabeaufforderung vor die erste Meldung.
gemeldet() { grep -qF "VORHANDEN, nicht kopiert: $1" "$tmp/aus"; }
neu_angelegt() {  # Quelle, Ziel, Rechte: gibt Abweichungen aus
  if [ -L "$p/$2" ] || ! cmp -s "$methoden/hooks/$1" "$p/$2"; then echo " $2 fehlt;"; return; fi
  [ "$(rechte "$p/$2")" = "$3" ] || echo " $2 hat Rechte $(rechte "$p/$2") statt $3;"
}
gelungen() {  # gibt Abweichungen aus
  klon_weg
  [ "$status" = 0 ] || echo " Status $status;"
  [ "$(cat "$tmp/brew" 2>/dev/null)" = "install gitleaks" ] || echo " brew bekommt \"$(cat "$tmp/brew" 2>/dev/null)\";"
  grep -qE 'command not found|parse error|syntax error|ABBRUCH' "$tmp/aus" && echo " Fehlermeldung;"
}
abgebrochen() {  # gibt Abweichungen aus
  klon_weg
  [ "$status" != 0 ] || echo " Status 0;"
  grep -q "ABBRUCH: " "$tmp/aus" || echo " keine Meldung;"
  [ ! -e "$tmp/brew" ] || echo " brew laeuft trotzdem;"
}

pruefen() {  # Shell
  echo "Einbaublock unter $1:"

  neues_projekt; einbau "$1"; ab="$(gelungen)"
  while read -r quelle ziel soll; do ab="$ab$(neu_angelegt "$quelle" "$ziel" "$soll")"; done <<< "$ziele"
  gemeldet "" && ab="$ab meldet vorhandene Datei;"
  melde "leeres Projekt: alles angelegt, Rechte genau, keine Fehlermeldung" "$ab"

  # Zweiter Lauf im selben Projekt: Eine Datei fehlt wieder, der Rest ist da.
  rm -f "$p/.claude/settings.json"; einbau "$1"; ab="$(gelungen)"
  while read -r quelle ziel soll; do
    ab="$ab$(neu_angelegt "$quelle" "$ziel" "$soll")"
    if [ "$ziel" = .claude/settings.json ]; then gemeldet "$ziel" && ab="$ab $ziel gemeldet;"
    else gemeldet "$ziel" || ab="$ab $ziel nicht gemeldet;"; fi
  done <<< "$ziele"
  melde "zweiter Lauf: Fehlendes ergaenzt, Rest gemeldet" "$ab"

  neues_projekt; einbau "$1" 2; ab="$(klon_weg)"
  [ "$status" = 0 ] || ab="$ab Status $status;"
  grep -qE 'ABBRUCH|cd: ' "$tmp/aus" && ab="$ab zweiter Lauf bricht ab;"
  [ "$(cat "$tmp/brew" 2>/dev/null)" = "$(printf 'install gitleaks\ninstall gitleaks')" ] || ab="$ab brew nicht zweimal;"
  while read -r quelle ziel soll; do
    ab="$ab$(neu_angelegt "$quelle" "$ziel" "$soll")"
    gemeldet "$ziel" || ab="$ab $ziel nicht gemeldet;"
  done <<< "$ziele"
  melde "zweimal in derselben Shell: zweiter Lauf meldet alles" "$ab"

  # Ohne Zeilenende am Schluss und mit Rechten, die der Block nie vergibt.
  neues_projekt; mkdir -p "$p/.claude/hooks"; ab=""
  while read -r _ ziel _; do printf 'eigener Inhalt %s' "$ziel" > "$p/$ziel"; chmod 640 "$p/$ziel"; done <<< "$ziele"
  einbau "$1"; ab="$(gelungen)"
  while read -r _ ziel _; do
    printf 'eigener Inhalt %s' "$ziel" | cmp -s - "$p/$ziel" || ab="$ab $ziel veraendert;"
    [ "$(rechte "$p/$ziel")" = 640 ] || ab="$ab $ziel hat neue Rechte;"
    gemeldet "$ziel" || ab="$ab $ziel nicht gemeldet;"
  done <<< "$ziele"
  melde "vorhandene Dateien: Bytes und Rechte unveraendert, jede gemeldet" "$ab"

  for art in gueltige tote; do
    neues_projekt; mkdir -p "$p/.claude/hooks"; nr=0
    while read -r _ ziel _; do
      nr=$((nr+1)); ln -s "$tmp/fremd/$nr" "$p/$ziel"
      [ $art = tote ] || { printf 'fremd %s' $nr > "$tmp/fremd/$nr"; chmod 640 "$tmp/fremd/$nr"; }
    done <<< "$ziele"
    einbau "$1"; ab="$(gelungen)"; nr=0
    while read -r _ ziel _; do
      nr=$((nr+1))
      [ -L "$p/$ziel" ] && [ "$(readlink "$p/$ziel")" = "$tmp/fremd/$nr" ] || ab="$ab Symlink $ziel veraendert;"
      if [ $art = tote ]; then [ ! -e "$tmp/fremd/$nr" ] || ab="$ab durch $ziel geschrieben;"
      else
        printf 'fremd %s' $nr | cmp -s - "$tmp/fremd/$nr" || ab="$ab durch $ziel geschrieben;"
        [ "$(rechte "$tmp/fremd/$nr")" = 640 ] || ab="$ab Ziel von $ziel hat neue Rechte;"
      fi
      gemeldet "$ziel" || ab="$ab $ziel nicht gemeldet;"
    done <<< "$ziele"
    melde "$art Symlinks: unveraendert, jeder gemeldet" "$ab"
  done

  neues_projekt; touch "$tmp/klon-scheitert"; einbau "$1"; ab="$(abgebrochen)"
  [ -z "$(cd "$p" && find . -type f)" ] || ab="$ab Dateien angelegt;"
  melde "Klon scheitert: Abbruch, nichts angelegt" "$ab"

  neues_projekt; rm -rf "$p"; einbau "$1"; ab="$(abgebrochen)"
  [ -z "$(ls -A "$tmp/arbeit")" ] || ab="$ab Dateien angelegt;"
  melde "Projektordner fehlt: Abbruch, nichts angelegt" "$ab"

  neues_projekt; echo Datei > "$p/.claude"; einbau "$1"; ab="$(abgebrochen)"
  [ "$(cd "$p" && find . -type f)" = ./.claude ] || ab="$ab Dateien angelegt;"
  melde "mkdir scheitert: Abbruch, nichts angelegt" "$ab"

  neues_projekt; rmdir "$p/.git/hooks"; einbau "$1"
  melde "eine Kopie scheitert: Abbruch" "$(abgebrochen)"

  # Gewollt: Status 0. Alle Dateien liegen, nur der Scanner fehlt, und das meldet der pre-commit.
  neues_projekt; touch "$tmp/brew-scheitert"; einbau "$1"; ab="$(gelungen)"
  while read -r quelle ziel soll; do ab="$ab$(neu_angelegt "$quelle" "$ziel" "$soll")"; done <<< "$ziele"
  grep -q "ohne Scanner blockiert der pre-commit" "$tmp/aus" || ab="$ab kein Hinweis;"
  melde "brew scheitert: Einbau vollstaendig, Hinweis, Status 0" "$ab"
}

gegenprobe() {  # Bezeichnung, erwartete Abweichung, Text im HTML, Ersatz
  python3 - "$html" "$tmp/gegen.html" "$3" "$4" <<'PY' || abbruch "Gegenprobe nicht anwendbar: $1"
import sys
quelle, ziel, alt, neu = sys.argv[1:]
seite = open(quelle, encoding="utf-8").read()
if alt not in seite:
    sys.exit(1)
seite = seite.replace(alt, neu)
if neu.endswith("{"):  # Gruppe statt Subshell: auch das Ende tauschen
    seite = seite.replace("false; }\n)</code>", "false; }\n}</code>")
open(ziel, "w", encoding="utf-8").write(seite)
PY
  bash "$0" --html "$tmp/gegen.html" "$methoden" > "$tmp/gegen.aus" 2>&1
  if [ $? = 1 ] && grep "^  FEHL" "$tmp/gegen.aus" | grep -qF -- "$2"; then
    printf '  rot   %-28s %s\n' "$1" "$(grep -F -- "$2" "$tmp/gegen.aus" | head -1 | cut -c9-130)"
  else printf '  BLIND %s\n' "$1"; fehler=1; fi
}

pruefen bash
pruefen zsh
if [ $gegenproben = 1 ]; then
  echo "Gegenproben (muessen rot sein):"
  meldung='echo "VORHANDEN, nicht kopiert: $2"; return'
  gegenprobe "falsche Rechte, Skripte" "Rechte 777 statt 755" ' 755 &amp;' ' 777 &amp;'
  gegenprobe "falsche Rechte, Dateien" "Rechte 666 statt 644" ' 644 &amp;' ' 666 &amp;'
  gegenprobe "Symlink geloescht" "tote Symlinks" "$meldung" "[ -L \"\$2\" ] &amp;&amp; rm \"\$2\"; $meldung"
  gegenprobe "Meldung unterdrueckt" "nicht gemeldet" "$meldung" "[ -L \"\$2\" ] || $meldung"
  gegenprobe "vorhandene Rechte geaendert" "hat neue Rechte" "$meldung" "chmod 777 \"\$2\"; $meldung"
  gegenprobe "fester Klonordner" "zweiter Lauf" 'L=$(mktemp -d "${TMPDIR:-/tmp}/leitplanken.XXXXXX") &amp;&amp; trap '"'rm -rf \"\$L\"' EXIT" 'L=/tmp/leitplanken'
  gegenprobe "ohne Subshell" "zweimal in derselben Shell" '<pre tabindex="0"><code>(' '<pre tabindex="0"><code>{'
  gegenprobe "Klonordner bleibt" "Klonordner bleibt liegen" "trap 'rm -rf \"\$L\"' EXIT" 'true'
  gegenprobe "brew-Fehler bricht ab" "brew scheitert" ' || echo "ohne Scanner blockiert der pre-commit"' ''
  gegenprobe "Status verdeckt" "Status 0" '; false; }' '; }'
  gegenprobe "brew trotz Abbruch" "brew laeuft trotzdem" '{ brew install' 'true; { brew install'
fi
exit $fehler
