Changed
- Guard-Aussagen auf dem Stand von zfdw-ki-leitplanken: Zahlen neu gemessen, Indexgrenze als
  Klasse (was schon unverändert im Index liegt, lässt der Guard bei jedem Befehl durch; das prüft
  der pre-commit-Hook).
- Werkbank vollständig: Methode 11 und 12, Stop-Hook, CI-Secret-Scan und Changelog-Sammler
  ergänzt, „fünf Vorlagen“ statt vier; Methodenzeilen 01–06 als Auswahl gekennzeichnet.
- Neuer Abschnitt „Drei Schichten“: Werkzeug-Guard, pre-commit, Server (CI-Secret-Scan und Push
  Protection), je mit dem, was sie nicht fangen; Sandbox und Netzausgang als Grenze, nicht als
  Schicht.

Added
- CI: Werkbank-Abgleich gegen den Dateibaum des Methoden-Repos (`werkzeuge/werkbank-check.py`,
  Rot-Beweis `test_werkbank.py`) und ein wöchentlicher Lauf, damit Drift auch ohne Site-PR auffällt.
