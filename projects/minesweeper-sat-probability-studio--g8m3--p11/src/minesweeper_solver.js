// Exact Minesweeper Constraint Propagation & Global-Mine-Count Convolution Solver (V2)
export function neighbors(r, c, rows, cols) {
  const out = [];
  for (let dr = -1; dr <= 1; dr++) {
    for (let dc = -1; dc <= 1; dc++) {
      if (dr === 0 && dc === 0) continue;
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < rows && nc >= 0 && nc < cols) out.push([nr, nc]);
    }
  }
  return out;
}

function nCk(n, k) {
  if (k < 0 || k > n) return 0;
  k = Math.min(k, n - k);
  let res = 1;
  for (let i = 1; i <= k; i++) res = (res * (n - k + i)) / i;
  return res;
}

export function solveBoardProbabilities(board, totalMines = null, maxCompVars = 20) {
  if (!Array.isArray(board) || board.length === 0 || !Array.isArray(board[0]) || board[0].length === 0) {
    throw new RangeError("Board must be a non-empty 2D array");
  }
  const rows = board.length, cols = board[0].length;
  const key = (r, c) => `${r},${c}`;

  const constraints = [];
  const frontierSet = new Set();
  const allHidden = [];
  let flaggedCount = 0;

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const v = board[r][c];
      if (v === "F") flaggedCount++;
      else if (v === null) allHidden.push(key(r, c));
      else if (typeof v === "number") {
        const unknowns = [];
        let flags = 0;
        for (const [nr, nc] of neighbors(r, c, rows, cols)) {
          if (board[nr][nc] === "F") flags++;
          else if (board[nr][nc] === null) unknowns.push(key(nr, nc));
        }
        const rem = v - flags;
        if (rem < 0 || rem > unknowns.length) throw new Error(`Inconsistent constraint at (${r},${c})`);
        if (unknowns.length > 0) {
          constraints.push({ vars: unknowns, sum: rem });
          for (const u of unknowns) frontierSet.add(u);
        }
      }
    }
  }

  if (totalMines !== null) {
    if (!Number.isInteger(totalMines) || totalMines < flaggedCount || totalMines > flaggedCount + allHidden.length) {
      throw new RangeError(`Invalid totalMines=${totalMines} (flagged=${flaggedCount}, hidden=${allHidden.length})`);
    }
  }

  const adj = new Map();
  for (const u of frontierSet) adj.set(u, new Set());
  for (const con of constraints) {
    for (let i = 0; i < con.vars.length; i++) {
      for (let j = i + 1; j < con.vars.length; j++) {
        adj.get(con.vars[i]).add(con.vars[j]);
        adj.get(con.vars[j]).add(con.vars[i]);
      }
    }
  }

  const visited = new Set();
  const components = [];
  for (const u of frontierSet) {
    if (visited.has(u)) continue;
    const compVars = [];
    const stack = [u];
    visited.add(u);
    while (stack.length) {
      const cur = stack.pop();
      compVars.push(cur);
      for (const nxt of adj.get(cur)) if (!visited.has(nxt)) { visited.add(nxt); stack.push(nxt); }
    }
    if (compVars.length > maxCompVars) throw new RangeError(`Component size ${compVars.length} exceeds cap ${maxCompVars}`);
    const varSet = new Set(compVars);
    components.push({ vars: compVars, cons: constraints.filter(c => c.vars.some(v => varSet.has(v))) });
  }

  // Per-component enumeration indexed by mine count k: dist[k] = count, hits[k][i] = hits for var i
  const compTallies = components.map(comp => {
    const vars = comp.vars, n = vars.length;
    const varIdx = new Map(vars.map((v, i) => [v, i]));
    const consIdx = comp.cons.map(c => ({ idxs: c.vars.map(v => varIdx.get(v)), sum: c.sum }));
    const assign = new Int8Array(n).fill(-1);
    const dist = new Map();
    const hits = new Map();

    function feasible() {
      for (const c of consIdx) {
        let ones = 0, unks = 0;
        for (const i of c.idxs) { if (assign[i] === 1) ones++; else if (assign[i] === -1) unks++; }
        if (ones > c.sum || ones + unks < c.sum) return false;
      }
      return true;
    }

    function dfs(pos, minesSoFar) {
      if (pos === n) {
        dist.set(minesSoFar, (dist.get(minesSoFar) || 0) + 1);
        if (!hits.has(minesSoFar)) hits.set(minesSoFar, new Float64Array(n));
        const h = hits.get(minesSoFar);
        for (let i = 0; i < n; i++) if (assign[i] === 1) h[i]++;
        return;
      }
      for (const val of [0, 1]) {
        assign[pos] = val;
        if (feasible()) dfs(pos + 1, minesSoFar + val);
      }
      assign[pos] = -1;
    }

    dfs(0, 0);
    if (dist.size === 0) throw new Error("No valid mine assignment for component");
    return { vars, dist, hits };
  });

  const nonFrontier = allHidden.filter(u => !frontierSet.has(u));
  const probs = new Map();

  if (totalMines === null) {
    for (const ct of compTallies) {
      let tot = 0;
      const sumHits = new Float64Array(ct.vars.length);
      for (const [k, cnt] of ct.dist.entries()) {
        tot += cnt;
        const h = ct.hits.get(k);
        for (let i = 0; i < ct.vars.length; i++) sumHits[i] += h[i];
      }
      ct.vars.forEach((v, i) => probs.set(v, sumHits[i] / tot));
    }
  } else {
    // Global mine-count convolution across components + binomial weighting for non-frontier cells
    const remMines = totalMines - flaggedCount;
    const M = compTallies.length;
    const prefix = [new Map([[0, 1]])];
    for (let c = 0; c < M; c++) {
      const nxt = new Map();
      for (const [s, w] of prefix[c].entries()) {
        for (const [k, cnt] of compTallies[c].dist.entries()) {
          if (s + k <= remMines) nxt.set(s + k, (nxt.get(s + k) || 0) + w * cnt);
        }
      }
      prefix.push(nxt);
    }
    const suffix = new Array(M + 1);
    suffix[M] = new Map([[0, 1]]);
    for (let c = M - 1; c >= 0; c--) {
      const nxt = new Map();
      for (const [s, w] of suffix[c + 1].entries()) {
        for (const [k, cnt] of compTallies[c].dist.entries()) {
          if (s + k <= remMines) nxt.set(s + k, (nxt.get(s + k) || 0) + w * cnt);
        }
      }
      suffix[c] = nxt;
    }

    let totalWeighted = 0;
    let nonFrontierWeightedMines = 0;
    for (const [s, w] of prefix[M].entries()) {
      const remNF = remMines - s;
      if (remNF >= 0 && remNF <= nonFrontier.length) {
        const ways = w * nCk(nonFrontier.length, remNF);
        totalWeighted += ways;
        if (nonFrontier.length > 0) nonFrontierWeightedMines += ways * (remNF / nonFrontier.length);
      }
    }
    if (totalWeighted === 0) throw new Error(`No global assignment matches totalMines=${totalMines}`);

    for (let c = 0; c < M; c++) {
      const ct = compTallies[c];
      const num = new Float64Array(ct.vars.length);
      for (const [sp, wp] of prefix[c].entries()) {
        for (const [ss, ws] of suffix[c + 1].entries()) {
          for (const [k, _cnt] of ct.dist.entries()) {
            const remNF = remMines - (sp + ss + k);
            if (remNF < 0 || remNF > nonFrontier.length) continue;
            const mult = wp * ws * nCk(nonFrontier.length, remNF);
            const h = ct.hits.get(k);
            for (let i = 0; i < ct.vars.length; i++) num[i] += mult * h[i];
          }
        }
      }
      ct.vars.forEach((v, i) => probs.set(v, num[i] / totalWeighted));
    }
    if (nonFrontier.length > 0) {
      const nfProb = nonFrontierWeightedMines / totalWeighted;
      for (const u of nonFrontier) probs.set(u, nfProb);
    }
  }

  const safeCells = [], mineCells = [];
  let bestCell = null, bestProb = 1.01;
  for (const [cell, p] of probs.entries()) {
    if (p <= 1e-12) safeCells.push(cell);
    else if (p >= 1 - 1e-12) mineCells.push(cell);
    if (p < bestProb) { bestProb = p; bestCell = cell; }
  }
  return {
    components: components.length,
    probabilities: Object.fromEntries(probs),
    safeCells: safeCells.sort(),
    mineCells: mineCells.sort(),
    bestMove: bestCell ? { cell: bestCell, mineProb: bestProb } : null,
    remainingUnknowns: allHidden.length,
    flaggedCount,
  };
}
