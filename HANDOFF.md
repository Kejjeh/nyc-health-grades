# Handoff

## State (2026-12-08)

Built. First refresh run on GitHub Actions; the four family PRs that merge `grades.json` into every
site's `family.js` (nyc-eats#25, nyc-deals#6, omakase#11, nyc-restaurants#57) add the badge.

## Next

- Done 2026-12-25: compared grades with NYC Eats' `grade` field. 6,363 of 7,965 shared place_ids agreed; most of the
  rest are only the two sites' different windows (3 years here, 18 months there). It found old permits winning a
  phone tie, fixed here in `match.Index`; `nyceats/spine.py` breaks the same tie by lowest camis.
- `inspection_type` (and sometimes `outcome`) changes between refreshes when one day has two kinds of visit:
  `dohmh.summarize` takes the last row, and the city does not return those rows in a fixed order.
- A food hall's shared phone matches on phone and building with no name in common (Jacob's Pickles, 55 Water St,
  gets a neighbour's record). ADR 0001 asks for a similar name; tightening the rule is the owner's call.
- Unmatched places: read `data/match_report.json` `unmatched_why`. The Omakase lists carry only a
  name and borough; most of their place_ids also come from NYC Eats with a phone.
- Possible later: the latest inspection's violations per restaurant (a third query, by camis).
