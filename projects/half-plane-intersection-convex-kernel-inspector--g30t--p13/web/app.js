(function () {
  const canvas = document.getElementById("geoCanvas");
  const stats = document.getElementById("stats");
  let poly = [];
  let dragIdx = -1;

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
    return [{ x: 200, y: 120 }, { x: 560, y: 220 }, { x: 460, y: 240 }, { x: 560, y: 260 }, { x: 200, y: 360 }];
  }
  function makeNonStar() {
    return [{ x: 160, y: 110 }, { x: 600, y: 110 }, { x: 600, y: 370 }, { x: 460, y: 370 }, { x: 460, y: 210 }, { x: 300, y: 210 }, { x: 300, y: 370 }, { x: 160, y: 370 }];
  }

  function area(pts) {
    let s = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      s += a.x * b.y - b.x * a.y;
    }
    return 0.5 * s;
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
      else if (!inA && inB) { out.push(segLineIntersect(A, B, p1, p2)); out.push(B); }
    }
    return out;
  }

  function segLineIntersect(A, B, P, Q) {
    const a1 = B.y - A.y, b1 = A.x - B.x, c1 = a1 * A.x + b1 * A.y;
    const a2 = Q.y - P.y, b2 = P.x - Q.x, c2 = a2 * P.x + b2 * P.y;
    const det = a1 * b2 - a2 * b1;
    if (Math.abs(det) < 1e-9) return A;
    return { x: (b2 * c1 - b1 * c2) / det, y: (a1 * c2 - a2 * c1) / det };
  }

  function computeKernel(verts) {
    let pts = verts.slice();
    if (area(pts) < 0) pts.reverse();
    let kernel = [{ x: -2000, y: -2000 }, { x: 2000, y: -2000 }, { x: 2000, y: 2000 }, { x: -2000, y: 2000 }];
    for (let i = 0; i < pts.length; i++) {
      kernel = clipHalfPlane(kernel, pts[i], pts[(i + 1) % pts.length]);
      if (kernel.length < 3) return [];
    }
    return kernel;
  }

  function draw() {
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const kernel = computeKernel(poly);
    // Polygon
    ctx.fillStyle = "rgba(56, 189, 248, 0.16)";
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
    ctx.beginPath();
    poly.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
    ctx.closePath(); ctx.fill(); ctx.stroke();
    // Kernel
    if (kernel.length >= 3) {
      ctx.fillStyle = "rgba(16, 185, 129, 0.45)";
      ctx.strokeStyle = "#10b981"; ctx.lineWidth = 2.5;
      ctx.beginPath();
      kernel.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath(); ctx.fill(); ctx.stroke();
    }
    // Vertices
    poly.forEach((p) => {
      ctx.fillStyle = "#f59e0b";
      ctx.beginPath(); ctx.arc(p.x, p.y, 6, 0, Math.PI * 2); ctx.fill();
    });
    const pA = Math.abs(area(poly));
    const kA = kernel.length >= 3 ? Math.abs(area(kernel)) : 0;
    stats.textContent = kernel.length >= 3
      ? `Star-shaped | Kernel/Polygon Area = ${((kA / Math.max(pA, 1)) * 100).toFixed(1)}%`
      : "NOT star-shaped (Kernel is EMPTY)";
  }

  if (canvas) {
    poly = makeStar();
    document.getElementById("starBtn").onclick = () => { poly = makeStar(); draw(); };
    document.getElementById("nakanoBtn").onclick = () => { poly = makeArrow(); draw(); };
    document.getElementById("spiralBtn").onclick = () => { poly = makeNonStar(); draw(); };
    canvas.onmousedown = (e) => {
      const r = canvas.getBoundingClientRect();
      const mx = (e.clientX - r.left) * (canvas.width / r.width), my = (e.clientY - r.top) * (canvas.height / r.height);
      dragIdx = poly.findIndex((p) => Math.hypot(p.x - mx, p.y - my) < 14);
    };
    canvas.onmousemove = (e) => {
      if (dragIdx < 0) return;
      const r = canvas.getBoundingClientRect();
      poly[dragIdx] = { x: (e.clientX - r.left) * (canvas.width / r.width), y: (e.clientY - r.top) * (canvas.height / r.height) };
      draw();
    };
    window.onmouseup = () => { dragIdx = -1; };
    draw();
  }
})();
