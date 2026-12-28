// Barrierefreiheit: axe-core (WCAG 2.1 A und AA) auf jeder Seite der Sitemap und auf 404.html,
// je einmal hell und einmal dunkel (prefers-color-scheme), jeder Lauf bei 1280 und 375 px: Ob ein
// Codeblock scrollt, haengt von der Breite ab. Exit 1 bei mindestens einem Fund, bei einem offenen
// Kontrastfall ohne Bewertung und wenn eine Seite ohne ihr Stylesheet geprueft wuerde.
//
// Aufruf und Einrichtung: README.md, Abschnitt „Barrierefreiheit“. Braucht einen lokalen Server
// im Wurzelordner der Site (Port 8765 oder AXE_PORT).
const { chromium } = require('playwright');
const { AxeBuilder } = require('@axe-core/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const BASIS = 'http://localhost:' + (process.env.AXE_PORT || 8765);
const DOMAIN = 'https://wirkarchitektur.de';
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'];
const MODI = ['light', 'dark'];
const BREITEN = [1280, 375];
// Nur nachweislich falsche Funde: { regel, selektor, grund }.
const AUSNAHMEN = [];
// Offene Kontrastfaelle, die axe nicht entscheiden kann und die ein Mensch angesehen hat:
// { seite, regel, selektor, grund }.
const BEWERTET = [];
// In beiden Listen muss jeder Eintrag genau passen und auf den echten Seiten etwas treffen, sonst
// scheitert der Test.
for (const e of [...AUSNAHMEN, ...BEWERTET]) assert.ok(e.grund && e.grund.trim(), `Eintrag ohne Grund: ${JSON.stringify(e)}`);

// Cloudflare Pages liefert /seite aus seite.html; der lokale http.server kann das nicht (wie in
// test_navigation.cjs).
const ohneEndung = (url) => { const u = new URL(url); return u.origin === BASIS && u.pathname !== '/' && !u.pathname.endsWith('/') && !u.pathname.split('/').pop().includes('.'); };

const sitemap = fs.readFileSync(path.join(__dirname, '..', 'sitemap.xml'), 'utf8');
const urlZahl = (sitemap.match(/<url>/g) || []).length;
const pfade = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => {
  assert.ok(m[1].startsWith(DOMAIN + '/'), `Fremde Adresse in der Sitemap: ${m[1]}`);
  return m[1].slice(DOMAIN.length);
});
const seiten = [...new Set([...pfade, '/404.html'])];

