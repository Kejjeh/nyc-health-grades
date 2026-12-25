// An invented city: what the health department and the owner's other sites answer.
// Nothing here is real: no restaurant, permit number, place_id, phone number or grade.
//
// Thirteen permits carry the checks. The rest is filler, there because the build refuses an
// answer that is too small to be true (dohmh.MIN_RESTAURANTS, sources.MIN_ROWS).

// Shaped like Google's place_ids: 27 characters. The family's badge file keeps the 8 before the last, "----joes".
const id = (name) => `ChIJ${name.padStart(22, '-')}x`;
const who = []; const inspections = [];
const permit = (camis, dba, boro, building, street, zipcode, phone, visits, at = [0, 0]) => {
  who.push({ camis, dba, boro, building, street, zipcode, phone, cuisine_description: 'Test Kitchen', latitude: String(at[0]), longitude: String(at[1]), last_inspected: `${visits.at(-1)[0]}T00:00:00.000` });
  for (const [day, grade, score, action = 'Violations were cited in the following area(s).'] of visits) {
    inspections.push({ camis, inspection_date: `${day}T00:00:00.000`, inspection_type: 'Cycle Inspection / Initial Inspection', action, score: String(score),
      ...(grade ? { grade, grade_date: `${day}T00:00:00.000` } : {}) });
  }
};
const CLOSED = 'Establishment Closed by DOHMH. Violations were cited in the following area(s) and those requiring immediate action were addressed.';

// By phone. The B is older than the A.
permit('1', "JOE'S PIZZA & PASTA", 'Manhattan', '7', 'CARMINE STREET', '10014', '2125550101', [['2025-02-01', 'B', 20], ['2026-03-05', 'A', 12]]);
// By name and building. Graded B, then inspected again with the grade still open.
permit('2', 'BLUE DOOR', 'Queens', '37-04', '74 STREET', '11372', '', [['2025-06-01', 'B', 18], ['2026-06-01', 'Z', 25]]);
// By distance: the roster has no phone or ZIP. It had an A, then it was closed.
permit('3', 'CANAL NOODLE', 'Manhattan', '200', 'CANAL STREET', '10013', '', [['2025-09-01', 'A', 9], ['2026-09-01', null, 61, CLOSED]], [40.718, -74.0]);
// Inspected, never graded. N is not a letter.
permit('4', 'NEW CORNER', 'Bronx', '10', 'ARTHUR AVENUE', '10458', '7185550104', [['2026-10-01', 'N', 30]]);
// Two of one chain in a ZIP, and the place is at neither.
permit('5', 'SHAKE PLACE', 'Manhattan', '1', 'PARK AVENUE', '10010', '', [['2026-01-10', 'A', 5]]);
permit('6', 'SHAKE PLACE', 'Manhattan', '200', 'PARK AVENUE', '10010', '', [['2026-01-11', 'C', 40]]);
// By name and borough alone.
permit('7', 'NONNA CARMELA', 'Brooklyn', '55', 'COURT STREET', '11201', '', [['2026-04-01', 'C', 33]]);
// Waiting for a first letter.
permit('8', 'OLIVE ROOM', 'Queens', '9', 'STEINWAY STREET', '11103', '7185550108', [['2026-05-01', 'P', 22]]);
// One hotel switchboard, two permits, the bar's the newer. Its C must not reach the dining room.
permit('9', 'HARBOR BAR', 'Manhattan', '100', 'WATER STREET', '10005', '2125550109', [['2026-07-03', 'C', 35]]);
permit('10', 'HARBOR DINING ROOM', 'Manhattan', '100', 'WATER STREET', '10005', '2125550109', [['2026-07-02', 'A', 10]]);
// A hostile name, matched by phone and building.
permit('11', '<IMG CLASS="planted" SRC="X">', 'Brooklyn', '66', 'BOND STREET', '11217', '7185550111', [['2026-08-01', 'A', 11]]);
// Two sites name the same place_id as two different restaurants.
permit('12', 'TWIN LEFT', 'Queens', '1', 'BROADWAY', '11106', '7185550112', [['2026-02-01', 'A', 7]]);
permit('13', 'TWIN RIGHT', 'Queens', '2', 'BROADWAY', '11106', '7185550113', [['2026-02-02', 'C', 41]]);
for (let i = 0; i < 15000; i++) permit(`f${i}`, `FILLER ${i}`, 'Staten Island', String(i), 'NOWHERE ROAD', '00000', '', [['2026-01-01', 'A', 1]]);

