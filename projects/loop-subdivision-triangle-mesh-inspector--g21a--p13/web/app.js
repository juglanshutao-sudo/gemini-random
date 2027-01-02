// Loop Subdivision Triangle Mesh Inspector — Exact Loop 1987 Mask + Interactive 3D Orbit
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;

function makeBase(kind) {
  if (kind === "tetra") {
    const s = 1 / Math.sqrt(3);
    return {
      V: [[s, s, s], [s, -s, -s], [-s, s, -s], [-s, -s, s]],
      F: [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]
    };
  }
  if (kind === "icosa") {
    const phi = (1 + Math.sqrt(5)) / 2;
    const raw = [
      [-1, phi, 0], [1, phi, 0], [-1, -phi, 0], [1, -phi, 0],
      [0, -1, phi], [0, 1, phi], [0, -1, -phi], [0, 1, -phi],
      [phi, 0, -1], [phi, 0, 1], [-phi, 0, -1], [-phi, 0, 1]
    ].map(([x, y, z]) => { const m = Math.hypot(x, y, z); return [x / m, y / m, z / m]; });
    const F = [
      [0,11,5],[0,5,1],[0,1,7],[0,7,10],[0,10,11],
      [1,5,9],[5,11,4],[11,10,2],[10,7,6],[7,1,8],
      [3,9,4],[3,4,2],[3,2,6],[3,6,8],[3,8,9],
      [4,9,5],[2,4,11],[6,2,10],[8,6,7],[9,8,1]
    ];
    return { V: raw, F };
  }
  return {
    V: [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],
    F: [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]]
  };
}

function loopSubdivide(V, F) {
  const edgeMap = new Map();
  const adj = Array.from({ length: V.length }, () => new Set());
  const ekey = (a, b) => (a < b ? `${a},${b}` : `${b},${a}`);
  for (const [a, b, c] of F) {
    adj[a].add(b); adj[a].add(c);
    adj[b].add(a); adj[b].add(c);
    adj[c].add(a); adj[c].add(b);
    for (const [u, v, opp] of [[a, b, c], [b, c, a], [c, a, b]]) {
      const k = ekey(u, v);
      if (!edgeMap.has(k)) edgeMap.set(k, { u: Math.min(u, v), v: Math.max(u, v), opps: [] });
      edgeMap.get(k).opps.push(opp);
    }
  }
  const newV = V.map((p, i) => {
    const nbrs = [...adj[i]];
    const n = nbrs.length;
    const beta = n === 3 ? 3 / 16 : (5 / 8 - Math.pow(3 / 8 + 0.25 * Math.cos((2 * Math.PI) / n), 2)) / n;
    let sx = 0, sy = 0, sz = 0;
    for (const nb of nbrs) { sx += V[nb][0]; sy += V[nb][1]; sz += V[nb][2]; }
    const w = 1 - n * beta;
    return [w * p[0] + beta * sx, w * p[1] + beta * sy, w * p[2] + beta * sz];
  });
  const oddIdx = new Map();
  for (const [k, info] of edgeMap.entries()) {
    const p1 = V[info.u], p2 = V[info.v];
    let pt;
    if (info.opps.length === 2) {
      const o1 = V[info.opps[0]], o2 = V[info.opps[1]];
      pt = [0, 1, 2].map(d => 0.375 * (p1[d] + p2[d]) + 0.125 * (o1[d] + o2[d]));
    } else {
      pt = [0, 1, 2].map(d => 0.5 * (p1[d] + p2[d]));
    }
    oddIdx.set(k, newV.length);
    newV.push(pt);
  }
  const newF = [];
  for (const [a, b, c] of F) {
    const ab = oddIdx.get(ekey(a, b)), bc = oddIdx.get(ekey(b, c)), ca = oddIdx.get(ekey(c, a));
    newF.push([a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]);
  }
  return { V: newV, F: newF };
}

let shape = "octa", level = 0, yaw = 0.65, pitch = 0.42, shade = true, wire = true, spin = false;
let mesh = makeBase(shape);
let dragging = false, lastX = 0, lastY = 0;

function rebuild() {
  mesh = makeBase(shape);
  for (let i = 0; i < level; i++) mesh = loopSubdivide(mesh.V, mesh.F);
  const edges = new Set();
  for (const [a, b, c] of mesh.F) {
    edges.add(a < b ? `${a},${b}` : `${b},${a}`);
    edges.add(b < c ? `${b},${c}` : `${c},${b}`);
    edges.add(c < a ? `${c},${a}` : `${a},${c}`);
  }
  if (typeof document !== "undefined") {
    document.getElementById("mV").textContent = String(mesh.V.length);
    document.getElementById("mE").textContent = String(edges.size);
    document.getElementById("mF").textContent = String(mesh.F.length);
    document.getElementById("mChi").textContent = String(mesh.V.length - edges.size + mesh.F.length);
  }
  draw();
}