// Hintergrund von body laut styles.css, hell und dunkel: Nur das Stylesheet setzt ihn.
const papier = [...fs.readFileSync(path.join(__dirname, '..', 'styles.css'), 'utf8').matchAll(/--papier:\s*#([0-9a-f]{6});/gi)]
  .map((m) => `rgb(${[0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)).join(', ')})`);
assert.equal(new Set(papier).size, 2, 'styles.css: --papier hell und dunkel nicht eindeutig');
const HINTERGRUND = { light: papier[0], dark: papier[1] };

const versionen = {};
const paketVersion = (name) => {
  let ordner = path.dirname(require.resolve(name));
  while (!fs.existsSync(path.join(ordner, 'package.json')) || JSON.parse(fs.readFileSync(path.join(ordner, 'package.json'))).name !== name) {
    assert.notEqual(path.dirname(ordner), ordner, `package.json zu ${name} nicht gefunden`);
    ordner = path.dirname(ordner);
  }
  return JSON.parse(fs.readFileSync(path.join(ordner, 'package.json'))).version;
};

// Prueft eine Seite in einem Modus. stil und ohneStylesheet dienen nur den Rot-Beweisen.
async function pruefe(browser, pfad, modus, { stil, ohneStylesheet } = {}) {
  const kontext = await browser.newContext({ colorScheme: modus, viewport: { width: BREITEN[0], height: 900 } });
  try {
    const page = await kontext.newPage();
    const cssStatus = [];
    const fehlgeschlagen = [];
    const melde = (url, was) => {
      const u = new URL(url);
      if (u.origin !== BASIS || u.pathname === '/favicon.ico') return;
      if (ohneStylesheet && u.pathname === '/styles.css') return;
      fehlgeschlagen.push(`${u.pathname} (${was})`);
    };
    page.on('requestfailed', (r) => melde(r.url(), (r.failure() || {}).errorText));
    page.on('response', (r) => {
      if (new URL(r.url()).pathname === '/styles.css') cssStatus.push(r.status());
      if (r.status() >= 400) melde(r.url(), r.status());
    });
    await page.route(ohneEndung, (route) => route.continue({ url: route.request().url().replace(/(\?|#|$)/, '.html$1') }));
    if (ohneStylesheet) await page.route((url) => new URL(url).pathname === '/styles.css', (route) => route.fulfill({ status: 404, body: '' }));

    const antwort = await page.goto(BASIS + pfad);
    assert.equal(antwort.status(), 200, pfad);
    assert.ok(await page.evaluate((m) => matchMedia(`(prefers-color-scheme: ${m})`).matches, modus), `Modus ${modus} wirkt nicht`);
    await stylesheetPruefen(page, pfad, modus, cssStatus);

    if (stil) await page.addStyleTag({ content: stil });
    const funde = [];
    const offen = [];
    for (const breite of BREITEN) {
      await page.setViewportSize({ width: breite, height: 900 });
      const ergebnis = await new AxeBuilder({ page }).withTags(TAGS).analyze();
      assert.ok(ergebnis.passes.length > 0, `${pfad}: axe hat keine Regel angewendet`);
      versionen['axe-core'] = ergebnis.testEngine.version;
      funde.push(...stellen(ergebnis.violations, pfad, modus, breite));
      offen.push(...stellen(ergebnis.incomplete, pfad, modus, breite));
    }
    assert.deepEqual(fehlgeschlagen, [], `${pfad} ${modus}: Anfragen an die eigene Seite fehlgeschlagen`);
    return { funde, offen };
  } finally {
    await kontext.close();
  }
}

// Ohne Stylesheet liefe axe ueber eine ungestaltete Seite und meldete gruen.
async function stylesheetPruefen(page, pfad, modus, cssStatus) {
  const ist = await page.evaluate(() => {
    const blatt = [...document.styleSheets].find((b) => b.href && new URL(b.href).pathname === '/styles.css');
    let regeln = 0;
    try { regeln = blatt ? blatt.cssRules.length : 0; } catch { /* nicht lesbar zaehlt als leer */ }
    return { regeln, hintergrund: getComputedStyle(document.body).backgroundColor };
  });
  const gut = cssStatus.length > 0 && cssStatus.every((s) => s === 200) && ist.regeln > 0 && ist.hintergrund === HINTERGRUND[modus];
  assert.ok(gut, `Stylesheet nicht angewendet: ${pfad} ${modus}, Status ${cssStatus.join(',') || 'keine Antwort'}, ${ist.regeln} Regeln, Hintergrund ${ist.hintergrund} statt ${HINTERGRUND[modus]}`);
}

const stellen = (ergebnisse, seite, modus, breite) => ergebnisse.flatMap((r) => r.nodes.map((n) => ({
  seite, modus, breite, regel: r.id, selektor: n.target.flat().join(' '), hinweis: (n.any[0] || n.all[0] || n.none[0] || {}).message || '',
})));

// Was macht rot? Jeder Fund ohne Ausnahme und jeder offene Kontrastfall ohne Bewertung. benutzt
// sammelt die getroffenen Eintraege; nur der Lauf ueber die echten Seiten gibt es mit.
function werten({ funde, offen }, { ausnahmen, bewertet, benutzt = new Set() }) {
  const treffer = (liste, s) => {
    const e = liste.find((x) => x.regel === s.regel && x.selektor === s.selektor && (liste !== bewertet || x.seite === s.seite));
    if (e) benutzt.add(e);
    return Boolean(e);
  };
  return {
    funde: funde.filter((s) => !treffer(ausnahmen, s)),
    offenRot: offen.filter((s) => s.regel === 'color-contrast' && !treffer(bewertet, s)),
  };
}

const zeile = (art, s) => `${art}  ${s.seite}  ${s.modus}  ${s.breite} px  ${s.regel}  ${s.selektor}  ${s.hinweis}`;

// Rot-Beweise auf der Startseite, je Modus im eigenen Kontext. Ihre Ergebnisse gehen nicht in den
// Bericht ein, und die Listen AUSNAHMEN und BEWERTET gelten hier nicht.
async function rotBeweise(browser) {
  const leer = { ausnahmen: [], bewertet: [] };
  const amLead = (liste) => liste.filter((s) => s.regel === 'color-contrast' && s.selektor.includes('.lead'));

  const kontrast = {};
  for (const modus of MODI) {
    const e = await pruefe(browser, '/', modus, { stil: '@media (prefers-color-scheme: dark) { .lead { color: #3a3d42 !important; } }' });
    kontrast[modus] = amLead(werten(e, leer).funde).length > 0;
  }
  assert.deepEqual(kontrast, { light: false, dark: true }, 'Rot-Beweis: eingebauter Kontrastfehler nicht erkannt');
  console.log('Rot-Beweis: eingebauter Kontrastfehler im Dunkelmodus erkannt, hell ohne Fund');

  for (const modus of MODI) {
    await assert.rejects(pruefe(browser, '/', modus, { ohneStylesheet: true }), /^AssertionError.*Stylesheet nicht angewendet/, `Rot-Beweis R1: fehlendes Stylesheet nicht erkannt (${modus})`);
  }
  console.log('Rot-Beweis R1: fehlendes Stylesheet (404) erkannt, hell und dunkel');

  for (const modus of MODI) {
    const e = await pruefe(browser, '/', modus, { stil: '.lead { background-image: linear-gradient(#000,#fff) !important; }' });
    const offen = amLead(e.offen);
    assert.ok(offen.length > 0, `Rot-Beweis R2: axe meldet keinen offenen Kontrastfall (${modus})`);
    assert.equal(werten({ funde: [], offen }, leer).offenRot.length, offen.length, `Rot-Beweis R2: offener Kontrastfall nicht als rot gewertet (${modus})`);
  }
  console.log('Rot-Beweis R2: offener Kontrastfall erkannt und ohne Bewertung rot, hell und dunkel');
}

(async () => {
  assert.ok(urlZahl > 0, 'Sitemap ohne Eintrag');
  const browser = await chromium.launch({ headless: true });
  await rotBeweise(browser);

  const benutzt = new Set();
  const summe = { funde: 0, offen: 0, offenRot: 0 };
  let laeufe = 0;
  const geprueft = new Set();
  for (const pfad of seiten) {
    for (const modus of MODI) {
      const ergebnis = await pruefe(browser, pfad, modus);
      const { funde, offenRot } = werten(ergebnis, { ausnahmen: AUSNAHMEN, bewertet: BEWERTET, benutzt });
      laeufe += 1;
      geprueft.add(pfad);
      summe.funde += funde.length;
      summe.offen += ergebnis.offen.length;
      summe.offenRot += offenRot.length;
      for (const s of funde) console.log(zeile('FUND ', s));
      for (const s of ergebnis.offen) console.log(zeile(offenRot.includes(s) ? 'OFFEN, ohne Bewertung' : 'offen', s));
      if (funde.length === 0 && ergebnis.offen.length === 0) console.log(`ok     ${pfad}  ${modus}`);
    }
  }
  await browser.close();

  versionen['@axe-core/playwright'] = paketVersion('@axe-core/playwright');
  versionen.playwright = paketVersion('playwright');
  console.log('Versionen: ' + Object.entries(versionen).map((v) => v.join(' ')).join(', '));
  console.log(`${geprueft.size} Seiten, ${laeufe} Läufe (je ${BREITEN.join(' und ')} px), ${summe.funde} Funde, ${summe.offen} offen, ${AUSNAHMEN.length} Ausnahmen`);
  assert.ok(geprueft.size >= urlZahl + 1, `Nur ${geprueft.size} Seiten geprüft, erwartet ${urlZahl + 1}`);
  assert.equal(laeufe, geprueft.size * MODI.length);
  const unbenutzt = [...AUSNAHMEN, ...BEWERTET].filter((e) => !benutzt.has(e));
  assert.deepEqual(unbenutzt, [], 'Eintrag trifft nichts mehr und muss weg');
  if (summe.offenRot > 0) console.log(`${summe.offenRot} offene Kontrastfälle ohne Bewertung: ansehen und in BEWERTET begründen oder beheben`);
  if (summe.funde > 0 || summe.offenRot > 0) process.exit(1);
})().catch((e) => { console.error(e); process.exit(1); });
