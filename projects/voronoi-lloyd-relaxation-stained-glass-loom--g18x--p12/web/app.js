// Centroidal Voronoi Stained-Glass Loom — Half-Plane Clipping + Lloyd Centroid Relaxation
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const W = 660, H = 480;

const PALETTES = {
  cathedral: ["#9f1239", "#1d4ed8", "#047857", "#b45309", "#6d28d9", "#0e7490", "#be123c", "#a16207"],
  seaglass:  ["#0f766e", "#0e7490", "#0369a1", "#15803d", "#3f6212", "#1d4ed8", "#0d9488", "#0284c7"],
  amber:     ["#9a3412", "#b45309", "#a16207", "#7c2d12", "#c2410c", "#92400e", "#d97706", "#78350f"]
};

let sites = [], iter = 0, lastShift = 0, palKey = "cathedral", autoRun = false;

function clipHP(poly, a, b, c) {
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const p1 = poly[i], p2 = poly[(i + 1) % poly.length];
    const d1 = a * p1[0] + b * p1[1] - c, d2 = a * p2[0] + b * p2[1] - c;
    if (d1 <= 1e-9) out.push(p1);
    if ((d1 <= 1e-9) !== (d2 <= 1e-9)) {
      const t = d1 / (d1 - d2);
      out.push([p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])]);
    }
  }
  return out;
}

function computeCells(pts) {
  return pts.map(([xi, yi], i) => {
    let poly = [[0, 0], [W, 0], [W, H], [0, H]];
    for (let j = 0; j < pts.length; j++) {
      if (i === j) continue;
      const [xj, yj] = pts[j];
      poly = clipHP(poly, xj - xi, yj - yi, 0.5 * (xj * xj + yj * yj - xi * xi - yi * yi));
      if (poly.length < 3) break;
    }
    return poly;
  });
}

function centroid(poly) {
  let a2 = 0, cx = 0, cy = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x0, y0] = poly[i], [x1, y1] = poly[(i + 1) % poly.length];
    const cr = x0 * y1 - x1 * y0;
    a2 += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr;
  }
  if (Math.abs(a2) < 1e-6) return poly[0];
  return [cx / (3 * a2), cy / (3 * a2)];
}

function relaxStep() {
  const cells = computeCells(sites);
  let totalShift = 0;
  sites = sites.map((s, i) => {
    if (cells[i].length < 3) return s;
    const c = centroid(cells[i]);
    totalShift += Math.hypot(c[0] - s[0], c[1] - s[1]);
    return c;
  });
  iter++;
  lastShift = totalShift / Math.max(1, sites.length);
  draw();
}

function draw() {
  if (!ctx) return;
  ctx.fillStyle = "#0e0d12";
  ctx.fillRect(0, 0, W, H);
  const cells = computeCells(sites);
  const pal = PALETTES[palKey];
  cells.forEach((poly, i) => {
    if (poly.length < 3) return;
    ctx.beginPath();
    poly.forEach((p, k) => (k === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
    ctx.closePath();
    ctx.fillStyle = pal[i % pal.length];
    ctx.fill();
    ctx.strokeStyle = "#18151c";
    ctx.lineWidth = 3.2;
    ctx.stroke();
  });
  ctx.fillStyle = "rgba(255, 251, 235, 0.72)";
  for (const [x, y] of sites) {
    ctx.beginPath(); ctx.arc(x, y, 2.2, 0, Math.PI * 2); ctx.fill();
  }
  document.getElementById("mSites").textContent = String(sites.length);
  document.getElementById("mIter").textContent = String(iter);
  document.getElementById("mShift").textContent = `${lastShift.toFixed(2)} px`;
}

function initSites(count) {
  sites = Array.from({ length: count }, () => [16 + Math.random() * (W - 32), 16 + Math.random() * (H - 32)]);
  iter = 0; lastShift = 0;
  draw();
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  document.getElementById("step").addEventListener("click", relaxStep);
  document.getElementById("reset").addEventListener("click", () => {
    autoRun = false;
    document.getElementById("btnAuto").setAttribute("aria-pressed", "false");
    document.getElementById("btnAuto").textContent = "Auto-Relax";
    initSites(Number(document.getElementById("slCount").value));
  });
  document.getElementById("btnAuto").addEventListener("click", e => {
    autoRun = !autoRun;
    e.target.setAttribute("aria-pressed", autoRun ? "true" : "false");
    e.target.textContent = autoRun ? "Stop Auto-Relax" : "Auto-Relax";
  });
  document.getElementById("slCount").addEventListener("input", e => {
    autoRun = false;
    document.getElementById("btnAuto").setAttribute("aria-pressed", "false");
    document.getElementById("btnAuto").textContent = "Auto-Relax";
    const n = Number(e.target.value);
    document.getElementById("vCount").textContent = String(n);
    initSites(n);
  });
  document.querySelectorAll("#palGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#palGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    palKey = btn.dataset.pal;
    draw();
  }));
  cv.addEventListener("click", e => {
    if (sites.length >= 80) return;
    const rect = cv.getBoundingClientRect();
    sites.push([((e.clientX - rect.left) / rect.width) * W, ((e.clientY - rect.top) / rect.height) * H]);
    draw();
  });

  initSites(36);
  let frame = 0;
  (function loop() {
    if (autoRun && ++frame % 8 === 0) {
      relaxStep();
      if (lastShift < 0.08) {
        autoRun = false;
        document.getElementById("btnAuto").setAttribute("aria-pressed", "false");
        document.getElementById("btnAuto").textContent = "Auto-Relax";
      }
    }
    requestAnimationFrame(loop);
  })();
}
