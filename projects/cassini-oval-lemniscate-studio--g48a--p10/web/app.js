const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const ratioEl = document.getElementById("ratio");
const rVal = document.getElementById("rVal");
const statsEl = document.getElementById("stats");
const toggleBtn = document.getElementById("toggleAnim");

let anim = true;
let rafId = null;
let dir = 1;

function resizeHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  cv.style.width = "760px";
  cv.style.height = "480px";
  cv.width = 760 * dpr;
  cv.height = 480 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

function classify(r) {
  if (Math.abs(r - 1.0) < 0.015) return "Bernoulli Lemniscate (b = a)";
  if (r < 1.0) return "Two Disjoint Loops (b < a)";
  if (r < Math.SQRT2) return "Non-Convex Peanut Oval (a < b < sqrt(2)a)";
  return "Convex Cassini Oval (b >= sqrt(2)a)";
}

function draw() {
  const W = 760, H = 480, cx = W / 2, cy = H / 2, a = 120;
  const ratio = parseFloat(ratioEl.value);
  const b = a * ratio;
  rVal.textContent = ratio.toFixed(2);

  ctx.clearRect(0, 0, W, H);
  // Subtle grid
  ctx.strokeStyle = "rgba(148,163,184,0.12)";
  ctx.beginPath();
  ctx.moveTo(0, cy); ctx.lineTo(W, cy);
  ctx.moveTo(cx, 0); ctx.lineTo(cx, H);
  ctx.stroke();

  // Family contour preview
  const ratios = [0.75, 1.0, 1.2, Math.SQRT2, 1.65];
  ratios.forEach((rr) => {
    const bb = a * rr;
    ctx.fillStyle = "rgba(56,189,248,0.18)";
    for (let i = 0; i < 360; i++) {
      const th = (2 * Math.PI * i) / 360;
      const disc = Math.pow(bb, 4) - Math.pow(a * a * Math.sin(2 * th), 2);
      if (disc < 0) continue;
      const sq = Math.sqrt(disc);
      for (const r2 of [a * a * Math.cos(2 * th) + sq, a * a * Math.cos(2 * th) - sq]) {
        if (r2 >= 0) {
          const rad = Math.sqrt(r2);
          ctx.fillRect(cx + rad * Math.cos(th), cy - rad * Math.sin(th), 1.4, 1.4);
        }
      }
    }
  });

  // Active curve
  ctx.fillStyle = "#38bdf8";
  for (let i = 0; i < 720; i++) {
    const th = (2 * Math.PI * i) / 720;
    const disc = Math.pow(b, 4) - Math.pow(a * a * Math.sin(2 * th), 2);
    if (disc < 0) continue;
    const sq = Math.sqrt(disc);
    for (const r2 of [a * a * Math.cos(2 * th) + sq, a * a * Math.cos(2 * th) - sq]) {
      if (r2 >= 0) {
        const rad = Math.sqrt(r2);
        ctx.fillRect(cx + rad * Math.cos(th) - 1.2, cy - rad * Math.sin(th) - 1.2, 2.4, 2.4);
      }
    }
  }

  // Foci
  for (const fx of [cx - a, cx + a]) {
    ctx.fillStyle = "#f43f5e";
    ctx.beginPath(); ctx.arc(fx, cy, 5, 0, 2 * Math.PI); ctx.fill();
  }
  statsEl.textContent = `Regime: ${classify(ratio)}
Foci: (±${a}, 0) | Constant Product b² = ${(b * b).toFixed(0)}`;
}

function tick() {
  if (!anim) { rafId = null; return; }
  let v = parseFloat(ratioEl.value) + 0.005 * dir;
  if (v >= 1.8) { v = 1.8; dir = -1; }
  if (v <= 0.5) { v = 0.5; dir = 1; }
  ratioEl.value = v.toFixed(2);
  draw();
  rafId = requestAnimationFrame(tick);
}

toggleBtn.onclick = () => {
  anim = !anim;
  toggleBtn.textContent = anim ? "Pause Sweep" : "Resume Sweep";
  if (anim && !rafId) rafId = requestAnimationFrame(tick);
};
ratioEl.oninput = () => draw();
resizeHiDPI();
draw();
rafId = requestAnimationFrame(tick);
