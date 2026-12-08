# 0001. Grades travel by place_id, matched by evidence, never guessed

Date: 2026-12-08. Status: accepted (owner asked for a grades file every site's family.js can read,
"the same way links.json works").

## Context

The city keys restaurants by `camis`; the owner's sites key them by Google `place_id`. A wrong match
would print a C, or a closure, on a restaurant that has neither.

## Decision

- Candidates come from the family's published Pages files (no checkouts, no Google calls).
- Rules in order: same phone (and ZIP, when both are known) with a similar name (most similar first when a switchboard is shared);
  similar name (>= 0.80) at the same building in the ZIP; the only similar name in a ZIP when no
  building is known; the only similar name within 75 m; for name-and-borough-only rows, the only
  near-exact (>= 0.95) name of 6+ letters in the borough.
- Sources disagreeing on a place leave it out. One permit can cover two Google listings (Jean-Georges and
  Nougatine; a duplicate listing), so when two place_ids land on one camis only those named like the permit
  (>= 0.80) keep it; a differently named neighbour that came in on a shared phone or building is dropped.
- `docs/grades.json` is `{site, places: {place_id: {label, grade}}}`, the shape nyc-deals ADR 0003's
  amendment lets `family.js` merge in as site key `grade`.

## Consequences

Some restaurants have no grade badge. `data/match_report.json` counts them and why.
