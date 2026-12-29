const assert = require("assert");
const { myersDiff, patienceDiff } = require("../src/diff_engine");

function reconstruct(ops) {
  const left = [], right = [];
  for (const o of ops) {
    if (o.op === "=" || o.op === "-") left.push(o.line);
    if (o.op === "=" || o.op === "+") right.push(o.line);
  }
  return { left, right };
}

const a = ["void foo() {", "  x = 1;", "}", "", "void bar() {", "  y = 2;", "}"];
const b = ["void baz() {", "  z = 0;", "}", "", "void foo() {", "  x = 1;", "}", "", "void bar() {", "  y = 2;", "}"];
for (const fn of [myersDiff, patienceDiff]) {
  const ops = fn(a, b);
  const { left, right } = reconstruct(ops);
  assert.deepStrictEqual(left, a);
  assert.deepStrictEqual(right, b);
}
console.log("P13 diff_engine tests PASS");
