Changed
- Barrierefreiheit: Jede Seite hat einen Skip-Link zum Inhalt, benannte Navigationen und eine
  Überschriften-Gliederung mit genau einem h1 ohne übersprungene Stufe; Impressum, Datenschutz
  und 404 waren vorher falsch gegliedert. Die Site-CI prüft das für alle Seiten.
- Impressum, Datenschutz und 404 haben die volle Fußzeile und das Icon der übrigen Seiten.
- Stylesheet: Fokusrahmen per `:focus-visible`, Druckansicht, Code scrollt waagerecht statt
  umzubrechen, ungenutzte Regeln entfernt; Werkbank-Tabellen haben einen vorgelesenen Kopf.
- Methodenseiten: deutsche Anführungszeichen typografisch geschlossen, Titel höchstens
  60 Zeichen, Description aus ganzen Sätzen statt mit Schnitt im Satz.
- Startseite: Die Installationsschritte im Einstieg folgen dem README des Methoden-Repos
  (pre-commit, pre-merge-commit, Scanner-Konfiguration); der Mail-Betreff ist korrekt kodiert.
- Header: `browsing-topics=()` statt `interest-cohort=()`, `Cross-Origin-Resource-Policy:
  same-origin`, die von Cloudflare Pages gesetzten Header `NEL` und `Report-To` entfernt.
- `/.well-known/security.txt` nach RFC 9116 mit Kontakt und Ablaufdatum.
