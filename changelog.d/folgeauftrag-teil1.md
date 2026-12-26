Changed
- **Startseite, Einbau:** Der Befehlsblock überschreibt keine vorhandene Datei mehr und nennt jede,
  die schon da war. Fehlt der Projektordner oder scheitert der Klon, kopiert er nichts. Der Hinweis
  zu `gitleaks` ist kein Kommentar mehr, weil interaktives zsh ihn als Argumente mitlas; er
  erscheint, wenn die Installation scheitert.
- **Startseite, Zahlen:** 77 statt 70 bewusste Nicht-Treffer. Die Zählung überging sieben Fälle,
  deren Ausgabe zusätzlich die Befehlslänge nennt.
- **Seite „Wie oft bessern wir nach?“:** Der Link auf das Messskript zeigt auf einen festen Commit
  statt auf den jeweils neuesten Stand.
- **CI:** Der Einbaublock der Startseite wird unter bash und zsh ausgeführt. Der ganze Hauptteil von
  „Wie oft bessern wir nach?“ wird wörtlich mit dem freigegebenen Text verglichen.
