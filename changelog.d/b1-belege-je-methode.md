Added
- Abschnitt „Was die Forschung dazu zeigt“ auf den Methodenseiten 01–05, 08, 10 und 12:
  je Methode bis zu vier fremde Studien ab Oktober 2025 mit Kernaussage, Grenze, Fundstelle
  im Original, Belegkraft und Link auf DOI oder arXiv. Widersprüche stehen beim Beleg, dem
  sie widersprechen (Kontextdateien: Gloaguen u. a. gegen Lulla u. a.); auf Methode 03 steht
  offen, dass die gemessene Länge der Konfigurationsdatei unserer Annahme widerspricht.
  Quelle ist `werkzeuge/belege.json`; der Generator erzeugt den Abschnitt, `test_belege.py`
  prüft Kennungen, Grenze, Einstufung, gültiges Datum, Drift und Verbotswörter, je mit
  Gegenprobe. Wörtlicher Originaltext steht nur im Feld `zitat_original` und erscheint im
  Listenpunkt seines Belegs als `<q class="zitat-original">`; nur dort, und nur mit genau diesem
  Text, ist ein Verbotswort erlaubt. Die Prüfung weist jede Listenstruktur ab, die der Generator nicht
  erzeugt (verschachtelte oder zusätzliche Listenpunkte). Ein Widerspruch steht höchstens einmal je Beleg in dessen Listenpunkt
  und zählt nicht zu den vier Belegen.
