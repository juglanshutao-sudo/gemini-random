const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const modelEl = document.getElementById("model"), clsEl = document.getElementById("cls");
function initData() {
  const arr = [];
  for (let i = 0; i < 40; i++) {
    const c = i < 20 ? 1 : -1;
    const x = (c > 0 ? 0.65 : 0.35) + (Math.random() - 0.5) * 0.35;
    const y = (c > 0 ? 0.65 : 0.35) + (Math.random() - 0.5) * 0.35;
    arr.push([x, y, c]);
  }
  return arr;
}
let pts = initData();
function train(kind) {
  let w = [0, 0, 0], bestW = [0, 0, 0], bestErr = 1e9;
  for (let ep = 0; ep < 120; ep++) {
    if (kind === "perceptron" || kind === "pocket") {
      for (const [x, y, c] of pts) {
        if (c * (w[0]*x + w[1]*y + w[2]) <= 0) {
          w[0] += 0.2*c*x; w[1] += 0.2*c*y; w[2] += 0.2*c;
          if (kind === "pocket") {
            let err = 0; for (const [px, py, pc] of pts) if (pc*(w[0]*px+w[1]*py+w[2]) <= 0) err++;
            if (err < bestErr) { bestErr = err; bestW = [...w]; }
          }
        }
      }
    } else if (kind === "adaline") {
      let g0 = 0, g1 = 0, g2 = 0;
      for (const [x, y, c] of pts) { const e = (w[0]*x + w[1]*y + w[2]) - c; g0 += e*x; g1 += e*y; g2 += e; }
      w[0] -= 0.1*g0/pts.length; w[1] -= 0.1*g1/pts.length; w[2] -= 0.1*g2/pts.length;
    } else {
      let g0 = 0, g1 = 0, g2 = 0;
      for (const [x, y, c] of pts) { const s = 1 / (1 + Math.exp(Math.max(-20, Math.min(20, c*(w[0]*x+w[1]*y+w[2]))))); g0 -= c*s*x; g1 -= c*s*y; g2 -= c*s; }
      w[0] -= 0.4*g0/pts.length; w[1] -= 0.4*g1/pts.length; w[2] -= 0.4*g2/pts.length;
    }
  }
  return kind === "pocket" ? bestW : w;
}
function draw() {
  const dpr = window.devicePixelRatio || 1, W = 440;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = W * dpr; cv.style.width = W + "px"; cv.style.height = W + "px"; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const w = train(modelEl.value);
  for (let py = 0; py < W; py += 4) for (let px = 0; px < W; px += 4) {
    const score = w[0]*(px/W) + w[1]*(py/W) + w[2];
    ctx.fillStyle = score >= 0 ? "rgba(251,191,36,0.25)" : "rgba(56,189,248,0.25)";
    ctx.fillRect(px, py, 4, 4);
  }
  for (const [x, y, c] of pts) {
    ctx.fillStyle = c > 0 ? "#fbbf24" : "#38bdf8";
    ctx.beginPath(); ctx.arc(x*W, y*W, 4.5, 0, Math.PI*2); ctx.fill();
  }
}
cv.onclick = (ev) => {
  const r = cv.getBoundingClientRect();
  pts.push([(ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height, +clsEl.value]);
  draw();
};
document.getElementById("reset").onclick = () => { pts = initData(); draw(); };
modelEl.onchange = draw; draw();
