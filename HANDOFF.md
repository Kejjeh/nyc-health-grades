# Handoff

## State (2026-12-08)

Built. First refresh run on GitHub Actions; the four family PRs that merge `grades.json` into every
site's `family.js` (nyc-eats#25, nyc-deals#6, omakase#11, nyc-restaurants#57) add the badge.

## Next

- Compare grades against NYC Eats' own `grade` field for the place_ids both have; they share the
  phone/name rules, so disagreements point at a matching bug in one of them.
- Unmatched places: read `data/match_report.json` `unmatched_why`. The Omakase lists carry only a
  name and borough; most of their place_ids also come from NYC Eats with a phone.
- Possible later: the latest inspection's violations per restaurant (a third query, by camis).
