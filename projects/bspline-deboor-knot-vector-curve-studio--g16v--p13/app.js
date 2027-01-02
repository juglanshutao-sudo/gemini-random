(function () {
  "use strict";

  const spCv = document.getElementById("spline-cv");
  const spCtx = spCv.getContext("2d");
  const bsCv = document.getElementById("basis-cv");
  const bsCtx = bsCv.getContext("2d");
  const degSel = document.getElementById("deg-sel");
  const knotSel = document.getElementById("knot-sel");
  const knotBadge = document.getElementById("knot-badge");
  const kvReadout = document.getElementById("kv-readout");

  const DEFAULT_PTS = [
    [80, 290], [160, 80], [290, 270], [410, 70], [540, 280], [670, 110]
  ];
  let pts = DEFAULT_PTS.map(p => p.slice());
  let dragIdx = -1;

  function buildKnots(n, p, mode) {
    const m = n + p + 1;
    const U = [];
    if (mode === "clamped") {
      const inner = m - 2 * p;
      for (let i = 0; i <= m; i++) {
        if (i <= p) U.push(0);
        else if (i >= m - p) U.push(1);
        else U.push((i - p) / inner);
      }
    } else {
      for (let i = 0; i <= m; i++) U.push(i / m);
    }
    return U;
  }

  function basisN(i, p, u, U) {
    if (p === 0) {
      if (u === U[U.length - 1] && U[i] <= u && u <= U[i + 1] && U[i] < U[i + 1]) return 1;
      return (U[i] <= u && u < U[i + 1]) ? 1 : 0;
    }
    const d1 = U[i + p] - U[i];
    const d2 = U[i + p + 1] - U[i + 1];
    const t1 = d1 > 1e-12 ? ((u - U[i]) / d1) * basisN(i, p - 1, u, U) : 0;
    const t2 = d2 > 1e-12 ? ((U[i + p + 1] - u) / d2) * basisN(i + 1, p - 1, u, U) : 0;
    return t1 + t2;
  }

  function render() {
    const p = parseInt(degSel.value, 10);
    const mode = knotSel.value;
    const n = pts.length - 1;
    const U = buildKnots(n, p, mode);
    const uMin = U[p], uMax = U[n + 1];

    knotBadge.textContent = `Degree p = ${p} · ${mode === "clamped" ? "Clamped" : "Uniform"}`;
    kvReadout.textContent = `U = [${U.map(v => v.toFixed(2)).join(", ")}]`;

    // 1. Draw B-Spline viewport
    spCtx.fillStyle = "#FFFFFF";
    spCtx.fillRect(0, 0, spCv.width, spCv.height);

    // CAD drafting grid
    spCtx.strokeStyle = "#F1F5F9";
    spCtx.lineWidth = 1;
    for (let x = 40; x < spCv.width; x += 40) { spCtx.beginPath(); spCtx.moveTo(x, 0); spCtx.lineTo(x, spCv.height); spCtx.stroke(); }
    for (let y = 40; y < spCv.height; y += 40) { spCtx.beginPath(); spCtx.moveTo(0, y); spCtx.lineTo(spCv.width, y); spCtx.stroke(); }

    // Control polygon
    spCtx.strokeStyle = "rgba(30, 58, 95, 0.45)";
    spCtx.lineWidth = 1.6;
    spCtx.setLineDash([6, 5]);
    spCtx.beginPath();
    pts.forEach((pt, i) => { if (i === 0) spCtx.moveTo(pt[0], pt[1]); else spCtx.lineTo(pt[0], pt[1]); });
    spCtx.stroke();
    spCtx.setLineDash([]);

    // Evaluate B-Spline
    spCtx.strokeStyle = "#C2410C";
    spCtx.lineWidth = 3.2;
    spCtx.beginPath();
    const steps = 160;
    for (let s = 0; s <= steps; s++) {
      const u = uMin + (s / steps) * (uMax - uMin);
      let x = 0, y = 0;
      for (let i = 0; i <= n; i++) {
        const b = basisN(i, p, u, U);
        x += b * pts[i][0];
        y += b * pts[i][1];
      }
      if (s === 0) spCtx.moveTo(x, y);
      else spCtx.lineTo(x, y);
    }
    spCtx.stroke();

    // Control vertices
    pts.forEach((pt, i) => {
      spCtx.fillStyle = "#1E3A5F";
      spCtx.beginPath();
      spCtx.arc(pt[0], pt[1], 7, 0, Math.PI * 2);
      spCtx.fill();
      spCtx.strokeStyle = "#FFFFFF";
      spCtx.lineWidth = 2;
      spCtx.stroke();
      spCtx.fillStyle = "#0F172A";
      spCtx.font = "700 11px system-ui, sans-serif";
      spCtx.fillText(`P${i}`, pt[0] + 10, pt[1] - 6);
    });

    // 2. Draw Basis Functions
    bsCtx.fillStyle = "#FFFFFF";
    bsCtx.fillRect(0, 0, bsCv.width, bsCv.height);
    const padX = 24, padY = 18;
    const bw = bsCv.width - padX * 2, bh = bsCv.height - padY * 2;
    bsCtx.strokeStyle = "#CBD5E1";
    bsCtx.lineWidth = 1;
    bsCtx.strokeRect(padX, padY, bw, bh);

    const colors = ["#1E3A5F", "#C2410C", "#0F766E", "#7C3AED", "#B45309", "#BE123C"];
    for (let i = 0; i <= n; i++) {
      bsCtx.strokeStyle = colors[i % colors.length];
      bsCtx.lineWidth = 2;
      bsCtx.beginPath();
      for (let s = 0; s <= 140; s++) {
        const u = uMin + (s / 140) * (uMax - uMin);
        const val = basisN(i, p, u, U);
        const sx = padX + ((u - uMin) / (uMax - uMin)) * bw;
        const sy = padY + (1 - val) * bh;
        if (s === 0) bsCtx.moveTo(sx, sy);
        else bsCtx.lineTo(sx, sy);
      }
      bsCtx.stroke();
    }
  }

  spCv.addEventListener("pointerdown", (e) => {
    const r = spCv.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * spCv.width;
    const py = ((e.clientY - r.top) / r.height) * spCv.height;
    dragIdx = pts.findIndex(pt => Math.hypot(pt[0] - px, pt[1] - py) < 18);
    if (dragIdx >= 0) spCv.setPointerCapture(e.pointerId);
  });
  spCv.addEventListener("pointermove", (e) => {
    if (dragIdx < 0) return;
    const r = spCv.getBoundingClientRect();
    pts[dragIdx][0] = Math.max(16, Math.min(spCv.width - 16, ((e.clientX - r.left) / r.width) * spCv.width));
    pts[dragIdx][1] = Math.max(16, Math.min(spCv.height - 16, ((e.clientY - r.top) / r.height) * spCv.height));
    render();
  });
  spCv.addEventListener("pointerup", () => { dragIdx = -1; });

  degSel.addEventListener("change", render);
  knotSel.addEventListener("change", render);
  document.getElementById("btn-reset").addEventListener("click", () => {
    pts = DEFAULT_PTS.map(p => p.slice());
    render();
  });

  render();
})();
