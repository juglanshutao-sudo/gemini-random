// Myers O(ND) Minimum Edit Script (with common prefix/suffix trim) & Patience Diff (V2)
function myersDiff(a, b) {
  if (!Array.isArray(a) || !Array.isArray(b)) throw new TypeError("Inputs must be arrays of lines");
  let start = 0;
  let endA = a.length, endB = b.length;
  while (start < endA && start < endB && a[start] === b[start]) start++;
  while (endA > start && endB > start && a[endA - 1] === b[endB - 1]) { endA--; endB--; }

  const prefix = a.slice(0, start).map(line => ({ op: "=", line }));
  const suffix = a.slice(endA).map(line => ({ op: "=", line }));
  const midA = a.slice(start, endA), midB = b.slice(start, endB);
  if (midA.length === 0 && midB.length === 0) return [...prefix, ...suffix];

  const n = midA.length, m = midB.length, maxD = n + m;
  const v = new Map([[1, 0]]);
  const trace = [];
  for (let d = 0; d <= maxD; d++) {
    trace.push(new Map(v));
    for (let k = -d; k <= d; k += 2) {
      let x = (k === -d || (k !== d && (v.get(k - 1) ?? -1) < (v.get(k + 1) ?? -1)))
        ? (v.get(k + 1) ?? 0) : ((v.get(k - 1) ?? 0) + 1);
      let y = x - k;
      while (x < n && y < m && midA[x] === midB[y]) { x++; y++; }
      v.set(k, x);
      if (x >= n && y >= m) return [...prefix, ..._backtrackMyers(midA, midB, trace), ...suffix];
    }
  }
  return [...prefix, ...suffix];
}

function _backtrackMyers(a, b, trace) {
  let x = a.length, y = b.length;
  const ops = [];
  for (let d = trace.length - 1; d >= 0; d--) {
    const v = trace[d], k = x - y;
    const prevK = (k === -d || (k !== d && (v.get(k - 1) ?? -1) < (v.get(k + 1) ?? -1))) ? k + 1 : k - 1;
    const prevX = v.get(prevK) ?? 0, prevY = prevX - prevK;
    while (x > prevX && y > prevY) { ops.push({ op: "=", line: a[x - 1] }); x--; y--; }
    if (d > 0) {
      if (x === prevX) { ops.push({ op: "+", line: b[y - 1] }); y--; }
      else { ops.push({ op: "-", line: a[x - 1] }); x--; }
    }
  }
  return ops.reverse();
}

function _uniqueLineLIS(a, b) {
  const countA = new Map(), countB = new Map();
  a.forEach(l => countA.set(l, (countA.get(l) || 0) + 1));
  b.forEach(l => countB.set(l, (countB.get(l) || 0) + 1));
  const posB = new Map();
  b.forEach((l, i) => { if (countB.get(l) === 1) posB.set(l, i); });
  const pairs = [];
  a.forEach((l, i) => { if (countA.get(l) === 1 && posB.has(l)) pairs.push([i, posB.get(l)]); });
  if (!pairs.length) return [];
  const piles = [], prev = new Array(pairs.length).fill(-1);
  for (let i = 0; i < pairs.length; i++) {
    const val = pairs[i][1];
    let lo = 0, hi = piles.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (pairs[piles[mid]][1] < val) lo = mid + 1; else hi = mid; }
    if (lo > 0) prev[i] = piles[lo - 1];
    piles[lo] = i;
  }
  const lis = [];
  let cur = piles[piles.length - 1];
  while (cur !== -1) { lis.push(pairs[cur]); cur = prev[cur]; }
  return lis.reverse();
}

function patienceDiff(a, b) {
  if (!Array.isArray(a) || !Array.isArray(b)) throw new TypeError("Inputs must be arrays of lines");
  const anchors = _uniqueLineLIS(a, b);
  if (!anchors.length) return myersDiff(a, b);
  const ops = [];
  let ai = 0, bi = 0;
  for (const [ax, bx] of anchors) {
    if (ai < ax || bi < bx) ops.push(...patienceDiff(a.slice(ai, ax), b.slice(bi, bx)));
    ops.push({ op: "=", line: a[ax] });
    ai = ax + 1; bi = bx + 1;
  }
  if (ai < a.length || bi < b.length) ops.push(...patienceDiff(a.slice(ai), b.slice(bi)));
  return ops;
}

if (typeof module !== "undefined") module.exports = { myersDiff, patienceDiff };