function draw() {
  if (!ctx) return;
  const W = 600, H = 460;
  ctx.fillStyle = "#fbfdff";
  ctx.fillRect(0, 0, W, H);
  // Subtle blueprint drafting grid
  ctx.strokeStyle = "rgba(15, 36, 62, 0.06)";
  ctx.lineWidth = 1;
  for (let x = 20; x < W; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
  for (let y = 20; y < H; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const rot = mesh.V.map(([x, y, z]) => {
    const x1 = x * cy - z * sy, z1 = x * sy + z * cy;
    const y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    return [x1, y2, z2];
  });
  const proj = rot.map(([x, y, z]) => {
    const sc = 470 / (z + 3.4);
    return [W / 2 + x * sc, H / 2 - y * sc, z];
  });

  const tris = mesh.F.map(([a, b, c]) => {
    const pa = rot[a], pb = rot[b], pc = rot[c];
    const ux = pb[0] - pa[0], uy = pb[1] - pa[1], uz = pb[2] - pa[2];
    const vx = pc[0] - pa[0], vy = pc[1] - pa[1], vz = pc[2] - pa[2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const nm = Math.hypot(nx, ny, nz) || 1;
    const lum = Math.max(0.18, Math.min(1, (nx * 0.4 + ny * 0.65 + nz * 0.65) / nm * 0.6 + 0.48));
    return { a, b, c, depth: (pa[2] + pb[2] + pc[2]) / 3, lum };
  }).sort((t1, t2) => t1.depth - t2.depth);

  for (const t of tris) {
    const p1 = proj[t.a], p2 = proj[t.b], p3 = proj[t.c];
    ctx.beginPath();
    ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]); ctx.lineTo(p3[0], p3[1]);
    ctx.closePath();
    if (shade) {
      const r = Math.round(165 + t.lum * 72), g = Math.round(196 + t.lum * 48), b = Math.round(230 + t.lum * 22);
      ctx.fillStyle = `rgb(${r},${g},${b})`;
      ctx.fill();
    }
    if (wire) {
      ctx.strokeStyle = shade ? "rgba(15, 36, 62, 0.52)" : "#0b5ed7";
      ctx.lineWidth = level >= 3 ? 0.6 : 1.15;
      ctx.stroke();
    }
  }
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 600 * dpr; cv.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  cv.addEventListener("pointerdown", e => { dragging = true; lastX = e.clientX; lastY = e.clientY; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", e => {
    if (!dragging) return;
    yaw += (e.clientX - lastX) * 0.01;
    pitch = Math.max(-1.4, Math.min(1.4, pitch + (e.clientY - lastY) * 0.01));
    lastX = e.clientX; lastY = e.clientY;
    draw();
  });
  cv.addEventListener("pointerup", () => { dragging = false; });
  cv.addEventListener("pointercancel", () => { dragging = false; });

  document.querySelectorAll("#shapeGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#shapeGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    shape = btn.dataset.shape;
    rebuild();
  }));
  document.querySelectorAll("#levelGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#levelGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    level = Number(btn.dataset.lvl);
    rebuild();
  }));
  document.getElementById("chkShade").addEventListener("change", e => { shade = e.target.checked; draw(); });
  document.getElementById("chkWire").addEventListener("change", e => { wire = e.target.checked; draw(); });
  let rafId = null;
  function spinStep() {
    if (!spin) { rafId = null; return; }
    if (!dragging) { yaw += 0.008; draw(); }
    rafId = requestAnimationFrame(spinStep);
  }
  cv.addEventListener("wheel", e => {
    e.preventDefault();
    const next = Math.max(0, Math.min(3, level + (e.deltaY < 0 ? 1 : -1)));
    if (next !== level) {
      level = next;
      document.querySelectorAll("#levelGroup button").forEach(b => b.setAttribute("aria-pressed", Number(b.dataset.lvl) === level ? "true" : "false"));
      rebuild();
    }
  }, { passive: false });
  document.getElementById("chkSpin").addEventListener("change", e => {
    spin = e.target.checked;
    if (spin && !rafId) rafId = requestAnimationFrame(spinStep);
  });
  document.getElementById("btnReset").addEventListener("click", () => { yaw = 0.65; pitch = 0.42; draw(); });

  rebuild();
}
