// Catmull-Clark Subdivision Surface Inspector — Exact Quad Subdivision + Control Cage Overlay
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;

function makeCage(kind) {
  if (kind === "lblock") {
    const V = [
      [-1.2,-1,-0.6],[0,-1,-0.6],[1.2,-1,-0.6],[-1.2,0,-0.6],[0,0,-0.6],[1.2,0,-0.6],[-1.2,1.2,-0.6],[0,1.2,-0.6],
      [-1.2,-1, 0.6],[0,-1, 0.6],[1.2,-1, 0.6],[-1.2,0, 0.6],[0,0, 0.6],[1.2,0, 0.6],[-1.2,1.2, 0.6],[0,1.2, 0.6]
    ];
    const F = [
      [0,3,4,1],[1,4,5,2],[3,6,7,4],
      [8,9,12,11],[9,10,13,12],[11,12,15,14],
      [0,1,9,8],[1,2,10,9],[2,5,13,10],[5,4,12,13],[4,7,15,12],[7,6,14,15],[6,3,11,14],[3,0,8,11]
    ];
    return { V, F };
  }
  return {
    V: [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],
    F: [[0,3,2,1],[4,5,6,7],[0,1,5,4],[2,3,7,6],[0,4,7,3],[1,2,6,5]]
  };
}

function catmullClark(V, F) {
  const fPts = F.map(f => {
    let x = 0, y = 0, z = 0;
    for (const vi of f) { x += V[vi][0]; y += V[vi][1]; z += V[vi][2]; }
    return [x / f.length, y / f.length, z / f.length];
  });
  const eMap = new Map();
  const vFaces = Array.from({ length: V.length }, () => []);
  const vEdges = Array.from({ length: V.length }, () => new Set());
  const ekey = (a, b) => (a < b ? `${a},${b}` : `${b},${a}`);
  F.forEach((f, fi) => {
    for (let i = 0; i < f.length; i++) {
      const a = f[i], b = f[(i + 1) % f.length];
      vFaces[a].push(fi);
      const k = ekey(a, b);
      vEdges[a].add(k); vEdges[b].add(k);
      if (!eMap.has(k)) eMap.set(k, { a: Math.min(a, b), b: Math.max(a, b), faces: [] });
      eMap.get(k).faces.push(fi);
    }
  });
  const newV = V.map((p, vi) => {
    const n = vFaces[vi].length;
    if (n === 0) return [...p];
    let fx = 0, fy = 0, fz = 0;
    for (const fi of vFaces[vi]) { fx += fPts[fi][0]; fy += fPts[fi][1]; fz += fPts[fi][2]; }
    fx /= n; fy /= n; fz /= n;
    let rx = 0, ry = 0, rz = 0;
    const ekList = [...vEdges[vi]];
    for (const k of ekList) {
      const e = eMap.get(k);
      rx += 0.5 * (V[e.a][0] + V[e.b][0]);
      ry += 0.5 * (V[e.a][1] + V[e.b][1]);
      rz += 0.5 * (V[e.a][2] + V[e.b][2]);
    }
    rx /= ekList.length; ry /= ekList.length; rz /= ekList.length;
    return [
      (fx + 2 * rx + (n - 3) * p[0]) / n,
      (fy + 2 * ry + (n - 3) * p[1]) / n,
      (fz + 2 * rz + (n - 3) * p[2]) / n
    ];
  });
  const fIdx = fPts.map(pt => { const idx = newV.length; newV.push(pt); return idx; });
  const eIdx = new Map();
  for (const [k, e] of eMap.entries()) {
    const pa = V[e.a], pb = V[e.b];
    let pt;
    if (e.faces.length === 2) {
      const f1 = fPts[e.faces[0]], f2 = fPts[e.faces[1]];
      pt = [0, 1, 2].map(d => 0.25 * (pa[d] + pb[d] + f1[d] + f2[d]));
    } else {
      pt = [0, 1, 2].map(d => 0.5 * (pa[d] + pb[d]));
    }
    eIdx.set(k, newV.length);
    newV.push(pt);
  }
  const newF = [];
  F.forEach((f, fi) => {
    const fc = fIdx[fi];
    for (let i = 0; i < f.length; i++) {
      const v = f[i], next = f[(i + 1) % f.length], prev = f[(i - 1 + f.length) % f.length];
      newF.push([v, eIdx.get(ekey(v, next)), fc, eIdx.get(ekey(prev, v))]);
    }
  });
  return { V: newV, F: newF };
}

let cageKind = "cube", level = 0, yaw = 0.55, pitch = 0.38, clay = true, showCage = true, spin = false;
let baseMesh = makeCage(cageKind), mesh = baseMesh;
let dragging = false, lx = 0, ly = 0;

