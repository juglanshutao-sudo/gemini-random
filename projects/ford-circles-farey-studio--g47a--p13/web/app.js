const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const nSlider = document.getElementById("nSlider");
const zSlider = document.getElementById("zSlider");
const xSlider = document.getElementById("xSlider");
const statsEl = document.getElementById("stats");

function farey(n) {
  let a = 0, b = 1, c = 1, d = n;
  const out = [[a, b]];
  while (c <= n) {
    const k = Math.floor((n + b) / d);
    const na = c, nb = d, nc = k * c - a, nd = k * d - b;
    a = na; b = nb; c = nc; d = nd;
    out.push([a, b]);
  }
  return out;
}

function resize() {
  const dpr = window.devicePixelRatio || 1;
  const r = cv.getBoundingClientRect();
  cv.width = Math.max(300, Math.floor(r.width * dpr));
  cv.height = Math.max(300, Math.floor(r.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  draw();
}

function draw() {
  const r = cv.getBoundingClientRect();
  const w = r.width, h = r.height;
  const n = parseInt(nSlider.value, 10);
  const zoom = parseFloat(zSlider.value);
  const centerX = parseFloat(xSlider.value);
  document.getElementById("nVal").textContent = String(n);
  document.getElementById("zVal").textContent = zoom.toFixed(1) + "x";
  document.getElementById("xVal").textContent = centerX.toFixed(2);

  ctx.clearRect(0, 0, w, h);
  const seq = farey(n);
  const scale = w * 0.9 * zoom;
  const baseY = h * 0.88;
  const toX = (x) => w / 2 + (x - centerX) * scale;
  const toY = (y) => baseY - y * scale;

  ctx.strokeStyle = "#475569";
  ctx.beginPath(); ctx.moveTo(0, baseY); ctx.lineTo(w, baseY); ctx.stroke();

  for (const [p, q] of seq) {
    const rad = 1 / (2 * q * q);
    const cx = toX(p / q), cy = toY(rad), pr = rad * scale;
    if (cx + pr < 0 || cx - pr > w || pr < 0.4) continue;
    const hue = (q * 37) % 360;
    ctx.fillStyle = `hsla(${hue}, 78%, 55%, 0.25)`;
    ctx.strokeStyle = `hsl(${hue}, 82%, 65%)`;
    ctx.lineWidth = 1.4;
    ctx.beginPath(); ctx.arc(cx, cy, pr, 0, 2 * Math.PI); ctx.fill(); ctx.stroke();
    if (pr > 18) {
      ctx.fillStyle = "#f8fafc";
      ctx.font = "12px ui-monospace";
      ctx.textAlign = "center";
      ctx.fillText(`${p}/${q}`, cx, cy + 4);
    }
  }
  statsEl.textContent = `Farey Order F_${n}: ${seq.length} fractions\nEvery consecutive pair (p1/q1, p2/q2) satisfies |p1*q2 - p2*q1| = 1`;
}

[nSlider, zSlider, xSlider].forEach((el) => el.addEventListener("input", draw));
window.addEventListener("resize", resize);
resize();
