const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const modeEl = document.getElementById("mode");
const REl = document.getElementById("R");
const rEl = document.getElementById("r");
const dEl = document.getElementById("d");
const statsEl = document.getElementById("stats");
const toggleBtn = document.getElementById("toggleBtn");

let running = true;
let phase = 0;

function gcd(a, b) {
  let x = Math.abs(a), y = Math.abs(b);
  while (y) { const t = x % y; x = y; y = t; }
  return x || 1;
}

function pointAt(R, r, d, mode, t) {
  if (mode === "epitrochoid") {
    const k = (R + r) / r;
    return [(R + r) * Math.cos(t) - d * Math.cos(k * t), (R + r) * Math.sin(t) - d * Math.sin(k * t)];
  }
  const k = (R - r) / r;
  return [(R - r) * Math.cos(t) + d * Math.cos(k * t), (R - r) * Math.sin(t) - d * Math.sin(k * t)];
}

function render() {
  const R = parseInt(REl.value, 10);
  const r = parseInt(rEl.value, 10);
  const d = parseFloat(dEl.value);
  const mode = modeEl.value;
  document.getElementById("RVal").textContent = R;
  document.getElementById("rVal").textContent = r;
  document.getElementById("dVal").textContent = d.toFixed(1);

  const g = gcd(R, r);
  const revs = r / g;
  const lobes = R / g;
  const maxRad = (mode === "epitrochoid" ? R + r : Math.abs(R - r)) + d;
  const scale = (cv.width * 0.43) / Math.max(1, maxRad);
  const cx = cv.width / 2, cy = cv.height / 2;

  ctx.clearRect(0, 0, cv.width, cv.height);
  // Fixed sun circle
  ctx.strokeStyle = "#30363d";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(cx, cy, R * scale, 0, Math.PI * 2);
  ctx.stroke();

  // Full curve
  const steps = revs * 240;
  let arcLen = 0;
  ctx.strokeStyle = "#58a6ff";
  ctx.lineWidth = 2;
  ctx.beginPath();
  let prev = null;
  for (let i = 0; i <= steps; i++) {
    const t = (Math.PI * 2 * revs * i) / steps;
    const [x, y] = pointAt(R, r, d, mode, t);
    if (prev) arcLen += Math.hypot(x - prev[0], y - prev[1]);
    prev = [x, y];
    const px = cx + x * scale, py = cy - y * scale;
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.stroke();

  // Animated planet gear & tracing arm
  const tCur = phase % (Math.PI * 2 * revs);
  const centerRad = mode === "epitrochoid" ? R + r : R - r;
  const gx = cx + centerRad * Math.cos(tCur) * scale;
  const gy = cy - centerRad * Math.sin(tCur) * scale;
  const [tx, ty] = pointAt(R, r, d, mode, tCur);
  const px = cx + tx * scale, py = cy - ty * scale;

  ctx.strokeStyle = "#e69f00";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(gx, gy, r * scale, 0, Math.PI * 2);
  ctx.stroke();

  ctx.strokeStyle = "#009e73";
  ctx.beginPath();
  ctx.moveTo(gx, gy);
  ctx.lineTo(px, py);
  ctx.stroke();

  ctx.fillStyle = "#ff7b72";
  ctx.beginPath();
  ctx.arc(px, py, 5, 0, Math.PI * 2);
  ctx.fill();

  statsEl.innerHTML = `Symmetry Lobes: <b>${lobes}</b><br/>Closure Revolutions: <b>${revs}</b><br/>Arc Length: <b>${arcLen.toFixed(2)}</b><br/>Max Envelope R: <b>${maxRad.toFixed(2)}</b>`;
}

function tick() {
  if (running) { phase += 0.025; render(); }
  requestAnimationFrame(tick);
}

toggleBtn.addEventListener("click", () => {
  running = !running;
  toggleBtn.textContent = running ? "Pause Animation" : "Resume Animation";
});
[modeEl, REl, rEl, dEl].forEach((el) => el.addEventListener("input", render));
tick();
