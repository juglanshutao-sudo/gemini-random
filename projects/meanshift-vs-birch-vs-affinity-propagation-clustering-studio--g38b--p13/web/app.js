const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const alg = document.getElementById("alg");
const palette = ["#38bdf8", "#fb923c", "#34d399", "#f472b6", "#a78bfa"];
const centers = [[220, 170], [540, 180], [380, 340]];
const pts = [];
let s = 42;
function rand() { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }
for (let c = 0; c < 3; c++) {
  for (let i = 0; i < 35; i++) {
    const a = rand() * Math.PI * 2, r = (rand() + rand()) * 36;
    pts.push([centers[c][0] + Math.cos(a) * r, centers[c][1] + Math.sin(a) * r, c]);
  }
}
function render() {
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, cv.width, cv.height);
  for (const [x, y, c] of pts) {
    ctx.fillStyle = palette[c % palette.length];
    ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill();
  }
  ctx.fillStyle = "#e2e8f0"; ctx.font = "14px system-ui";
  ctx.fillText("Active mode: " + alg.options[alg.selectedIndex].text, 16, 26);
}
alg.addEventListener("change", render);
render();
