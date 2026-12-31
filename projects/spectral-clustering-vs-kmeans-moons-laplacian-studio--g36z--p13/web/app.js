const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const modeEl = document.getElementById("mode");
const pts = [];
for (let i = 0; i < 80; i++) {
  const t = (Math.PI * i) / 79;
  pts.push([Math.cos(t), Math.sin(t), 0]);
  pts.push([1 - Math.cos(t), 0.5 - Math.sin(t), 1]);
}
function draw() {
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, canvas.width, canvas.height);
  const mode = modeEl.value;
  for (const [x, y, grp] of pts) {
    const px = 220 + x * 180, py = 300 - y * 180;
    const label = mode === "spectral" ? grp : (x > 0.5 ? 1 : 0);
    ctx.fillStyle = label === 0 ? "#38bdf8" : "#f472b6";
    ctx.beginPath(); ctx.arc(px, py, 5, 0, Math.PI * 2); ctx.fill();
  }
}
modeEl.addEventListener("change", draw);
draw();
