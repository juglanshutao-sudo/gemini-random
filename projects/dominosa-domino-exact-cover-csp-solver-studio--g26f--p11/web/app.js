const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const selOrder = document.getElementById("selOrder");
const statusBox = document.getElementById("statusBox");

let order = 4, rows = 5, cols = 6, grid = [], solution = [], placed = [];

function pairKey(a, b) { return a <= b ? `${a}-${b}` : `${b}-${a}`; }

function randomTiling(R, C) {
  const used = Array.from({ length: R }, () => Array(C).fill(false));
  const out = [];
  function dfs() {
    for (let r = 0; r < R; r++) {
      for (let c = 0; c < C; c++) {
        if (!used[r][c]) {
          const opts = [];
          if (c + 1 < C && !used[r][c + 1]) opts.push([r, c + 1]);
          if (r + 1 < R && !used[r + 1][c]) opts.push([r + 1, c]);
          if (opts.length === 2 && Math.random() < 0.5) opts.reverse();
          for (const [nr, nc] of opts) {
            used[r][c] = used[nr][nc] = true;
            out.push([[r, c], [nr, nc]]);
            if (dfs()) return true;
            out.pop();
            used[r][c] = used[nr][nc] = false;
          }
          return false;
        }
      }
    }
    return true;
  }
  dfs();
  return out;
}


function countSolutions(g, ord, limit = 2) {
  const R = ord + 1, C = ord + 2;
  const needed = [];
  const pairEdges = new Map();
  const cellEdges = Array.from({ length: R * C }, () => []);
  const edges = [];
  for (let i = 0; i <= ord; i++) for (let j = i; j <= ord; j++) { const k = `${i}-${j}`; needed.push(k); pairEdges.set(k, []); }
  for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
    for (const [nr, nc] of [[r, c + 1], [r + 1, c]]) {
      if (nr < R && nc < C) {
        const k = pairKey(g[r][c], g[nr][nc]);
        const idx = edges.length;
        edges.push([r * C + c, nr * C + nc, k]);
        cellEdges[r * C + c].push(idx);
        cellEdges[nr * C + nc].push(idx);
        pairEdges.get(k).push(idx);
      }
    }
  }
  const usedCell = new Uint8Array(R * C);
  const usedPair = new Set();
  let found = 0;
  function bt(placedCount) {
    if (found >= limit) return;
    if (placedCount === needed.length) { found++; return; }
    let best = null;
    for (const k of needed) {
      if (usedPair.has(k)) continue;
      const cands = pairEdges.get(k).filter(e => !usedCell[edges[e][0]] && !usedCell[edges[e][1]]);
      if (cands.length === 0) return;
      if (!best || cands.length < best.length) { best = cands; if (best.length === 1) break; }
    }
    if (!best || best.length > 1) {
      for (let u = 0; u < R * C; u++) {
        if (usedCell[u]) continue;
        const cands = cellEdges[u].filter(e => !usedPair.has(edges[e][2]) && !usedCell[edges[e][0]] && !usedCell[edges[e][1]]);
        if (cands.length === 0) return;
        if (!best || cands.length < best.length) { best = cands; if (best.length === 1) break; }
      }
    }
    for (const e of best) {
      const [u, v, k] = edges[e];
      usedCell[u] = usedCell[v] = 1; usedPair.add(k);
      bt(placedCount + 1);
      usedPair.delete(k); usedCell[u] = usedCell[v] = 0;
      if (found >= limit) return;
    }
  }
  bt(0);
  return found;
}

function newPuzzle() {
  order = parseInt(selOrder.value, 10);
  rows = order + 1; cols = order + 2;
  const pairs = [];
  for (let i = 0; i <= order; i++) for (let j = i; j <= order; j++) pairs.push([i, j]);
  for (let attempt = 0; attempt < 250; attempt++) {
    for (let i = pairs.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pairs[i], pairs[j]] = [pairs[j], pairs[i]]; }
    const candSol = randomTiling(rows, cols);
    const candGrid = Array.from({ length: rows }, () => Array(cols).fill(0));
    candSol.forEach(([[r1, c1], [r2, c2]], idx) => {
      const [a, b] = Math.random() < 0.5 ? pairs[idx] : [pairs[idx][1], pairs[idx][0]];
      candGrid[r1][c1] = a; candGrid[r2][c2] = b;
    });
    if (countSolutions(candGrid, order, 2) === 1) {
      solution = candSol; grid = candGrid; break;
    }
  }
  placed = [];
  draw();
}

