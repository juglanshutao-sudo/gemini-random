const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statsEl = document.getElementById("stats");
const depthSlider = document.getElementById("depthSlider");
const COLS = 7, ROWS = 6, ORDER = [3, 2, 4, 1, 5, 0, 6];
let grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
let turn = 1, over = false, moveCount = 0, aiTimer = null, hoverCol = -1;

const PALETTE = {
  birch: "#F6F2EA",
  slot: "#EDE6D9",
  cobalt: "#1D4E89",
  cobaltDeep: "#153966",
  terracotta: "#D1493E",
  marigold: "#E9B44C",
  ink: "#1F2429",
  highlight: "rgba(255, 253, 248, 0.14)",
};

function boardMetrics(w, h) {
  const topSpace = Math.min(64, h * 0.13);
  const availH = h - topSpace - 20;
  const availW = w - 24;
  const cell = Math.min(availW / COLS, availH / ROWS);
  const bw = cell * COLS;
  const bh = cell * ROWS;
  const ox = (w - bw) / 2;
  const oy = topSpace + (availH - bh) / 2;
  return { cell, bw, bh, ox, oy };
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const r = cv.getBoundingClientRect();
  cv.width = Math.max(300, Math.floor(r.width * dpr));
  cv.height = Math.max(300, Math.floor(r.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  draw();
}

function checkWin(g, p) {
  const dirs = [[1, 0], [0, 1], [1, 1], [1, -1]];
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      if (g[r][c] !== p) continue;
      for (const [dr, dc] of dirs) {
        let k = 1;
        while (k < 4) {
          const nr = r + dr * k, nc = c + dc * k;
          if (nr < 0 || nr >= ROWS || nc < 0 || nc >= COLS || g[nr][nc] !== p) break;
          k++;
        }
        if (k === 4) return true;
      }
    }
  }
  return false;
}

function dropRow(g, c) {
  for (let r = ROWS - 1; r >= 0; r--) if (g[r][c] === 0) return r;
  return -1;
}

function evalBoard(g, p) {
  let s = 0;
  const opp = 3 - p;
  for (let r = 0; r < ROWS; r++) {
    if (g[r][3] === p) s += 4;
    else if (g[r][3] === opp) s -= 4;
    for (let c = 0; c < COLS; c++) {
      const v = g[r][c];
      if (v === 0) continue;
      const sign = v === p ? 3 : -3;
      if (c + 1 < COLS && g[r][c + 1] === v) s += sign;
      if (r + 1 < ROWS && g[r + 1][c] === v) s += sign;
    }
  }
  return s;
}

function negamax(g, depth, alpha, beta, p, moves) {
  const legal = ORDER.filter((c) => dropRow(g, c) !== -1);
  if (legal.length === 0) return 0;
  for (const c of legal) {
    const r = dropRow(g, c);
    g[r][c] = p;
    const w = checkWin(g, p);
    g[r][c] = 0;
    if (w) return 10000 - moves;
  }
  if (depth === 0) return evalBoard(g, p);
  let best = -1e9;
  for (const c of legal) {
    const r = dropRow(g, c);
    g[r][c] = p;
    const v = -negamax(g, depth - 1, -beta, -alpha, 3 - p, moves + 1);
    g[r][c] = 0;
    if (v > best) best = v;
    if (best > alpha) alpha = best;
    if (alpha >= beta) break;
  }
  return best;
}

function bestAiCol() {
  const d = parseInt(depthSlider.value, 10);
  const legal = ORDER.filter((c) => dropRow(grid, c) !== -1);
  let bestC = legal[0], bestV = -1e9;
  for (const c of legal) {
    const r = dropRow(grid, c);
    grid[r][c] = turn;
    if (checkWin(grid, turn)) {
      grid[r][c] = 0;
      return c;
    }
    const v = -negamax(grid, d - 1, -1e9, 1e9, 3 - turn, moveCount + 1);
    grid[r][c] = 0;
    if (v > bestV) {
      bestV = v;
      bestC = c;
    }
  }
  return bestC;
}

