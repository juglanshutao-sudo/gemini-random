(function () {
  "use strict";

  const canvas = document.getElementById("curve-canvas");
  const ctx = canvas.getContext("2d");
  const stiffEl = document.getElementById("stiff-sl");
  const dampEl = document.getElementById("damp-sl");
  const massEl = document.getElementById("mass-sl");
  const stiffV = document.getElementById("stiff-v");
  const dampV = document.getElementById("damp-v");
  const massV = document.getElementById("mass-v");
  const cssPill = document.getElementById("css-pill");
  const mZeta = document.getElementById("m-zeta");
  const mOver = document.getElementById("m-over");
  const mSettle = document.getElementById("m-settle");
  const dotBez = document.getElementById("dot-bez");
  const dotSpr = document.getElementById("dot-spr");

  let p1 = [0.25, 0.80];
  let p2 = [0.25, 1.00];
  let dragHandle = null;
  let rafId = null;

  const PAD_L = 54, PAD_R = 26, PAD_T = 56, PAD_B = 46;
  const plotW = canvas.width - PAD_L - PAD_R;
  const plotH = canvas.height - PAD_T - PAD_B;
  const toX = (u) => PAD_L + u * plotW;
  const toY = (v) => PAD_T + (1 - v) * plotH;
  const fromX = (px) => Math.max(0, Math.min(1, (px - PAD_L) / plotW));
  const fromY = (py) => Math.max(-0.6, Math.min(1.6, 1 - (py - PAD_T) / plotH));

  let cachedSpring = null;

  function render() {
    const k = parseFloat(stiffEl.value);
    const c = parseFloat(dampEl.value);
    const m = parseFloat(massEl.value);
    stiffV.textContent = String(k);
    dampV.textContent = String(c);
    massV.textContent = m.toFixed(1);
    cssPill.textContent = `cubic-bezier(${p1[0].toFixed(2)}, ${p1[1].toFixed(2)}, ${p2[0].toFixed(2)}, ${p2[1].toFixed(2)})`;

    cachedSpring = simulateSpring({ stiffness: k, damping: c, mass: m, dt: 1 / 120, maxTime: 2.0 });
    mZeta.textContent = cachedSpring.dampingRatio.toFixed(2);
    mOver.textContent = `${cachedSpring.overshootPct.toFixed(1)}%`;
    mSettle.textContent = `${(cachedSpring.settleTime || 2.0).toFixed(2)} s`;

    const bezFn = cubicBezier(p1[0], p1[1], p2[0], p2[1]);

    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Axes & 0..1 box
    ctx.strokeStyle = "#E5E7EB";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const gx = toX(i / 4), gy = toY(i / 4);
      ctx.beginPath(); ctx.moveTo(gx, PAD_T - 20); ctx.lineTo(gx, canvas.height - PAD_B); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(PAD_L, gy); ctx.lineTo(canvas.width - PAD_R, gy); ctx.stroke();
    }
    ctx.strokeStyle = "#9CA3AF";
    ctx.lineWidth = 1.4;
    ctx.strokeRect(PAD_L, PAD_T, plotW, plotH);

    // Spring curve (indigo)
    const pts = cachedSpring.points;
    const tMax = Math.max(1.0, pts[pts.length - 1].t);
    ctx.strokeStyle = "#3730A3";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    pts.forEach((pt, idx) => {
      const sx = toX(pt.t / tMax), sy = toY(pt.x);
      if (idx === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    });
    ctx.stroke();

    // Bezier curve (vermilion)
    ctx.strokeStyle = "#C81E1E";
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    for (let i = 0; i <= 80; i++) {
      const u = i / 80;
      const sx = toX(u), sy = toY(bezFn(u));
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }
    ctx.stroke();

    // Control handles
    ctx.strokeStyle = "rgba(200, 30, 30, 0.45)";
    ctx.lineWidth = 1.5;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(toX(0), toY(0)); ctx.lineTo(toX(p1[0]), toY(p1[1]));
    ctx.moveTo(toX(1), toY(1)); ctx.lineTo(toX(p2[0]), toY(p2[1]));
    ctx.stroke();
    ctx.setLineDash([]);

    [p1, p2].forEach((pt, idx) => {
      ctx.fillStyle = "#C81E1E";
      ctx.beginPath();
      ctx.arc(toX(pt[0]), toY(pt[1]), 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = "#111827";
      ctx.font = "700 11px system-ui, sans-serif";
      ctx.fillText(`P${idx + 1}`, toX(pt[0]) + 10, toY(pt[1]) + 4);
    });
  }

  function replay() {
    if (rafId !== null) cancelAnimationFrame(rafId);
    const bezFn = cubicBezier(p1[0], p1[1], p2[0], p2[1]);
    const pts = cachedSpring.points;
    const durMs = 1200;
    const start = performance.now();

    function frame(now) {
      const u = Math.min(1, (now - start) / durMs);
      const bVal = bezFn(u);
      const sIdx = Math.min(pts.length - 1, Math.floor(u * (pts.length - 1)));
      const sVal = pts[sIdx].x;
      dotBez.style.left = `calc(${(bVal * 82 + 6).toFixed(2)}% - 7px)`;
      dotSpr.style.left = `calc(${(sVal * 82 + 6).toFixed(2)}% - 7px)`;
      if (u < 1) rafId = requestAnimationFrame(frame);
      else rafId = null;
    }
    rafId = requestAnimationFrame(frame);
  }

  canvas.addEventListener("pointerdown", (e) => {
    const r = canvas.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * canvas.width;
    const py = ((e.clientY - r.top) / r.height) * canvas.height;
    const d1 = Math.hypot(px - toX(p1[0]), py - toY(p1[1]));
    const d2 = Math.hypot(px - toX(p2[0]), py - toY(p2[1]));
    if (d1 < 22) dragHandle = p1;
    else if (d2 < 22) dragHandle = p2;
    if (dragHandle) canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!dragHandle) return;
    const r = canvas.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * canvas.width;
    const py = ((e.clientY - r.top) / r.height) * canvas.height;
    dragHandle[0] = fromX(px);
    dragHandle[1] = fromY(py);
    render();
  });
  canvas.addEventListener("pointerup", () => { dragHandle = null; });

  document.querySelectorAll(".p-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const [x1, y1, x2, y2] = btn.dataset.p.split(",").map(Number);
      const [k, c, m] = btn.dataset.s.split(",").map(Number);
      p1 = [x1, y1]; p2 = [x2, y2];
      stiffEl.value = String(k); dampEl.value = String(c); massEl.value = String(m);
      render();
      replay();
    });
  });

  [stiffEl, dampEl, massEl].forEach(el => el.addEventListener("input", render));
  document.getElementById("btn-replay").addEventListener("click", replay);

  render();
})();
