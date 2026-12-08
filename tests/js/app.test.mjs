import { test } from "node:test";
import assert from "node:assert/strict";
import { matches, status, titleCase } from "../../docs/app.js";

const any = { q: "", grade: "any", borough: "any" };
const row = { name: "JOE'S PIZZA", address: "7 Carmine Street", borough: "Manhattan", cuisine: "Pizza", grade: "A", pending: false, closed_on: null };

test("a closure outranks the letter; pending shows beside it", () => {
  assert.equal(status({ ...row, closed_on: "2026-11-02" }).key, "closed");
  assert.equal(status({ ...row, pending: true }).text, "Grade A, re-grade pending");
  assert.equal(status({ ...row, grade: null, pending: true }).key, "pending");
  assert.equal(status({ ...row, grade: null }).key, "none");
});

test("filters: grade, pending, borough and search", () => {
  assert.ok(matches(row, any));
  assert.ok(!matches(row, { ...any, grade: "B" }));
  assert.ok(matches({ ...row, pending: true }, { ...any, grade: "pending" }));
  assert.ok(!matches({ ...row, pending: true, closed_on: "2026-11-02" }, { ...any, grade: "pending" }));
  assert.ok(!matches(row, { ...any, borough: "Queens" }));
  assert.ok(matches(row, { ...any, q: "carmine" }));
  assert.ok(!matches(row, { ...any, q: "sushi" }));
});

test("the city's capitals read as names", () => {
  assert.equal(titleCase("JOE'S PIZZA"), "Joe's Pizza");
  assert.equal(titleCase("BAR & GRILL (MIDTOWN)"), "Bar & Grill (Midtown)");
});
