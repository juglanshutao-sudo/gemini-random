function tokenize(pattern) {
  const ops = new Set(["(", ")", "|", "*", "+", "?"]);
  const raw = [];
  for (let i = 0; i < pattern.length; i++) {
    const ch = pattern[i];
    if (ch === "\\" && i + 1 < pattern.length) {
      raw.push({ type: "lit", val: pattern[++i] });
    } else if (ops.has(ch)) {
      raw.push({ type: "op", val: ch });
    } else {
      raw.push({ type: "lit", val: ch });
    }
  }
  const out = [];
  for (let i = 0; i < raw.length; i++) {
    const t1 = raw[i];
    out.push(t1);
    if (i + 1 < raw.length) {
      const t2 = raw[i + 1];
      const leftEnds = t1.type === "lit" || t1.val === ")" || t1.val === "*" || t1.val === "+" || t1.val === "?";
      const rightStarts = t2.type === "lit" || t2.val === "(";
      if (leftEnds && rightStarts) out.push({ type: "op", val: "CONCAT" });
    }
  }
  return out;
}

function toPostfix(pattern) {
  const prec = { "|": 1, CONCAT: 2, "*": 3, "+": 3, "?": 3 };
  const tokens = tokenize(pattern);
  const out = [], st = [];
  for (const tok of tokens) {
    if (tok.type === "lit") out.push(tok);
    else if (tok.val === "(") st.push(tok);
    else if (tok.val === ")") {
      while (st.length && st[st.length - 1].val !== "(") out.push(st.pop());
      if (!st.length) throw new SyntaxError("Unmatched ')'");
      st.pop();
    } else {
      while (st.length && st[st.length - 1].val !== "(" && prec[st[st.length - 1].val] >= prec[tok.val]) out.push(st.pop());
      st.push(tok);
    }
  }
  while (st.length) {
    const top = st.pop();
    if (top.val === "(") throw new SyntaxError("Unmatched '('");
    out.push(top);
  }
  return out;
}

function buildThompsonNFA(pattern) {
  const postfix = toPostfix(pattern);
  let nextId = 0;
  const newState = () => ({ id: nextId++, eps: [], trans: {} });
  const stack = [];
  const alphabet = new Set();

  for (const tok of postfix) {
    if (tok.type === "lit") {
      alphabet.add(tok.val);
      const s = newState(), e = newState();
      s.trans[tok.val] = [e];
      stack.push({ start: s, accept: e });
    } else if (tok.val === "CONCAT") {
      if (stack.length < 2) throw new SyntaxError("Missing operand for concatenation");
      const b = stack.pop(), a = stack.pop();
      a.accept.eps.push(b.start);
      stack.push({ start: a.start, accept: b.accept });
    } else if (tok.val === "|") {
      if (stack.length < 2) throw new SyntaxError("Missing operand for '|'");
      const b = stack.pop(), a = stack.pop();
      const s = newState(), e = newState();
      s.eps.push(a.start, b.start);
      a.accept.eps.push(e); b.accept.eps.push(e);
      stack.push({ start: s, accept: e });
    } else {
      if (stack.length < 1) throw new SyntaxError(`Missing operand for '${tok.val}'`);
      const a = stack.pop();
      const s = newState(), e = newState();
      s.eps.push(a.start);
      a.accept.eps.push(e);
      if (tok.val === "*" || tok.val === "?") s.eps.push(e);
      if (tok.val === "*" || tok.val === "+") a.accept.eps.push(a.start);
      stack.push({ start: s, accept: e });
    }
  }
  if (stack.length !== 1) throw new SyntaxError("Invalid regular expression");
  return { start: stack[0].start, accept: stack[0].accept, stateCount: nextId, alphabet: [...alphabet].sort() };
}

function epsClosure(states) {
  const vis = new Set(states), q = [...states];
  while (q.length) {
    const s = q.pop();
    for (const nxt of s.eps) if (!vis.has(nxt)) { vis.add(nxt); q.push(nxt); }
  }
  return [...vis].sort((a, b) => a.id - b.id);
}

