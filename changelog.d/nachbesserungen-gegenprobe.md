Changed
- Seite „Wie oft bessern wir nach?“ (`/nachbesserungen`): Sie nennt jetzt die Gegenprobe von Hand
  und beendet die Messung. Das Skript erfasst die tatsächlichen Nachbesserungen nicht zuverlässig,
  die Quote taugt deshalb nicht als Kennzahl oder für Vergleiche und wird nicht weiter erhoben.
  Neu ist der Abschnitt „Was die Gegenprobe ergab“. Auf „Was wir nicht wissen“ entfällt bei
  Frage 1 die Ankündigung, die Quote zu messen, und der Vorbehalt „bis ein eigener Vergleich
  vorliegt“. `werkzeuge/test_nachbesserungen.py` verlangt den neuen Abschnitt,
  `werkzeuge/test_offene_fragen.py` bei Frage 1 statt „Messen wollen wir“ den Verweis auf
  `/nachbesserungen`. Beide Tests vergleichen die freigegebenen Textstellen wörtlich; jede Änderung
  daran braucht eine neue Freigabe.
