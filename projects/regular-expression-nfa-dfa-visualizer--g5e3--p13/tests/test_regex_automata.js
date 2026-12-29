const test = require("node:test");
const assert = require("node:assert/strict");
const { buildThompsonNFA, subsetConstructionDFA, matchDFA, detectReDoSRisk } = require("../src/regex_automata.js");

test("Thompson NFA -> Subset DFA matches (a|b)*abb accurately", () => {
  const dfa = subsetConstructionDFA(buildThompsonNFA("(a|b)*abb"));
  assert.equal(matchDFA(dfa, "abb"), true);
  assert.equal(matchDFA(dfa, "babaabb"), true);
  assert.equal(matchDFA(dfa, "abba"), false);
});

test("detects nested quantifier ReDoS risk", () => {
  assert.equal(detectReDoSRisk("(a+)+b").vulnerable, true);
  assert.equal(detectReDoSRisk("(a|b)*abb").vulnerable, false);
});
