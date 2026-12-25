// Runs the real build on an invented city, then opens the real page on what the build wrote.
//
//   node .claude/skills/verify/verify.mjs       (PYTHON=... to choose the interpreter)
//
// Offline. The build runs in a copy under the system's temporary folder, so the committed files
// in docs/ and data/ are never written. The page is docs/index.html with its own scripts, in jsdom.
// jsdom has no layout engine, so this cannot see what CSS does (SKILL.md, step 3).
// Exit 0 all passed, 1 a check failed, 2 jsdom or Python's requests is missing.
process.exitCode = 1;       // until the last line says otherwise: a run that dies early has not passed
process.env.TZ = 'America/Los_Angeles';     // a date must not slip a day west of New York
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { EXPECTED, good, HOODS, JOES, LINKS, PACKED, short, thin } from './world.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '..', '..', '..');
const DOCS = join(ROOT, 'docs');
const CACHE = process.env.NYC_GRADES_VERIFY_DEPS || join(homedir(), '.cache', 'nyc-health-grades-verify');
if (!existsSync(join(CACHE, 'node_modules', 'jsdom'))) {
  console.error(`jsdom is missing. It stays outside the repo:\n  npm install --prefix "${CACHE}" jsdom@31`);
  process.exit(2);
}
const python = [process.env.PYTHON, 'python3', 'python'].filter(Boolean).find((p) => spawnSync(p, ['-c', 'import requests']).status === 0);
if (!python) { console.error('No Python with requests was found. Run: pip install -r requirements.txt'); process.exit(2); }
const { JSDOM, VirtualConsole, requestInterceptor } = createRequire(join(CACHE, 'x.js'))('jsdom');

/* ---------- checks ---------- */

let passed = 0; let failed = 0;
const problems = [];
const check = (name, ok, got) => {
  if (ok) { passed += 1; console.log(`  ok    ${name}`); } else { failed += 1; console.log(`  FAIL  ${name}${got === undefined ? '' : `\n          got: ${got}`}`); }
};
const sorted = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, sorted(v[k])])) : v);
const same = (name, got, want) => check(name, JSON.stringify(sorted(got)) === JSON.stringify(sorted(want)), JSON.stringify(got));
process.on('unhandledRejection', (e) => problems.push(`unhandled rejection: ${e?.message || e}`));
process.on('uncaughtException', (e) => problems.push(`uncaught: ${e?.message || e}`));
const read = (...p) => JSON.parse(readFileSync(join(...p), 'utf8'));

/* places.json holds a column per field: a value per row, or {values, at} with an index per row (ADR 0002).
   Read here on purpose without docs/app.js `unpack`, so that a mistake there shows. */
function rowsOf({ places: columns }) {
  const rows = columns.place_id.map(() => ({}));
  for (const [field, c] of Object.entries(columns)) {
    const { length } = Array.isArray(c) ? c : c.at;
    if (length !== rows.length) throw new Error(`places.json: ${field} has ${length} values for ${rows.length} rows`);
    rows.forEach((r, i) => { r[field] = Array.isArray(c) ? c[i] : c.values[c.at[i]]; });
  }
  return rows;
}

/* ---------- the build ---------- */

