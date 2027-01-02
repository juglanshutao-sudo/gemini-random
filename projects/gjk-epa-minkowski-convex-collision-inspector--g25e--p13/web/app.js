(() => {
  const worldCanvas = document.getElementById("world-canvas");
  const wCtx = worldCanvas.getContext("2d");
  const minkCanvas = document.getElementById("mink-canvas");
  const mCtx = minkCanvas.getContext("2d");
  const badge = document.getElementById("badge");
  const telemetry = document.getElementById("telemetry");
  const rotA = document.getElementById("rot-a");
  const rotB = document.getElementById("rot-b");
  const rotAVal = document.getElementById("rot-a-val");
  const rotBVal = document.getElementById("rot-b-val");
  const resetPoseBtn = document.getElementById("reset-pose");

  const INITIAL_A = { x: 185, y: 210, sides: 5, r: 68 };
  const INITIAL_B = { x: 285, y: 225, sides: 4, r: 62 };

  const shapeA = { ...INITIAL_A };
  const shapeB = { ...INITIAL_B };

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
    const ac = dot(a, c);
    const bc = dot(b, c);
    return [b[0] * ac - a[0] * bc, b[1] * ac - a[1] * bc];
  };
  const support = (poly, d) => poly.reduce((best, p) => (dot(p, d) > dot(best, d) ? p : best), poly[0]);
  const minkSup = (A, B, d) => sub(support(A, d), support(B, [-d[0], -d[1]]));

  function gjk(A, B) {
    let d = [1, 0];
    const simplex = [minkSup(A, B, d)];
    d = [-simplex[0][0], -simplex[0][1]];
    if (Math.hypot(d[0], d[1]) < 1e-9) return { hit: true, simplex };
    for (let iter = 0; iter < 48; iter++) {
      const a = minkSup(A, B, d);
      if (dot(a, d) < 0) return { hit: false, simplex };
      simplex.push(a);
      if (simplex.length === 2) {
        const [b, a0] = simplex;
        const ab = sub(b, a0);
        const ao = [-a0[0], -a0[1]];
        d = triple(ab, ao, ab);
        if (Math.hypot(d[0], d[1]) < 1e-9) {
          if (dot(a0, b) <= 1e-9) return { hit: true, simplex };
          d = [-ab[1], ab[0]];
        }
      } else {
        const [c, b, a0] = simplex;
        const ab = sub(b, a0);
        const ac = sub(c, a0);
        const ao = [-a0[0], -a0[1]];
        const abp = triple(ac, ab, ab);
        const acp = triple(ab, ac, ac);
        if (dot(abp, ao) > 0) {
          simplex.splice(0, 1);
          d = abp;
        } else if (dot(acp, ao) > 0) {
          simplex.splice(1, 1);
          d = acp;
        } else {
          return { hit: true, simplex };
        }
      }
    }
    return { hit: false, simplex };
  }

  function convexHull(pts) {
    const s = pts.slice().sort((p, q) => (p[0] === q[0] ? p[1] - q[1] : p[0] - q[0]));
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [];
    const hi = [];
    for (const p of s) {
      while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop();
      lo.push(p);
    }
    for (let i = s.length - 1; i >= 0; i--) {
      const p = s[i];
      while (hi.length >= 2 && cross(hi[hi.length - 2], hi[hi.length - 1], p) <= 0) hi.pop();
      hi.push(p);
    }
    return lo.slice(0, -1).concat(hi.slice(0, -1));
  }

  function epa(A, B, simplex) {
    const poly = simplex.slice();
    const cz = (poly[1][0] - poly[0][0]) * (poly[2][1] - poly[0][1]) - (poly[1][1] - poly[0][1]) * (poly[2][0] - poly[0][0]);
    if (cz < 0) [poly[1], poly[2]] = [poly[2], poly[1]];
    let bestN = [1, 0];
    let bestD = Infinity;
    for (let iter = 0; iter < 48; iter++) {
      let bestI = 0;
      bestD = Infinity;
      for (let i = 0; i < poly.length; i++) {
        const a = poly[i];
        const b = poly[(i + 1) % poly.length];
        const e = sub(b, a);
        const len = Math.hypot(e[1], -e[0]) || 1;
        const n = [e[1] / len, -e[0] / len];
        const dist = dot(n, a);
        if (dist < bestD) {
          bestD = dist;
          bestN = n;
          bestI = (i + 1) % poly.length;
        }
      }
      const p = minkSup(A, B, bestN);
      if (dot(p, bestN) - bestD < 0.05) return { normal: bestN, depth: Math.max(0, bestD) };
      poly.splice(bestI, 0, p);
    }
    return { normal: bestN, depth: Math.max(0, bestD) };
  }

  function drawBlueprintGrid(ctx, w, h, step) {
    ctx.fillStyle = "#F8FAFC";
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "#E5E9F0";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let x = 0; x <= w; x += step) {
      ctx.moveTo(x + 0.5, 0);
      ctx.lineTo(x + 0.5, h);
    }
    for (let y = 0; y <= h; y += step) {
      ctx.moveTo(0, y + 0.5);
      ctx.lineTo(w, y + 0.5);
    }
    ctx.stroke();
  }

  function drawPoly(ctx, pts, fill, stroke, lineWidth = 2) {
    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.strokeStyle = stroke;
    ctx.lineWidth = lineWidth;
    ctx.stroke();
  }

  function drawArrow(ctx, x1, y1, x2, y2, color, lineWidth = 2.5) {
    const angle = Math.atan2(y2 - y1, x2 - x1);
    const len = Math.hypot(x2 - x1, y2 - y1);
    if (len < 1) return;
    const head = Math.min(10, Math.max(5, len * 0.35));

    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = lineWidth;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(x2, y2);
    ctx.lineTo(x2 - head * Math.cos(angle - Math.PI / 6), y2 - head * Math.sin(angle - Math.PI / 6));
    ctx.lineTo(x2 - head * Math.cos(angle + Math.PI / 6), y2 - head * Math.sin(angle + Math.PI / 6));
    ctx.closePath();
    ctx.fill();
  }

  function drawCenterMark(ctx, x, y, label, color) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, 3.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.font = "700 11px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText(label, x + 7, y - 5);
  }

  function render() {
    const degA = Number(rotA.value);
    const degB = Number(rotB.value);
    rotAVal.textContent = `${degA}°`;
    rotBVal.textContent = `${degB}°`;

    const A = makePoly(shapeA, degA);
    const B = makePoly(shapeB, degB);
    const res = gjk(A, B);
    const mtv = res.hit && res.simplex.length === 3 ? epa(A, B, res.simplex) : null;

    // World Space viewport
    drawBlueprintGrid(wCtx, worldCanvas.width, worldCanvas.height, 30);
    drawPoly(wCtx, A, "rgba(5, 150, 105, 0.20)", "#059669", 2.2);
    drawPoly(wCtx, B, "rgba(37, 99, 235, 0.20)", "#2563EB", 2.2);
    drawCenterMark(wCtx, shapeA.x, shapeA.y, "A", "#047857");
    drawCenterMark(wCtx, shapeB.x, shapeB.y, "B", "#1D4ED8");

    if (mtv) {
      const tx = shapeA.x - mtv.normal[0] * mtv.depth;
      const ty = shapeA.y - mtv.normal[1] * mtv.depth;
      drawArrow(wCtx, shapeA.x, shapeA.y, tx, ty, "#DC2626", 2.8);
    }

    // Minkowski Space viewport
    const diffPts = [];
    for (const a of A) for (const b of B) diffPts.push(sub(a, b));
    const hull = convexHull(diffPts);
    const ox = minkCanvas.width / 2;
    const oy = minkCanvas.height / 2;

    drawBlueprintGrid(mCtx, minkCanvas.width, minkCanvas.height, 30);

    // Coordinate axes
    mCtx.strokeStyle = "#94A3B8";
    mCtx.lineWidth = 1.25;
    mCtx.beginPath();
    mCtx.moveTo(0, oy);
    mCtx.lineTo(minkCanvas.width, oy);
    mCtx.moveTo(ox, 0);
    mCtx.lineTo(ox, minkCanvas.height);
    mCtx.stroke();

    mCtx.fillStyle = "#4B5563";
    mCtx.font = "600 10px ui-monospace, SFMono-Regular, Menlo, monospace";
    mCtx.textAlign = "right";
    mCtx.textBaseline = "bottom";
    mCtx.fillText("+x", minkCanvas.width - 8, oy - 6);
    mCtx.textAlign = "left";
    mCtx.textBaseline = "top";
    mCtx.fillText("+y", ox + 6, minkCanvas.height - 18);

    // Hull & GJK simplex
    drawPoly(
      mCtx,
      hull.map((p) => [ox + p[0], oy + p[1]]),
      "rgba(37, 99, 235, 0.12)",
      "#334155",
      1.8
    );

    if (res.simplex.length >= 2) {
      drawPoly(
        mCtx,
        res.simplex.map((p) => [ox + p[0], oy + p[1]]),
        "rgba(180, 83, 9, 0.16)",
        "#B45309",
        2
      );
    }

    if (mtv) {
      drawArrow(mCtx, ox, oy, ox + mtv.normal[0] * mtv.depth, oy + mtv.normal[1] * mtv.depth, "#DC2626", 2.8);
    }

    // Origin crosshair marker
    mCtx.fillStyle = "#DC2626";
    mCtx.beginPath();
    mCtx.arc(ox, oy, 4.5, 0, Math.PI * 2);
    mCtx.fill();
    mCtx.strokeStyle = "#FFFFFF";
    mCtx.lineWidth = 1.5;
    mCtx.stroke();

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
    if (worldCanvas.setPointerCapture) worldCanvas.setPointerCapture(e.pointerId);
  });

  window.addEventListener("pointermove", (e) => {
    if (!dragTarget) return;
    const r = worldCanvas.getBoundingClientRect();
    dragTarget.x = Math.max(20, Math.min(worldCanvas.width - 20, ((e.clientX - r.left) / r.width) * worldCanvas.width));
    dragTarget.y = Math.max(20, Math.min(worldCanvas.height - 20, ((e.clientY - r.top) / r.height) * worldCanvas.height));
    render();
  });

  window.addEventListener("pointerup", () => {
    dragTarget = null;
  });
  window.addEventListener("pointercancel", () => {
    dragTarget = null;
  });

  rotA.addEventListener("input", render);
  rotB.addEventListener("input", render);
  resetPoseBtn.addEventListener("click", () => {
    shapeA.x = INITIAL_A.x;
    shapeA.y = INITIAL_A.y;
    shapeB.x = INITIAL_B.x;
    shapeB.y = INITIAL_B.y;
    rotA.value = "15";
    rotB.value = "35";
    render();
  });

  render();
})();
