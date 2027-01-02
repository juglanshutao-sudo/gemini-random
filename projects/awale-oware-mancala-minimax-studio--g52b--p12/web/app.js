// Awale / Oware Minimax Studio — Complete Oware rules + Alpha-Beta Minimax + HiDPI Teak Board
const LABELS = ["A", "B", "C", "D", "E", "F", "f", "e", "d", "c", "b", "a"];

function cloneState(st) {
  return { pits: [...st.pits], scores: [...st.scores], turn: st.turn };
}

function legalMoves(st) {
  const start = st.turn === 0 ? 0 : 6;
  const oppStart = st.turn === 0 ? 6 : 0;
  const oppEmpty = st.pits.slice(oppStart, oppStart + 6).every(v => v === 0);
  const moves = [];
  for (let i = start; i < start + 6; i++) {
    if (st.pits[i] === 0) continue;
    if (oppEmpty) {
      const next = applyMoveRaw(st, i);
      if (next.pits.slice(oppStart, oppStart + 6).some(v => v > 0)) moves.push(i);
    } else {
      moves.push(i);
    }
  }
  return moves;
}

function applyMoveRaw(st, pit) {
  const next = cloneState(st);
  let seeds = next.pits[pit];
  next.pits[pit] = 0;
  let idx = pit;
  while (seeds > 0) {
    idx = (idx + 1) % 12;
    if (idx === pit) continue;
    next.pits[idx]++;
    seeds--;
  }
  const oppStart = st.turn === 0 ? 6 : 0;
  const oppEnd = oppStart + 5;
  const backup = [...next.pits];
  let captured = 0;
  let cur = idx;
  while (cur >= oppStart && cur <= oppEnd && (next.pits[cur] === 2 || next.pits[cur] === 3)) {
    captured += next.pits[cur];
    next.pits[cur] = 0;
    cur--;
  }
  // Grand slam rule: if capture empties all opponent pits, undo capture
  if (captured > 0 && next.pits.slice(oppStart, oppStart + 6).every(v => v === 0)) {
    next.pits = backup;
    captured = 0;
  }
  next.scores[st.turn] += captured;
  next.turn = 1 - st.turn;
  return next;
}

function minimax(st, depth, alpha, beta, maxPlayer) {
  const moves = legalMoves(st);
  if (depth === 0 || moves.length === 0 || st.scores[0] >= 25 || st.scores[1] >= 25) {
    const scoreDiff = st.scores[maxPlayer] - st.scores[1 - maxPlayer];
    const seedDiff = (maxPlayer === 1 ? 1 : -1) * (
      st.pits.slice(6).reduce((a, b) => a + b, 0) - st.pits.slice(0, 6).reduce((a, b) => a + b, 0)
    );
    return { val: scoreDiff * 10 + seedDiff * 0.25, move: moves[0] ?? -1 };
  }
  const maximizing = st.turn === maxPlayer;
  let bestMove = moves[0];
  let bestVal = maximizing ? -Infinity : Infinity;
  for (const m of moves) {
    const child = applyMoveRaw(st, m);
    const res = minimax(child, depth - 1, alpha, beta, maxPlayer);
    if (maximizing) {
      if (res.val > bestVal) { bestVal = res.val; bestMove = m; }
      alpha = Math.max(alpha, bestVal);
    } else {
      if (res.val < bestVal) { bestVal = res.val; bestMove = m; }
      beta = Math.min(beta, bestVal);
    }
    if (beta <= alpha) break;
  }
  return { val: bestVal, move: bestMove };
}

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const pitButtons = document.getElementById("pitButtons");
const moveLog = document.getElementById("moveLog");
let state = { pits: Array(12).fill(4), scores: [0, 0], turn: 0 };
let history = [];
let lastPit = -1;
let aiPending = false;

const PIT_COORDS = [];
for (let i = 0; i < 6; i++) PIT_COORDS[i] = [130 + i * 100, 215];
for (let i = 0; i < 6; i++) PIT_COORDS[11 - i] = [130 + i * 100, 85];

