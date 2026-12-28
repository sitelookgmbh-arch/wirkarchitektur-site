Added
- **Barrierefreiheit in der CI:** Neuer Job `barrierefreiheit` prüft jede Seite der Sitemap und
  `404.html` mit axe-core (WCAG 2.1 A und AA), hell und dunkel, bei 1280 und 375 px. Vier
  Codeblöcke der Startseite, die seitlich scrollen, sind dadurch jetzt mit der Tastatur erreichbar.
  Der Job scheitert auch, wenn eine Seite ihr Stylesheet nicht lädt oder axe einen Kontrast nicht
  entscheiden kann und niemand den Fall bewertet hat.
