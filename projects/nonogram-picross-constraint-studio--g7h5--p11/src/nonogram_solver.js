function generateLineConfigs(len, clues, current) {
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

function solveNonogram(rowClues, colClues) {
  const R = rowClues.length, C = colClues.length;
  const grid = Array.from({ length: R }, () => new Array(C).fill(0));
  let changed = true;
  while (changed) {
    changed = false;
    for (let r = 0; r < R; r++) {
      const cfgs = generateLineConfigs(C, rowClues[r], grid[r]);
      if (cfgs.length === 0) return { solved: false, contradictory: true, grid };
      for (let c = 0; c < C; c++) {
        if (grid[r][c] !== 0) continue;
        const v0 = cfgs[0][c];
        if (cfgs.every(cfg => cfg[c] === v0)) { grid[r][c] = v0; changed = true; }
      }
    }
    for (let c = 0; c < C; c++) {
      const col = grid.map(row => row[c]);
      const cfgs = generateLineConfigs(R, colClues[c], col);
      if (cfgs.length === 0) return { solved: false, contradictory: true, grid };
      for (let r = 0; r < R; r++) {
        if (grid[r][c] !== 0) continue;
        const v0 = cfgs[0][r];
        if (cfgs.every(cfg => cfg[r] === v0)) { grid[r][c] = v0; changed = true; }
      }
    }
  }
  const solved = grid.every(row => row.every(v => v !== 0));
  return { solved, contradictory: false, grid };
}

if (typeof module !== "undefined") module.exports = { generateLineConfigs, solveNonogram };
