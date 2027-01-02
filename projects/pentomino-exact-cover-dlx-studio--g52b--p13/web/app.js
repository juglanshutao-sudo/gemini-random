// 12-Pentomino Exact-Cover Studio — Client-side Knuth Algorithm X (MRV) + Bauhaus Marquetry Renderer
const PENTOMINOES = {
  F: [[0,1],[0,2],[1,0],[1,1],[2,1]],
  I: [[0,0],[0,1],[0,2],[0,3],[0,4]],
  L: [[0,0],[1,0],[2,0],[3,0],[3,1]],
  N: [[0,1],[1,1],[2,0],[2,1],[3,0]],
  P: [[0,0],[0,1],[1,0],[1,1],[2,0]],
  T: [[0,0],[0,1],[0,2],[1,1],[2,1]],
  U: [[0,0],[0,2],[1,0],[1,1],[1,2]],
  V: [[0,0],[1,0],[2,0],[2,1],[2,2]],
  W: [[0,0],[1,0],[1,1],[2,1],[2,2]],
  X: [[0,1],[1,0],[1,1],[1,2],[2,1]],
  Y: [[0,1],[1,0],[1,1],[2,1],[3,1]],
  Z: [[0,0],[0,1],[1,1],[2,1],[2,2]]
};

const PALETTE = {
  F: "#c85a32", I: "#2b5d87", L: "#d49b38", N: "#4f7a5a",
  P: "#8e4a62", T: "#357f7a", U: "#b66d38", V: "#465482",
  W: "#7c8340", X: "#a63d40", Y: "#587d9a", Z: "#6b5478"
};
const DARK_INK_PIECES = new Set(["L", "U", "W", "F", "Y"]);

function orientations(cells) {
  const seen = new Map();
  for (const flip of [1, -1]) {
    for (let rot = 0; rot < 4; rot++) {
      const cur = cells.map(([r, c]) => {
        let rr = r, cc = c * flip;
        for (let k = 0; k < rot; k++) { const tmp = rr; rr = cc; cc = -tmp; }
        return [rr, cc];
      });
      const mr = Math.min(...cur.map(p => p[0]));
      const mc = Math.min(...cur.map(p => p[1]));
      const norm = cur.map(([r, c]) => [r - mr, c - mc]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      const key = norm.map(p => p.join(",")).join(";");
      if (!seen.has(key)) seen.set(key, norm);
    }
  }
  return [...seen.values()];
}

function* solvePentominoGen(rows, cols) {
  const X = new Map();
  const names = Object.keys(PENTOMINOES);
  for (const p of names) X.set(p, new Set());
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) X.set(`${r},${c}`, new Set());

  const Y = [];
  let rid = 0;
  for (const pname of names) {
    let orients = orientations(PENTOMINOES[pname]);
    if (pname === "X") orients = orients.slice(0, 1);
    for (const shape of orients) {
      const maxR = Math.max(...shape.map(p => p[0]));
      const maxC = Math.max(...shape.map(p => p[1]));
      for (let r = 0; r <= rows - 1 - maxR; r++) {
        for (let c = 0; c <= cols - 1 - maxC; c++) {
          if (pname === "X" && (r > Math.floor((rows - maxR) / 2) || c > Math.floor((cols - maxC) / 2))) continue;
          const hit = [pname, ...shape.map(([dr, dc]) => `${r + dr},${c + dc}`)];
          Y[rid] = hit;
          for (const col of hit) X.get(col).add(rid);
          rid++;
        }
      }
    }
  }

  function cover(col) {
    const removed = [...X.get(col)];
    for (const r of removed) {
      for (const j of Y[r]) {
        if (j !== col) X.get(j).delete(r);
      }
    }
    X.delete(col);
    return removed;
  }

  function uncover(col, removed) {
    X.set(col, new Set(removed));
    for (let i = removed.length - 1; i >= 0; i--) {
      const r = removed[i];
      for (const j of Y[r]) {
        if (j !== col) X.get(j).add(r);
      }
    }
  }

  const solRows = [];
  function* search() {
    if (X.size === 0) {
      const board = Array.from({ length: rows }, () => Array(cols).fill(""));
      const order = [];
      for (const r of solRows) {
        const pname = Y[r][0];
        order.push(pname);
        for (let i = 1; i < Y[r].length; i++) {
          const [rr, cc] = Y[r][i].split(",").map(Number);
          board[rr][cc] = pname;
        }
      }
      yield { board, order };
      return;
    }
    let bestCol = null, bestSize = Infinity;
    for (const [k, s] of X.entries()) {
      if (s.size < bestSize) { bestSize = s.size; bestCol = k; if (bestSize === 0) return; }
    }
    const candidates = [...X.get(bestCol)];
    for (const r of candidates) {
      solRows.push(r);
      const saved = [];
      for (const j of Y[r]) {
        if (X.has(j)) saved.push([j, cover(j)]);
      }
      yield* search();
      for (let i = saved.length - 1; i >= 0; i--) uncover(saved[i][0], saved[i][1]);
      solRows.pop();
    }
  }
  yield* search();
}

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
let curRows = 6, curCols = 10;
let solverGen = null;
let solCount = 0;
let currentSol = null;
let visiblePieces = 12;
let highlightPiece = null;
let showLabels = true;
let animTimer = null;
let lastW = 0, lastH = 0, lastDpr = 0;

