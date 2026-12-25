# Agent guide

## What this is

A public static site and a family index of NYC restaurant health inspection grades, keyed by Google
`place_id`. `grades/` (Python 3.13, `requests` only) reads the city's DOHMH inspection results and
the place_ids the owner's other sites publish, matches them, and writes `docs/grades.json` (read by
every site's `family.js`) and `docs/data/places.json` (this site's page). **Current state: built,
refreshed weekly by GitHub Actions.** Read `HANDOFF.md` for what's next; decisions in `docs/adr/`.

## Commands (verified from repo root, 2026-12-08)

```bash
pip install -r requirements.txt               # requests, pytest
python -m pytest tests -q                     # <1s, offline. Expect: 40 passed (JS tests skip without node)
python -m grades build                        # NETWORK, free: DOHMH + the family's Pages files -> docs/
python -m grades build --allow-shrink         # only after checking why >20% fewer places have a grade
python -m http.server 8790 --directory docs   # view the site; file:// does NOT work (fetch)
```

The cloud sandbox can't reach data.cityofnewyork.us or kejjeh.github.io: run the build through the
**Refresh grades** workflow (`workflow_dispatch`) and read its summary.

## Architecture map

| File | Role |
|---|---|
| `grades/dohmh.py` | Two grouped Socrata queries (who, each inspection) -> one record per `camis`; `label()` is the badge text |
| `grades/sources.py` | The family's published payloads -> candidate rows with place_id; `MIN_ROWS` guards a broken source |
| `grades/match.py` | place_id -> camis. Phone / name+building / name in ZIP copied from nyc-eats `SpineIndex.match`; plus 75 m and unique-in-borough rules. Conflicts are dropped, never guessed |
| `grades/build.py` | Writes `docs/grades.json`, `docs/data/places.json` (packed by column, ADR 0002; nyc-food reads it too), `data/match_report.json`; refuses a >20% shrink |
| `grades/names.py`, `jsonio.py` | Copied from nyc-eats (copy-not-package) |
| `docs/index.html`, `app.js`, `styles.css` | The page; pure functions tested in `tests/js` |
| `docs/family.js` | Identical copy of the family file (nyc-deals is the original). Change it in all six repos at once |

## Conventions and gotchas

- **Never hand-edit** `docs/grades.json`, `docs/data/places.json`, `data/match_report.json`.
- **A miss is reported, never guessed** (ADR 0001). Two sources disagreeing leave the place out;
  of two place_ids on one camis, only those named like the permit keep it (a phone match also needs the same ZIP). Don't loosen a rule to raise the match count without the owner.
- **Only A, B, C are letters.** N is "not yet graded"; Z and P are "pending". A closure on the latest
  inspection outranks the letter. Null means unknown.
- `docs/grades.json` reaches every page of every family site through nyc-food's daily `family.json` (its ADR 0003),
  and is read directly when that can't be had: keep each entry to `{label, grade}`.
- Frontend: bump `?v=N` on a changed `.js`/`.css`. No `innerHTML`; text via `textContent`.
- `docs/family.js` must stay byte-identical with nyc-eats, nyc-deals, nyc-food, omakase and nyc-restaurants.
- Other repos are never written from here; this repo only reads their public Pages files.

## Check your work end to end

Run the `verify` skill first (`node .claude/skills/verify/verify.mjs`, ~3 s, offline): it runs the real build on an invented city and opens the real page on the result. Expect `VERIFY PASSED`. What to build, how it should look and what is worth protecting: `.claude/principles/PRODUCT.md`, `DESIGN.md`, `SECURITY.md`. They are kept out of `docs/` because GitHub Pages publishes that folder.

## Before you finish any task

1. `python -m pytest tests -q` -> `40 passed` (more if you added tests).
2. If matching or output changed: run the Refresh grades workflow and read `matched` / `matched_by` /
   `unmatched_why` in its summary against the last run.
3. `git diff --stat` -> only files you meant to change.

## Lessons from past mistakes

When a review finds a mistake that could happen again, the fix PR adds a test for it. If a test can't catch it, the PR adds one line here instead. Keep this list short. Drop a line only when a test would catch the mistake anywhere it could happen again.

- The same city data must give the same page. The city sends rows in any order, so pick by a rule, never "the last row" (#9).
- A pipe hides a failure: `build | tee` passed while the build had failed. Use `pipefail` (#1).
- A shared phone or building is not the same restaurant. Check name and ZIP too (#2).

## Model routing

Safe for Sonnet: page CSS/copy, docs, tests, running the refresh. Escalate to Opus: match rules and
thresholds in `match.py`, grade semantics in `dohmh.summarize`/`label`, the family index shape.
