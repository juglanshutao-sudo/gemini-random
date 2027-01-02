(function () {
  const LOGICAL_W = 760;
  const LOGICAL_H = 480;
  const canvas = document.getElementById("geoCanvas");
  const stats = document.getElementById("stats");
  const metricFeasible = document.getElementById("metricFeasible");
  const metricRatio = document.getElementById("metricRatio");
  const metricPolyArea = document.getElementById("metricPolyArea");
  const metricKernelArea = document.getElementById("metricKernelArea");
  const coordBody = document.getElementById("coordBody");
  const showNormalsEl = document.getElementById("showNormals");
  const starBtn = document.getElementById("starBtn");
  const nakanoBtn = document.getElementById("nakanoBtn");
  const spiralBtn = document.getElementById("spiralBtn");
  const presetBtns = [starBtn, nakanoBtn, spiralBtn];

  let poly = [];
  let dragIdx = -1;
  let hoverIdx = -1;

  function setupHiDPI() {
    if (!canvas) return null;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(LOGICAL_W * dpr);
    canvas.height = Math.round(LOGICAL_H * dpr);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return ctx;
  }

  function makeStar() {
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const r = i % 2 === 0 ? 185 : 95;
      const a = -Math.PI / 2 + (i * Math.PI) / 5;
      pts.push({ x: 380 + r * Math.cos(a), y: 240 + r * Math.sin(a) });
    }
    return pts;
  }

  function makeArrow() {
    return [
      { x: 200, y: 120 },
      { x: 560, y: 220 },
      { x: 460, y: 240 },
      { x: 560, y: 260 },
      { x: 200, y: 360 }
    ];
  }

  function makeNonStar() {
    return [
      { x: 160, y: 110 },
      { x: 600, y: 110 },
      { x: 600, y: 370 },
      { x: 460, y: 370 },
      { x: 460, y: 210 },
      { x: 300, y: 210 },
      { x: 300, y: 370 },
      { x: 160, y: 370 }
    ];
  }

  function area(pts) {
    let s = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      s += a.x * b.y - b.x * a.y;
    }
    return 0.5 * s;
  }

  function segLineIntersect(A, B, P, Q) {
    const a1 = B.y - A.y, b1 = A.x - B.x, c1 = a1 * A.x + b1 * A.y;
    const a2 = Q.y - P.y, b2 = P.x - Q.x, c2 = a2 * P.x + b2 * P.y;
    const det = a1 * b2 - a2 * b1;
    if (Math.abs(det) < 1e-9) return A;
    return { x: (b2 * c1 - b1 * c2) / det, y: (a1 * c2 - a2 * c1) / det };
  }

  function clipHalfPlane(subject, p1, p2) {
    const dx = p2.x - p1.x, dy = p2.y - p1.y;
    const inside = (q) => dx * (q.y - p1.y) - dy * (q.x - p1.x) >= -1e-6;
    const out = [];
    for (let i = 0; i < subject.length; i++) {
      const A = subject[i], B = subject[(i + 1) % subject.length];
      const inA = inside(A), inB = inside(B);
      if (inA && inB) out.push(B);
      else if (inA && !inB) out.push(segLineIntersect(A, B, p1, p2));
      else if (!inA && inB) {
        out.push(segLineIntersect(A, B, p1, p2));
        out.push(B);
      }
    }
    return out;
  }

  function computeKernel(verts) {
    let pts = verts.slice();
    if (area(pts) < 0) pts.reverse();
    let kernel = [
      { x: -2000, y: -2000 },
      { x: 2000, y: -2000 },
      { x: 2000, y: 2000 },
      { x: -2000, y: 2000 }
    ];
    for (let i = 0; i < pts.length; i++) {
      kernel = clipHalfPlane(kernel, pts[i], pts[(i + 1) % pts.length]);
      if (kernel.length < 3) return [];
    }
    return kernel;
  }

  function drawVellumGrid(ctx) {
    ctx.fillStyle = "#f5f6f2";
    ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);

    // Minor drafting grid
    ctx.strokeStyle = "rgba(24, 30, 36, 0.055)";
    ctx.lineWidth = 0.75;
    for (let x = 20; x < LOGICAL_W; x += 20) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, LOGICAL_H);
      ctx.stroke();
    }
    for (let y = 20; y < LOGICAL_H; y += 20) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(LOGICAL_W, y);
      ctx.stroke();
    }

    // Major drafting grid
    ctx.strokeStyle = "rgba(24, 30, 36, 0.11)";
    ctx.lineWidth = 1;
    for (let x = 80; x < LOGICAL_W; x += 80) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, LOGICAL_H);
      ctx.stroke();
    }
    for (let y = 80; y < LOGICAL_H; y += 80) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(LOGICAL_W, y);
      ctx.stroke();
    }
  }

  function drawInwardNormals(ctx, pts) {
    const orient = area(pts) >= 0 ? 1 : -1;
    ctx.save();
    ctx.strokeStyle = "#1d4ed8";
    ctx.fillStyle = "#1d4ed8";
    ctx.lineWidth = 1.4;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i];
      const b = pts[(i + 1) % pts.length];
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const len = Math.hypot(dx, dy);
      if (len < 12) continue;
      // Inward normal matches clipHalfPlane sign convention
      const nx = (-dy / len) * orient;
      const ny = (dx / len) * orient;
      const mx = (a.x + b.x) / 2;
      const my = (a.y + b.y) / 2;
      const ex = mx + nx * 18;
      const ey = my + ny * 18;

      ctx.beginPath();
      ctx.moveTo(mx, my);
      ctx.lineTo(ex, ey);
      ctx.stroke();

      // Tiny arrowhead
      const tx = -nx * 5;
      const ty = -ny * 5;
      const px = -ny * 3.2;
      const py = nx * 3.2;
      ctx.beginPath();
      ctx.moveTo(ex, ey);
      ctx.lineTo(ex + tx + px, ey + ty + py);
      ctx.lineTo(ex + tx - px, ey + ty - py);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }

  function updateCoordLedger() {
    coordBody.innerHTML = "";
    poly.forEach((p, idx) => {
      const tr = document.createElement("tr");
      if (idx === dragIdx || idx === hoverIdx) tr.className = "is-dragging";
      const tdV = document.createElement("td");
      tdV.textContent = `V${idx}`;
      const tdX = document.createElement("td");
      tdX.textContent = p.x.toFixed(0);
      const tdY = document.createElement("td");
      tdY.textContent = p.y.toFixed(0);
      tr.append(tdV, tdX, tdY);
      coordBody.appendChild(tr);
    });
  }

  function setActivePreset(activeBtn) {
    for (const btn of presetBtns) {
      const active = btn === activeBtn;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  const ctx = setupHiDPI();

  function draw() {
    if (!ctx) return;
    drawVellumGrid(ctx);
    const kernel = computeKernel(poly);

    // Polygon body
    ctx.fillStyle = "rgba(29, 78, 216, 0.08)";
    ctx.strokeStyle = "#181e24";
    ctx.lineWidth = 2;
    ctx.beginPath();
    poly.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Cobalt inward half-plane normals
    if (showNormalsEl.checked) {
      drawInwardNormals(ctx, poly);
    }

    // Emerald convex kernel with architectural 45° drafting hatch
    if (kernel.length >= 3) {
      ctx.save();
      ctx.beginPath();
      kernel.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.fillStyle = "rgba(5, 150, 105, 0.24)";
      ctx.fill();
      ctx.clip();

      ctx.strokeStyle = "rgba(4, 120, 87, 0.35)";
      ctx.lineWidth = 1;
      for (let d = -LOGICAL_H; d < LOGICAL_W + LOGICAL_H; d += 10) {
        ctx.beginPath();
        ctx.moveTo(d, 0);
        ctx.lineTo(d - LOGICAL_H, LOGICAL_H);
        ctx.stroke();
      }
      ctx.restore();

      ctx.beginPath();
      kernel.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.strokeStyle = "#059669";
      ctx.lineWidth = 2.5;
      ctx.stroke();
    }

    // Vertex handles + labels
    ctx.font = "600 10px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.textBaseline = "middle";
    poly.forEach((p, idx) => {
      const active = idx === dragIdx || idx === hoverIdx;
      if (active) {
        ctx.beginPath();
        ctx.arc(p.x, p.y, 10, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(29, 78, 216, 0.16)";
        ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(p.x, p.y, 5.5, 0, Math.PI * 2);
      ctx.fillStyle = active ? "#1d4ed8" : "#181e24";
      ctx.fill();
      ctx.strokeStyle = "#fcfdf9";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      ctx.fillStyle = "#181e24";
      ctx.fillText(`V${idx}`, p.x + 9, p.y - 8);
    });

    // Telemetry
    const pA = Math.abs(area(poly));
    const kA = kernel.length >= 3 ? Math.abs(area(kernel)) : 0;
    const isStar = kernel.length >= 3;
    const ratio = isStar ? `${((kA / Math.max(pA, 1)) * 100).toFixed(1)}%` : "0.0%";

    stats.textContent = isStar
      ? `Star-shaped | Kernel/Polygon Area = ${ratio}`
      : "NOT star-shaped (Kernel is EMPTY)";
    stats.classList.toggle("is-empty", !isStar);

    metricFeasible.textContent = isStar ? "Star-shaped" : "Empty kernel";
    metricRatio.textContent = ratio;
    metricPolyArea.textContent = `${Math.round(pA)} px²`;
    metricKernelArea.textContent = `${Math.round(kA)} px²`;

    updateCoordLedger();
  }

  function pointerToLogical(e) {
    const r = canvas.getBoundingClientRect();
    return {
      x: Math.max(16, Math.min(LOGICAL_W - 16, (e.clientX - r.left) * (LOGICAL_W / r.width))),
      y: Math.max(16, Math.min(LOGICAL_H - 16, (e.clientY - r.top) * (LOGICAL_H / r.height)))
    };
  }

  if (canvas) {
    poly = makeStar();

    starBtn.addEventListener("click", () => {
      poly = makeStar();
      setActivePreset(starBtn);
      draw();
    });
    nakanoBtn.addEventListener("click", () => {
      poly = makeArrow();
      setActivePreset(nakanoBtn);
      draw();
    });
    spiralBtn.addEventListener("click", () => {
      poly = makeNonStar();
      setActivePreset(spiralBtn);
      draw();
    });
    showNormalsEl.addEventListener("change", draw);

    canvas.addEventListener("pointerdown", (e) => {
      const m = pointerToLogical(e);
      dragIdx = poly.findIndex((p) => Math.hypot(p.x - m.x, p.y - m.y) < 16);
      if (dragIdx >= 0) {
        canvas.setPointerCapture(e.pointerId);
        draw();
      }
    });

    canvas.addEventListener("pointermove", (e) => {
      const m = pointerToLogical(e);
      if (dragIdx >= 0) {
        poly[dragIdx] = m;
        draw();
        return;
      }
      const nextHover = poly.findIndex((p) => Math.hypot(p.x - m.x, p.y - m.y) < 16);
      if (nextHover !== hoverIdx) {
        hoverIdx = nextHover;
        canvas.style.cursor = hoverIdx >= 0 ? "grab" : "crosshair";
        draw();
      }
    });

    window.addEventListener("pointerup", () => {
      if (dragIdx >= 0) {
        dragIdx = -1;
        canvas.style.cursor = hoverIdx >= 0 ? "grab" : "crosshair";
        draw();
      }
    });

    draw();
  }
})();