function setupCanvas() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = 760 * dpr;
  canvas.height = 300 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function drawSeeds(cx, cy, count) {
  const shown = Math.min(count, 16);
  for (let k = 0; k < shown; k++) {
    const ring = k === 0 ? 0 : k < 7 ? 12 : 23;
    const ang = k === 0 ? 0 : ((k < 7 ? k - 1 : k - 7) / (k < 7 ? 6 : 10)) * Math.PI * 2 + 0.3;
    const sx = cx + Math.cos(ang) * ring;
    const sy = cy + Math.sin(ang) * ring;
    ctx.fillStyle = "#f7efe0";
    ctx.beginPath();
    ctx.ellipse(sx, sy, 5.2, 3.6, ang, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#b8a68a";
    ctx.lineWidth = 0.8;
    ctx.stroke();
  }
}

function draw() {
  ctx.fillStyle = "#3a2314";
  ctx.fillRect(0, 0, 760, 300);

  // Subtle teak grain bands
  ctx.fillStyle = "rgba(255,235,205,0.04)";
  for (let y = 12; y < 300; y += 26) ctx.fillRect(0, y, 760, 8);

  // Side store troughs
  for (const [x, label, val] of [[38, "N", state.scores[1]], [722, "S", state.scores[0]]]) {
    ctx.fillStyle = "#221309";
    ctx.beginPath();
    ctx.roundRect(x - 24, 42, 48, 216, 20);
    ctx.fill();
    ctx.fillStyle = "#e6d5bc";
    ctx.font = "700 18px ui-monospace, Menlo, monospace";
    ctx.textAlign = "center";
    ctx.fillText(String(val), x, 156);
    ctx.fillStyle = "#bfa586";
    ctx.font = "600 11px system-ui";
    ctx.fillText(label, x, 180);
  }

  const legal = new Set(legalMoves(state));
  for (let idx = 0; idx < 12; idx++) {
    const [x, y] = PIT_COORDS[idx];
    ctx.fillStyle = "#221309";
    ctx.beginPath();
    ctx.arc(x, y, 39, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = idx === lastPit ? "#e3a64b" : (state.turn === 0 && legal.has(idx) ? "#d69838" : "#4f321e");
    ctx.lineWidth = idx === lastPit ? 3 : 1.8;
    ctx.stroke();

    drawSeeds(x, y, state.pits[idx]);

    // Pit count badge
    ctx.fillStyle = "#f7efe0";
    ctx.font = "700 12px ui-monospace, Menlo, monospace";
    ctx.textAlign = "center";
    ctx.fillText(`${LABELS[idx]}: ${state.pits[idx]}`, x, idx < 6 ? y + 55 : y - 47);
  }

  document.getElementById("scoreP0").textContent = String(state.scores[0]);
  document.getElementById("scoreP1").textContent = String(state.scores[1]);
  const over = isGameOver();
  document.getElementById("turnBadge").textContent = over ? "Finished" : (state.turn === 0 ? "South (You)" : "North (AI)");
  document.getElementById("btnUndo").disabled = history.length === 0 || aiPending;

  for (let i = 0; i < 6; i++) {
    const btn = pitBtnEls[i];
    btn.textContent = `${LABELS[i]} (${state.pits[i]})`;
    btn.disabled = aiPending || state.turn !== 0 || !legal.has(i) || over;
    btn.setAttribute("aria-label", `South Pit ${LABELS[i]}, ${state.pits[i]} seeds`);
  }
}

function isGameOver() {
  return state.scores[0] >= 25 || state.scores[1] >= 25 || legalMoves(state).length === 0;
}

function finalizeIfOver() {
  if (!isGameOver()) return false;
  if (legalMoves(state).length === 0) {
    state.scores[0] += state.pits.slice(0, 6).reduce((a, b) => a + b, 0);
    state.scores[1] += state.pits.slice(6).reduce((a, b) => a + b, 0);
    state.pits.fill(0);
  }
  const msg = state.scores[0] > state.scores[1] ? "South wins!" : state.scores[1] > state.scores[0] ? "North (AI) wins!" : "Match drawn.";
  moveLog.textContent = `${msg} Final score: South ${state.scores[0]} – North ${state.scores[1]}.`;
  draw();
  return true;
}

function playHuman(pit) {
  if (aiPending || state.turn !== 0 || !legalMoves(state).includes(pit)) return;
  history.push(cloneState(state));
  const before = state.scores[0];
  state = applyMoveRaw(state, pit);
  lastPit = pit;
  const cap = state.scores[0] - before;
  moveLog.textContent = `South sowed pit ${LABELS[pit]}${cap ? ` and captured ${cap} seeds` : ""}.`;
  draw();
  if (finalizeIfOver()) return;

  aiPending = true;
  draw();
  const myMatch = matchId;
  clearTimeout(aiTimer);
  aiTimer = setTimeout(() => {
    aiTimer = null;
    if (myMatch !== matchId) return;
    const depth = Number(document.getElementById("depthSelect").value);
    const best = minimax(state, depth, -Infinity, Infinity, 1);
    if (best.move >= 0) {
      const b1 = state.scores[1];
      state = applyMoveRaw(state, best.move);
      lastPit = best.move;
      const cap1 = state.scores[1] - b1;
      moveLog.textContent = `North (AI, depth ${depth}) sowed pit ${LABELS[best.move]}${cap1 ? ` and captured ${cap1} seeds` : ""}.`;
    }
    aiPending = false;
    draw();
    finalizeIfOver();
  }, 240);
}

canvas.addEventListener("click", e => {
  const rect = canvas.getBoundingClientRect();
  const x = (e.clientX - rect.left) * (760 / rect.width);
  const y = (e.clientY - rect.top) * (300 / rect.height);
  for (let i = 0; i < 6; i++) {
    if (Math.hypot(x - PIT_COORDS[i][0], y - PIT_COORDS[i][1]) <= 40) {
      playHuman(i);
      break;
    }
  }
});

document.getElementById("btnUndo").addEventListener("click", () => {
  if (!history.length || aiPending) return;
  state = history.pop();
  lastPit = -1;
  moveLog.textContent = "Reverted to previous South turn.";
  draw();
});
document.getElementById("btnNew").addEventListener("click", () => {
  matchId++;
  clearTimeout(aiTimer);
  aiTimer = null;
  state = { pits: Array(12).fill(4), scores: [0, 0], turn: 0 };
  history = [];
  lastPit = -1;
  aiPending = false;
  moveLog.textContent = "New match started. Select any South pit (A–F).";
  draw();
});

let aiTimer = null;
let matchId = 0;
const pitBtnEls = Array.from({ length: 6 }, (_, i) => {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "pit-btn";
  btn.addEventListener("click", () => playHuman(i));
  pitButtons.appendChild(btn);
  return btn;
});
setupCanvas();
draw();
