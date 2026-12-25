# NYC health grades

The city's latest restaurant inspection grade for every restaurant on the owner's other
sites, keyed by Google `place_id`, at **https://kejjeh.github.io/nyc-health-grades/**.

- **Data:** [DOHMH restaurant inspection results](https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j),
  NYC Open Data. Free, no key. No Google call anywhere in this repo.
- **Which restaurants:** every place_id published by NYC Eats, the award roster (nyc-restaurants),
  NYC Deals (set menus and happy hours) and the omakase repo's NYC cuisine lists (omakase, Italian, pizza,
  ramen, bagels, dim sum), read from their GitHub Pages files.
- **Matching:** phone, then name and building in the ZIP, then name within 75 m, then a near-exact
  name unique in its borough. Anything ambiguous is left out and counted in `data/match_report.json`.
- **Published:**
  - `docs/grades.json`: the family index, `{site, places: {place_id: {label, grade}}}`. Every site's
    `docs/family.js` merges it in as site key `grade`, so each card can show "Health grade A"
    (nyc-deals ADR 0003, amended 2026-12-08).
  - `docs/data/places.json`: this site's own rows, packed by column (ADR 0002).
- **Refresh:** `.github/workflows/refresh.yml`, Tuesdays, and on demand from the Actions tab.

```bash
pip install -r requirements.txt
python -m pytest tests -q            # offline
python -m grades build               # network, free: ~1-2 min
python -m http.server 8790 --directory docs
```