function build(tmp) {
  console.log('\nThe build, on an invented city');
  cpSync(join(ROOT, 'grades'), join(tmp, 'grades'), { recursive: true, filter: (f) => !f.includes('__pycache__') });
  const run = (world, ...flags) => {
    writeFileSync(join(tmp, 'answers.json'), JSON.stringify(world));
    return spawnSync(python, ['-B', join(HERE, 'offline.py'), tmp, join(tmp, 'answers.json'), 'build', ...flags], { encoding: 'utf8' });
  };
  const first = run(good);
  check('python -m grades build finishes', first.status === 0, first.stderr.trim().split('\n').slice(-3).join(' | '));
  const places = read(tmp, 'docs', 'data', 'places.json');
  const index = read(tmp, 'docs', 'grades.json');
  const report = read(tmp, 'data', 'match_report.json'); const rows = rowsOf(places);
  same('each place got the right permit, by the right rule, and no other place got one',
    Object.fromEntries(Object.entries(report.matched_to).map(([pid, line]) => [pid, /^(\S+) (.+) \S+; /.exec(line)?.slice(1)])), EXPECTED.how);
  same('the match report says which sites and how the last visit ended', Object.fromEntries(Object.keys(EXPECTED.report).map((k) => [k, report.matched_to[k]])), EXPECTED.report);
  same("the page's file has the same 8, each once", rows.map((r) => r.place_id).sort(), Object.keys(EXPECTED.how).sort());
  same("and Joe's row, unpacked, is right in every field", rows.find((r) => r.place_id === JOES), EXPECTED.joes);
  same('the badges the other sites read', Object.fromEntries(Object.entries(index.places).map(([k, v]) => [k, v.label])), EXPECTED.labels);
  same('the totals', Object.fromEntries(Object.keys(EXPECTED.meta).map((k) => [k, places.meta[k]])), EXPECTED.meta);
  same('two sites that disagree leave the place out, and the report says so', report.sources_disagree, EXPECTED.disagree);

  const before = readFileSync(join(tmp, 'docs', 'grades.json'), 'utf8');
  const kept = () => readFileSync(join(tmp, 'docs', 'grades.json'), 'utf8') === before;
  const fewer = run(thin);
  check('4 badges after 7 are refused, and the published file is untouched', fewer.status !== 0 && /refusing to publish: 4 graded places, down from 7/.test(fewer.stderr) && kept(), `exit ${fewer.status}: ${fewer.stderr.trim().slice(-200)}`);
  const outage = run(short);
  check('a short answer from the city is refused too', outage.status !== 0 && /refusing: DOHMH gave/.test(outage.stderr) && kept(), `exit ${outage.status}: ${outage.stderr.trim().slice(-200)}`);
  return { places, index };
}

/* ---------- the browser ---------- */

let boots = 0;
async function open({ places, index }, { hash = '', joined = true } = {}) {
  const html = readFileSync(join(DOCS, 'index.html'), 'utf8');
  const virtualConsole = new VirtualConsole();
  virtualConsole.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) problems.push(`page error: ${e.cause?.message || e.message}`); });
  for (const level of ['error', 'warn']) virtualConsole.on(level, (...a) => problems.push(`console.${level}: ${a.join(' ')}`));
  const site = 'https://kejjeh.github.io/nyc-health-grades/';
  const { window } = new JSDOM(html, {
    url: site + hash, runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole,
    resources: { interceptors: [requestInterceptor((req) => {
      const file = join(DOCS, new URL(req.url).pathname.replace('/nyc-health-grades/', ''));
      if (req.url.startsWith(site) && existsSync(file)) return new Response(readFileSync(file), { headers: { 'content-type': /\.css/.test(req.url) ? 'text/css' : 'text/javascript' } });
      problems.push(`the page loads ${req.url}, which docs/ does not have`);
      return new Response('', { status: 404 });
    })] },
  });
  await new Promise((go) => { window.addEventListener('load', go); });
  const answers = { '/nyc-health-grades/data/places.json': places, '/nyc-health-grades/grades.json': index, '/nyc-food/family.json': joined ? PACKED : null, '/nyc-deals/links.json': structuredClone(LINKS), '/nyc-food/places.json': HOODS };
  // jsdom does not run module scripts, so the page's own module is imported here, with this page as its globals.
  globalThis.fetch = window.fetch = async (input) => {
    const url = new URL(String(input), window.location.href);
    const body = url.origin === 'https://kejjeh.github.io' ? answers[url.pathname] : undefined;
    if (body === undefined) problems.push(`unknown address: ${url.href}`);
    return new Response(JSON.stringify(body ?? {}), { status: body ? 200 : 503 });
  };
  for (const k of ['document', 'location', 'Option', 'Family']) Object.defineProperty(globalThis, k, { value: window[k], configurable: true });
  globalThis.addEventListener = window.addEventListener.bind(window);
  const { document } = window;
  for (const s of document.querySelectorAll('script[type=module]')) await import(`${pathToFileURL(join(DOCS, s.getAttribute('src').split('?')[0]))}?boot=${boots += 1}`);
  const $ = (s) => document.querySelector(s);
  const text = (n) => (typeof n === 'string' ? $(n) : n)?.textContent.replace(/\s+/g, ' ').trim() ?? '(missing)';
  const fire = (s, value, type) => { if (!$(s)) throw new Error(`nothing on the page for ${s}`); $(s).value = value; $(s).dispatchEvent(new window.Event(type, { bubbles: true })); };
  const p = {
    window, $, text,
    names: () => [...document.querySelectorAll('#list h3')].map((n) => n.textContent),
    lines: (name) => [...[...document.querySelectorAll('#list .place')].find((n) => n.querySelector('h3').textContent.startsWith(name)).querySelectorAll('p')].map(text),
    card: (name) => p.lines(name).join(' | '),
    pick: (s, value) => fire(s, value, 'change'),
    type: (value) => fire('#q', value, 'input'),
    until: async (what, fn) => {
      for (const end = Date.now() + 5000; Date.now() < end;) { if (fn()) { check(what, true); return; } await new Promise((go) => setTimeout(go, 20)); }
      check(`${what} (waited 5 s)`, false, text('main').slice(0, 200));
    },
    quiet: (step) => {
      if ($('.planted')) problems.push('markup from the data was rendered');
      same(`${step}: no errors, unknown addresses or planted markup`, problems.splice(0), []);
    },
  };
  return p;
}

