const c = document.getElementById("board"), ctx = c.getContext("2d"), cardsEl = document.getElementById("cards");
let board = [[-1,-1,-2,-1,-1],[0,0,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[1,1,2,1,1]];
let turn = 0, sel = null;
function draw() {
  ctx.clearRect(0, 0, 400, 400);
  for (let r = 0; r < 5; r++) for (let k = 0; k < 5; k++) {
    ctx.strokeStyle = "#5c4a32"; ctx.strokeRect(k * 80, r * 80, 80, 80);
    const v = board[r][k];
    if (v !== 0) {
      ctx.fillStyle = v > 0 ? "#b83227" : "#24527a";
      ctx.beginPath(); ctx.arc(k * 80 + 40, r * 80 + 40, Math.abs(v) === 2 ? 26 : 16, 0, Math.PI * 2); ctx.fill();
    }
    if (sel && sel[0] === r && sel[1] === k) { ctx.strokeStyle = "#e67e22"; ctx.lineWidth = 3; ctx.strokeRect(k * 80 + 3, r * 80 + 3, 74, 74); ctx.lineWidth = 1; }
  }
  cardsEl.textContent = `Turn: ${turn === 0 ? "Red (Bottom)" : "Blue (Top)"} — click piece then destination`;
}
c.addEventListener("click", (e) => {
  const rect = c.getBoundingClientRect(), k = Math.floor((e.clientX - rect.left) / 80), r = Math.floor((e.clientY - rect.top) / 80);
  const sign = turn === 0 ? 1 : -1;
  if (!sel && board[r][k] * sign > 0) { sel = [r, k]; draw(); return; }
  if (sel) {
    const [sr, sc] = sel;
    if (board[r][k] * sign <= 0 && Math.abs(r - sr) + Math.abs(k - sc) <= 2) {
      board[r][k] = board[sr][sc]; board[sr][sc] = 0; turn = 1 - turn;
    }
    sel = null; draw();
  }
});
draw();
