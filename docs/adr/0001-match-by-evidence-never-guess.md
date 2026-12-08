# 0001. Grades travel by place_id, matched by evidence, never guessed

Date: 2026-12-08. Status: accepted (owner asked for a grades file every site's family.js can read,
"the same way links.json works").

## Context

The city keys restaurants by `camis`; the owner's sites key them by Google `place_id`. A wrong match
would print a C, or a closure, on a restaurant that has neither.

## Decision

- Candidates come from the family's published Pages files (no checkouts, no Google calls).
- Rules in order: same phone with a similar name (most similar first when a switchboard is shared);
  similar name (>= 0.80) at the same building in the ZIP; the only similar name in a ZIP when no
  building is known; the only similar name within 75 m; for name-and-borough-only rows, the only
  near-exact (>= 0.95) name of 6+ letters in the borough.
- Sources disagreeing on a place, or two place_ids landing on one camis, leave the place out.
- `docs/grades.json` is `{site, places: {place_id: {label, grade}}}`, the shape nyc-deals ADR 0003's
  amendment lets `family.js` merge in as site key `grade`.

## Consequences

Some restaurants have no grade badge. `data/match_report.json` counts them and why.
