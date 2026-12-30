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

function newPuzzle() {
  order = parseInt(selOrder.value, 10);
  rows = order + 1; cols = order + 2;
  const pairs = [];
  for (let i = 0; i <= order; i++) for (let j = i; j <= order; j++) pairs.push([i, j]);
  for (let i = pairs.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [pairs[i], pairs[j]] = [pairs[j], pairs[i]]; }
  solution = randomTiling(rows, cols);
  grid = Array.from({ length: rows }, () => Array(cols).fill(0));
  solution.forEach(([[r1, c1], [r2, c2]], idx) => {
    const [a, b] = Math.random() < 0.5 ? pairs[idx] : [pairs[idx][1], pairs[idx][0]];
    grid[r1][c1] = a; grid[r2][c2] = b;
  });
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
