// Kakuro Cross-Sum CSP Solver (V2) with Strict Validation, Bitmask Propagation & MRV Backtracking
export function possibleMasks(length, targetSum) {
  if (!Number.isInteger(length) || length < 1 || length > 9) {
    throw new RangeError("Run length must be an integer in 1..9");
  }
  if (!Number.isInteger(targetSum) || targetSum < 1 || targetSum > 45) {
    throw new RangeError("Target sum must be an integer in 1..45");
  }
  const valid = [];
  function dfs(start, remLen, remSum, mask) {
    if (remLen === 0) {
      if (remSum === 0) valid.push(mask);
      return;
    }
    for (let d = start; d <= 9; d++) {
      if (d > remSum) break;
      dfs(d + 1, remLen - 1, remSum - d, mask | (1 << d));
    }
  }
  dfs(1, length, targetSum, 0);
  return valid;
}

export function solveKakuro(gridSpec, maxSolutions = 2) {
  if (!gridSpec || typeof gridSpec !== "object") {
    throw new RangeError("gridSpec must be an object");
  }
  const { rows, cols, runs } = gridSpec;
  if (!Number.isInteger(rows) || rows <= 0 || !Number.isInteger(cols) || cols <= 0) {
    throw new RangeError("rows and cols must be positive integers");
  }
  if (!Array.isArray(runs) || runs.length === 0) {
    throw new RangeError("runs must be a non-empty array");
  }

  const cellIndex = new Map();
  const cells = [];
  for (let rIdx = 0; rIdx < runs.length; rIdx++) {
    const run = runs[rIdx];
    if (!run || !Array.isArray(run.cells) || run.cells.length < 1 || run.cells.length > 9) {
      throw new RangeError(`Run ${rIdx} must have 1..9 cells`);
    }
    if (!Number.isInteger(run.sum) || run.sum < 1 || run.sum > 45) {
      throw new RangeError(`Run ${rIdx} sum must be an integer in 1..45`);
    }
    const seenInRun = new Set();
    for (const pair of run.cells) {
      if (!Array.isArray(pair) || pair.length !== 2) {
        throw new RangeError(`Run ${rIdx} contains invalid cell coordinate`);
      }
      const [r, c] = pair;
      if (!Number.isInteger(r) || !Number.isInteger(c) || r < 0 || r >= rows || c < 0 || c >= cols) {
        throw new RangeError(`Cell [${r},${c}] is out of bounds for ${rows}x${cols} grid`);
      }
      const key = `${r},${c}`;
      if (seenInRun.has(key)) {
        throw new RangeError(`Duplicate cell [${r},${c}] in run ${rIdx}`);
      }
      seenInRun.add(key);
      if (!cellIndex.has(key)) {
        cellIndex.set(key, cells.length);
        cells.push([r, c]);
      }
    }
  }

  const nCells = cells.length;
  const cellRuns = Array.from({ length: nCells }, () => []);
  const runCells = runs.map((run, rIdx) =>
    run.cells.map(([r, c]) => {
      const idx = cellIndex.get(`${r},${c}`);
      cellRuns[idx].push(rIdx);
      return idx;
    })
  );

  const initDomains = new Int32Array(nCells).fill(0x3fe);
  for (let rIdx = 0; rIdx < runs.length; rIdx++) {
    const masks = possibleMasks(runCells[rIdx].length, runs[rIdx].sum);
    if (masks.length === 0) {
      return { solvable: false, unique: false, solutions: [], nodes: 0 };
    }
    let union = 0;
    for (const m of masks) union |= m;
    for (const ci of runCells[rIdx]) initDomains[ci] &= union;
  }

  const assignment = new Int32Array(nCells);
  const solutions = [];
  let nodes = 0;

  function isRunFeasible(rIdx) {
    let usedMask = 0;
    let partialSum = 0;
    let empty = 0;
    for (const ci of runCells[rIdx]) {
      const v = assignment[ci];
      if (v > 0) {
        if (usedMask & (1 << v)) return false;
        usedMask |= 1 << v;
        partialSum += v;
      } else {
        empty++;
      }
    }
    const rem = runs[rIdx].sum - partialSum;
    if (rem < 0) return false;
    if (empty === 0) return rem === 0;
    let minS = 0, maxS = 0, cnt = 0;
    for (let d = 1; d <= 9 && cnt < empty; d++) {
      if (!(usedMask & (1 << d))) { minS += d; cnt++; }
    }
    if (cnt < empty || rem < minS) return false;
    cnt = 0;
    for (let d = 9; d >= 1 && cnt < empty; d--) {
      if (!(usedMask & (1 << d))) { maxS += d; cnt++; }
    }
    return rem <= maxS;
  }

  function backtrack(domains) {
    if (solutions.length >= maxSolutions) return;
    nodes++;
    let bestCell = -1;
    let bestCount = 10;
    for (let i = 0; i < nCells; i++) {
      if (assignment[i] === 0) {
        let c = 0;
        let m = domains[i];
        while (m) { m &= m - 1; c++; }
        if (c === 0) return;
        if (c < bestCount) { bestCount = c; bestCell = i; }
      }
    }
    if (bestCell === -1) {
      const grid = Array.from({ length: rows }, () => Array(cols).fill(0));
      for (let i = 0; i < nCells; i++) {
        const [r, c] = cells[i];
        grid[r][c] = assignment[i];
      }
      solutions.push(grid);
      return;
    }

    for (let d = 1; d <= 9; d++) {
      if (!(domains[bestCell] & (1 << d))) continue;
      assignment[bestCell] = d;
      let ok = true;
      for (const rIdx of cellRuns[bestCell]) {
        if (!isRunFeasible(rIdx)) { ok = false; break; }
      }
      if (ok) {
        const nextDom = domains.slice();
        nextDom[bestCell] = 1 << d;
        for (const rIdx of cellRuns[bestCell]) {
          for (const peer of runCells[rIdx]) {
            if (peer !== bestCell) nextDom[peer] &= ~(1 << d);
          }
        }
        backtrack(nextDom);
      }
      assignment[bestCell] = 0;
    }
  }

  backtrack(initDomains);
  return { solvable: solutions.length > 0, unique: solutions.length === 1, solutions, nodes };
}
