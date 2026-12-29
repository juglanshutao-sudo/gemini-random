// Supports literals, concatenation, alternation '|', Kleene star '*', plus '+', optional '?', and parentheses '()'
function insertConcat(pattern) {
  let out = "";
  const isLit = c => c !== "(" && c !== ")" && c !== "|" && c !== "*" && c !== "+" && c !== "?";
  for (let i = 0; i < pattern.length; i++) {
    const c1 = pattern[i];
    out += c1;
    if (i + 1 < pattern.length) {
      const c2 = pattern[i + 1];
      if ((isLit(c1) || c1 === ")" || c1 === "*" || c1 === "+" || c1 === "?") && (isLit(c2) || c2 === "(")) {
        out += ".";
      }
    }
  }
  return out;
}

function toPostfix(pattern) {
  const prec = { "|": 1, ".": 2, "*": 3, "+": 3, "?": 3 };
  const input = insertConcat(pattern);
  let out = "";
  const st = [];
  for (const ch of input) {
    if (ch === "(") st.push(ch);
    else if (ch === ")") {
      while (st.length && st[st.length - 1] !== "(") out += st.pop();
      if (!st.length) throw new SyntaxError("Unmatched ')'");
      st.pop();
    } else if (prec[ch]) {
      while (st.length && st[st.length - 1] !== "(" && prec[st[st.length - 1]] >= prec[ch]) out += st.pop();
      st.push(ch);
    } else {
      out += ch;
    }
  }
  while (st.length) {
    const top = st.pop();
    if (top === "(") throw new SyntaxError("Unmatched '('");
    out += top;
  }
  return out;
}

function buildThompsonNFA(pattern) {
  const postfix = toPostfix(pattern);
  let nextId = 0;
  const newState = () => ({ id: nextId++, eps: [], trans: {} });
  const stack = [];
  const alphabet = new Set();

  for (const ch of postfix) {
    if (ch === ".") {
      const b = stack.pop(), a = stack.pop();
      a.accept.eps.push(b.start);
      stack.push({ start: a.start, accept: b.accept });
    } else if (ch === "|") {
      const b = stack.pop(), a = stack.pop();
      const s = newState(), e = newState();
      s.eps.push(a.start, b.start);
      a.accept.eps.push(e); b.accept.eps.push(e);
      stack.push({ start: s, accept: e });
    } else if (ch === "*" || ch === "+" || ch === "?") {
      const a = stack.pop();
      const s = newState(), e = newState();
      s.eps.push(a.start);
      a.accept.eps.push(e);
      if (ch === "*" || ch === "?") s.eps.push(e);
      if (ch === "*" || ch === "+") a.accept.eps.push(a.start);
      stack.push({ start: s, accept: e });
    } else {
      alphabet.add(ch);
      const s = newState(), e = newState();
      s.trans[ch] = [e];
      stack.push({ start: s, accept: e });
    }
  }
  if (stack.length !== 1) throw new SyntaxError("Invalid regular expression");
  return { start: stack[0].start, accept: stack[0].accept, stateCount: nextId, alphabet: [...alphabet].sort() };
}

function epsClosure(states) {
  const vis = new Set(states);
  const q = [...states];
  while (q.length) {
    const s = q.pop();
    for (const nxt of s.eps) if (!vis.has(nxt)) { vis.add(nxt); q.push(nxt); }
  }
  return [...vis].sort((a, b) => a.id - b.id);
}

function subsetConstructionDFA(nfa) {
  const keyOf = arr => arr.map(s => s.id).join(",");
  const startSet = epsClosure([nfa.start]);
  const map = new Map();
  const states = [];
  const queue = [startSet];
  map.set(keyOf(startSet), 0);
  states.push({ id: 0, accept: startSet.includes(nfa.accept), trans: {} });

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
        const nid = states.length;
        map.set(k, nid);
        states.push({ id: nid, accept: cl.includes(nfa.accept), trans: {} });
        queue.push(cl);
      }
      states[curId].trans[sym] = map.get(k);
    }
  }
  return { start: 0, states, alphabet: nfa.alphabet };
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
  // Flag classic nested quantifiers like (a+)+, (a*)*, (a|aa)+
  const nested = /\([^()]*[*+][^()]*\)[*+]/.test(pattern);
  return { vulnerable: nested, reason: nested ? "Nested quantifier detected (exponential backtracking risk in NFA engines)" : "No nested quantifier detected" };
}

if (typeof module !== "undefined") module.exports = { buildThompsonNFA, subsetConstructionDFA, matchDFA, detectReDoSRisk };
