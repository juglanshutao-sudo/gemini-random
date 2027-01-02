const assert = require("assert");
const { myersDiff, patienceDiff } = require("../src/diff_engine");

const editDist = ops => ops.filter(o => o.op !== "=").length;
// Minimum edit distance test: ["a","b","c"] -> ["a","x","c"] must have edit distance 2 (1 del + 1 ins)
assert.strictEqual(editDist(myersDiff(["a", "b", "c"], ["a", "x", "c"])), 2);
assert.strictEqual(editDist(myersDiff([], [])), 0);
assert.strictEqual(editDist(myersDiff(["x", "y"], ["x", "y"])), 0);

// Patience diff preserves unique anchor lines cleanly
const a = ["void foo() {", "  x = 1;", "}", "", "void bar() {", "  y = 2;", "}"];
const b = ["void baz() {", "  z = 0;", "}", "", "void foo() {", "  x = 1;", "}", "", "void bar() {", "  y = 2;", "}"];
const pops = patienceDiff(a, b);
assert.strictEqual(editDist(pops), 4);
console.log("P13 V2 tests PASS");
