const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const BASIS = 'http://localhost:'+(process.env.NAV_PORT || 8765);
// Cloudflare Pages liefert /seite aus seite.html; der lokale http.server kann das nicht.
// Die Route bildet es nach, damit die echten Links (ohne .html) geklickt werden koennen.
const ohneEndung = (url) => { const u = new URL(url); return u.origin === BASIS && u.pathname !== '/' && !u.pathname.endsWith('/') && !u.pathname.split('/').pop().includes('.'); };
(async () => {
 const browser = await chromium.launch({headless:true});
 const page = await browser.newPage();
 await page.route(ohneEndung, route => route.continue({url: route.request().url().replace(/(\?|#|$)/, '.html$1')}));
 for (const width of [375,1440]) {
  await page.setViewportSize({width,height:900});
  await page.goto(BASIS+'/');
  const result = await page.evaluate(() => ({viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,nav:[...document.querySelectorAll('header nav a')].map(a=>a.textContent)}));
  assert.ok(result.scrollWidth <= width);
  assert.deepEqual(result.nav,['Einstieg','Werkbank','Methode','Guard','Untersuchung U1','Was wir nicht wissen','Neu geprüft','Mit sitelook','Kontakt']);
  console.log(JSON.stringify(result));
  await page.locator('#einstieg a[href="#mit-sitelook"]').click();
  assert.equal(new URL(page.url()).hash,'#mit-sitelook');
  assert.equal(await page.locator('#mit-sitelook a[href^="mailto:"]').getAttribute('href'),'mailto:info@sitelook.gmbh?subject=Einf%C3%BChrung%20Leitplanken');
  assert.equal(await page.locator('#kontakt a[href^="mailto:"]').count(),0);
  assert.equal(await page.locator('#kontakt a').count(),2);
  assert.equal(await page.locator('#einordnung').count(),1);
  assert.equal(await page.locator('#offen').count(),1);
  // Einstieg fuer Entscheider: ein h1 vor dem Technikteil, drei Fragen, vier Links auf vorhandene Seiten.
  await page.goto(BASIS+'/');
  assert.equal(await page.locator('h1').count(),1);
  assert.equal(await page.locator('main > section').first().locator('h1').textContent(),'Wer behält die Kontrolle, wenn KI am Code mitschreibt?');
  assert.deepEqual(await page.locator('main > section').nth(1).evaluate(s => s.id),'drei-fragen');
  assert.deepEqual(await page.locator('#drei-fragen h3').allTextContents(),['Was darf der Agent ändern?','Woran ist zu erkennen, dass etwas fertig ist?','Was ist nicht belegt?']);
  assert.equal(await page.locator('main > section').nth(2).locator('h2').textContent(),'Leitplanken für Repos,in denen eine KI mitschreibt.');
  // Abstand: „Mehr dazu“ steht nicht dichter an der naechsten Frage als die Frage an ihrer Antwort.
  const abstaende = await page.evaluate(() => {
   const r = e => e.getBoundingClientRect();
   const h3 = [...document.querySelectorAll('#drei-fragen h3')];
   return h3.slice(0, -1).map((h, i) => ({frageAntwort: r(h.nextElementSibling).top - r(h).bottom, mehrNaechste: r(h3[i + 1]).top - r(h3[i + 1].previousElementSibling).bottom}));
  });
  for (const a of abstaende) assert.ok(a.mehrNaechste >= a.frageAntwort, `bei ${width}px: „Mehr dazu“ → nächste Frage ${a.mehrNaechste}px, Frage → Antwort ${a.frageAntwort}px`);
  const einstiegsLinks = await page.locator('#drei-fragen a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  assert.deepEqual(einstiegsLinks,['/methode/01-sprintplan-und-write-scope','/methode/04-deterministische-guards','/methode/05-verifikation-statt-behauptung','/was-wir-nicht-wissen']);
  for (const [i,ziel] of einstiegsLinks.entries()) {
   await page.goto(BASIS+'/');
   const antwort = page.waitForResponse(r => r.request().isNavigationRequest() && new URL(r.url()).pathname.startsWith(ziel));
   await page.locator('#drei-fragen a').nth(i).click();
   assert.equal((await antwort).status(),200, ziel);
   await page.waitForURL(BASIS+ziel);
   assert.equal(await page.locator('main h1').count(),1, ziel);
  }
  await page.goto(BASIS+'/');
  // Seite „Was wir nicht wissen“: ueber die Hauptnavigation erreichbar und bei dieser Breite bedienbar.
  await page.locator('header nav a', {hasText:'Was wir nicht wissen'}).click();
  await page.waitForURL(BASIS+'/was-wir-nicht-wissen');
  assert.equal(await page.locator('h1').textContent(),'Was wir nicht wissen');
  const unterseite = await page.evaluate(() => ({scrollWidth:document.documentElement.scrollWidth,fragen:document.querySelectorAll('main section[data-frage]').length,belege:document.querySelectorAll('main [data-beleg] a[href^="https://"]').length}));
  assert.ok(unterseite.scrollWidth <= width, `Seite breiter als ${width}px: ${unterseite.scrollWidth}`);
  assert.equal(unterseite.fragen,4);
  assert.equal(unterseite.belege,9);
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.className),'skip');
  await page.keyboard.press('Enter');
  assert.equal(new URL(page.url()).hash,'#inhalt');
  console.log(JSON.stringify({width,unterseite}));
  // Seite „Wie oft bessern wir nach?“: nur ueber Frage 1 erreichbar, Tabelle ohne waagerechtes Scrollen.
  const zuNachbesserungen = page.waitForResponse(r => r.request().isNavigationRequest() && new URL(r.url()).pathname.startsWith('/nachbesserungen'));
  await page.locator('section[data-frage="1"] a[href="/nachbesserungen"]').click();
  assert.equal((await zuNachbesserungen).status(),200);
  await page.waitForURL(BASIS+'/nachbesserungen');
  assert.equal(await page.locator('h1').textContent(),'Wie oft bessern wir nach?');
  const nachbesserung = await page.evaluate(() => ({scrollWidth:document.documentElement.scrollWidth,zeilen:document.querySelectorAll('table[data-zaehlung] tbody tr').length,tabelleRechts:Math.round(document.querySelector('table[data-zaehlung]').getBoundingClientRect().right)}));
  assert.ok(nachbesserung.scrollWidth <= width, `Seite breiter als ${width}px: ${nachbesserung.scrollWidth}`);
  assert.ok(nachbesserung.tabelleRechts <= width, `Tabelle breiter als ${width}px`);
  assert.equal(nachbesserung.zeilen,2);
  assert.equal(await page.locator('header a[href="/nachbesserungen"], footer a[href="/nachbesserungen"]').count(),0);
  console.log(JSON.stringify({width,nachbesserung}));
  // Seite „Neu geprüft“: ueber die Hauptnavigation erreichbar, auch lange Befehle passen in die Breite.
  await page.goto(BASIS+'/');
  await page.locator('header nav a', {hasText:'Neu geprüft'}).click();
  await page.waitForURL(BASIS+'/neu-geprueft');
  assert.equal(await page.locator('h1').textContent(),'Neu geprüft');
  const neuGeprueft = await page.evaluate(() => ({scrollWidth:document.documentElement.scrollWidth,eintraege:document.querySelectorAll('main section[data-eintrag]').length}));
  assert.ok(neuGeprueft.scrollWidth <= width, `Seite breiter als ${width}px: ${neuGeprueft.scrollWidth}`);
  assert.ok(neuGeprueft.eintraege >= 1);
  console.log(JSON.stringify({width,neuGeprueft}));
 }
 for (const path of ['impressum.html','datenschutz.html','404.html','was-wir-nicht-wissen.html','nachbesserungen.html','neu-geprueft.html','methode/index.html','methode/01-sprintplan-und-write-scope.html']) {
  await page.goto(BASIS+'/'+path);
  assert.equal(await page.locator('footer a[href="/#mit-sitelook"]').count(),1);
  assert.equal(await page.locator('footer a[href="/#kontakt"]').count(),1);
  if (['impressum.html','datenschutz.html','was-wir-nicht-wissen.html','nachbesserungen.html','neu-geprueft.html'].includes(path)) assert.equal(await page.locator('meta[property="og:image"]').getAttribute('content'),'https://wirkarchitektur.de/og-wirkarchitektur.png');
 }
 // Fusszeile: jede handgeschriebene Seite fuehrt per Klick auf „Was wir nicht wissen“, die Methodenseiten bleiben unveraendert.
 for (const path of ['','impressum.html','datenschutz.html','404.html','was-wir-nicht-wissen.html','nachbesserungen.html','neu-geprueft.html']) {
  await page.goto(BASIS+'/'+path);
  await page.locator('footer a[href="/was-wir-nicht-wissen"]').click();
  await page.waitForURL(BASIS+'/was-wir-nicht-wissen');
  assert.equal(await page.locator('h1').textContent(),'Was wir nicht wissen', path);
 }
 for (const path of ['methode/index.html','methode/01-sprintplan-und-write-scope.html']) {
  await page.goto(BASIS+'/'+path);
  assert.equal(await page.locator('a[href="/was-wir-nicht-wissen"]').count(),0, path);
 }
 console.log('Sprungziel, CTA, Kontakt, erhaltene Abschnitte, Unterseiten-Fußzeilen, OG und „Was wir nicht wissen“: OK');
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