function subsetConstructionDFA(nfa) {
  const keyOf = arr => arr.map(s => s.id).join(",");
  const startSet = epsClosure([nfa.start]);
  const map = new Map([[keyOf(startSet), 0]]);
  const states = [{ id: 0, accept: startSet.includes(nfa.accept), trans: {} }];
  const queue = [startSet];
  while (queue.length) {
    const cur = queue.shift();
    const curId = map.get(keyOf(cur));
    for (const sym of nfa.alphabet) {
      const moved = [];
      for (const s of cur) if (s.trans[sym]) moved.push(...s.trans[sym]);
      if (!moved.length) continue;
      const cl = epsClosure(moved);
      const k = keyOf(cl);
      if (!map.has(k)) {
        map.set(k, states.length);
        states.push({ id: states.length, accept: cl.includes(nfa.accept), trans: {} });
        queue.push(cl);
      }
      states[curId].trans[sym] = map.get(k);
    }
  }
  return { start: 0, states, alphabet: nfa.alphabet };
}

function minimizeDFA(dfa) {
  // Hopcroft partition refinement
  const acc = new Set(), nonAcc = new Set();
  for (const s of dfa.states) (s.accept ? acc : nonAcc).add(s.id);
  let P = [acc, nonAcc].filter(g => g.size > 0);
  let changed = true;
  while (changed) {
    changed = false;
    const stateToGroup = new Map();
    P.forEach((g, gi) => { for (const sid of g) stateToGroup.set(sid, gi); });
    const nextP = [];
    for (const g of P) {
      const buckets = new Map();
      for (const sid of g) {
        const sig = dfa.alphabet.map(sym => {
          const t = dfa.states[sid].trans[sym];
          return t === undefined ? -1 : stateToGroup.get(t);
        }).join(",");
        if (!buckets.has(sig)) buckets.set(sig, new Set());
        buckets.get(sig).add(sid);
      }
      if (buckets.size > 1) changed = true;
      for (const b of buckets.values()) nextP.push(b);
    }
    P = nextP;
  }
  const groupOf = new Map();
  P.forEach((g, gi) => { for (const sid of g) groupOf.set(sid, gi); });
  const minStates = P.map((g, gi) => {
    const rep = dfa.states[[...g][0]];
    const trans = {};
    for (const sym of dfa.alphabet) {
      if (rep.trans[sym] !== undefined) trans[sym] = groupOf.get(rep.trans[sym]);
    }
    return { id: gi, accept: rep.accept, trans };
  });
  return { start: groupOf.get(dfa.start), states: minStates, alphabet: dfa.alphabet };
}

function matchDFA(dfa, str) {
  let cur = dfa.start;
  for (const ch of str) {
    const nxt = dfa.states[cur].trans[ch];
    if (nxt === undefined) return false;
    cur = nxt;
  }
  return dfa.states[cur].accept;
}

function detectReDoSRisk(pattern) {
  // Detect arbitrarily nested quantifiers via paren stack + duplicate alternation branches
  let depth = 0, quantAtDepth = [];
  let nestedQuant = false;
  for (let i = 0; i < pattern.length; i++) {
    const ch = pattern[i];
    if (ch === "(") { depth++; quantAtDepth.push(false); }
    else if (ch === ")") {
      const innerHad = quantAtDepth.pop() || false;
      depth = Math.max(0, depth - 1);
      const nxt = pattern[i + 1];
      if (innerHad && (nxt === "*" || nxt === "+")) nestedQuant = true;
      if (innerHad && quantAtDepth.length) quantAtDepth[quantAtDepth.length - 1] = true;
    } else if ((ch === "*" || ch === "+") && quantAtDepth.length) {
      quantAtDepth[quantAtDepth.length - 1] = true;
    }
  }
  const overlapAlt = /\(([^()|]+)\|\1\)[*+]/.test(pattern);
  const vulnerable = nestedQuant || overlapAlt;
  return { vulnerable, reason: vulnerable ? "Exponential backtracking risk (nested quantifier or overlapping alternation)" : "No ReDoS hazard detected" };
}

if (typeof module !== "undefined") module.exports = { buildThompsonNFA, subsetConstructionDFA, minimizeDFA, matchDFA, detectReDoSRisk };
