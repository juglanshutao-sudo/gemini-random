const N = 9;
const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
let pawns = [[8, 4], [0, 4]];
function draw() {
  if (!ctx) return;
  const s = canvas.width / N;
  ctx.fillStyle = "#1e293b"; ctx.fillRect(0, 0, canvas.width, canvas.height);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    ctx.fillStyle = "#334155"; ctx.fillRect(c * s + 4, r * s + 4, s - 8, s - 8);
  }
  const cols = ["#38bdf8", "#f43f5e"];
  pawns.forEach(([r, c], i) => {
    ctx.fillStyle = cols[i]; ctx.beginPath();
    ctx.arc(c * s + s / 2, r * s + s / 2, s * 0.3, 0, Math.PI * 2); ctx.fill();
  });
}
if (canvas) draw();
