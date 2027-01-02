// Peg Solitaire Backtracking Studio — Heirloom Tabletop + Bounded DFS Hint Solver
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const MASK = ["  OOO  ","  OOO  ","OOOOOOO","OOOOOOO","OOOOOOO","  OOO  ","  OOO  "];
const PRESETS = {
  english: ["  OOO  ","  OOO  ","OOOOOOO","OOO.OOO","OOOOOOO","  OOO  ","  OOO  "],
  cross:   ["  ...  ","  .O.  ","..OOO..","...O...","...O...","  ...  ","  ...  "],
  diamond: ["  ...  ","  .O.  ","..OOO..",".OO.OO.","..OOO..","  .O.  ","  ...  "]
};
const DIRS = [[-2,0],[2,0],[0,-2],[0,2]];
let presetKey = "english", board = [], sel = null, history = [];

function loadPreset(key) {
  presetKey = key;
  const rows = PRESETS[key];
  board = rows.map((row, r) => [...row].map((ch, c) => (MASK[r][c] === " " ? -1 : ch === "O" ? 1 : 0)));
  sel = null; history = [];
  setStat("Select a peg to see legal jumps.");
  draw();
}

function setStat(msg) {
  const el = document.getElementById("stat");
  if (el) el.textContent = msg;
}

function legalMoves(b) {
  const out = [];
  for (let r = 0; r < 7; r++) for (let c = 0; c < 7; c++) {
    if (b[r][c] !== 1) continue;
    for (const [dr, dc] of DIRS) {
      const nr = r + dr, nc = c + dc, mr = r + dr / 2, mc = c + dc / 2;
      if (nr >= 0 && nr < 7 && nc >= 0 && nc < 7 && b[nr][nc] === 0 && b[mr][mc] === 1) {
        out.push([r, c, nr, nc]);
      }
    }
  }
  return out;
}

function countPegs(b) {
  let n = 0;
  for (let r = 0; r < 7; r++) for (let c = 0; c < 7; c++) if (b[r][c] === 1) n++;
  return n;
}

function findHint() {
  const copy = board.map(r => [...r]);
  const visited = new Set();
  let nodes = 0;
  function dfs(b, pegs) {
    if (pegs === 1) return [];
    if (++nodes > 35000) return null;
    const key = b.map(r => r.join("")).join("|");
    if (visited.has(key)) return null;
    visited.add(key);
    for (const m of legalMoves(b)) {
      const [r, c, nr, nc] = m;
      const mr = (r + nr) >> 1, mc = (c + nc) >> 1;
      b[r][c] = 0; b[mr][mc] = 0; b[nr][nc] = 1;
      const res = dfs(b, pegs - 1);
      b[r][c] = 1; b[mr][mc] = 1; b[nr][nc] = 0;
      if (res) return [m, ...res];
    }
    return null;
  }
  const sol = dfs(copy, countPegs(copy));
  if (sol && sol.length) return { move: sol[0], exact: true };
  const ms = legalMoves(board);
  return ms.length ? { move: ms[0], exact: false } : null;
}

function applyMove(r, c, nr, nc) {
  const mr = (r + nr) >> 1, mc = (c + nc) >> 1;
  history.push(board.map(row => [...row]));
  board[r][c] = 0; board[mr][mc] = 0; board[nr][nc] = 1;
  sel = null;
  const rem = countPegs(board), moves = legalMoves(board).length;
  if (rem === 1) setStat("Solved! Single peg remaining.");
  else if (moves === 0) setStat(`No legal jumps left (${rem} pegs remaining). Undo or Reset.`);
  else setStat(`Jumped (${r + 1},${c + 1}) → (${nr + 1},${nc + 1}).`);
  draw();
}

