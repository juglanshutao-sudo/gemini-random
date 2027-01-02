function normalizeClues(clues) {
  return (clues || []).filter(v => Number.isInteger(v) && v > 0);
}

function generateLineConfigs(len, rawClues, current) {
  const clues = normalizeClues(rawClues);
  const results = [];
  const totalClues = clues.length;
  function dfs(pos, ci, line) {
    if (ci === totalClues) {
      for (let i = pos; i < len; i++) {
        if (current[i] === 1) return;
        line[i] = -1;
      }
      results.push(line.slice());
      return;
    }
    const blk = clues[ci];
    const remMin = clues.slice(ci + 1).reduce((a, b) => a + b + 1, 0);
    const maxStart = len - blk - remMin;
    for (let s = pos; s <= maxStart; s++) {
      let ok = true;
      for (let i = pos; i < s; i++) { if (current[i] === 1) { ok = false; break; } line[i] = -1; }
      if (!ok) break;
      for (let i = s; i < s + blk; i++) { if (current[i] === -1) { ok = false; break; } line[i] = 1; }
      if (!ok) continue;
      if (s + blk < len) {
        if (current[s + blk] === 1) continue;
        line[s + blk] = -1;
        dfs(s + blk + 1, ci + 1, line);
      } else {
        dfs(s + blk, ci + 1, line);
      }
    }
  }
  dfs(0, 0, new Array(len).fill(-1));
  return results;
}

function propagate(grid, rowClues, colClues) {
  const R = rowClues.length, C = colClues.length;
  let changed = true;
  while (changed) {
    changed = false;
    for (let r = 0; r < R; r++) {
      const cfgs = generateLineConfigs(C, rowClues[r], grid[r]);
      if (cfgs.length === 0) return false;
      for (let c = 0; c < C; c++) {
        if (grid[r][c] !== 0) continue;
        const v0 = cfgs[0][c];
        if (cfgs.every(cfg => cfg[c] === v0)) { grid[r][c] = v0; changed = true; }
      }
    }
    for (let c = 0; c < C; c++) {
      const col = grid.map(row => row[c]);
      const cfgs = generateLineConfigs(R, colClues[c], col);
      if (cfgs.length === 0) return false;
      for (let r = 0; r < R; r++) {
        if (grid[r][c] !== 0) continue;
        const v0 = cfgs[0][r];
        if (cfgs.every(cfg => cfg[r] === v0)) { grid[r][c] = v0; changed = true; }
      }
    }
  }
  return true;
}

function solveNonogram(rowClues, colClues) {
  const R = rowClues.length, C = colClues.length;
  const sumR = rowClues.reduce((s, r) => s + normalizeClues(r).reduce((a, b) => a + b, 0), 0);
  const sumC = colClues.reduce((s, c) => s + normalizeClues(c).reduce((a, b) => a + b, 0), 0);
  if (sumR !== sumC) return { solved: false, contradictory: true, unique: false, grid: [] };
  const solutions = [];
  function search(grid) {
    if (solutions.length >= 2) return;
    if (!propagate(grid, rowClues, colClues)) return;
    let br = -1, bc = -1;
    for (let r = 0; r < R && br === -1; r++)
      for (let c = 0; c < C; c++) if (grid[r][c] === 0) { br = r; bc = c; break; }
    if (br === -1) { solutions.push(grid.map(row => row.slice())); return; }
    for (const val of [1, -1]) {
      const copy = grid.map(row => row.slice());
      copy[br][bc] = val;
      search(copy);
    }
  }
  search(Array.from({ length: R }, () => new Array(C).fill(0)));
  if (solutions.length === 0) return { solved: false, contradictory: true, unique: false, grid: [] };
  return { solved: true, contradictory: false, unique: solutions.length === 1, grid: solutions[0] };
}

if (typeof module !== "undefined") module.exports = { generateLineConfigs, solveNonogram };
