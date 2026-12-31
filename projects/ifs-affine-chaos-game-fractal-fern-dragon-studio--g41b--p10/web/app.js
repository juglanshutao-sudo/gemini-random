const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const presetEl = document.getElementById("preset"), ptsEl = document.getElementById("pts");
const PRESETS = {
  fern: [[0.01,0,0,0,0.16,0,0],[0.85,0.85,0.04,-0.04,0.85,0,1.6],[0.07,0.2,-0.26,0.23,0.22,0,1.6],[0.07,-0.15,0.28,0.26,0.24,0,0.44]],
  sierpinski: [[1/3,0.5,0,0,0.5,0,0],[1/3,0.5,0,0,0.5,0.5,0],[1/3,0.5,0,0,0.5,0.25,0.433]],
  dragon: [[0.5,0.5,-0.5,0.5,0.5,0,0],[0.5,-0.5,-0.5,0.5,-0.5,1,0]],
};
function render() {
  const rules = PRESETS[presetEl.value], n = +ptsEl.value;
  let x = 0, y = 0; const xs = [], ys = [];
  for (let i = 0; i < n + 20; i++) {
    let u = Math.random(), acc = 0, r = rules[rules.length - 1];
    for (const rule of rules) { acc += rule[0]; if (u <= acc) { r = rule; break; } }
    const nx = r[1] * x + r[2] * y + r[5], ny = r[3] * x + r[4] * y + r[6];
    x = nx; y = ny;
    if (i >= 20) { xs.push(x); ys.push(y); }
  }
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  const sc = 480 / Math.max(maxX - minX, maxY - minY, 1e-6);
  ctx.fillStyle = "#0b1020"; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.fillStyle = "#34d399";
  for (let i = 0; i < xs.length; i++) {
    const px = 40 + (xs[i] - minX) * sc, py = cv.height - 40 - (ys[i] - minY) * sc;
    ctx.fillRect(px, py, 1.2, 1.2);
  }
}
presetEl.addEventListener("change", render); ptsEl.addEventListener("input", render); render();
