(() => {
  function catmullSegment(p0, p1, p2, p3, alpha, samples = 48) {
    const dist = (a, b) => Math.max(Math.hypot(b.x - a.x, b.y - a.y), 1e-4);
    const t0 = 0;
    const t1 = t0 + Math.pow(dist(p0, p1), alpha);
    const t2 = t1 + Math.pow(dist(p1, p2), alpha);
    const t3 = t2 + Math.pow(dist(p2, p3), alpha);
    const pts = [];
    const lerp = (a, b, w) => ({ x: a.x * (1 - w) + b.x * w, y: a.y * (1 - w) + b.y * w });
    for (let i = 0; i <= samples; i++) {
      const t = t1 + ((t2 - t1) * i) / samples;
      const A1 = lerp(p0, p1, (t - t0) / (t1 - t0));
      const A2 = lerp(p1, p2, (t - t1) / (t2 - t1));
      const A3 = lerp(p2, p3, (t - t2) / (t3 - t2));
      const B1 = lerp(A1, A2, (t - t0) / (t2 - t0));
      const B2 = lerp(A2, A3, (t - t1) / (t3 - t1));
      pts.push(lerp(B1, B2, (t - t1) / (t2 - t1)));
    }
    return pts;
  }

  function fullSpline(ctrl, alpha) {
    const out = [];
    for (let i = 0; i < ctrl.length - 3; i++) {
      const seg = catmullSegment(ctrl[i], ctrl[i + 1], ctrl[i + 2], ctrl[i + 3], alpha, 40);
      out.push(...(i === 0 ? seg : seg.slice(1)));
    }
    return out;
  }

  function sampleAtFraction(poly, frac) {
    if (poly.length < 2) return poly[0] || { x: 0, y: 0 };
    const cum = [0];
    for (let i = 1; i < poly.length; i++) {
      cum.push(cum[i - 1] + Math.hypot(poly[i].x - poly[i - 1].x, poly[i].y - poly[i - 1].y));
    }
    const target = frac * cum[cum.length - 1];
    for (let i = 1; i < cum.length; i++) {
      if (cum[i] >= target) {
        const w = (target - cum[i - 1]) / Math.max(cum[i] - cum[i - 1], 1e-6);
        return {
          x: poly[i - 1].x + w * (poly[i].x - poly[i - 1].x),
          y: poly[i - 1].y + w * (poly[i].y - poly[i - 1].y)
        };
      }
    }
    return poly[poly.length - 1];
  }

  if (typeof document === "undefined") return;
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");

  const PRESETS = {
    cusp: [
      { x: 110, y: 440 }, { x: 150, y: 160 }, { x: 185, y: 160 },
      { x: 470, y: 420 }, { x: 710, y: 160 }, { x: 760, y: 440 }
    ],
    wave: [
      { x: 90, y: 310 }, { x: 240, y: 140 }, { x: 410, y: 420 },
      { x: 580, y: 150 }, { x: 740, y: 400 }, { x: 850, y: 260 }
    ]
  };
  let pts = PRESETS.cusp.map((p) => ({ ...p }));
  let dragIdx = -1;
  let phase = 0;

  cv.addEventListener("pointerdown", (e) => {
    const r = cv.getBoundingClientRect();
    const mx = ((e.clientX - r.left) / r.width) * cv.width;
    const my = ((e.clientY - r.top) / r.height) * cv.height;
    dragIdx = pts.findIndex((p) => Math.hypot(p.x - mx, p.y - my) < 16);
  });
  cv.addEventListener("pointermove", (e) => {
    if (dragIdx < 0) return;
    const r = cv.getBoundingClientRect();
    pts[dragIdx].x = ((e.clientX - r.left) / r.width) * cv.width;
    pts[dragIdx].y = ((e.clientY - r.top) / r.height) * cv.height;
  });
  window.addEventListener("pointerup", () => { dragIdx = -1; });
  document.getElementById("btnCusp").addEventListener("click", () => { pts = PRESETS.cusp.map((p) => ({ ...p })); });
  document.getElementById("btnWave").addEventListener("click", () => { pts = PRESETS.wave.map((p) => ({ ...p })); });

  function strokePoly(poly, color, width) {
    if (poly.length < 2) return;
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.moveTo(poly[0].x, poly[0].y);
    for (let i = 1; i < poly.length; i++) ctx.lineTo(poly[i].x, poly[i].y);
    ctx.stroke();
  }

  function draw() {
    phase = (phase + 0.003) % 1;
    ctx.clearRect(0, 0, cv.width, cv.height);
    strokePoly(pts, "#334155", 1);

    if (document.getElementById("chkU").checked) strokePoly(fullSpline(pts, 0.0), "#f87171", 2.2);
    const cent = fullSpline(pts, 0.5);
    if (document.getElementById("chkC").checked) strokePoly(cent, "#34d399", 3.0);
    if (document.getElementById("chkH").checked) strokePoly(fullSpline(pts, 1.0), "#60a5fa", 2.2);

    if (document.getElementById("chkArc").checked && cent.length > 2) {
      const bead = sampleAtFraction(cent, phase);
      ctx.fillStyle = "#fde047";
      ctx.beginPath();
      ctx.arc(bead.x, bead.y, 7, 0, Math.PI * 2);
      ctx.fill();
    }

    for (let i = 0; i < pts.length; i++) {
      ctx.fillStyle = "#f8fafc";
      ctx.beginPath();
      ctx.arc(pts[i].x, pts[i].y, 6, 0, Math.PI * 2);
      ctx.fill();
    }
    requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);
})();
