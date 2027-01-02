const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const msg = document.getElementById("msg");
const SIZE = 480;
const CELL = SIZE / 8;
const DIRS = [[-1,-1],[-1,0],[-1,1],[0,-1],[0,1],[1,-1],[1,0],[1,1]];

function setupHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = SIZE + "px";
  cv.style.height = SIZE + "px";
  cv.width = Math.round(SIZE * dpr);
  cv.height = Math.round(SIZE * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
setupHiDPI();

let board, turn;
function reset() {
  board = Array.from({length: 8}, () => Array(8).fill(0));
  board[3][3] = 2; board[4][4] = 2; board[3][4] = 1; board[4][3] = 1;
  turn = 1;
  draw();
}
function getFlips(b, r, c, p) {
  if (b[r][c] !== 0) return [];
  const opp = 3 - p, flips = [];
  for (const [dr, dc] of DIRS) {
    let nr = r + dr, nc = c + dc, line = [];
    while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === opp) {
      line.push([nr, nc]); nr += dr; nc += dc;
    }
    if (line.length && nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === p) flips.push(...line);
  }
  return flips;
}
function legalMoves(b, p) {
  const out = [];
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
    const fl = getFlips(b, r, c, p);
    if (fl.length) out.push({r, c, fl});
  }
  return out;
}
function cloneApply(b, mv, p) {
  const nb = b.map(row => row.slice());
  nb[mv.r][mv.c] = p;
  for (const [fr, fc] of mv.fl) nb[fr][fc] = p;
  return nb;
}
function evalBoard(b, p) {
  const opp = 3 - p;
  let mc = 0, oc = 0, md = 0, od = 0;
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
    const isCorner = (r === 0 || r === 7) && (c === 0 || c === 7);
    if (b[r][c] === p) { md++; if (isCorner) mc++; }
    else if (b[r][c] === opp) { od++; if (isCorner) oc++; }
  }
  return 25 * (mc - oc) + 3 * (legalMoves(b, p).length - legalMoves(b, opp).length) + (md - od);
}
function alphaBeta(b, p, depth, alpha, beta) {
  if (depth === 0) return evalBoard(b, p);
  const moves = legalMoves(b, p);
  if (!moves.length) {
    const om = legalMoves(b, 3 - p);
    if (!om.length) {
      let d = 0;
      for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) if (b[r][c] === p) d++; else if (b[r][c] === 3 - p) d--;
      return d > 0 ? 10000 + d : (d < 0 ? -10000 + d : 0);
    }
    return -alphaBeta(b, 3 - p, depth - 1, -beta, -alpha);
  }
  let best = -1e9;
  for (const mv of moves) {
    const val = -alphaBeta(cloneApply(b, mv, p), 3 - p, depth - 1, -beta, -alpha);
    if (val > best) best = val;
    if (val > alpha) alpha = val;
    if (alpha >= beta) break;
  }
  return best;
}
function draw() {
  ctx.fillStyle = "#166534";
  ctx.fillRect(0, 0, SIZE, SIZE);
  ctx.strokeStyle = "#052e16";
  for (let i = 0; i <= 8; i++) {
    ctx.beginPath(); ctx.moveTo(i * CELL, 0); ctx.lineTo(i * CELL, SIZE); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, i * CELL); ctx.lineTo(SIZE, i * CELL); ctx.stroke();
  }
  const moves = legalMoves(board, turn);
  const oppMoves = legalMoves(board, 3 - turn);
  for (const m of moves) {
    ctx.fillStyle = "rgba(250, 204, 21, 0.32)";
    ctx.beginPath(); ctx.arc((m.c + 0.5) * CELL, (m.r + 0.5) * CELL, 9, 0, Math.PI * 2); ctx.fill();
  }
  let bCnt = 0, wCnt = 0;
  for (let r = 0; r < 8; r++) for (let c = 0; c < 8; c++) {
    if (board[r][c] === 0) continue;
    if (board[r][c] === 1) bCnt++; else wCnt++;
    ctx.fillStyle = board[r][c] === 1 ? "#0f172a" : "#f8fafc";
    ctx.beginPath(); ctx.arc((c + 0.5) * CELL, (r + 0.5) * CELL, CELL * 0.39, 0, Math.PI * 2); ctx.fill();
  }
  if (!moves.length && !oppMoves.length) {
    const winner = bCnt > wCnt ? "Black wins!" : (wCnt > bCnt ? "White wins!" : "Draw!");
    msg.textContent = `Game Over — ${winner} | Black: ${bCnt} | White: ${wCnt}`;
  } else {
    msg.textContent = `Turn: ${turn === 1 ? "Black" : "White"} | Black: ${bCnt} | White: ${wCnt} | Legal: ${moves.length}`;
  }
}
cv.addEventListener("click", e => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left) / (rect.width / 8));
  const r = Math.floor((e.clientY - rect.top) / (rect.height / 8));
  if (r < 0 || r >= 8 || c < 0 || c >= 8) return;
  const fl = getFlips(board, r, c, turn);
  if (!fl.length) return;
  board[r][c] = turn;
  for (const [fr, fc] of fl) board[fr][fc] = turn;
  turn = 3 - turn;
  if (!legalMoves(board, turn).length && legalMoves(board, 3 - turn).length) turn = 3 - turn;
  draw();
});
document.getElementById("aiBtn").addEventListener("click", () => {
  const moves = legalMoves(board, turn);
  if (!moves.length) return;
  let bestMv = moves[0], alpha = -1e9;
  for (const mv of moves) {
    const val = -alphaBeta(cloneApply(board, mv, turn), 3 - turn, 2, -1e9, -alpha);
    if (val > alpha) { alpha = val; bestMv = mv; }
  }
  board[bestMv.r][bestMv.c] = turn;
  for (const [fr, fc] of bestMv.fl) board[fr][fc] = turn;
  turn = 3 - turn;
  if (!legalMoves(board, turn).length && legalMoves(board, 3 - turn).length) turn = 3 - turn;
  draw();
});
document.getElementById("resetBtn").addEventListener("click", reset);
reset();
