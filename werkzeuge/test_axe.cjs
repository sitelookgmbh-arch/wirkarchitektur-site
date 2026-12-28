// Barrierefreiheit: axe-core (WCAG 2.1 A und AA) auf jeder Seite der Sitemap und auf 404.html,
// je einmal hell und einmal dunkel (prefers-color-scheme), jeder Lauf bei 1280 und 375 px: Ob ein
// Codeblock scrollt, haengt von der Breite ab. Exit 1 bei mindestens einem Fund.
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
// Nur nachweislich falsche Funde: { regel, selektor, grund }. Beides muss genau passen; eine
// Ausnahme, die nichts mehr trifft, laesst den Test scheitern.
const AUSNAHMEN = [];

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

const benutzt = new Set();
const ausgenommen = (regel, selektor) => {
  const i = AUSNAHMEN.findIndex((a) => a.regel === regel && a.selektor === selektor);
  if (i >= 0) benutzt.add(i);
  return i >= 0;
};

// Prueft eine Seite in einem Modus; stil dient nur dem Rot-Beweis.
async function pruefe(browser, pfad, modus, stil) {
  const kontext = await browser.newContext({ colorScheme: modus, viewport: { width: BREITEN[0], height: 900 } });
  const page = await kontext.newPage();
  await page.route(ohneEndung, (route) => route.continue({ url: route.request().url().replace(/(\?|#|$)/, '.html$1') }));
  const antwort = await page.goto(BASIS + pfad);
  assert.equal(antwort.status(), 200, pfad);
  assert.ok(await page.evaluate((m) => matchMedia(`(prefers-color-scheme: ${m})`).matches, modus), `Modus ${modus} wirkt nicht`);
  if (stil) await page.addStyleTag({ content: stil });
  const funde = [];
  const unklar = [];
  for (const breite of BREITEN) {
    await page.setViewportSize({ width: breite, height: 900 });
    const ergebnis = await new AxeBuilder({ page }).withTags(TAGS).analyze();
    assert.ok(ergebnis.passes.length > 0, `${pfad}: axe hat keine Regel angewendet`);
    funde.push(...auswerten(ergebnis, breite));
    unklar.push(...ergebnis.incomplete.map((r) => `${r.id} (${r.nodes.length}, ${breite} px)`));
  }
  await kontext.close();
  return { funde, unklar };
}

function auswerten(ergebnis, breite) {
  return ergebnis.violations.map((v) => ({
    regel: v.id,
    breite,
    stellen: v.nodes.map((n) => ({ selektor: n.target.flat().join(' '), hinweis: (n.any[0] || n.all[0] || n.none[0] || {}).message || '' }))
      .filter((s) => !ausgenommen(v.id, s.selektor)),
  })).filter((f) => f.stellen.length > 0);
}

(async () => {
  assert.ok(urlZahl > 0, 'Sitemap ohne Eintrag');
  const browser = await chromium.launch({ headless: true });

  // Rot-Beweis: Ein Kontrastfehler nur im Dunkelmodus faellt dort auf und hell nicht.
  const fehler = '@media (prefers-color-scheme: dark) { .lead { color: #3a3d42 !important; } }';
  const rot = {};
  for (const modus of MODI) {
    const { funde } = await pruefe(browser, '/', modus, fehler);
    rot[modus] = funde.some((f) => f.regel === 'color-contrast' && f.stellen.some((s) => s.selektor.includes('.lead')));
  }
  assert.deepEqual(rot, { light: false, dark: true }, 'Rot-Beweis: eingebauter Kontrastfehler nicht erkannt');
  console.log('Rot-Beweis: eingebauter Kontrastfehler im Dunkelmodus erkannt, hell ohne Fund');

  let summe = 0;
  let laeufe = 0;
  const geprueft = new Set();
  for (const pfad of seiten) {
    for (const modus of MODI) {
      const { funde, unklar } = await pruefe(browser, pfad, modus);
      laeufe += 1;
      geprueft.add(pfad);
      for (const f of funde) {
        summe += f.stellen.length;
        console.log(`FUND    ${pfad}  ${modus}  ${f.breite} px  ${f.regel}  Anzahl ${f.stellen.length}`);
        for (const s of f.stellen) console.log(`          ${s.selektor}  ${s.hinweis}`);
      }
      if (funde.length === 0) console.log(`ok      ${pfad}  ${modus}`);
      if (unklar.length > 0) console.log(`        von axe nicht entscheidbar: ${unklar.join(', ')}`);
    }
  }
  await browser.close();

  console.log(`${geprueft.size} Seiten, ${laeufe} Läufe (je ${BREITEN.join(' und ')} px), ${summe} Funde, ${AUSNAHMEN.length} Ausnahmen`);
  assert.ok(geprueft.size >= urlZahl + 1, `Nur ${geprueft.size} Seiten geprüft, erwartet ${urlZahl + 1}`);
  assert.equal(laeufe, geprueft.size * MODI.length);
  assert.equal(benutzt.size, AUSNAHMEN.length, 'Eine Ausnahme trifft nichts mehr und muss weg');
  if (summe > 0) process.exit(1);
})().catch((e) => { console.error(e); process.exit(1); });