function draw() {
  if (!ctx) return;
  const W = 460, cell = (W - 44) / 7, pad = 22;
  ctx.fillStyle = "#5c2d16";
  ctx.beginPath(); ctx.arc(W / 2, W / 2, W / 2 - 4, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = "#d9a05b"; ctx.lineWidth = 3; ctx.stroke();

  const selTargets = new Set();
  if (sel) {
    for (const [r, c, nr, nc] of legalMoves(board)) {
      if (r === sel[0] && c === sel[1]) selTargets.add(`${nr},${nc}`);
    }
  }

  for (let r = 0; r < 7; r++) for (let c = 0; c < 7; c++) {
    if (board[r][c] === -1) continue;
    const x = pad + (c + 0.5) * cell, y = pad + (r + 0.5) * cell;
    ctx.fillStyle = "#3a1b0d";
    ctx.beginPath(); ctx.arc(x, y, 20, 0, Math.PI * 2); ctx.fill();
    if (selTargets.has(`${r},${c}`)) {
      ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(x, y, 16, 0, Math.PI * 2); ctx.stroke();
    }
    if (board[r][c] === 1) {
      const isSel = sel && sel[0] === r && sel[1] === c;
      ctx.fillStyle = isSel ? "#f59e0b" : "#f7efe0";
      ctx.beginPath(); ctx.arc(x, y, 15, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = isSel ? "#fffbeb" : "#c8b69b"; ctx.lineWidth = 2; ctx.stroke();
    }
  }
  const pegs = countPegs(board), legal = legalMoves(board).length;
  document.getElementById("mPegs").textContent = String(pegs);
  document.getElementById("mMoves").textContent = String(history.length);
  document.getElementById("mLegal").textContent = String(legal);
  document.getElementById("btnUndo").disabled = history.length === 0;
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 460 * dpr; cv.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  cv.addEventListener("click", ev => {
    const rect = cv.getBoundingClientRect();
    const x = (ev.clientX - rect.left) * (460 / rect.width) - 22;
    const y = (ev.clientY - rect.top) * (460 / rect.height) - 22;
    const cell = (460 - 44) / 7;
    const c = Math.floor(x / cell), r = Math.floor(y / cell);
    if (r < 0 || r >= 7 || c < 0 || c >= 7 || board[r][c] === -1) return;
    if (board[r][c] === 1) { sel = [r, c]; draw(); return; }
    if (sel && board[r][c] === 0) {
      const dr = r - sel[0], dc = c - sel[1];
      if ((Math.abs(dr) === 2 && dc === 0) || (Math.abs(dc) === 2 && dr === 0)) {
        const mr = sel[0] + dr / 2, mc = sel[1] + dc / 2;
        if (board[mr][mc] === 1) applyMove(sel[0], sel[1], r, c);
      }
    }
  });

  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    loadPreset(btn.dataset.preset);
  }));
  let cursor = [3, 3];
  cv.addEventListener("keydown", e => {
    const d = { ArrowUp: [-1,0], ArrowDown: [1,0], ArrowLeft: [0,-1], ArrowRight: [0,1] }[e.key];
    if (d) {
      e.preventDefault();
      const nr = Math.max(0, Math.min(6, cursor[0] + d[0]));
      const nc = Math.max(0, Math.min(6, cursor[1] + d[1]));
      if (board[nr][nc] !== -1) { cursor = [nr, nc]; setStat(`Cursor at (${nr+1},${nc+1}). Press Enter to select or jump.`); draw(); }
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      const [r, c] = cursor;
      if (board[r][c] === 1) { sel = [r, c]; draw(); }
      else if (sel && board[r][c] === 0) {
        const dr = r - sel[0], dc = c - sel[1];
        if ((Math.abs(dr) === 2 && dc === 0) || (Math.abs(dc) === 2 && dr === 0)) {
          const mr = sel[0] + dr / 2, mc = sel[1] + dc / 2;
          if (board[mr][mc] === 1) applyMove(sel[0], sel[1], r, c);
        }
      }
    }
  });
  document.getElementById("btnHint").addEventListener("click", () => {
    const h = findHint();
    if (!h) { setStat("No legal jumps remaining."); return; }
    const [r, c, nr, nc] = h.move;
    applyMove(r, c, nr, nc);
    if (countPegs(board) > 1) {
      setStat(h.exact ? `DFS winning move: (${r+1},${c+1}) → (${nr+1},${nc+1}).` : `Heuristic jump: (${r+1},${c+1}) → (${nr+1},${nc+1}).`);
    }
  });
  document.getElementById("btnUndo").addEventListener("click", () => {
    if (!history.length) return;
    board = history.pop(); sel = null;
    setStat("Undid last jump.");
    draw();
  });
  document.getElementById("reset").addEventListener("click", () => loadPreset(presetKey));
  loadPreset("english");
}
