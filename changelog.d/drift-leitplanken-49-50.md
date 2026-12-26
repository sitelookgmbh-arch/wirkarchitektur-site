Changed
- **Startseite:** Testfälle, Nicht-Treffer und Mutanten des Daten-Guards auf den aktuellen Stand
  des Methoden-Repos gesetzt (308 Testfälle, davon 70 bewusste Nicht-Treffer; 100 Mutanten, davon
  94 des Guards und 6 der Prüfwerkzeuge), dazu die Beispielausgabe und die Stand-Angaben.
- **ISO-Fundstellen zu Methode 04:** Fünf Verweise auf die README der Hooks zeigen auf die
  verschobenen Zeilen, die Texte sind unverändert.
- **CI:** Der Job, der die Zahlen der Startseite misst, installiert `zsh` wie die CI des
  Methoden-Repos. Ohne `zsh` laufen 41 Testfälle weniger.
