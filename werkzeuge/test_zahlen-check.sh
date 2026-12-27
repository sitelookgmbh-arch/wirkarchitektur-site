#!/usr/bin/env bash
# Rot-Beweis fuer zahlen-check.sh
#
# Ein Check, der gruen ist, beweist nur etwas, wenn er auch rot werden kann.
# Dieses Skript verfaelscht je eine Zahl in einer Kopie von index.html und
# verlangt, dass zahlen-check.sh jede Verfaelschung bemerkt. Die Ist-Zahlen
# kommen per --ist aus der unveraenderten Seite; ob die selbst stimmt, prueft
# der eigentliche Lauf von zahlen-check.sh (in CI direkt davor).
#
# Aufruf:  werkzeuge/test_zahlen-check.sh
# Rueckgabe: 0 = jede Verfaelschung erkannt, 1 = blinder Fleck.

set -uo pipefail
site="$(cd "$(dirname "$0")/.." && pwd)"
check="$site/werkzeuge/zahlen-check.sh"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

zahl() { grep -oE "$1" "$site/index.html" | head -1 | grep -oE '[0-9]+' | head -1; }
ist="$(zahl '[0-9]+ Testfälle') $(zahl 'davon [0-9]+ bewusste') $(zahl 'baut [0-9]+ absichtlich') $(zahl '[0-9]+ des Guards und') $(zahl '[0-9]+ der Prüfwerkzeuge')"
fehler=0

fall() {  # Bezeichnung, erwarteter Code, sed-Ausdruck
  cp "$site/index.html" "$tmp/index.html"
  [ -n "$3" ] && sed -i.bak -E "$3" "$tmp/index.html"
  "$check" --html "$tmp/index.html" --ist "$ist" >/dev/null 2>&1; code=$?
  if [ "$code" = "$2" ]; then
    printf '  ok    %-34s (Code %s)\n' "$1" "$code"
  else
    printf '  FEHL  %-34s (Code %s, erwartet %s)\n' "$1" "$code" "$2"
    fehler=1
  fi
}

echo "Gegenprobe:"
fall "unveraenderte Seite"                 0 ""
echo "Verfaelschungen (muessen rot werden):"
fall "Testfaelle falsch"                   1 's/[0-9]+ Testfälle/1 Testfälle/'
fall "Nicht-Treffer falsch"                1 's/davon [0-9]+ bewusste/davon 1 bewusste/'
fall "Beispielausgabe falsch"              1 's/[0-9]+ bestanden, 0 fehlgeschlagen/1 bestanden, 0 fehlgeschlagen/'
fall "Mutanten falsch"                     1 's/baut [0-9]+ absichtlich/baut 1 absichtlich/'
fall "Guard-Mutanten falsch"               1 's/[0-9]+ des Guards und/1 des Guards und/'
fall "Werkzeug-Mutanten falsch"            1 's/[0-9]+ der Prüfwerkzeuge/1 der Prüfwerkzeuge/'
fall "HTML-Groesse falsch"                 1 's#<strong>[0-9]+,[0-9] kB</strong> HTML#<strong>0,1 kB</strong> HTML#'
fall "CSS-Groesse falsch"                  1 's#<strong>[0-9]+,[0-9] kB</strong> CSS#<strong>0,1 kB</strong> CSS#'
fall "Zahl fehlt ganz"                     1 's/[0-9]+ Testfälle/viele Testfälle/'

# Zaehlung selbst: ein nachgebautes Methoden-Repo, dessen Suite beide Zeilenformen ausgibt.
# Drei Nicht-Treffer (zwei "(Code 0)", einer "(Code 0, N Bytes)"), zwei Treffer.
echo "Zaehlung der Nicht-Treffer aus der Ausgabe der Suite:"
mkdir -p "$tmp/repo/hooks/tests"
cat > "$tmp/repo/hooks/tests/test-guard.sh" <<'SUITE'
#!/bin/sh
echo "  ok    harmlose Datei                               (Code 0)"
echo "  ok    Bulk-Add ohne geschuetzte Datei              (Code 0)"
echo "  ok    langes Wort unter der Grenze, harmlos        (Code 0, 49938 Bytes)"
echo "  ok    .env vorhanden                               (Code 2)"
echo "  ok    ueber der Grenze                             (Code 2, 50001 Bytes)"
echo "5 bestanden, 0 fehlgeschlagen"
SUITE
cat > "$tmp/repo/hooks/tests/rot-beweis.sh" <<'SUITE'
#!/bin/sh
echo "  rot   Mutante A"
echo "Mutanten der Pruefwerkzeuge"
echo "  rot   Mutante B"
echo "2 erkannt, 0 blind"
SUITE
chmod +x "$tmp/repo/hooks/tests/"*.sh
zaehlung() {  # Bezeichnung, erwarteter Code, Nicht-Treffer auf der Seite
  sed -E -e 's/[0-9]+ Testfälle/5 Testfälle/' -e "s/davon [0-9]+ bewusste/davon $3 bewusste/" \
    -e 's/[0-9]+ bestanden, 0 fehlgeschlagen/5 bestanden, 0 fehlgeschlagen/' \
    -e 's/baut [0-9]+ absichtlich/baut 2 absichtlich/' -e 's/[0-9]+ des Guards und/1 des Guards und/' \
    -e 's/[0-9]+ der Prüfwerkzeuge/1 der Prüfwerkzeuge/' "$site/index.html" > "$tmp/index.html"
  "$check" --html "$tmp/index.html" "$tmp/repo" >/dev/null 2>&1; code=$?
  if [ "$code" = "$2" ]; then
    printf '  ok    %-34s (Code %s)\n' "$1" "$code"
  else
    printf '  FEHL  %-34s (Code %s, erwartet %s)\n' "$1" "$code" "$2"
    fehler=1
  fi
}
zaehlung "beide Zeilenformen zaehlen"        0 3
zaehlung "ohne die Form mit Bytes"           1 2
zaehlung "Treffer mit Bytes mitgezaehlt"     1 4

exit $fehler
