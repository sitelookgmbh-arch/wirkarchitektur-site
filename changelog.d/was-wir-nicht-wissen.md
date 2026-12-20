Added
- Seite „Was wir nicht wissen“ (`/was-wir-nicht-wissen`): vier offene Fragen zu Freigabe,
  Kontextdateien, Produktivitätszahlen und Prüfungen vor der Installation von Skills, je mit
  Kurzantwort, Beleg samt Grenze, Lücke und dem, was wir messen wollen. Erreichbar über die
  Hauptnavigation der Startseite und die Fußzeile der handgeschriebenen Seiten; die
  Methodenseiten bleiben unverändert.
- `werkzeuge/belege.json` hat die Liste `offene_fragen`: neue Einträge im Schema der übrigen
  Belege, aber mit `frage` statt `methode`; vorhandene Belege stehen dort nur als Verweis auf
  ihre `id`. `werkzeuge/test_offene_fragen.py` prüft jede Quellenangabe der Seite gegen ihren
  Eintrag (Autoren, Jahr, Kennung, Link), den Aufbau je Frage, den Umfang und die Wortwahl, je
  mit Gegenprobe, und läuft in der CI.
