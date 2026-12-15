import assert from "node:assert/strict";
import { resolveJournalHost } from "./journal-host.mjs";
const key = "SyntheticBridge";
const bridge = Object.freeze({});
const parent = { origin: "https://example.test", [key]: bridge };
const child = { origin: parent.origin, location: { origin: "null" }, parent };
assert.equal(resolveJournalHost(child, key), bridge);
const local = {};
assert.equal(resolveJournalHost({ ...child, [key]: local }, key), local);
let touched = 0;
const inaccessible = { get origin() { throw Error("blocked"); }, get [key]() { touched++; return bridge; } };
for (const origin of ["null", "", undefined, "https://other.test"]) {
  const guarded = { origin: parent.origin, get [key]() { touched++; return bridge; } };
  assert.equal(resolveJournalHost({ origin, parent: guarded }, key), null);
}
assert.equal(resolveJournalHost({ ...child, parent: inaccessible }, key), null);
assert.equal(touched, 0);
const top = { origin: parent.origin }; top.parent = top;
assert.equal(resolveJournalHost(top, key), null);
console.log("Journal bridge origin policy: synthetic unit checks PASS");
