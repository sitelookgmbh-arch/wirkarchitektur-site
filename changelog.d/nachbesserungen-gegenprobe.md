Changed
- Seite „Wie oft bessern wir nach?“ (`/nachbesserungen`): Sie nennt jetzt die Gegenprobe von Hand
  und beendet die Messung. Das Skript erfasst die tatsächlichen Nachbesserungen nicht zuverlässig,
  die Quote taugt deshalb nicht als Kennzahl oder für Vergleiche und wird nicht weiter erhoben.
  Neu ist der Abschnitt „Was die Gegenprobe ergab“. Auf „Was wir nicht wissen“ entfällt bei
  Frage 1 die Ankündigung, die Quote zu messen, und der Vorbehalt „bis ein eigener Vergleich
  vorliegt“. `werkzeuge/test_nachbesserungen.py` verlangt den Abschnitt und den neuen Kurztext und
  schlägt an, wenn die Seite einen Vergleich ankündigt. `werkzeuge/test_offene_fragen.py` verlangt
  bei Frage 1 statt „Messen wollen wir“ den Verweis auf `/nachbesserungen`. Beide Tests erkennen
  Ankündigungen unabhängig von der Satzstellung, und die Zahlen der Stichproben sind festgehalten.
