// Othello Reversi Strategy Studio — Persistent 8x8 Board + Positional AI + Safe Timer Cancellation
const DIRS = [[-1,-1],[-1,0],[-1,1],[0,-1],[0,1],[1,-1],[1,0],[1,1]];
const WEIGHTS = [
  100,-20,10,5,5,10,-20,100, -20,-50,-2,-2,-2,-2,-50,-20, 10,-2,1,1,1,1,-2,10, 5,-2,1,1,1,1,-2,5,
  5,-2,1,1,1,1,-2,5, 10,-2,1,1,1,1,-2,10, -20,-50,-2,-2,-2,-2,-50,-20, 100,-20,10,5,5,10,-20,100
];

let board = new Int8Array(64), turn = 1, history = [], aiTimer = null, matchId = 0, cells = [];

function flipsFor(b, r, c, player) {
  if (b[r * 8 + c] !== 0) return [];
  const opp = -player, flips = [];
  for (const [dr, dc] of DIRS) {
    let nr = r + dr, nc = c + dc, line = [];
    while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr * 8 + nc] === opp) {
      line.push(nr * 8 + nc); nr += dr; nc += dc;
    }
    if (line.length && nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr * 8 + nc] === player) flips.push(...line);
  }
  return flips;
}

function legalMoves(b, player) {
  const out = [];
  for (let i = 0; i < 64; i++) {
    const fl = flipsFor(b, i >> 3, i & 7, player);
    if (fl.length) out.push({ idx: i, flips: fl });
  }
  return out;
}

function setStatus(msg) { const el = document.getElementById("status"); if (el) el.textContent = msg; }

function buildBoard() {
  const el = document.getElementById("board");
  if (!el) return;
  el.innerHTML = ""; cells = [];
  for (let i = 0; i < 64; i++) {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "sq";
    btn.addEventListener("click", () => humanMove(i));
    el.appendChild(btn); cells.push(btn);
  }
}

function syncBoard() {
  const moves = turn === 1 ? new Set(legalMoves(board, 1).map(m => m.idx)) : new Set();
  let bCnt = 0, wCnt = 0;
  for (let i = 0; i < 64; i++) {
    const v = board[i], btn = cells[i], r = (i >> 3) + 1, c = (i & 7) + 1;
    if (v === 1) { bCnt++; btn.innerHTML = '<span class="disc b"></span>'; btn.disabled = true; btn.setAttribute("aria-label", `Row ${r} Col ${c}: Black disc`); }
    else if (v === -1) { wCnt++; btn.innerHTML = '<span class="disc w"></span>'; btn.disabled = true; btn.setAttribute("aria-label", `Row ${r} Col ${c}: White disc`); }
    else if (moves.has(i)) { btn.innerHTML = '<span class="dot"></span>'; btn.disabled = false; btn.setAttribute("aria-label", `Row ${r} Col ${c}: legal move`); }
    else { btn.innerHTML = ""; btn.disabled = true; btn.setAttribute("aria-label", `Row ${r} Col ${c}: empty`); }
  }
  document.getElementById("sB").textContent = String(bCnt);
  document.getElementById("sW").textContent = String(wCnt);
  document.getElementById("btnUndo").disabled = history.length === 0;
}

function checkGameEnd() {
  const mB = legalMoves(board, 1), mW = legalMoves(board, -1);
  if (!mB.length && !mW.length) {
    let b = 0, w = 0;
    for (const v of board) { if (v === 1) b++; else if (v === -1) w++; }
    setStatus(b > w ? `Match over: Black wins ${b}–${w}!` : w > b ? `Match over: White AI wins ${w}–${b}.` : `Match over: Draw ${b}–${w}.`);
    turn = 0; syncBoard();
    return true;
  }
  return false;
}

function aiTurn(runId) {
  aiTimer = null;
  if (runId !== matchId || turn !== -1) return;
  const moves = legalMoves(board, -1);
  if (!moves.length) {
    if (!checkGameEnd()) { turn = 1; setStatus("White AI has no moves — your turn (Black)."); syncBoard(); }
    return;
  }
  let best = moves[0], bestScore = -Infinity;
  for (const m of moves) {
    const score = WEIGHTS[m.idx] + m.flips.length * 2;
    if (score > bestScore) { bestScore = score; best = m; }
  }
  board[best.idx] = -1;
  for (const f of best.flips) board[f] = -1;
  if (checkGameEnd()) return;
  if (legalMoves(board, 1).length) { turn = 1; setStatus("White AI moved. Your turn (Black)."); syncBoard(); }
  else { setStatus("No legal moves for Black — White AI moves again."); syncBoard(); aiTimer = setTimeout(() => aiTurn(runId), 320); }
}

function humanMove(idx) {
  if (turn !== 1) return;
  const fl = flipsFor(board, idx >> 3, idx & 7, 1);
  if (!fl.length) return;
  history.push(Int8Array.from(board));
  board[idx] = 1;
  for (const f of fl) board[f] = 1;
  if (checkGameEnd()) return;
  turn = -1; setStatus("White AI is thinking..."); syncBoard();
  const runId = matchId;
  aiTimer = setTimeout(() => aiTurn(runId), 260);
}

function newMatch() {
  if (aiTimer) { clearTimeout(aiTimer); aiTimer = null; }
  matchId++;
  board.fill(0);
  board[27] = -1; board[28] = 1; board[35] = 1; board[36] = -1;
  turn = 1; history = [];
  setStatus("Your turn (Black). Legal moves are marked.");
  syncBoard();
}

if (typeof document !== "undefined" && document.getElementById("board")) {
  buildBoard();
  document.getElementById("btnNew").addEventListener("click", newMatch);
  document.getElementById("btnUndo").addEventListener("click", () => {
    if (!history.length) return;
    if (aiTimer) { clearTimeout(aiTimer); aiTimer = null; }
    matchId++;
    board = history.pop(); turn = 1;
    setStatus("Undid last turn. Your turn (Black).");
    syncBoard();
  });
  newMatch();
}
