const canvas = document.getElementById("cv");
const ctx = canvas.getContext("2d");
const pIn = document.getElementById("pIn");
const qIn = document.getElementById("qIn");
const showEvo = document.getElementById("showEvo");
const pVal = document.getElementById("pVal");
const qVal = document.getElementById("qVal");
const statsEl = document.getElementById("stats");

const LOGICAL_SIZE = 560;
function setupHiDPI() {
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = LOGICAL_SIZE + "px";
  canvas.style.height = LOGICAL_SIZE + "px";
  canvas.width = Math.round(LOGICAL_SIZE * dpr);
  canvas.height = Math.round(LOGICAL_SIZE * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
setupHiDPI();

function gcd(a, b) { return b === 0 ? a : gcd(b, a % b); }

function draw() {
  const p = parseInt(pIn.value, 10);
  const q = parseInt(qIn.value, 10);
  pVal.textContent = p;
  qVal.textContent = q;
  const g = gcd(p, q);
  const pr = p / g, qr = q / g;
  const k = pr / qr;
  const R = 1.0, r = R / k;
  const cx = LOGICAL_SIZE / 2, cy = LOGICAL_SIZE / 2;
  const evoFactor = k > 2 ? Math.abs(k / (k - 2)) : 1.0;
  const maxExtent = (showEvo.checked && k > 2) ? Math.max(1.0, evoFactor) : 1.0;
  const scale = (LOGICAL_SIZE * 0.42) / maxExtent;

  ctx.clearRect(0, 0, LOGICAL_SIZE, LOGICAL_SIZE);
  ctx.strokeStyle = "#1e293b";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, R * scale, 0, Math.PI * 2);
  ctx.stroke();

  const steps = Math.max(720, pr * 120);
  const tMax = 2 * Math.PI * qr;

  if (showEvo.checked && k > 2) {
    ctx.strokeStyle = "rgba(245, 158, 11, 0.78)";
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    const s = k / (k - 2);
    for (let i = 0; i <= steps; i++) {
      const t = (tMax * i) / steps;
      const ex = s * ((R - r) * Math.cos(t) - r * Math.cos(((R - r) / r) * t));
      const ey = s * ((R - r) * Math.sin(t) + r * Math.sin(((R - r) / r) * t));
      const px = cx + ex * scale, py = cy - ey * scale;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.setLineDash([]);
  }

  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  for (let i = 0; i <= steps; i++) {
    const t = (tMax * i) / steps;
    const x = (R - r) * Math.cos(t) + r * Math.cos(((R - r) / r) * t);
    const y = (R - r) * Math.sin(t) - r * Math.sin(((R - r) / r) * t);
    const px = cx + x * scale, py = cy - y * scale;
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.stroke();

  const arcLen = 8.0 * (pr - qr) * (R / pr);
  const area = qr === 1 ? ((pr - 1) * (pr - 2) / (pr * pr)) * Math.PI * R * R : NaN;
  const evoNote = k <= 2 ? " | Evolute: degenerate (k<=2)" : (showEvo.checked ? ` | Evolute scale: ${evoFactor.toFixed(2)}x` : "");
  statsEl.textContent = `k = ${pr}/${qr} | Cusps: ${pr} | Arc: ${arcLen.toFixed(4)} | Area: ${Number.isNaN(area) ? "N/A (self-intersecting)" : area.toFixed(4)}${evoNote}`;
}

[pIn, qIn, showEvo].forEach(el => el.addEventListener("input", draw));
draw();