function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  const pad = 44;
  const cell = Math.min((cv.width - 2 * pad) / cols, (cv.height - 2 * pad) / rows);
  const ox = (cv.width - cell * cols) / 2, oy = (cv.height - cell * rows) / 2;

  const pairCounts = {};
  placed.forEach(([[r1, c1], [r2, c2]]) => {
    const k = pairKey(grid[r1][c1], grid[r2][c2]);
    pairCounts[k] = (pairCounts[k] || 0) + 1;
  });

  // Draw grid background
  ctx.strokeStyle = "#2b3042"; ctx.lineWidth = 1;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      ctx.strokeRect(ox + c * cell, oy + r * cell, cell, cell);
    }
  }

  // Draw placed dominoes
  placed.forEach(([[r1, c1], [r2, c2]]) => {
    const k = pairKey(grid[r1][c1], grid[r2][c2]);
    const dup = pairCounts[k] > 1;
    const x = ox + Math.min(c1, c2) * cell + 5;
    const y = oy + Math.min(r1, r2) * cell + 5;
    const w = (c1 === c2 ? cell : cell * 2) - 10;
    const h = (r1 === r2 ? cell : cell * 2) - 10;
    ctx.fillStyle = dup ? "rgba(239,68,68,0.28)" : "rgba(245,158,11,0.22)";
    ctx.strokeStyle = dup ? "#ef4444" : "#f59e0b";
    ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.roundRect(x, y, w, h, 10); ctx.fill(); ctx.stroke();
  });

  // Draw digits
  ctx.fillStyle = "#eef1f8";
  ctx.font = `bold ${Math.floor(cell * 0.44)}px system-ui`;
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      ctx.fillText(String(grid[r][c]), ox + (c + 0.5) * cell, oy + (r + 0.5) * cell);
    }
  }

  const total = ((order + 1) * (order + 2)) / 2;
  const dups = Object.values(pairCounts).filter(v => v > 1).length;
  statusBox.textContent = placed.length === total && dups === 0
    ? `Solved! All ${total} unique dominoes placed.`
    : `Placed: ${placed.length} / ${total}` + (dups ? ` (${dups} duplicate pair!)` : "");
}

cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  const mx = (e.clientX - rect.left) * (cv.width / rect.width);
  const my = (e.clientY - rect.top) * (cv.height / rect.height);
  const pad = 44;
  const cell = Math.min((cv.width - 2 * pad) / cols, (cv.height - 2 * pad) / rows);
  const ox = (cv.width - cell * cols) / 2, oy = (cv.height - cell * rows) / 2;

  let best = null, bestD = cell * 0.45;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      if (c + 1 < cols) {
        const d = Math.hypot(mx - (ox + (c + 1) * cell), my - (oy + (r + 0.5) * cell));
        if (d < bestD) { bestD = d; best = [[r, c], [r, c + 1]]; }
      }
      if (r + 1 < rows) {
        const d = Math.hypot(mx - (ox + (c + 0.5) * cell), my - (oy + (r + 1) * cell));
        if (d < bestD) { bestD = d; best = [[r, c], [r + 1, c]]; }
      }
    }
  }
  if (!best) return;
  const [[r1, c1], [r2, c2]] = best;
  const idx = placed.findIndex(([[a, b], [c, d]]) => (a === r1 && b === c1 && c === r2 && d === c2));
  if (idx >= 0) {
    placed.splice(idx, 1);
  } else {
    placed = placed.filter(([[a, b], [c, d]]) => !(
      (a === r1 && b === c1) || (c === r1 && d === c1) ||
      (a === r2 && b === c2) || (c === r2 && d === c2)
    ));
    placed.push(best);
  }
  draw();
});

document.getElementById("btnNew").addEventListener("click", newPuzzle);
selOrder.addEventListener("change", newPuzzle);
document.getElementById("btnClear").addEventListener("click", () => { placed = []; draw(); });
document.getElementById("btnSolve").addEventListener("click", () => { placed = solution.map(x => [x[0].slice(), x[1].slice()]); draw(); });
document.getElementById("btnHint").addEventListener("click", () => {
  for (const dom of solution) {
    const [[r1, c1], [r2, c2]] = dom;
    const exists = placed.some(([[a, b], [c, d]]) => a === r1 && b === c1 && c === r2 && d === c2);
    if (!exists) {
      placed = placed.filter(([[a, b], [c, d]]) => !((a === r1 && b === c1) || (c === r1 && d === c1) || (a === r2 && b === c2) || (c === r2 && d === c2)));
      placed.push([dom[0].slice(), dom[1].slice()]);
      draw();
      return;
    }
  }
});

newPuzzle();
