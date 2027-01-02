(function () {
  "use strict";

  const cv = document.getElementById("cr-cv");
  const ctx = cv.getContext("2d");
  const chkCompare = document.getElementById("chk-compare");
  const chkTicks = document.getElementById("chk-ticks");
  const lenPill = document.getElementById("len-pill");

  let activeAlpha = 0.5;
  let pts = [
    [90, 290], [230, 120], [340, 130], [362, 136], [560, 310], [720, 120]
  ];
  let dragIdx = -1;

  function evalSegment(p0, p1, p2, p3, alpha, steps) {
    const knot = (ti, a, b) => ti + Math.pow(Math.max(1e-4, Math.hypot(b[0] - a[0], b[1] - a[1])), alpha);
    const t0 = 0;
    const t1 = knot(t0, p0, p1);
    const t2 = knot(t1, p1, p2);
    const t3 = knot(t2, p2, p3);
    const out = [];
    for (let s = 0; s <= steps; s++) {
      const t = t1 + (s / steps) * (t2 - t1);
      const lerp = (a, b, ta, tb) => {
        const w = (t - ta) / Math.max(1e-9, tb - ta);
        return [a[0] + w * (b[0] - a[0]), a[1] + w * (b[1] - a[1])];
      };
      const A1 = lerp(p0, p1, t0, t1);
      const A2 = lerp(p1, p2, t1, t2);
      const A3 = lerp(p2, p3, t2, t3);
      const B1 = lerp(A1, A2, t0, t2);
      const B2 = lerp(A2, A3, t1, t3);
      out.push(lerp(B1, B2, t1, t2));
    }
    return out;
  }

  function sampleSpline(alpha) {
    const ext = [pts[0], ...pts, pts[pts.length - 1]];
    const poly = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const seg = evalSegment(ext[i], ext[i + 1], ext[i + 2], ext[i + 3], alpha, 36);
      seg.forEach((p, idx) => { if (i === 0 || idx > 0) poly.push(p); });
    }
    return poly;
  }

  function polyLength(poly) {
    let L = 0;
    for (let i = 1; i < poly.length; i++) L += Math.hypot(poly[i][0] - poly[i - 1][0], poly[i][1] - poly[i - 1][1]);
    return L;
  }

  function drawPoly(poly, color, lw, dash) {
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.setLineDash(dash || []);
    ctx.beginPath();
    poly.forEach((p, i) => { if (i === 0) ctx.moveTo(p[0], p[1]); else ctx.lineTo(p[0], p[1]); });
    ctx.stroke();
    ctx.setLineDash([]);
  }

  function render() {
    ctx.fillStyle = "#FAFAFA";
    ctx.fillRect(0, 0, cv.width, cv.height);

    if (chkCompare.checked) {
      drawPoly(sampleSpline(0), "rgba(190, 18, 60, 0.72)", activeAlpha === 0 ? 3.2 : 1.8, activeAlpha === 0 ? [] : [6, 4]);
      drawPoly(sampleSpline(1), "rgba(146, 64, 14, 0.72)", activeAlpha === 1 ? 3.2 : 1.8, activeAlpha === 1 ? [] : [3, 4]);
      drawPoly(sampleSpline(0.5), "#0F766E", activeAlpha === 0.5 ? 3.4 : 2.0, []);
    }

    const activePoly = sampleSpline(activeAlpha);
    const activeCol = activeAlpha === 0.5 ? "#0F766E" : (activeAlpha === 0 ? "#BE123C" : "#92400E");
    if (!chkCompare.checked) drawPoly(activePoly, activeCol, 3.2, []);

    const totalLen = polyLength(activePoly);
    lenPill.textContent = `α = ${activeAlpha} · Arc Length: ${totalLen.toFixed(0)} px`;

    // Equal arc-length ticks
    if (chkTicks.checked && totalLen > 10) {
      const nTicks = 18;
      const stepL = totalLen / nTicks;
      let acc = 0, nextTarget = stepL;
      ctx.fillStyle = "#111827";
      for (let i = 1; i < activePoly.length; i++) {
        const segL = Math.hypot(activePoly[i][0] - activePoly[i - 1][0], activePoly[i][1] - activePoly[i - 1][1]);
        acc += segL;
        while (acc >= nextTarget && nextTarget < totalLen) {
          const overshoot = acc - nextTarget;
          const t = 1 - overshoot / Math.max(1e-9, segL);
          const x = activePoly[i - 1][0] + t * (activePoly[i][0] - activePoly[i - 1][0]);
          const y = activePoly[i - 1][1] + t * (activePoly[i][1] - activePoly[i - 1][1]);
          ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
          nextTarget += stepL;
        }
      }
    }

    // Control knots
    pts.forEach((p, idx) => {
      ctx.fillStyle = "#111827";
      ctx.beginPath(); ctx.arc(p[0], p[1], 7, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = "#111827";
      ctx.font = "700 11px system-ui, sans-serif";
      ctx.fillText(`K${idx}`, p[0] + 10, p[1] - 6);
    });
  }

  cv.addEventListener("pointerdown", (e) => {
    const r = cv.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * cv.width;
    const py = ((e.clientY - r.top) / r.height) * cv.height;
    dragIdx = pts.findIndex(p => Math.hypot(p[0] - px, p[1] - py) < 18);
    if (dragIdx >= 0) cv.setPointerCapture(e.pointerId);
  });
  cv.addEventListener("pointermove", (e) => {
    if (dragIdx < 0) return;
    const r = cv.getBoundingClientRect();
    pts[dragIdx][0] = Math.max(18, Math.min(cv.width - 18, ((e.clientX - r.left) / r.width) * cv.width));
    pts[dragIdx][1] = Math.max(18, Math.min(cv.height - 18, ((e.clientY - r.top) / r.height) * cv.height));
    render();
  });
  cv.addEventListener("pointerup", () => { dragIdx = -1; });

  document.querySelectorAll(".a-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".a-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      activeAlpha = parseFloat(btn.dataset.a);
      render();
    });
  });

  document.getElementById("btn-cusp").addEventListener("click", () => {
    pts = [[80, 320], [340, 90], [358, 96], [362, 108], [620, 320], [740, 120]];
    render();
  });

  chkCompare.addEventListener("change", render);
  chkTicks.addEventListener("change", render);
  render();
})();