function rebuild() {
  baseMesh = makeCage(cageKind);
  mesh = baseMesh;
  for (let i = 0; i < level; i++) mesh = catmullClark(mesh.V, mesh.F);
  if (typeof document !== "undefined") {
    document.getElementById("mV").textContent = String(mesh.V.length);
    document.getElementById("mF").textContent = String(mesh.F.length);
    document.getElementById("mL").textContent = String(level);
    const ck = document.getElementById("chkCage");
    if (ck) ck.disabled = (level === 0);
  }
  draw();
}

function projectPts(V, W, H) {
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const rot = V.map(([x, y, z]) => {
    const x1 = x * cy - z * sy, z1 = x * sy + z * cy;
    return [x1, y * cp - z1 * sp, y * sp + z1 * cp];
  });
  const proj = rot.map(([x, y, z]) => {
    const sc = 430 / (z + 4.3);
    return [W / 2 + x * sc, H / 2 - y * sc, z];
  });
  return { rot, proj };
}

function draw() {
  if (!ctx) return;
  const W = 600, H = 460;
  ctx.fillStyle = "#fbf7f1";
  ctx.fillRect(0, 0, W, H);
  const { rot, proj } = projectPts(mesh.V, W, H);
  const quads = mesh.F.map(f => {
    const p0 = rot[f[0]], p1 = rot[f[1]], p2 = rot[f[2]];
    const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
    const vx = p2[0] - p0[0], vy = p2[1] - p0[1], vz = p2[2] - p0[2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const nm = Math.hypot(nx, ny, nz) || 1;
    const lum = Math.max(0.2, Math.min(1, (nx * 0.4 + ny * 0.65 + nz * 0.65) / nm * 0.58 + 0.5));
    const depth = f.reduce((acc, vi) => acc + rot[vi][2], 0) / f.length;
    return { f, depth, lum };
  }).sort((a, b) => a.depth - b.depth);

  for (const q of quads) {
    ctx.beginPath();
    q.f.forEach((vi, i) => (i === 0 ? ctx.moveTo(proj[vi][0], proj[vi][1]) : ctx.lineTo(proj[vi][0], proj[vi][1])));
    ctx.closePath();
    if (clay) {
      const r = Math.round(176 + q.lum * 64), g = Math.round(108 + q.lum * 76), b = Math.round(68 + q.lum * 68);
      ctx.fillStyle = `rgb(${r},${g},${b})`;
      ctx.fill();
    }
    ctx.strokeStyle = clay ? "rgba(42, 30, 23, 0.42)" : "#b45309";
    ctx.lineWidth = level >= 3 ? 0.55 : 1.1;
    ctx.stroke();
  }

  if (showCage && level > 0) {
    const bp = projectPts(baseMesh.V, W, H).proj;
    ctx.strokeStyle = "rgba(42, 30, 23, 0.36)";
    ctx.lineWidth = 1.25;
    ctx.setLineDash([5, 4]);
    for (const f of baseMesh.F) {
      ctx.beginPath();
      f.forEach((vi, i) => (i === 0 ? ctx.moveTo(bp[vi][0], bp[vi][1]) : ctx.lineTo(bp[vi][0], bp[vi][1])));
      ctx.closePath();
      ctx.stroke();
    }
    ctx.setLineDash([]);
  }
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = 600 * dpr; cv.height = 460 * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  cv.addEventListener("pointerdown", e => { dragging = true; lx = e.clientX; ly = e.clientY; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", e => {
    if (!dragging) return;
    yaw += (e.clientX - lx) * 0.01;
    pitch = Math.max(-1.4, Math.min(1.4, pitch + (e.clientY - ly) * 0.01));
    lx = e.clientX; ly = e.clientY;
    draw();
  });
  cv.addEventListener("pointerup", () => { dragging = false; });
  cv.addEventListener("pointercancel", () => { dragging = false; });

  document.querySelectorAll("#cageGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#cageGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    cageKind = btn.dataset.cage;
    rebuild();
  }));
  document.querySelectorAll("#lvlGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#lvlGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    level = Number(btn.dataset.lvl);
    rebuild();
  }));
  document.getElementById("chkClay").addEventListener("change", e => { clay = e.target.checked; draw(); });
  document.getElementById("chkCage").addEventListener("change", e => { showCage = e.target.checked; draw(); });
  let rafId = null;
  function spinStep() {
    if (!spin) { rafId = null; return; }
    if (!dragging) { yaw += 0.008; draw(); }
    rafId = requestAnimationFrame(spinStep);
  }
  document.getElementById("chkSpin").addEventListener("change", e => {
    spin = e.target.checked;
    if (spin && !rafId) rafId = requestAnimationFrame(spinStep);
  });
  document.getElementById("btnReset").addEventListener("click", () => { yaw = 0.55; pitch = 0.38; draw(); });

  rebuild();
}
