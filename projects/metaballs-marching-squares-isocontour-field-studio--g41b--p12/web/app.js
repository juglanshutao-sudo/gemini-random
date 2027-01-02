// Metaballs Marching Squares Isocontour Field Studio — Topographic Multi-Level Contour Extraction
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;

const CASES = {
  1: [[3, 0]], 2: [[0, 1]], 3: [[3, 1]], 4: [[1, 2]],
  5: [[3, 0], [1, 2]], 6: [[0, 2]], 7: [[3, 2]], 8: [[2, 3]],
  9: [[0, 2]], 10: [[0, 1], [2, 3]], 11: [[1, 2]], 12: [[1, 3]],
  13: [[0, 1]], 14: [[3, 0]]
};

function interp(p, q, a, b, iso) {
  const diff = b - a;
  const f = Math.abs(diff) > 1e-9 ? Math.max(0, Math.min(1, (iso - a) / diff)) : 0.5;
  return p + f * (q - p);
}

let t = 0, running = true, gridN = 48, showBands = true, showCenters = true;
let pointerBall = null;

function drawContours(F, N, step, iso, color, lineWidth) {
  let segs = 0;
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.beginPath();
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const v00 = F[j][i], v10 = F[j][i + 1], v11 = F[j + 1][i + 1], v01 = F[j + 1][i];
    const mask = (v00 >= iso ? 1 : 0) | (v10 >= iso ? 2 : 0) | (v11 >= iso ? 4 : 0) | (v01 >= iso ? 8 : 0);
    const pairs = CASES[mask];
    if (!pairs) continue;
    const x0 = i * step, x1 = (i + 1) * step, y0 = j * step, y1 = (j + 1) * step;
    const edgePt = e => {
      if (e === 0) return [interp(x0, x1, v00, v10, iso), y0];
      if (e === 1) return [x1, interp(y0, y1, v10, v11, iso)];
      if (e === 2) return [interp(x0, x1, v01, v11, iso), y1];
      return [x0, interp(y0, y1, v00, v01, iso)];
    };
    for (const [e1, e2] of pairs) {
      const p1 = edgePt(e1), p2 = edgePt(e2);
      ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]);
      segs++;
    }
  }
  ctx.stroke();
  return segs;
}

function render() {
  if (!ctx) return;
  const W = 480, N = gridN, step = W / N;
  const iso = parseFloat(document.getElementById("iso").value);
  const balls = [
    [240 + 102 * Math.cos(t), 240 + 78 * Math.sin(t * 1.25), 58],
    [240 + 88 * Math.sin(t * 0.85), 240 + 96 * Math.cos(t * 1.1), 52],
    [240 + 68 * Math.cos(t * 1.55), 240 - 66 * Math.sin(t), 44]
  ];
  if (pointerBall) balls.push([pointerBall[0], pointerBall[1], 48]);

  const F = Array.from({ length: N + 1 }, (_, j) => Array.from({ length: N + 1 }, (_, i) => {
    const x = i * step, y = j * step;
    let s = 0;
    for (const [bx, by, r] of balls) s += (r * r) / ((x - bx) ** 2 + (y - by) ** 2 + 1);
    return s;
  }));

  ctx.fillStyle = "#fbf9f4";
  ctx.fillRect(0, 0, W, W);
  // Subtle cartographic graticule
  ctx.strokeStyle = "rgba(31, 41, 51, 0.06)";
  ctx.lineWidth = 1;
  for (let p = 48; p < W; p += 48) {
    ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, W); ctx.moveTo(0, p); ctx.lineTo(W, p); ctx.stroke();
  }

  let segs = 0;
  if (showBands) {
    drawContours(F, N, step, iso * 0.55, "rgba(13, 148, 136, 0.35)", 1.1);
    drawContours(F, N, step, iso * 1.65, "rgba(180, 83, 9, 0.55)", 1.4);
  }
  segs = drawContours(F, N, step, iso, "#0f766e", 2.4);

  if (showCenters) {
    for (const [bx, by] of balls) {
      ctx.fillStyle = "#b45309";
      ctx.beginPath(); ctx.arc(bx, by, 4, 0, Math.PI * 2); ctx.fill();
    }
  }
  document.getElementById("mIso").textContent = iso.toFixed(2);
  document.getElementById("mSegs").textContent = String(segs);
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 480 * dpr; cv.height = 480 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const setPtr = e => {
    const rect = cv.getBoundingClientRect();
    const px = Math.max(0, Math.min(480, ((e.clientX - rect.left) / rect.width) * 480));
    const py = Math.max(0, Math.min(480, ((e.clientY - rect.top) / rect.height) * 480));
    pointerBall = [px, py];
    if (!running) render();
  };
  cv.addEventListener("pointerdown", e => { cv.setPointerCapture(e.pointerId); setPtr(e); });
  cv.addEventListener("pointermove", e => { if (e.buttons) setPtr(e); });
  cv.addEventListener("pointerup", () => { pointerBall = null; if (!running) render(); });
  cv.addEventListener("pointercancel", () => { pointerBall = null; if (!running) render(); });

  document.getElementById("iso").addEventListener("input", e => { document.getElementById("vIso").textContent = parseFloat(e.target.value).toFixed(2); if (!running) render(); });
  document.getElementById("slGrid").addEventListener("input", e => { gridN = Number(e.target.value); document.getElementById("vGrid").textContent = `${gridN}×${gridN}`; if (!running) render(); });
  document.getElementById("chkBands").addEventListener("change", e => { showBands = e.target.checked; if (!running) render(); });
  document.getElementById("chkCenters").addEventListener("change", e => { showCenters = e.target.checked; if (!running) render(); });
  document.getElementById("toggle").addEventListener("click", e => {
    running = !running;
    e.target.textContent = running ? "Pause Motion" : "Resume Motion";
    e.target.setAttribute("aria-pressed", running ? "false" : "true");
  });

  (function loop() {
    if (running) { t += 0.022; render(); }
    requestAnimationFrame(loop);
  })();
}