const PLANTED = '<img Class="planted" Src="x">';      // the city's capitals, put in title case
async function page(built) {
  console.log('\nThe page, on what the build wrote');
  let p = await open(built);
  await p.until('it lists all 8, A to Z', () => p.names().join() === [PLANTED, 'Blue Door', 'Canal Noodle', 'Harbor Dining Room', "Joe's Pizza & Pasta", 'New Corner', 'Nonna Carmela', 'Olive Room'].join());
  const today = new Date(built.places.meta.generated_at).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' });
  same('it says when, and how many', p.text('#updated'), `Inspections as of ${today} · 8 restaurants matched`);
  await p.until('badges from the other sites arrive', () => /Elsewhere: In NYC Eats · More in West Village/.test(p.card("Joe's")));
  same('a card: grade and date, where, and the last visit', p.lines("Joe's").slice(0, 3), ['Grade A · graded Mar 5, 2026', '7 Carmine Street, Manhattan, 10014 · Test Kitchen',
    'Last inspected Mar 5, 2026 · 12 violation points · Cycle Inspection / Initial Inspection']);
  same('an open re-inspection, no letter yet, and never graded read differently', ['Blue', 'Olive', 'New'].map((n) => p.lines(n)[0]), ['Grade B, re-grade pending · graded Jun 1, 2025', 'Grade pending', 'No grade yet']);
  check('a closure shows its date, not a letter', /^Closed by the Health Dept/.test(p.lines('Canal')[0]) && /^Closed Sep 1, 2026/.test(p.lines('Canal')[2]) && !/Grade A/.test(p.card('Canal')), p.card('Canal'));
  p.quiet('opening the page');

  const by = (v) => { p.pick('#grade', v); return p.names().map((n) => n.split(' ')[0]).join(' '); };
  same('the grade menu', ['A', 'B', 'C', 'pending', 'closed', 'none'].map(by), ["<img Harbor Joe's", 'Blue', 'Nonna', 'Blue Olive', 'Canal', 'New']);
  p.pick('#grade', 'any');
  same('the boroughs on offer', [...p.$('#borough').options].map((o) => o.value), ['any', 'Bronx', 'Brooklyn', 'Manhattan', 'Queens']);
  p.pick('#borough', 'Queens');
  same('a borough and its count', [p.names(), p.text('#count')], [['Blue Door', 'Olive Room'], '2 of 8 restaurants']);
  p.type('carmine');
  check('filters add up, and an empty list says so', p.names().length === 0 && !p.$('#empty').hidden && /Nothing matches/.test(p.text('#empty')), p.text('#empty'));
  p.pick('#borough', 'any');
  same('search finds a street', p.names(), ["Joe's Pizza & Pasta"]);
  p.quiet('filters');
  p.window.close();

  p = await open(built, { hash: built.index.site.url.split('/').pop().replace('{place_id}', JOES), joined: false });
  await p.until('the badge link from another site opens that one restaurant', () => p.names().join() === "Joe's Pizza & Pasta" && /followed a link/.test(p.text('#count')));
  await p.until("without the joined badge file, each site's own file is read", () => /Elsewhere: In NYC Eats, by its own file · More in West Village/.test(p.card("Joe's")));
  p.$('#count a').click();
  await p.until('and one press shows every restaurant again', () => p.names().length === 8);
  p.quiet('a linked restaurant');
  p.window.close();
}

