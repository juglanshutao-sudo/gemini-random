const ROWS = 4, COLS = 4;
const ROOMS = [
  {cells: [[0,0],[0,1],[1,0],[1,1]], clue: 1},
  {cells: [[0,2],[0,3],[1,2],[1,3]], clue: 1},
  {cells: [[2,0],[2,1],[3,0],[3,1]], clue: 1},
  {cells: [[2,2],[2,3],[3,2],[3,3]], clue: 2},
];
let grid = Array.from({length: ROWS}, () => Array(COLS).fill(0));
function roomOf(r, c) {
  return ROOMS.findIndex(rm => rm.cells.some(([rr, cc]) => rr === r && cc === c));
}
function isValid(g) {
  for (const rm of ROOMS) {
    if (rm.clue !== null) {
      const cnt = rm.cells.filter(([r, c]) => g[r][c] === 1).length;
      if (cnt !== rm.clue) return false;
    }
  }
  for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
    if (g[r][c] === 1 && ((r + 1 < ROWS && g[r + 1][c] === 1) || (c + 1 < COLS && g[r][c + 1] === 1))) return false;
  }
  const whites = [];
  for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) if (g[r][c] === 0) whites.push([r, c]);
  if (whites.length) {
    const seen = new Set([`${whites[0][0]},${whites[0][1]}`]);
    const q = [whites[0]];
    while (q.length) {
      const [r, c] = q.shift();
      for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr = r + dr, nc = c + dc, k = `${nr},${nc}`;
        if (nr >= 0 && nr < ROWS && nc >= 0 && nc < COLS && g[nr][nc] === 0 && !seen.has(k)) {
          seen.add(k); q.push([nr, nc]);
        }
      }
    }
    if (seen.size !== whites.length) return false;
  }
  for (let r = 0; r < ROWS; r++) {
    const rs = new Set();
    for (let c = 0; c < COLS; c++) { if (g[r][c] === 0) { rs.add(roomOf(r, c)); if (rs.size >= 3) return false; } else rs.clear(); }
  }
  for (let c = 0; c < COLS; c++) {
    const rs = new Set();
    for (let r = 0; r < ROWS; r++) { if (g[r][c] === 0) { rs.add(roomOf(r, c)); if (rs.size >= 3) return false; } else rs.clear(); }
  }
  return true;
}
function solveCSP() {
  const g = Array.from({length: ROWS}, () => Array(COLS).fill(0));
  function bt(pos) {
    if (pos === ROWS * COLS) return isValid(g);
    const r = Math.floor(pos / COLS), c = pos % COLS;
    for (const v of [0, 1]) { g[r][c] = v; if (v === 1 && ((r > 0 && g[r-1][c] === 1) || (c > 0 && g[r][c-1] === 1))) continue; if (bt(pos + 1)) return true; }
    return false;
  }
  return bt(0) ? g : null;
}
if (typeof document !== "undefined") {
  const canvas = document.getElementById("board"), ctx = canvas.getContext("2d");
  const statusEl = document.getElementById("status");
  function draw() {
    const s = canvas.width / COLS;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
      ctx.fillStyle = grid[r][c] === 1 ? "#111827" : "#f9fafb";
      ctx.fillRect(c * s, r * s, s, s);
      ctx.strokeStyle = "#d1d5db"; ctx.lineWidth = 1; ctx.strokeRect(c * s, r * s, s, s);
    }
    ctx.strokeStyle = "#1f2937"; ctx.lineWidth = 4;
    ctx.strokeRect(0, 0, 2 * s, 2 * s); ctx.strokeRect(2 * s, 0, 2 * s, 2 * s);
    ctx.strokeRect(0, 2 * s, 2 * s, 2 * s); ctx.strokeRect(2 * s, 2 * s, 2 * s, 2 * s);
    ctx.fillStyle = "#dc2626"; ctx.font = "bold 20px sans-serif";
    for (const rm of ROOMS) {
      const [r, c] = rm.cells[0];
      ctx.fillText(String(rm.clue), c * s + 10, r * s + 26);
    }
    statusEl.textContent = isValid(grid) ? "Valid Heyawake Solution!" : "Incomplete / Constraint Violation";
  }
  canvas.onclick = (e) => {
    const rect = canvas.getBoundingClientRect();
    const c = Math.max(0, Math.min(COLS - 1, Math.floor(((e.clientX - rect.left) / rect.width) * COLS)));
    const r = Math.max(0, Math.min(ROWS - 1, Math.floor(((e.clientY - rect.top) / rect.height) * ROWS)));
    grid[r][c] = 1 - grid[r][c]; draw();
  };
  document.getElementById("solveBtn").onclick = () => { const sol = solveCSP(); if (sol) { grid = sol; draw(); } };
  document.getElementById("clearBtn").onclick = () => { grid = Array.from({length: ROWS}, () => Array(COLS).fill(0)); draw(); };
  draw();
}