function playCol(c) {
  if (over || c < 0 || c >= COLS) return;
  const r = dropRow(grid, c);
  if (r === -1) return;
  grid[r][c] = turn;
  moveCount++;
  if (checkWin(grid, turn)) {
    over = true;
    statsEl.textContent = (turn === 1 ? "Red (You)" : "Yellow (AI)") + " wins!";
  } else if (moveCount >= COLS * ROWS) {
    over = true;
    statsEl.textContent = "Draw game!";
  } else {
    turn = 3 - turn;
    statsEl.textContent = turn === 1 ? "Red (You) to play." : "Yellow (AI) thinking...";
  }
  draw();
}

function draw() {
  const rect = cv.getBoundingClientRect();
  const w = rect.width;
  const h = rect.height;
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = PALETTE.birch;
  ctx.fillRect(0, 0, w, h);

  const { cell, bw, bh, ox, oy } = boardMetrics(w, h);

  // Subtle hard offset tabletop shadow under the cobalt rack
  ctx.fillStyle = "#CFC5B4";
  ctx.fillRect(ox + 8, oy + 8, bw, bh);

  // Matte cobalt board body with Bauhaus crisp ink frame
  ctx.fillStyle = PALETTE.cobalt;
  ctx.fillRect(ox, oy, bw, bh);

  // Tactile drop-column highlight when hovering
  if (!over && turn === 1 && hoverCol >= 0 && hoverCol < COLS && dropRow(grid, hoverCol) !== -1) {
    const hx = ox + hoverCol * cell;
    ctx.fillStyle = PALETTE.highlight;
    ctx.fillRect(hx, oy, cell, bh);

    // Ghost preview disc above the column
    const gcx = hx + cell * 0.5;
    const gcy = oy - cell * 0.42;
    ctx.fillStyle = PALETTE.terracotta;
    ctx.strokeStyle = PALETTE.ink;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(gcx, Math.max(cell * 0.34, gcy), cell * 0.3, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  // Board outline
  ctx.strokeStyle = PALETTE.ink;
  ctx.lineWidth = 2.5;
  ctx.strokeRect(ox, oy, bw, bh);

  // Cutout slots and terracotta / marigold discs
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const cx = ox + (c + 0.5) * cell;
      const cy = oy + (r + 0.5) * cell;
      const radius = cell * 0.37;
      const v = grid[r][c];

      ctx.fillStyle = v === 0 ? PALETTE.slot : v === 1 ? PALETTE.terracotta : PALETTE.marigold;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = v === 0 ? PALETTE.cobaltDeep : PALETTE.ink;
      ctx.lineWidth = v === 0 ? 2 : 2.2;
      ctx.stroke();

      // Subtle concentric Bauhaus inner ring on placed discs
      if (v !== 0) {
        ctx.strokeStyle = "rgba(31, 36, 41, 0.22)";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(cx, cy, radius * 0.62, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }
}

cv.addEventListener("mousemove", (e) => {
  const rect = cv.getBoundingClientRect();
  const { cell, ox } = boardMetrics(rect.width, rect.height);
  const col = Math.floor((e.clientX - rect.left - ox) / cell);
  const next = col >= 0 && col < COLS ? col : -1;
  if (next !== hoverCol) {
    hoverCol = next;
    draw();
  }
});

cv.addEventListener("mouseleave", () => {
  if (hoverCol !== -1) {
    hoverCol = -1;
    draw();
  }
});

cv.addEventListener("click", (e) => {
  if (over || turn !== 1 || aiTimer !== null) return;
  const rect = cv.getBoundingClientRect();
  const { cell, ox } = boardMetrics(rect.width, rect.height);
  const col = Math.floor((e.clientX - rect.left - ox) / cell);
  if (col < 0 || col >= COLS) return;
  playCol(col);
  if (!over && turn === 2) {
    aiTimer = setTimeout(() => {
      aiTimer = null;
      if (!over && turn === 2) playCol(bestAiCol());
    }, 120);
  }
});

depthSlider.addEventListener("input", () => {
  document.getElementById("dVal").textContent = depthSlider.value;
});

document.getElementById("aiMoveBtn").addEventListener("click", () => {
  if (over || aiTimer !== null) return;
  playCol(bestAiCol());
});

document.getElementById("resetBtn").addEventListener("click", () => {
  if (aiTimer !== null) {
    clearTimeout(aiTimer);
    aiTimer = null;
  }
  grid = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
  turn = 1;
  over = false;
  moveCount = 0;
  hoverCol = -1;
  statsEl.textContent = "Red (You) to play. Click a column.";
  draw();
});

window.addEventListener("resize", resize);
resize();
