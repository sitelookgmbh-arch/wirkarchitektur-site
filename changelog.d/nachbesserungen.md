Added
- Seite „Wie oft bessern wir nach?“ (`/nachbesserungen`): eine erste Zahl aus dem eigenen
  Betrieb. Von 472 Änderungen in einem internen Repo wurden 17 bis 21 % innerhalb von 30 Tagen
  nachgebessert, je nachdem, was als Korrektur zählt. Dazu stehen auf der Seite die Grenzen
  der Zahl und der Link auf das öffentliche Messskript. Erreichbar über Frage 1 auf „Was wir
  nicht wissen“ und die Sitemap, nicht über Navigation oder Fußzeile. Dort heißt es jetzt
  „bis ein eigener Vergleich vorliegt“ statt „bis eine eigene Zahl vorliegt“, und „Messen
  wollen wir“ verweist auf die neue Seite. `werkzeuge/test_nachbesserungen.py` prüft Anteile,
  Spanne, Nenner, den Link auf das Skript gegen leitplanken `main` und die Erreichbarkeit, mit
  Gegenproben. Der Navigationstest klickt die Seite bei 375 und 1440 px an.
- Methode 01: Unter dem Volltext-Link steht ein Link auf das ausgefüllte, frei erfundene
  Beispiel. Er kommt aus dem Generator (`BEISPIELE` in `methodenseiten.py`), dessen Prüfung
  bricht ab, wenn die Datei im Methoden-Repo fehlt. Seite und Sitemap sind auf dem Stand von
  leitplanken `main`. Die Zeilenangaben der ISO-Tabelle zu Methode 01 sind angeglichen
  (81–84, 181–183).
