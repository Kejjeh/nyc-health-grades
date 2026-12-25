// The page. Pure functions are exported and tested under node (tests/js); the rest runs in the browser.

/** places.json's columns (grades/build.py `pack`) back to one object per restaurant. */
export function unpack(columns) {
  const names = Object.keys(columns);
  const cols = names.map((n) => {
    const c = columns[n];
    return Array.isArray(c) ? c : c.at.map((i) => c.values[i]);
  });
  return cols[0].map((_, i) => Object.fromEntries(names.map((n, k) => [n, cols[k][i]])));
}

/** The badge text for a row: what the restaurant has posted, in words. */
export function status(r) {
  if (r.closed_on) return { key: "closed", text: "Closed by the Health Dept", letter: "!" };
  if (r.grade) return { key: r.grade, text: r.pending ? `Grade ${r.grade}, re-grade pending` : `Grade ${r.grade}`, letter: r.grade };
  if (r.pending) return { key: "pending", text: "Grade pending", letter: "…" };
  return { key: "none", text: "No grade yet", letter: "–" };
}

/** Does a row pass the filters? */
export function matches(r, f) {
  if (f.borough !== "any" && r.borough !== f.borough) return false;
  if (f.grade !== "any") {
    const s = status(r).key;
    if (f.grade === "pending" ? !(r.pending && !r.closed_on) : s !== f.grade) return false;
  }
  const q = (f.q || "").trim().toLowerCase();
  if (q && !`${r.name} ${r.address || ""} ${r.cuisine || ""}`.toLowerCase().includes(q)) return false;
  return true;
}

/** Title Case for the city's all-caps names: "JOE'S PIZZA" -> "Joe's Pizza". */
export function titleCase(s) {
  return String(s || "").toLowerCase().replace(/(^|[\s\-/&(])([a-z])/g, (m, p, c) => p + c.toUpperCase());
}

export function fmtDate(iso) {
  if (!iso) return "unknown";
  return new Date(iso + "T12:00:00Z").toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
}

// ---------------------------------------------------------------- browser only
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);
  const STEP = 100;
  const state = { rows: [], family: null, place: null, shown: STEP, f: { q: "", grade: "any", borough: "any" } };
  const readPlace = () => { state.place = globalThis.Family ? globalThis.Family.placeFromHash(location.hash) : null; };

  // Searching or filtering asks for more than the linked restaurant, so it leaves the link first.
  const leavePlace = () => {
    if (!state.place) return;
    history.replaceState(null, "", location.pathname + location.search);
    readPlace();
  };

  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function card(r) {
    const li = el("li", "place");
    const s = status(r);
    const mark = el("span", `mark g-${s.key}`, s.letter);
    mark.setAttribute("aria-hidden", "true");
    const body = el("div", "body");
    body.append(el("h3", "", titleCase(r.name)));
    body.append(el("p", "status", s.text + (r.grade_date && r.grade ? ` · graded ${fmtDate(r.grade_date)}` : "")));
    const where = [r.address, r.borough, r.zip].filter(Boolean).join(", ");
    body.append(el("p", "meta", [where, r.cuisine].filter(Boolean).join(" · ")));
    const last = r.closed_on ? `Closed ${fmtDate(r.closed_on)}` : `Last inspected ${fmtDate(r.last_inspected)}`;
    const score = r.score == null ? "" : ` · ${r.score} violation points`;
    body.append(el("p", "meta", last + score + (r.inspection_type ? ` · ${r.inspection_type}` : "")));
    if (globalThis.Family && state.family) {
      const fam = globalThis.Family.badgeRow(globalThis.Family.badgesFor(state.family, r.place_id, ["grade"]));
      if (fam) body.append(fam);
    }
    li.append(mark, body);
    return li;
  }

  function render() {
    const pool = state.place ? state.rows.filter((r) => r.place_id === state.place) : state.rows;
    // A followed link shows that restaurant whatever the filters say.
    const hits = state.place ? pool : pool.filter((r) => matches(r, state.f));
    $("count").textContent = `${hits.length.toLocaleString()} of ${state.rows.length.toLocaleString()} restaurants`;
    if (state.place) {
      const all = el("a", "", "Show every restaurant");
      all.href = "#";
      $("count").append(" · the restaurant you followed a link to · ", all);
    }
    $("list").replaceChildren(...hits.slice(0, state.shown).map(card));
    $("more").hidden = hits.length <= state.shown;
    $("empty").hidden = hits.length > 0;
    $("empty").textContent = "Nothing matches these filters.";
  }

  async function start() {
    let data;
    try {
      const res = await fetch("data/places.json", { cache: "no-cache" });
      if (!res.ok) throw new Error(String(res.status));
      data = await res.json();
    } catch (e) {
      $("empty").hidden = false;
      $("empty").textContent = "The grades could not be loaded. Try again in a minute.";
      return;
    }
    state.rows = unpack(data.places).sort((a, b) => titleCase(a.name).localeCompare(titleCase(b.name)));
    const m = data.meta;
    $("updated").textContent = `Inspections as of ${fmtDate(m.generated_at.slice(0, 10))} · ${m.matched.toLocaleString()} restaurants matched`;
    const sel = $("borough");
    for (const b of [...new Set(state.rows.map((r) => r.borough).filter(Boolean))].sort()) sel.append(new Option(b, b));
    const reset = () => { state.shown = STEP; render(); };
    const filter = (key, value) => { state.f[key] = value; leavePlace(); reset(); };
    $("q").addEventListener("input", (e) => filter("q", e.target.value));
    $("grade").addEventListener("change", (e) => filter("grade", e.target.value));
    sel.addEventListener("change", (e) => filter("borough", e.target.value));
    $("filters").addEventListener("submit", (e) => e.preventDefault());
    $("more").addEventListener("click", () => { state.shown += STEP; render(); });
    readPlace();
    addEventListener("hashchange", () => { readPlace(); reset(); });
    render();
    if (globalThis.Family) globalThis.Family.loadLinks().then((links) => { state.family = links; if (links) render(); });
  }

  start();
}
