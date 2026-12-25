---
name: verify
description: Prove that a change to the NYC health grades build or page works, end to end. Use after any change to grades/ or docs/, before opening or merging a PR, when reviewing someone else's PR, and whenever you are about to say that a grade, a match or the page is right.
---

# Verify NYC health grades

`tests/` checks each rule alone. Nothing there runs `python -m grades build` or loads `docs/index.html`, so a broken import, a renamed element or a grade that lands on the wrong card can pass all of it. This runs both.

## 1. Build an invented city and open the page on it (about 3 seconds)

```bash
node .claude/skills/verify/verify.mjs        # PYTHON=path/to/python if requests lives in a venv
```

It copies `grades/` to a temporary folder and runs the real command there, with the network answered from `world.mjs`: thirteen invented permits, one for most matching rules and each kind of grade, plus filler. A shared permit and a chain's phone in another ZIP are covered only by `tests/test_match.py`. Name in the same ZIP is covered by neither, so check a change to it by hand. It checks who got which permit and badge, and that a refused build leaves the published copy alone. It never writes the committed files. Then it opens the real `docs/index.html` on that output: cards, filters, search, and a link from another site. Last, it checks the committed `docs/grades.json` against `docs/data/places.json`, opens the page on them and follows links to a few real restaurants. `places.json` is packed by column (`docs/adr/0002`); the script unpacks it with its own code, so a mistake in the page's `unpack` shows.

Pass: the last line is `VERIFY PASSED`. Exit 2 means jsdom or Python's `requests` is missing; the message has the one command to install it.

When it fails, decide which of the two is wrong before editing either:

- **The code:** fix it.
- **The expectation,** because behaviour was meant to change: work the new answer out by hand from the permits in `world.mjs`. Never copy what the build printed. A looser match rule is the owner's call (`docs/adr/0001`), not a reason to edit `EXPECTED`.

If your change adds a source, an address, a rule or a control, add it to `world.mjs` and `verify.mjs` in the same PR. An address the world doesn't know stops the run and is named.

## 2. Run the tests

`python -m pytest tests -q`

## 3. What step 1 cannot see

- **Real data.** After a change to matching or output, run the Refresh grades workflow and compare `matched`, `matched_by` and `unmatched_why` with the last run. That workflow commits to the site, so it is a release, not a test.
- **Layout.** There is no layout engine here. For a change to markup or styles, run `python -m http.server 8790 --directory docs` and look at `http://localhost:8790/` in whatever real browser this session has, at a desktop width and at 375 px.
- **Badges from other sites.** They only load on the live site.

## 4. Report

Say which steps ran, on which commit, and paste the last lines of step 1. Name anything you didn't check, such as "no real browser here, so layout is unchecked". A step you skipped is not a pass.
