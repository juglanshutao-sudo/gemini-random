const c = document.getElementById("board"), ctx = c.getContext("2d");
const levels = Array.from({ length: 5 }, () => Array(5).fill(0));
const workers = [[1, 1], [3, 3], [1, 3], [3, 1]];
function draw() {
  ctx.clearRect(0, 0, 400, 400);
  for (let r = 0; r < 5; r++) for (let k = 0; k < 5; k++) {
    ctx.fillStyle = ["#eef5f9","#cfe2f3","#9fc5e8","#6fa8dc","#1c4587"][levels[r][k]];
    ctx.fillRect(k * 80 + 2, r * 80 + 2, 76, 76);
    ctx.strokeStyle = "#2b6cb0"; ctx.strokeRect(k * 80, r * 80, 80, 80);
    if (levels[r][k] > 0) { ctx.fillStyle = levels[r][k] === 4 ? "#fff" : "#111"; ctx.fillText("L" + levels[r][k], k * 80 + 8, r * 80 + 18); }
  }
  workers.forEach(([r, k], i) => {
    ctx.fillStyle = i < 2 ? "#e74c3c" : "#2ecc71";
    ctx.beginPath(); ctx.arc(k * 80 + 40, r * 80 + 40, 18, 0, Math.PI * 2); ctx.fill();
  });
}
c.addEventListener("click", (e) => {
  const rect = c.getBoundingClientRect(), k = Math.floor((e.clientX - rect.left) / 80), r = Math.floor((e.clientY - rect.top) / 80);
  if (levels[r][k] < 4) levels[r][k] += 1;
  draw();
});
draw();
