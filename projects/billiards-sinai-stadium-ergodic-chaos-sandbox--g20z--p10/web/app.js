// Bunimovich Stadium vs Circle Billiard Chaos Sandbox — Exact Ray-Stadium Reflection & Twin-Ray Divergence
const canvas = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = canvas ? canvas.getContext("2d") : null;

function stepStadium(state, L, R) {
  let { x, y, vx, vy } = state;
  let bestT = Infinity, nx = 0, ny = 0;
  const eps = 1e-9;
  if (L > 0 && Math.abs(vy) > eps) {
    for (const [yw, nny] of [[R, -1], [-R, 1]]) {
      const t = (yw - y) / vy;
      if (t > eps && t < bestT) {
        const xh = x + t * vx;
        if (xh >= -L - eps && xh <= L + eps) { bestT = t; nx = 0; ny = nny; }
      }
    }
  }
  for (const [cx, sgn] of [[L, 1], [-L, -1]]) {
    const dx = x - cx, dy = y;
    const b = 2 * (dx * vx + dy * vy);
    const c = dx * dx + dy * dy - R * R;
    const disc = b * b - 4 * c;
    if (disc >= 0) {
      const t = (-b + Math.sqrt(disc)) * 0.5;
      if (t > eps && t < bestT) {
        const xh = x + t * vx, yh = y + t * vy;
        if ((sgn > 0 && xh >= L - 1e-7) || (sgn < 0 && xh <= -L + 1e-7)) {
          bestT = t; nx = -(xh - cx) / R; ny = -yh / R;
        }
      }
    }
  }
  if (!isFinite(bestT)) return state;
  x += bestT * vx; y += bestT * vy;
  const dot = vx * nx + vy * ny;
  vx -= 2 * dot * nx; vy -= 2 * dot * ny;
  const nm = Math.hypot(vx, vy);
  return { x, y, vx: vx / nm, vy: vy / nm };
}

function traceRay(L, angleRad, bounces) {
  let st = { x: 0, y: 0.25, vx: Math.cos(angleRad), vy: Math.sin(angleRad) };
  const pts = [[st.x, st.y]];
  for (let i = 0; i < bounces; i++) {
    st = stepStadium(st, L, 1.0);
    pts.push([st.x, st.y]);
  }
  return pts;
}

function draw() {
  if (!ctx) return;
  const L = parseFloat(document.getElementById("len").value);
  const angDeg = parseFloat(document.getElementById("slAng").value);
  const bounces = parseInt(document.getElementById("slBounces").value, 10);
  const twin = document.getElementById("chkTwin").checked;

  document.getElementById("vLen").textContent = L.toFixed(2);
  document.getElementById("vAng").textContent = `${angDeg}°`;
  document.getElementById("vBounces").textContent = String(bounces);
  document.getElementById("mRegime").textContent = L === 0 ? "Integrable Circle" : "Ergodic Stadium";

  const W = 680, H = 380, sc = 118, ox = W / 2, oy = H / 2;
  ctx.fillStyle = "#14532d";
  ctx.fillRect(0, 0, W, H);

  // Draw brass stadium boundary
  ctx.strokeStyle = "#f59e0b";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.arc(ox + L * sc, oy, sc, -Math.PI / 2, Math.PI / 2);
  ctx.arc(ox - L * sc, oy, sc, Math.PI / 2, (3 * Math.PI) / 2);
  ctx.closePath();
  ctx.fillStyle = "#166534";
  ctx.fill();
  ctx.stroke();

  const rad = (angDeg * Math.PI) / 180;
  const ptsA = traceRay(L, rad, bounces);
  const ptsB = traceRay(L, rad + 0.002, bounces);

  const strokePath = (pts, color, width) => {
    ctx.strokeStyle = color; ctx.lineWidth = width;
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(ox + x * sc, oy - y * sc) : ctx.lineTo(ox + x * sc, oy - y * sc)));
    ctx.stroke();
  };

  strokePath(ptsA, "rgba(254, 249, 235, 0.9)", 1.7);
  if (twin) strokePath(ptsB, "rgba(251, 191, 36, 0.78)", 1.3);

  const lastA = ptsA[ptsA.length - 1], lastB = ptsB[ptsB.length - 1];
  const div = Math.hypot(lastA[0] - lastB[0], lastA[1] - lastB[1]);
  document.getElementById("mDiv").textContent = div.toFixed(3);
}

if (canvas) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = 680 * dpr; canvas.height = 380 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  ["len", "slAng", "slBounces"].forEach(id => document.getElementById(id).addEventListener("input", draw));
  document.getElementById("chkTwin").addEventListener("change", draw);
  document.getElementById("btnCircle").addEventListener("click", () => { document.getElementById("len").value = "0"; draw(); });
  document.getElementById("btnStadium").addEventListener("click", () => { document.getElementById("len").value = "1.0"; draw(); });
  draw();
}
