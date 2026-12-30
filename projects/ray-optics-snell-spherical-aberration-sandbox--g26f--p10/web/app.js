const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const sN = document.getElementById("sN");
const sR = document.getElementById("sR");
const sA = document.getElementById("sA");
const sC = document.getElementById("sC");
const chkDisp = document.getElementById("chkDisp");

function norm(v) { const l = Math.hypot(v.x, v.y) || 1; return { x: v.x / l, y: v.y / l }; }
function dot(a, b) { return a.x * b.x + a.y * b.y; }

function refract(d, n, n1, n2) {
  d = norm(d); n = norm(n);
  if (dot(d, n) > 0) n = { x: -n.x, y: -n.y };
  const cosI = -dot(d, n);
  const eta = n1 / n2;
  const sin2T = eta * eta * Math.max(0, 1 - cosI * cosI);
  if (sin2T > 1) return { dir: norm({ x: d.x + 2 * cosI * n.x, y: d.y + 2 * cosI * n.y }), tir: true };
  const cosT = Math.sqrt(Math.max(0, 1 - sin2T));
  return { dir: norm({ x: eta * d.x + (eta * cosI - cosT) * n.x, y: eta * d.y + (eta * cosI - cosT) * n.y }), tir: false };
}

function intersectCircle(orig, d, c, R) {
  const ocx = orig.x - c.x, ocy = orig.y - c.y;
  const b = 2 * (ocx * d.x + ocy * d.y);
  const cc = ocx * ocx + ocy * ocy - R * R;
  const disc = b * b - 4 * cc;
  if (disc < 0) return [];
  const sq = Math.sqrt(disc);
  return [(-b - sq) / 2, (-b + sq) / 2].filter(t => t > 1e-6).sort((a, b2) => a - b2);
}

function traceRay(y0, lens, nGlass) {
  const orig = { x: -340, y: y0 }, d = { x: 1, y: 0 };
  const pts = [orig];
  const cL = { x: -lens.t / 2 + lens.R, y: 0 };
  const cR = { x: lens.t / 2 - lens.R, y: 0 };
  let hit1 = null;
  for (const t of intersectCircle(orig, d, cL, lens.R)) {
    const p = { x: orig.x + d.x * t, y: orig.y + d.y * t };
    if (p.x <= 0 && Math.abs(p.y) <= lens.ap) { hit1 = p; break; }
  }
  if (!hit1) { pts.push({ x: 520, y: y0 }); return { pts, xFocus: null }; }
  pts.push(hit1);
  const r1 = refract(d, { x: hit1.x - cL.x, y: hit1.y - cL.y }, 1.0, nGlass);
  if (r1.tir) { pts.push({ x: hit1.x + r1.dir.x * 240, y: hit1.y + r1.dir.y * 240 }); return { pts, xFocus: null }; }
  let hit2 = null;
  for (const t of intersectCircle(hit1, r1.dir, cR, lens.R)) {
    const p = { x: hit1.x + r1.dir.x * t, y: hit1.y + r1.dir.y * t };
    if (p.x >= hit1.x - 1e-4 && Math.abs(p.y) <= lens.ap * 1.15) { hit2 = p; break; }
  }
  if (!hit2) { pts.push({ x: hit1.x + r1.dir.x * 300, y: hit1.y + r1.dir.y * 300 }); return { pts, xFocus: null }; }
  pts.push(hit2);
  const r2 = refract(r1.dir, { x: hit2.x - cR.x, y: hit2.y - cR.y }, nGlass, 1.0);
  let xFocus = null;
  if (!r2.tir && Math.abs(r2.dir.y) > 1e-9) {
    const tAxis = -hit2.y / r2.dir.y;
    if (tAxis > 0) xFocus = hit2.x + tAxis * r2.dir.x;
  }
  const tEnd = Math.abs(r2.dir.x) > 1e-6 ? Math.max(20, (520 - hit2.x) / r2.dir.x) : 300;
  pts.push({ x: hit2.x + r2.dir.x * tEnd, y: hit2.y + r2.dir.y * tEnd });
  return { pts, xFocus };
}

function render() {
  const n = parseFloat(sN.value), R = parseFloat(sR.value), ap = Math.min(parseFloat(sA.value), R - 8), count = parseInt(sC.value, 10);
  document.getElementById("vN").textContent = n.toFixed(2);
  document.getElementById("vR").textContent = R.toFixed(0);
  document.getElementById("vA").textContent = ap.toFixed(0);
  document.getElementById("vC").textContent = count;
  const sag = R - Math.sqrt(Math.max(1, R * R - ap * ap));
  const lens = { R, t: 2 * sag + 14, ap };
  const ox = 340, oy = cv.height / 2;

  ctx.clearRect(0, 0, cv.width, cv.height);
  // Optical axis
  ctx.strokeStyle = "#22304a"; ctx.setLineDash([6, 6]); ctx.beginPath(); ctx.moveTo(0, oy); ctx.lineTo(cv.width, oy); ctx.stroke(); ctx.setLineDash([]);

  // Draw biconvex glass lens
  const cL = -lens.t / 2 + R, cR = lens.t / 2 - R;
  const ang = Math.asin(ap / R);
  ctx.save();
  ctx.fillStyle = "rgba(56, 189, 248, 0.16)";
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(ox + cL, oy, R, Math.PI - ang, Math.PI + ang);
  ctx.arc(ox + cR, oy, R, -ang, ang);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.restore();

  const bands = chkDisp.checked ? [[n - 0.03, "rgba(248,113,113,0.75)"], [n, "rgba(74,222,128,0.75)"], [n + 0.04, "rgba(96,165,250,0.8)"]] : [[n, "rgba(250,204,21,0.82)"]];
  for (const [nBand, color] of bands) {
    ctx.strokeStyle = color;
    ctx.lineWidth = chkDisp.checked ? 1.2 : 1.6;
    for (let i = 0; i < count; i++) {
      const frac = count === 1 ? 0 : (i / (count - 1)) * 2 - 1;
      const y0 = frac * ap * 0.9;
      const res = traceRay(y0, lens, nBand);
      ctx.beginPath();
      res.pts.forEach((p, idx) => idx === 0 ? ctx.moveTo(ox + p.x, oy + p.y) : ctx.lineTo(ox + p.x, oy + p.y));
      ctx.stroke();
    }
  }

  const par = traceRay(1.0, lens, n).xFocus;
  const mar = traceRay(ap * 0.85, lens, n).xFocus;
  document.getElementById("mPar").textContent = par ? `${par.toFixed(1)} px` : "N/A";
  document.getElementById("mMar").textContent = mar ? `${mar.toFixed(1)} px` : "N/A";
  document.getElementById("mLsa").textContent = (par && mar) ? `${(par - mar).toFixed(1)} px` : "N/A";

  if (par && mar) {
    ctx.fillStyle = "#4ade80"; ctx.beginPath(); ctx.arc(ox + par, oy, 4.5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#f87171"; ctx.beginPath(); ctx.arc(ox + mar, oy, 4.5, 0, Math.PI * 2); ctx.fill();
  }
}

[sN, sR, sA, sC, chkDisp].forEach(el => el.addEventListener("input", render));
document.getElementById("btnReset").addEventListener("click", () => {
  sN.value = "1.52"; sR.value = "180"; sA.value = "88"; sC.value = "15"; chkDisp.checked = false; render();
});
render();
