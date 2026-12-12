Fixed
- Startseite: Die Wirkungsaussage zum Guard ist auf seine Reichweite beschränkt. Er prüft
  Befehle über das Shell-Werkzeug des Assistenten, ist eine Schicht und keine Sicherung;
  ein Link führt auf die Grenzen in `hooks/README.md` im Methoden-Repo.
- Startseite: Der veraltete Code-Auszug des grep-Vorfilters ist entfernt und durch einen
  Verweis auf `hooks/guard-geschuetzte-daten.sh` und die README der Hooks ersetzt.
- Startseite: Testfälle, Nicht-Treffer und Mutanten tragen einen Stand (gemessen an
  `zfdw-ki-leitplanken` `main` @ `3a4d16b`, 12.12.2026, nach den Merges von #26 und #27).
  Testfälle 72 → 79, Nicht-Treffer 19 → 23, Mutanten 17 → 53.
- Startseite: Die Wirkung des Guards ist genauer beschrieben. Er blockt `git add` und
  `git commit` mit Pfaden oder `-a`, wenn sie eine geschützte Datei neu stagen würden. Was
  schon im Index liegt, prüft bei jedem Commit erst der pre-commit-Hook, auch bei
  `git commit -am`; Werkbank, Einbau-Absatz und Härtungen sagen dasselbe. Globs und breite Formen misst er über das
  ganze Repo, also eher zu breit als zu eng.
- Startseite: Die 53 Mutanten des Rot-Beweises sind aufgeteilt (48 des Guards, 5 der
  Prüfwerkzeuge), zwei Beispiele berichtigt; der Zahlen-Check misst beide Teilzahlen.