async function committed() {
  console.log('\nThe committed docs/');
  const places = read(DOCS, 'data', 'places.json'); const index = read(DOCS, 'grades.json');
  const rows = rowsOf(places); const n = rows.length;
  const badge = (r) => (r.closed_on ? `Closed by the Health Dept ${r.closed_on}` : r.grade ? `Health grade ${r.grade}` : r.pending ? 'Health grade pending' : null);
  const want = Object.fromEntries(rows.filter(badge).map((r) => [r.place_id, { label: badge(r), grade: r.grade }]));
  const apart = [...new Set([...Object.keys(want), ...Object.keys(index.places)])].filter((k) => JSON.stringify(sorted(want[k])) !== JSON.stringify(sorted(index.places[k])));
  same(`grades.json says the same as the ${n.toLocaleString()} rows of places.json`, apart.slice(0, 3), []);
  check('the counts in meta agree with the rows', places.meta.matched === n && places.meta.with_badge === Object.keys(index.places).length, JSON.stringify(places.meta));
  const p = await open({ places, index }, { joined: false });
  await p.until('the page opens on it, 100 at a time', () => p.names().length === 100 && p.text('#count') === `${n.toLocaleString()} of ${n.toLocaleString()} restaurants`);
  p.$('#more').click();
  same('Show more adds 100', p.names().length, 200);
  const cs = rows.filter((r) => r.grade === 'C' && !r.closed_on).length;
  p.pick('#grade', 'C');
  same('grade C finds every C that is not closed, back at the top', [p.text('#count').split(' ')[0], p.names().length], [cs.toLocaleString(), Math.min(100, cs)]);
  // The page unpacks the file itself. Follow a link to a few rows, end to end, and compare every fact on the card.
  const day = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' });
  const wrong = [];
  const few = new Set([0, 0.2, 0.4, 0.6, 0.8, 1].map((x) => rows[Math.round(x * (n - 1))]).concat(rows.find((r) => r.closed_on) ?? []));
  for (const r of few) {
    await new Promise((go) => { p.window.addEventListener('hashchange', go, { once: true }); p.window.location.hash = `#place=${r.place_id}`; });
    const card = [p.names().join(), ...p.lines('')].join(' | ').replace(/\s+/g, ' ').toLowerCase();
    const facts = [r.name, [r.address, r.borough, r.zip].filter(Boolean).join(', '), r.cuisine, r.closed_on ? `closed ${day(r.closed_on)}` : `last inspected ${day(r.last_inspected)}`,
      r.score !== null && `${r.score} violation points`, r.inspection_type, !r.closed_on && r.grade && `grade ${r.grade}`, !r.closed_on && r.grade && `graded ${day(r.grade_date)}`];
    for (const f of facts.filter(Boolean)) if (!card.includes(f.replace(/\s+/g, ' ').trim().toLowerCase())) wrong.push(`${r.place_id}: no "${f}" in ${card}`);
  }
  same(`${few.size} real restaurants, first to last, read on their cards as in the file`, wrong.slice(0, 2), []);
  const [id, first] = Object.entries(index.places)[0];
  const links = await p.window.Family.loadLinks();
  same('family.js reads grades.json as the other sites do', p.window.Family.badgesFor(links, id, []).filter((b) => b.key === 'grade').map((b) => [b.label, b.url]), [[first.label, `https://kejjeh.github.io/nyc-health-grades/#place=${id}`]]);
  p.quiet('the real grades');
  p.window.close();
}

const tmp = mkdtempSync(join(tmpdir(), 'grades-verify-'));
let finished = false;
try {
  await page(build(tmp));
  await committed();
  finished = true;
} catch (e) {
  check('the run gets to the end', false, [e?.message || String(e), ...problems].join(' | '));
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
console.log(`\n${passed} passed, ${failed} failed\n${finished && !failed ? 'VERIFY PASSED' : 'VERIFY FAILED'}`);
process.exit(finished && !failed ? 0 : 1);
