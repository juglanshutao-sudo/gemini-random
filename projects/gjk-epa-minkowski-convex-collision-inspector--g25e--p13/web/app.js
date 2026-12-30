(() => {
  const worldCanvas = document.getElementById("world-canvas");
  const wCtx = worldCanvas.getContext("2d");
  const minkCanvas = document.getElementById("mink-canvas");
  const mCtx = minkCanvas.getContext("2d");
  const badge = document.getElementById("badge");
  const telemetry = document.getElementById("telemetry");
  const rotA = document.getElementById("rot-a");
  const rotB = document.getElementById("rot-b");

  const shapeA = { x: 185, y: 210, sides: 5, r: 68 };
  const shapeB = { x: 285, y: 225, sides: 4, r: 62 };

  function makePoly(s, deg) {
    const rad = (deg * Math.PI) / 180;
    const pts = [];
    for (let i = 0; i < s.sides; i++) {
      const a = rad + (i * 2 * Math.PI) / s.sides;
      pts.push([s.x + Math.cos(a) * s.r, s.y + Math.sin(a) * s.r]);
    }
    return pts;
  }

  const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
  const triple = (a, b, c) => {
    const ac = dot(a, c), bc = dot(b, c);
    return [b[0] * ac - a[0] * bc, b[1] * ac - a[1] * bc];
  };
  const support = (poly, d) => poly.reduce((best, p) => (dot(p, d) > dot(best, d) ? p : best), poly[0]);
  const minkSup = (A, B, d) => sub(support(A, d), support(B, [-d[0], -d[1]]));

  function gjk(A, B) {
    let d = [1, 0];
    const simplex = [minkSup(A, B, d)];
    d = [-simplex[0][0], -simplex[0][1]];
    for (let iter = 0; iter < 48; iter++) {
      const a = minkSup(A, B, d);
      if (dot(a, d) < 0) return { hit: false, simplex };
      simplex.push(a);
      if (simplex.length === 2) {
        const [b, a0] = simplex;
        const ab = sub(b, a0), ao = [-a0[0], -a0[1]];
        d = triple(ab, ao, ab);
        if (Math.hypot(d[0], d[1]) < 1e-9) { if (dot(a0, b) <= 1e-9) return { hit: true, simplex }; d = [-ab[1], ab[0]]; }
      } else {
        const [c, b, a0] = simplex;
        const ab = sub(b, a0), ac = sub(c, a0), ao = [-a0[0], -a0[1]];
        const abp = triple(ac, ab, ab), acp = triple(ab, ac, ac);
        if (dot(abp, ao) > 0) { simplex.splice(0, 1); d = abp; }
        else if (dot(acp, ao) > 0) { simplex.splice(1, 1); d = acp; }
        else return { hit: true, simplex };
      }
    }
    return { hit: false, simplex };
  }

  function convexHull(pts) {
    const s = pts.slice().sort((p, q) => (p[0] === q[0] ? p[1] - q[1] : p[0] - q[0]));
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], hi = [];
    for (const p of s) { while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (let i = s.length - 1; i >= 0; i--) { const p = s[i]; while (hi.length >= 2 && cross(hi[hi.length - 2], hi[hi.length - 1], p) <= 0) hi.pop(); hi.push(p); }
    return lo.slice(0, -1).concat(hi.slice(0, -1));
  }

  function epa(A, B, simplex) {
    const poly = simplex.slice();
    const cz = (poly[1][0] - poly[0][0]) * (poly[2][1] - poly[0][1]) - (poly[1][1] - poly[0][1]) * (poly[2][0] - poly[0][0]);
    if (cz < 0) [poly[1], poly[2]] = [poly[2], poly[1]];
    let bestN = [1, 0], bestD = Infinity;
    for (let iter = 0; iter < 48; iter++) {
      let bestI = 0; bestD = Infinity;
      for (let i = 0; i < poly.length; i++) {
        const a = poly[i], b = poly[(i + 1) % poly.length];
        const e = sub(b, a);
        const len = Math.hypot(e[1], -e[0]) || 1;
        const n = [e[1] / len, -e[0] / len];
        const dist = dot(n, a);
        if (dist < bestD) { bestD = dist; bestN = n; bestI = (i + 1) % poly.length; }
      }
      const p = minkSup(A, B, bestN);
      if (dot(p, bestN) - bestD < 0.05) return { normal: bestN, depth: Math.max(0, bestD) };
      poly.splice(bestI, 0, p);
    }
    return { normal: bestN, depth: Math.max(0, bestD) };
  }

  function drawPoly(ctx, pts, fill, stroke) {
    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
    ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
    ctx.strokeStyle = stroke; ctx.lineWidth = 2; ctx.stroke();
  }

  function render() {
    const A = makePoly(shapeA, Number(rotA.value));
    const B = makePoly(shapeB, Number(rotB.value));
    const res = gjk(A, B);
    const mtv = res.hit && res.simplex.length === 3 ? epa(A, B, res.simplex) : null;

    wCtx.clearRect(0, 0, worldCanvas.width, worldCanvas.height);
    drawPoly(wCtx, A, "rgba(56, 189, 248, 0.28)", "#38bdf8");
    drawPoly(wCtx, B, "rgba(244, 114, 182, 0.28)", "#f472b6");

    if (mtv) {
      wCtx.strokeStyle = "#facc15"; wCtx.lineWidth = 3;
      wCtx.beginPath();
      wCtx.moveTo(shapeA.x, shapeA.y);
      wCtx.lineTo(shapeA.x - mtv.normal[0] * mtv.depth, shapeA.y - mtv.normal[1] * mtv.depth);
      wCtx.stroke();
    }

    const diffPts = [];
    for (const a of A) for (const b of B) diffPts.push(sub(a, b));
    const hull = convexHull(diffPts);
    const ox = minkCanvas.width / 2, oy = minkCanvas.height / 2;
    mCtx.clearRect(0, 0, minkCanvas.width, minkCanvas.height);
    mCtx.strokeStyle = "#1e293b"; mCtx.lineWidth = 1;
    mCtx.beginPath(); mCtx.moveTo(0, oy); mCtx.lineTo(minkCanvas.width, oy); mCtx.moveTo(ox, 0); mCtx.lineTo(ox, minkCanvas.height); mCtx.stroke();

    drawPoly(mCtx, hull.map((p) => [ox + p[0], oy + p[1]]), "rgba(167, 139, 250, 0.22)", "#a78bfa");
    if (res.simplex.length >= 2) {
      drawPoly(mCtx, res.simplex.map((p) => [ox + p[0], oy + p[1]]), "rgba(250, 204, 21, 0.25)", "#facc15");
    }
    mCtx.fillStyle = "#ef4444";
    mCtx.beginPath(); mCtx.arc(ox, oy, 5, 0, Math.PI * 2); mCtx.fill();

    badge.textContent = res.hit ? "COLLIDING (Origin ∈ A ⊖ B)" : "SEPARATED";
    badge.classList.toggle("hit", res.hit);
    telemetry.textContent = mtv
      ? `EPA MTV: depth=${mtv.depth.toFixed(1)}px, normal=(${mtv.normal[0].toFixed(2)}, ${mtv.normal[1].toFixed(2)})`
      : "No penetration (separated)";
  }

  let dragTarget = null;
  worldCanvas.addEventListener("pointerdown", (e) => {
    const r = worldCanvas.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * worldCanvas.width;
    const y = ((e.clientY - r.top) / r.height) * worldCanvas.height;
    const dA = Math.hypot(x - shapeA.x, y - shapeA.y);
    const dB = Math.hypot(x - shapeB.x, y - shapeB.y);
    dragTarget = dA < dB ? shapeA : shapeB;
  });
  window.addEventListener("pointermove", (e) => {
    if (!dragTarget) return;
    const r = worldCanvas.getBoundingClientRect();
    dragTarget.x = ((e.clientX - r.left) / r.width) * worldCanvas.width;
    dragTarget.y = ((e.clientY - r.top) / r.height) * worldCanvas.height;
    render();
  });
  window.addEventListener("pointerup", () => { dragTarget = null; });
  rotA.addEventListener("input", render);
  rotB.addEventListener("input", render);
  render();
})();
