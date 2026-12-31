const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const clues = [[null, 5, null, 4], [4, null, null, null], [null, 5, null, null], [null, null, null, 2]];
const rows = clues.length, cols = clues[0].length;
const board = Array.from({ length: rows }, () => Array(cols).fill(0));
function visCount(r, c) {
  let cnt = 1;
  for (const [dr, dc] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
    let nr = r + dr, nc = c + dc;
    while (nr >= 0 && nr < rows && nc >= 0 && nc < cols && board[nr][nc] === 0) {
      cnt++; nr += dr; nc += dc;
    }
  }
  return cnt;
}
function draw() {
  const cw = canvas.width / cols, ch = canvas.height / rows;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      ctx.fillStyle = board[r][c] ? "#0f172a" : "#f8fafc";
      ctx.fillRect(c * cw, r * ch, cw, ch);
      ctx.strokeStyle = "#475569"; ctx.strokeRect(c * cw, r * ch, cw, ch);
      if (clues[r][c] !== null) {
        const ok = visCount(r, c) === clues[r][c];
        ctx.fillStyle = ok ? "#16a34a" : "#0284c7";
        ctx.font = "bold 28px sans-serif";
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(String(clues[r][c]), (c + 0.5) * cw, (r + 0.5) * ch);
      }
    }
  }
}
canvas.addEventListener("click", (e) => {
  const rect = canvas.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left) / (rect.width / cols));
  const r = Math.floor((e.clientY - rect.top) / (rect.height / rows));
  if (r >= 0 && r < rows && c >= 0 && c < cols && clues[r][c] === null) {
    board[r][c] = 1 - board[r][c];
    draw();
  }
});
draw();
