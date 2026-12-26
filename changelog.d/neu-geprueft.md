Added
- Seite „Neu geprüft“ (`/neu-geprueft`): Sie ordnet sicherheitskritische Meldungen zu Coding-Agenten
  ein, mit Stufe, Prüfdatum, Beleg, Grenze und Folge für die Methoden. Erster Eintrag ist
  Plugin4Shell. Die Seite steht in der Hauptnavigation der Startseite hinter „Was wir nicht wissen“.
  `werkzeuge/test_neu_geprueft.py` prüft den Aufbau jedes Eintrags und vergleicht den Hauptteil
  wörtlich mit dem freigegebenen Text. `werkzeuge/test_wer.py` prüft Kopfzeile, Hauptteil
  und Fußzeile getrennt, damit die Kopfzeile nicht mit dem ersten Satz der Seite verschmilzt.
