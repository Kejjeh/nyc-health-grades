# Product principles

What this site is for, and how to choose when two good options conflict. The matching rules and their reasons are in `docs/adr/0001-match-by-evidence-never-guess.md`.

Lines marked **(inferred)** were read from the code and history, not from anything the owner wrote. Owner: correct or delete them.

## Who it is for

1. **The other food sites.** Every card on them can show "Health grade A" from `docs/grades.json`. This is the main use. **(inferred)**
2. **Someone checking a restaurant** before they go: what is its grade, how old is it, and is anything pending?

## Principles

1. **No grade beats a wrong grade.** A bad match would print a C, or a closure, on a restaurant that has neither. A miss is counted and explained, never guessed.
2. **Say what the restaurant has posted.** Only A, B and C are letters. "Grade pending" and "No grade yet" are different things, and both are shown in words.
3. **A closure comes first.** If the latest inspection closed the place, that outranks any letter.
4. **The date matters.** Each letter carries the day it was given, and each card the day of the last visit.
5. **Names decide between neighbours.** A shared phone or building is not enough to hand a bar's grade to the dining room next door. A phone and building with no name in common still match today; `HANDOFF.md` lists that as the owner's call.
6. **An outage is not news.** The build refuses to publish when the city, a source site or the number of grades is far smaller than it should be.
7. **Small for everyone else.** `grades.json` reaches every page of every family site, joined into nyc-food's `family.json`, so each entry holds a label and a letter, nothing more.
8. **Free.** City open data and the family's own pages. No Google call, no key needed, no server.

## The owner's calls

Change these only when the owner says so.

- Any looser matching rule or threshold, even if it finds more matches.
- What each code from the city means on a card.
- The shape of `grades.json`, because the other sites read it.
- Publishing with `--allow-shrink`, after someone has found out why.

## Out of scope

- Judging a restaurant beyond the city's words, or mixing the grade into a score. **(inferred)**
- Restaurants that none of the owner's sites list.
- Listing each violation. It is noted as a possible later step.
- Writing to the other repos.
