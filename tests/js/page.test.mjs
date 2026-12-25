import { test } from "node:test";
import assert from "node:assert/strict";

// The page itself, run on a stand-in DOM: just enough elements for docs/app.js to start.
const LINKED = "ChIJ0Zb6HANZwokRnGIntPyqjLQ";
const els = {};
const make = () => ({ listeners: {}, kids: [], textContent: "", value: "", hidden: false,
  append(...k) { this.kids.push(...k); }, replaceChildren(...k) { this.kids = k; }, setAttribute() {},
  addEventListener(type, fn) { this.listeners[type] = fn; } });
const get = (id) => (els[id] ??= make());
const set = (id, type, value) => { get(id).value = value; get(id).listeners[type]({ target: get(id) }); };
const words = (n) => (typeof n === "string" ? n : n.textContent + n.kids.map(words).join(" "));
const names = () => get("list").kids.map((li) => words(li.kids[1].kids[0]));

const columns = { place_id: [LINKED, "ChIJ1111111111111111111111Q"], name: ["LINKED ROOM", "BRONX TABLE"],
  borough: ["Queens", "Bronx"], address: ["1 A ST", "2 B ST"], grade: ["A", "B"] };
globalThis.document = { getElementById: get, createElement: make };
globalThis.Option = class { constructor() { Object.assign(this, make()); } };
globalThis.location = { hash: "", pathname: "/", search: "" };
globalThis.history = { replaceState: (a, b, url) => { location.hash = url.includes("#") ? url : ""; } };
const onWindow = {};
globalThis.addEventListener = (type, fn) => { onWindow[type] = fn; };
globalThis.Family = { placeFromHash: (h) => h.split("place=")[1] || null, loadLinks: async () => null };

const follow = () => { location.hash = `#place=${LINKED}`; onWindow.hashchange(); };

// Bug this prevents (found 2026-12-25): after a #place= link from another of the owner's sites,
// the search box, the grade and the borough did nothing until "Show every restaurant" was clicked.
test("searching or filtering after a link leaves the linked restaurant", async () => {
  globalThis.fetch = async () => ({ ok: true, json: async () => ({ meta: { generated_at: "2026-12-20T00:00:00Z", matched: 2 }, places: columns }) });
  await import("../../docs/app.js?page");
  await new Promise((go) => setTimeout(go, 20));
  assert.deepEqual(names(), ["Bronx Table", "Linked Room"]);
  for (const [id, type, value, back] of [["q", "input", "bronx", ""], ["grade", "change", "B", "any"], ["borough", "change", "Bronx", "any"]]) {
    follow();
    assert.deepEqual(names(), ["Linked Room"]);
    set(id, type, value);
    assert.deepEqual(names(), ["Bronx Table"], id);
    assert.equal(location.hash, "");
    set(id, type, back);
  }
});
