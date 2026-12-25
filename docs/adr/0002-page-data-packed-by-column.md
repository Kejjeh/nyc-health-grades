# 0002. The page's data is packed by column

Date: 2026-12-25. Status: accepted (owner's speed target: under 0.3 MB to open).

## Context

`docs/data/places.json` was a list of 8,212 rows: 507 KB compressed. The field names repeat on every row,
and seven fields were read by nobody.

## Decision

- `grades/build.py` `pack` writes one column per field, sorted by name. A field with few distinct values
  is `{"values": [...], "at": [index per row]}`. `unpack` in `docs/app.js` turns it back into rows.
  291 KB compressed, 17 ms to unpack.
- Fields no page reads (`camis`, `how`, `sites`, `inspections`, `outcome`, and `label`, which
  `docs/grades.json` has) left the file. The first five are in `data/match_report.json` `matched_to`, one line per place_id.
- nyc-food's daily build reads this file too (`hub/sources.py` `unpack_columns`). Change the shape there first.

## Consequences

A diff of `places.json` no longer shows one line per restaurant. `matched_to` and `docs/grades.json` still do.
Almost half of what is left is the place_ids, which do not compress.
