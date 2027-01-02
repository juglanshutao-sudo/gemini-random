function rayHit(p1, d1, p2, d2) {
  const det = d1[0] * d2[1] - d1[1] * d2[0];
  if (Math.abs(det) < 1e-9) return null;
  const dx = p2[0] - p1[0], dy = p2[1] - p1[1];
  const t = (dx * d2[1] - dy * d2[0]) / det, u = (dx * d1[1] - dy * d1[0]) / det;
  return (t > 1e-5 && u > -1e-5) ? [p1[0] + t * d1[0], p1[1] + t * d1[1], t] : null;
}
function hankin(verts, deg) {
  const ang = deg * Math.PI / 180, rays = [];
  for (let i = 0; i < verts.length; i++) {
    const [x1, y1] = verts[i], [x2, y2] = verts[(i + 1) % verts.length];
    const ex = x2 - x1, ey = y2 - y1, len = Math.hypot(ex, ey);
    const ux = ex / len, uy = ey / len, nx = -uy, ny = ux;
    const m = [0.5 * (x1 + x2), 0.5 * (y1 + y2)];
    rays.push([m, [Math.cos(ang) * (-ux) + Math.sin(ang) * nx, Math.cos(ang) * (-uy) + Math.sin(ang) * ny]]);
    rays.push([m, [Math.cos(ang) * ux + Math.sin(ang) * nx, Math.cos(ang) * uy + Math.sin(ang) * ny]]);
  }
  const segs = [];
  for (let i = 0; i < rays.length; i++) {
    let bestT = Infinity, bestPt = null;
    for (let j = 0; j < rays.length; j++) {
      if (i === j) continue;
      const h = rayHit(rays[i][0], rays[i][1], rays[j][0], rays[j][1]);
      if (h && h[2] < bestT) { bestT = h[2]; bestPt = [h[0], h[1]]; }
    }
    if (bestPt) segs.push([rays[i][0], bestPt]);
  }
  return segs;
}
if (typeof document !== "undefined") {
  const canvas = document.getElementById("loom"), ctx = canvas.getContext("2d");
  const kindEl = document.getElementById("kind"), angEl = document.getElementById("angle"), wEl = document.getElementById("width");
  function render() {
    const deg = parseFloat(angEl.value), sw = parseFloat(wEl.value);
    document.getElementById("angVal").textContent = `${deg}°`;
    ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, canvas.width, canvas.height);
    const segs = [];
    if (kindEl.value === "hex") {
      const r = 56, dx = 1.5 * r, dy = Math.sqrt(3) * r;
      for (let row = 0; row < 6; row++) for (let col = 0; col < 7; col++) {
        const cx = col * dx + 30, cy = row * dy + (col % 2 ? dy / 2 : 0) + 30;
        const verts = Array.from({length: 6}, (_, k) => [cx + r * Math.cos(k * Math.PI / 3), cy + r * Math.sin(k * Math.PI / 3)]);
        segs.push(...hankin(verts, deg));
      }
    } else {
      const s = 104;
      for (let row = 0; row < 5; row++) for (let col = 0; col < 5; col++) {
        const x = col * s, y = row * s;
        segs.push(...hankin([[x, y], [x + s, y], [x + s, y + s], [x, y + s]], deg));
      }
    }
    ctx.lineCap = "round";
    for (const [color, lw] of [["#0f172a", sw + 4], ["#f59e0b", sw]]) {
      ctx.strokeStyle = color; ctx.lineWidth = lw;
      ctx.beginPath();
      for (const [a, b] of segs) { ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); }
      ctx.stroke();
    }
  }
  kindEl.onchange = angEl.oninput = wEl.oninput = render;
  render();
}
