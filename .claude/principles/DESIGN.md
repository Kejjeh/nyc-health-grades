# Design principles

How the page should look and behave. It is a small lookup page; keep it one.

Lines marked **(inferred)** were read from the code, not from anything the owner wrote. Owner: correct or delete them.

## Principles

1. **The grade first.** A large mark on the left, then the name, then the grade in words. **(inferred)**
2. **Words carry the meaning.** The mark is hidden from screen readers and the status line says the same thing in full. Never rely on the colour.
3. **The city's look for the city's letters.** Blue A, green B, orange C. Red is only for a closure, grey for anything without a letter. **(inferred)**
4. **Plain filters that add up.** Search, grade and borough work together, and the count above the list always says how many of how many.
5. **A followed link wins.** A badge on another site opens that one restaurant, whatever the filters say, with one press to see them all.
6. **Every state is written out.** Nothing found, not loaded and never graded each have their own sentence.
7. **Explain the grade on the page.** How points become letters, where the data comes from and how a restaurant is matched all sit under the list.
8. **Readable names.** The city writes in capitals; the page shows them as names.

## Always

- A hundred cards at a time, then "Show more". A changed filter starts again at the top. **(inferred)**
- Dates are calendar days and must read the same in every time zone.
- Build elements and set text. Never build HTML from data.
- The other sites' badges may fail quietly. The grades may not: the page says it could not load them.
- System fonts, no framework, no build step, no outside script.
- Raise `?v=N` in `index.html` when a script or stylesheet changes.
- `docs/family.js` is the same file on every family site. Change all copies together or none.