function drawBoard() {
  if (!currentSol) return;
  const cell = Math.floor(Math.min(720 / curCols, 420 / curRows));
  const W = curCols * cell, H = curRows * cell;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (W !== lastW || H !== lastH || dpr !== lastDpr) {
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    lastW = W; lastH = H; lastDpr = dpr;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  ctx.fillStyle = "#efe6d5";
  ctx.fillRect(0, 0, W, H);

  const allowed = new Set(currentSol.order.slice(0, visiblePieces));
  const b = currentSol.board;

  // Draw empty grid subtly
  ctx.strokeStyle = "#dfd2bc";
  ctx.lineWidth = 1;
  for (let r = 0; r <= curRows; r++) {
    ctx.beginPath(); ctx.moveTo(0, r * cell); ctx.lineTo(W, r * cell); ctx.stroke();
  }
  for (let c = 0; c <= curCols; c++) {
    ctx.beginPath(); ctx.moveTo(c * cell, 0); ctx.lineTo(c * cell, H); ctx.stroke();
  }

  for (let r = 0; r < curRows; r++) {
    for (let c = 0; c < curCols; c++) {
      const p = b[r][c];
      if (!p || !allowed.has(p)) continue;
      const x = c * cell, y = r * cell;
      ctx.save();
      if (highlightPiece && highlightPiece !== p) ctx.globalAlpha = 0.25;
      ctx.fillStyle = PALETTE[p];
      ctx.fillRect(x, y, cell, cell);
      // Subtle bevel highlight
      ctx.fillStyle = "rgba(255,255,255,0.12)";
      ctx.fillRect(x, y, cell, 3);
      ctx.fillRect(x, y, 3, cell);
      ctx.fillStyle = "rgba(0,0,0,0.15)";
      ctx.fillRect(x, y + cell - 3, cell, 3);
      ctx.fillRect(x + cell - 3, y, 3, cell);
      ctx.restore();
    }
  }

  // Crisp outer piece joints where adjacent cells differ
  ctx.strokeStyle = "#1e1b18";
  ctx.lineWidth = 2.2;
  for (let r = 0; r < curRows; r++) {
    for (let c = 0; c < curCols; c++) {
      const p = b[r][c];
      if (!p || !allowed.has(p)) continue;
      const x = c * cell, y = r * cell;
      if (r === 0 || b[r - 1][c] !== p) { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + cell, y); ctx.stroke(); }
      if (r === curRows - 1 || b[r + 1][c] !== p) { ctx.beginPath(); ctx.moveTo(x, y + cell); ctx.lineTo(x + cell, y + cell); ctx.stroke(); }
      if (c === 0 || b[r][c - 1] !== p) { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + cell); ctx.stroke(); }
      if (c === curCols - 1 || b[r][c + 1] !== p) { ctx.beginPath(); ctx.moveTo(x + cell, y); ctx.lineTo(x + cell, y + cell); ctx.stroke(); }
    }
  }

  if (showLabels) {
    ctx.font = `700 ${Math.max(12, Math.floor(cell * 0.34))}px ui-monospace, Menlo, monospace`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let r = 0; r < curRows; r++) {
      for (let c = 0; c < curCols; c++) {
        const p = b[r][c];
        if (!p || !allowed.has(p)) continue;
        if (highlightPiece && highlightPiece !== p) continue;
        ctx.fillStyle = DARK_INK_PIECES.has(p) ? "#181512" : "#fffaf2";
        ctx.fillText(p, c * cell + cell / 2, r * cell + cell / 2);
      }
    }
  }
}