const eats = (name, title, more) => ({ id: id(name), name: title, phone: null, address: null, zip: null, borough: null, lat: null, lng: null, ...more });
const fill = (key, n, extra = {}) => Array.from({ length: n }, (_, i) => ({ [key === 'eats' ? 'id' : 'place_id']: `filler_${key}_${i}`, name: `Zq${key}${i}`, ...extra }));
const sources = {
  '/nyc-eats/data/restaurants.json': { restaurants: [
    eats('joes', "Joe's Pizza", { phone: '(212) 555-0101', address: '7 Carmine St, New York, NY 10014, USA', zip: '10014', borough: 'Manhattan' }),
    eats('blue', 'Blue Door', { address: '37-04 74th St, Jackson Heights, NY 11372, USA', zip: '11372', borough: 'Queens' }),
    eats('corner', 'New Corner', { phone: '(718) 555-0104', address: '10 Arthur Ave, Bronx, NY 10458, USA', zip: '10458', borough: 'Bronx' }),
    eats('shake', 'Shake Place', { address: '50 Park Ave, New York, NY 10010, USA', zip: '10010', borough: 'Manhattan' }),
    eats('olive', 'Olive Room', { phone: '(718) 555-0108', address: '9 Steinway St, Astoria, NY 11103, USA', zip: '11103', borough: 'Queens' }),
    eats('harbor', 'Harbor Dining Room', { phone: '(212) 555-0109', address: '100 Water St, New York, NY 10005, USA', zip: '10005', borough: 'Manhattan' }),
    eats('planted', 'Bond Street Counter', { phone: '(718) 555-0111', address: '66 Bond St, Brooklyn, NY 11217, USA', zip: '11217', borough: 'Brooklyn' }),
    eats('twin', 'Twin Left', { phone: '(718) 555-0112', address: '1 Broadway, Astoria, NY 11106, USA', zip: '11106', borough: 'Queens' }),
    ...fill('eats', 5000)] },
  '/nyc-restaurants/data/venues.json': { venues: [
    { place_id: id('canal'), name: 'Canal Noodle', address: 'Canal Street', borough: 'Manhattan', lat: 40.71854, lng: -74.0 },   // 60 m away: the same place
    { place_id: id('canal_far'), name: 'Canal Noodle', address: 'Canal Street', borough: 'Manhattan', lat: 40.7168, lng: -74.0 },   // 134 m away: not known to be
    { place_id: id('twin'), name: 'Twin Right', phone: '(718) 555-0113', address: '2 Broadway, Queens, NY, 11106', borough: 'Queens' },
    ...fill('roster', 1000)] },
  '/nyc-deals/data.json': { deals: [{ place_id: id('joes'), restaurant: "Joe's Pizza", phone: '(212) 555-0101' }], happy_hours: [] },
  '/omakase/pizza/data.json': [{ place_id: id('nonna'), name: 'Nonna Carmela', borough: 'Brooklyn' }, ...fill('pizza', 300)],
  '/omakase/omakase/data.json': fill('omakase', 50), '/omakase/italian/data.json': fill('italian', 50), '/omakase/ramen/data.json': fill('ramen', 40),
  '/omakase/bagels/data.json': fill('bagels', 15), '/omakase/dimsum/data.json': fill('dimsum', 30),
};

/* What offline.py serves. Two bad days: most graded places vanish, or the city answers short. */
export const good = { who, inspections, sources };
export const thin = { ...good, inspections: inspections.filter((r) => !['1', '7', '11'].includes(r.camis)) };
export const short = { ...good, who: who.slice(0, 500), inspections: inspections.slice(0, 500) };

/* Worked out by hand from the rows above, never from what the build printed. */
export const EXPECTED = {
  how: { [id('joes')]: ['1', 'phone'], [id('blue')]: ['2', 'name+building'], [id('canal')]: ['3', 'name within 75 m'], [id('corner')]: ['4', 'phone'],
    [id('nonna')]: ['7', 'unique name in borough'], [id('olive')]: ['8', 'phone'], [id('harbor')]: ['10', 'phone'], [id('planted')]: ['11', 'phone'] },
  // What a person looking into a wrong match reads: permit, rule, sites; visits and how the last one ended.
  report: { [id('joes')]: '1 phone eats+deal; 2 inspections, last outcome violations', [id('canal')]: '3 name within 75 m roster; 2 inspections, last outcome closed' },
  // One restaurant as the page's file holds it.
  joes: { place_id: id('joes'), name: "JOE'S PIZZA & PASTA", borough: 'Manhattan', address: '7 Carmine Street', zip: '10014', cuisine: 'Test Kitchen', grade: 'A',
    grade_date: '2026-03-05', pending: false, closed_on: null, last_inspected: '2026-03-05', inspection_type: 'Cycle Inspection / Initial Inspection', score: 12 },
  labels: { [id('joes')]: 'Health grade A', [id('blue')]: 'Health grade B', [id('canal')]: 'Closed by the Health Dept 2026-09-01', [id('nonna')]: 'Health grade C',
    [id('olive')]: 'Health grade pending', [id('harbor')]: 'Health grade A', [id('planted')]: 'Health grade A' },
  meta: { matched: 8, with_badge: 7, grades: { A: 4, B: 1, C: 1, none: 2 }, pending: 2, closed_by_dohmh: 1 },
  disagree: [id('twin')],
};
export const JOES = id('joes');

/* Badges from the other sites. The page reads one file that joins them: 8 characters a place, then per site
   a number a place (0 = no label, else 1 + its place in `values`). When it can't be had, it reads each site's
   own file. The label there is a different one, so a check can tell which was read. */
const at = (name, path) => ({ name, url: `https://kejjeh.github.io/${path}/#place={place_id}` });
const EATS = at('NYC Eats', 'nyc-eats'); const HOOD = at('NYC Food', 'nyc-food');
export const PACKED = { sites: { eats: EATS, grade: at('NYC health grades', 'nyc-health-grades'), hood: HOOD }, ids: '----blue' + '----joes',
  labels: { eats: { values: ['In NYC Eats'], at: [0, 1] }, grade: { values: ['Health grade A'], at: [0, 1] }, hood: { values: ['More in Jackson Heights', 'More in West Village'], at: [1, 2] } } };
export const LINKS = { sites: { eats: EATS }, places: { [JOES]: { eats: 'In NYC Eats, by its own file' } } };
export const HOODS = { site: HOOD, places: { [JOES]: { label: 'More in West Village' } } };
