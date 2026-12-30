const canvas = typeof document !== "undefined" ? document.getElementById("cv") : null;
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
if (canvas) {
  const ctx = canvas.getContext("2d");
  const draw = () => {
    const L = parseFloat(document.getElementById("len").value);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const sc = 110, ox = canvas.width / 2, oy = canvas.height / 2;
    ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(ox + L * sc, oy, sc, -Math.PI / 2, Math.PI / 2);
    ctx.arc(ox - L * sc, oy, sc, Math.PI / 2, 3 * Math.PI / 2);
    ctx.closePath(); ctx.stroke();
    for (const [col, dth] of [["#38bdf8", 0], ["#f97316", 1e-4]]) {
      let s = { x: 0.1, y: 0.2, vx: Math.cos(0.73 + dth), vy: Math.sin(0.73 + dth) };
      ctx.strokeStyle = col; ctx.lineWidth = 1.2; ctx.beginPath();
      ctx.moveTo(ox + s.x * sc, oy - s.y * sc);
      for (let i = 0; i < 40; i++) { s = stepStadium(s, L, 1.0); ctx.lineTo(ox + s.x * sc, oy - s.y * sc); }
      ctx.stroke();
    }
  };
  document.getElementById("len").addEventListener("input", draw);
  draw();
}
