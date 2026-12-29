const test = require("node:test");
const assert = require("node:assert/strict");
const { buildThompsonNFA, subsetConstructionDFA, minimizeDFA, matchDFA, detectReDoSRisk } = require("../src/regex_automata.js");

test("literal dot, SyntaxError on malformed regex, and Hopcroft minimization", () => {
  const dotDfa = minimizeDFA(subsetConstructionDFA(buildThompsonNFA("a.b")));
  assert.equal(matchDFA(dotDfa, "a.b"), true);
  assert.equal(matchDFA(dotDfa, "axb"), false);
  assert.throws(() => buildThompsonNFA("a|"), SyntaxError);
  assert.throws(() => buildThompsonNFA("*a"), SyntaxError);

  const raw = subsetConstructionDFA(buildThompsonNFA("(a|b)*abb"));
  const min = minimizeDFA(raw);
  assert.ok(min.states.length <= raw.states.length);
  assert.equal(matchDFA(min, "babaabb"), true);
  assert.equal(matchDFA(min, "abba"), false);
});

test("detects deeply nested quantifiers and overlapping alternation ReDoS", () => {
  assert.equal(detectReDoSRisk("((a+))+b").vulnerable, true);
  assert.equal(detectReDoSRisk("(a|a)+b").vulnerable, true);
  assert.equal(detectReDoSRisk("(a|b)*abb").vulnerable, false);
});
