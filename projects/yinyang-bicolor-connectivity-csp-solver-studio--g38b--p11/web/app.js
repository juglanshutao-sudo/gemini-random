const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const clues = [[0,1,-1,1],[-1,-1,0,-1],[0,-1,-1,1],[0,0,-1,1]];
const grid = clues.map(r => r.slice());
const N = 4, S = cv.width / N;

function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      ctx.strokeStyle = "#4b5563";
      ctx.strokeRect(c * S, r * S, S, S);
      if (grid[r][c] !== -1) {
        ctx.beginPath();
        ctx.arc(c * S + S / 2, r * S + S / 2, S * 0.34, 0, Math.PI * 2);
        ctx.fillStyle = grid[r][c] === 0 ? "#f8fafc" : "#0f172a";
        ctx.fill();
        ctx.strokeStyle = "#94a3b8";
        ctx.lineWidth = clues[r][c] !== -1 ? 3 : 1.5;
        ctx.stroke();
      }
    }
  }
}
cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor((e.clientX - rect.left) / S);
  const r = Math.floor((e.clientY - rect.top) / S);
  if (clues[r][c] === -1) {
    grid[r][c] = grid[r][c] === -1 ? 0 : (grid[r][c] === 0 ? 1 : -1);
    draw();
  }
});
draw();
