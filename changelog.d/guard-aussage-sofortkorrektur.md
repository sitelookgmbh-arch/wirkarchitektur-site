Fixed
- Startseite: Die Wirkungsaussage zum Guard ist auf seine Reichweite beschränkt. Er prüft
  Befehle über das Shell-Werkzeug des Assistenten, ist eine Schicht und keine Sicherung;
  ein Link führt auf die Grenzen in `hooks/README.md` im Methoden-Repo.
- Startseite: Der veraltete Code-Auszug des grep-Vorfilters ist entfernt und durch einen
  Verweis auf `hooks/guard-geschuetzte-daten.sh` und die README der Hooks ersetzt.
- Startseite: Testfälle, Nicht-Treffer und Mutanten tragen einen Stand (gemessen an
  `zfdw-ki-leitplanken` `main` @ `3feb81d`, 12.12.2026, nach dem Merge von #26).
  Testfälle 72 → 79, Nicht-Treffer 19 → 23, Mutanten 17 → 53.
