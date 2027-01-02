const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), stat = document.getElementById("stat");
const MASK = ["..OOO..","..OOO..","OOOOOOO","OOO.OOO","OOOOOOO","..OOO..","..OOO.."];
let board = [], sel = null;
function init() {
  board = MASK.map(row => [...row].map(ch => ch === "O" ? 1 : ch === "." ? 0 : -1));
  sel = null; draw();
}
function draw() {
  const dpr = window.devicePixelRatio || 1, W = 420, cell = W / 7;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = W * dpr; cv.style.width = W + "px"; cv.style.height = W + "px"; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.fillStyle = "#0b1120"; ctx.fillRect(0, 0, W, W);
  let count = 0;
  for (let r = 0; r < 7; r++) for (let c = 0; c < 7; c++) {
    if (board[r][c] === -1) continue;
    if (board[r][c] === 1) count++;
    const x = (c + 0.5) * cell, y = (r + 0.5) * cell;
    ctx.fillStyle = "#1e293b"; ctx.beginPath(); ctx.arc(x, y, 22, 0, Math.PI * 2); ctx.fill();
    if (board[r][c] === 1) {
      ctx.fillStyle = (sel && sel[0] === r && sel[1] === c) ? "#f59e0b" : "#38bdf8";
      ctx.beginPath(); ctx.arc(x, y, 16, 0, Math.PI * 2); ctx.fill();
    }
  }
  stat.textContent = `Pegs remaining: ${count}`;
}
cv.onclick = (ev) => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((ev.clientX - rect.left) / rect.width) * 7);
  const r = Math.floor(((ev.clientY - rect.top) / rect.height) * 7);
  if (r < 0 || r >= 7 || c < 0 || c >= 7 || board[r][c] === -1) return;
  if (board[r][c] === 1) { sel = [r, c]; draw(); return; }
  if (sel && board[r][c] === 0) {
    const dr = r - sel[0], dc = c - sel[1];
    if ((Math.abs(dr) === 2 && dc === 0) || (Math.abs(dc) === 2 && dr === 0)) {
      const mr = sel[0] + dr / 2, mc = sel[1] + dc / 2;
      if (board[mr][mc] === 1) { board[sel[0]][sel[1]] = 0; board[mr][mc] = 0; board[r][c] = 1; sel = null; draw(); }
    }
  }
};
document.getElementById("reset").onclick = init;
init();
