// Exact Minesweeper Constraint Propagation & Connected-Component Probability Solver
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

/**
 * board: 2D array where:
 *   null = hidden unknown cell
 *   'F'  = flagged mine
 *   0..8 = revealed clue number
 */
export function solveBoardProbabilities(board, totalMines = null) {
  const rows = board.length, cols = board[0].length;
  const key = (r, c) => `${r},${c}`;

  // Build linear constraints from revealed clues
  const constraints = [];
  const frontierSet = new Set();
  let flaggedCount = 0;
  let hiddenCount = 0;

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const v = board[r][c];
      if (v === "F") flaggedCount++;
      else if (v === null) hiddenCount++;
      else if (typeof v === "number") {
        const unknowns = [];
        let flags = 0;
        for (const [nr, nc] of neighbors(r, c, rows, cols)) {
          if (board[nr][nc] === "F") flags++;
          else if (board[nr][nc] === null) unknowns.push(key(nr, nc));
        }
        const rem = v - flags;
        if (rem < 0 || rem > unknowns.length) {
          throw new Error(`Inconsistent board constraint at (${r},${c}): rem=${rem}, unknowns=${unknowns.length}`);
        }
        if (unknowns.length > 0) {
          constraints.push({ vars: unknowns, sum: rem });
          for (const u of unknowns) frontierSet.add(u);
        }
      }
    }
  }

  // Partition frontier variables into connected components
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
      for (const nxt of adj.get(cur)) {
        if (!visited.has(nxt)) { visited.add(nxt); stack.push(nxt); }
      }
    }
    const varSet = new Set(compVars);
    const compCons = constraints.filter(con => con.vars.some(v => varSet.has(v)));
    components.push({ vars: compVars, cons: compCons });
  }

  const probs = new Map();
  const safeCells = [];
  const mineCells = [];

  // Exact backtracking enumeration per connected component
  for (const comp of components) {
    const vars = comp.vars;
    const n = vars.length;
    const varIdx = new Map(vars.map((v, i) => [v, i]));
    const consIdx = comp.cons.map(c => ({ idxs: c.vars.map(v => varIdx.get(v)), sum: c.sum }));
    const assign = new Int8Array(n).fill(-1);
    const mineHits = new Float64Array(n);
    let solutions = 0;

    function feasible() {
      for (const c of consIdx) {
        let ones = 0, unks = 0;
        for (const i of c.idxs) {
          if (assign[i] === 1) ones++;
          else if (assign[i] === -1) unks++;
        }
        if (ones > c.sum || ones + unks < c.sum) return false;
      }
      return true;
    }

    function dfs(pos) {
      if (pos === n) {
        solutions++;
        for (let i = 0; i < n; i++) if (assign[i] === 1) mineHits[i]++;
        return;
      }
      for (const val of [0, 1]) {
        assign[pos] = val;
        if (feasible()) dfs(pos + 1);
      }
      assign[pos] = -1;
    }

    dfs(0);
    if (solutions === 0) throw new Error("No valid mine assignment for component");
    for (let i = 0; i < n; i++) {
      const p = mineHits[i] / solutions;
      probs.set(vars[i], p);
      if (p === 0) safeCells.push(vars[i]);
      else if (p === 1) mineCells.push(vars[i]);
    }
  }

  // Recommend best next move (lowest mine probability)
  let bestCell = null, bestProb = 1.01;
  for (const [cell, p] of probs.entries()) {
    if (p < bestProb) { bestProb = p; bestCell = cell; }
  }
  return {
    components: components.length,
    probabilities: Object.fromEntries(probs),
    safeCells: safeCells.sort(),
    mineCells: mineCells.sort(),
    bestMove: bestCell ? { cell: bestCell, mineProb: bestProb } : null,
    remainingUnknowns: hiddenCount,
    flaggedCount,
  };
}