function nextSolution() {
  if (animTimer) { clearInterval(animTimer); animTimer = null; }
  const t0 = performance.now();
  let step = solverGen.next();
  if (step.done) {
    solverGen = solvePentominoGen(curRows, curCols);
    solCount = 0;
    step = solverGen.next();
    document.getElementById("statusNote").textContent = `Cycled through all solutions for ${curRows} × ${curCols}; restarted at Solution #1.`;
  }
  const ms = (performance.now() - t0).toFixed(1);
  if (!step.done) {
    solCount++;
    currentSol = step.value;
    visiblePieces = 12;
    document.getElementById("boardDim").textContent = `${curRows} × ${curCols}`;
    document.getElementById("solIndex").textContent = `#${solCount}`;
    document.getElementById("solveMs").textContent = `${ms} ms`;
    canvas.setAttribute("aria-label", `12-Pentomino ${curRows} by ${curCols} board, solution ${solCount}`);
    drawBoard();
  }
}

function setBoardSize(r, c) {
  curRows = r; curCols = c;
  solCount = 0;
  solverGen = solvePentominoGen(curRows, curCols);
  nextSolution();
}

// Build 12-piece miniature SVG legend tray
const pieceGrid = document.getElementById("pieceGrid");
for (const [name, cells] of Object.entries(PENTOMINOES)) {
  const maxR = Math.max(...cells.map(p => p[0])) + 1;
  const maxC = Math.max(...cells.map(p => p[1])) + 1;
  const s = 9;
  const rects = cells.map(([r, c]) => `<rect x="${c * s + 1}" y="${r * s + 1}" width="${s - 1.5}" height="${s - 1.5}" rx="1" fill="${PALETTE[name]}"/>`).join("");
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "piece-chip";
  btn.setAttribute("aria-pressed", "false");
  btn.innerHTML = `<svg width="${maxC * s + 2}" height="${maxR * s + 2}" viewBox="0 0 ${maxC * s + 2} ${maxR * s + 2}" aria-hidden="true">${rects}</svg><span class="piece-name">${name}</span>`;
  btn.addEventListener("mouseenter", () => { highlightPiece = name; drawBoard(); });
  btn.addEventListener("mouseleave", () => { if (btn.getAttribute("aria-pressed") !== "true") { highlightPiece = null; drawBoard(); } });
  btn.addEventListener("focus", () => { highlightPiece = name; drawBoard(); });
  btn.addEventListener("blur", () => { if (btn.getAttribute("aria-pressed") !== "true") { highlightPiece = null; drawBoard(); } });
  btn.addEventListener("click", () => {
    const active = btn.getAttribute("aria-pressed") === "true";
    for (const b of pieceGrid.querySelectorAll("button")) b.setAttribute("aria-pressed", "false");
    if (active) { highlightPiece = null; }
    else { btn.setAttribute("aria-pressed", "true"); highlightPiece = name; }
    drawBoard();
  });
  pieceGrid.appendChild(btn);
}

document.querySelectorAll("#dimGroup button").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#dimGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    setBoardSize(Number(btn.dataset.r), Number(btn.dataset.c));
  });
});
document.getElementById("btnNext").addEventListener("click", nextSolution);
document.getElementById("btnAnimate").addEventListener("click", () => {
  if (!currentSol) return;
  if (animTimer) { clearInterval(animTimer); animTimer = null; }
  visiblePieces = 0;
  drawBoard();
  animTimer = setInterval(() => {
    visiblePieces++;
    drawBoard();
    if (visiblePieces >= 12) { clearInterval(animTimer); animTimer = null; }
  }, 150);
});
document.getElementById("btnLabels").addEventListener("click", e => {
  showLabels = !showLabels;
  e.target.setAttribute("aria-pressed", showLabels ? "true" : "false");
  e.target.textContent = showLabels ? "Labels: On" : "Labels: Off";
  drawBoard();
});

setBoardSize(6, 10);
