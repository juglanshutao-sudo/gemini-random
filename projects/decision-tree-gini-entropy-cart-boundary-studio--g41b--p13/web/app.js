// CART Decision Tree Boundary Studio — Gini & Entropy Impurity Interactive Classifier
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const W = 600, H = 440;

function makeDataset(kind) {
  const pts = [];
  let s = 42;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = 0; i < 48; i++) {
    const x = 0.08 + rnd() * 0.84, y = 0.08 + rnd() * 0.84;
    let c = 0;
    if (kind === "xor") c = (x < 0.5) === (y < 0.5) ? 0 : 1;
    else if (kind === "diag") c = x + y > 1.0 ? 1 : 0;
    else c = Math.hypot(x - 0.5, y - 0.5) < 0.28 ? 1 : 0;
    pts.push({ x, y, c });
  }
  return pts;
}

function impurity(counts, crit) {
  const n = counts[0] + counts[1];
  if (!n) return 0;
  const p0 = counts[0] / n, p1 = counts[1] / n;
  if (crit === "entropy") return -(p0 > 0 ? p0 * Math.log2(p0) : 0) - (p1 > 0 ? p1 * Math.log2(p1) : 0);
  return 1 - p0 * p0 - p1 * p1;
}

function buildTree(pts, depth, maxD, crit) {
  const counts = [0, 0];
  for (const p of pts) counts[p.c]++;
  const pred = counts[1] > counts[0] ? 1 : 0;
  if (depth >= maxD || counts[0] === 0 || counts[1] === 0 || pts.length < 3) return { leaf: true, pred };
  const baseImp = impurity(counts, crit);
  let bestGain = 1e-6, best = null;
  for (const feat of ["x", "y"]) {
    const vals = [...new Set(pts.map(p => p[feat]))].sort((a, b) => a - b);
    for (let i = 0; i < vals.length - 1; i++) {
      const thr = 0.5 * (vals[i] + vals[i + 1]);
      const lc = [0, 0], rc = [0, 0];
      for (const p of pts) (p[feat] <= thr ? lc : rc)[p.c]++;
      const ln = lc[0] + lc[1], rn = rc[0] + rc[1];
      if (!ln || !rn) continue;
      const gain = baseImp - (ln / pts.length) * impurity(lc, crit) - (rn / pts.length) * impurity(rc, crit);
      if (gain > bestGain) { bestGain = gain; best = { feat, thr }; }
    }
  }
  if (!best) return { leaf: true, pred };
  const left = pts.filter(p => p[best.feat] <= best.thr);
  const right = pts.filter(p => p[best.feat] > best.thr);
  return { leaf: false, feat: best.feat, thr: best.thr, left: buildTree(left, depth + 1, maxD, crit), right: buildTree(right, depth + 1, maxD, crit) };
}

function predict(node, x, y) {
  while (!node.leaf) node = (node.feat === "x" ? x : y) <= node.thr ? node.left : node.right;
  return node.pred;
}

function countLeaves(node) { return node.leaf ? 1 : countLeaves(node.left) + countLeaves(node.right); }

let dsKind = "xor", points = makeDataset("xor"), addClass = 0;

function draw() {
  if (!ctx) return;
  const maxD = Number(document.getElementById("depth").value);
  const crit = document.getElementById("crit").value;
  const tree = buildTree(points, 0, maxD, crit);

  // Fill decision regions
  const step = 6;
  for (let py = 0; py < H; py += step) {
    for (let px = 0; px < W; px += step) {
      const cls = predict(tree, (px + 3) / W, (py + 3) / H);
      ctx.fillStyle = cls === 0 ? "#dcfce7" : "#ffe4e6";
      ctx.fillRect(px, py, step, step);
    }
  }

  // Draw split lines recursively
  function drawSplits(node, x0, x1, y0, y1) {
    if (node.leaf) return;
    ctx.strokeStyle = "rgba(27, 36, 32, 0.65)";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    if (node.feat === "x") {
      const sx = node.thr * W;
      ctx.moveTo(sx, y0 * H); ctx.lineTo(sx, y1 * H); ctx.stroke();
      drawSplits(node.left, x0, node.thr, y0, y1);
      drawSplits(node.right, node.thr, x1, y0, y1);
    } else {
      const sy = node.thr * H;
      ctx.moveTo(x0 * W, sy); ctx.lineTo(x1 * W, sy); ctx.stroke();
      drawSplits(node.left, x0, x1, y0, node.thr);
      drawSplits(node.right, x0, x1, node.thr, y1);
    }
  }
  drawSplits(tree, 0, 1, 0, 1);

  let ok = 0;
  for (const p of points) {
    if (predict(tree, p.x, p.y) === p.c) ok++;
    ctx.fillStyle = p.c === 0 ? "#14532d" : "#9f1239";
    ctx.beginPath(); ctx.arc(p.x * W, p.y * H, 6, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 2; ctx.stroke();
  }
  document.getElementById("mAcc").textContent = `${Math.round((ok / Math.max(1, points.length)) * 100)}%`;
  document.getElementById("mLeaves").textContent = String(countLeaves(tree));
  document.getElementById("mCrit").textContent = crit === "gini" ? "Gini" : "Entropy";
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  document.querySelectorAll("#dsGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#dsGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    dsKind = btn.dataset.ds;
    points = makeDataset(dsKind);
    draw();
  }));
  document.getElementById("crit").addEventListener("change", draw);
  document.getElementById("depth").addEventListener("input", e => { document.getElementById("vDepth").textContent = e.target.value; draw(); });
  document.getElementById("btnCls").addEventListener("click", e => {
    addClass = 1 - addClass;
    e.target.textContent = addClass === 0 ? "Add Class: Forest (A)" : "Add Class: Berry (B)";
    e.target.setAttribute("aria-pressed", addClass === 1 ? "true" : "false");
  });
  document.getElementById("btnReset").addEventListener("click", () => { points = makeDataset(dsKind); draw(); });
  cv.addEventListener("click", e => {
    const rect = cv.getBoundingClientRect();
    const x = Math.max(0.02, Math.min(0.98, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0.02, Math.min(0.98, (e.clientY - rect.top) / rect.height));
    points.push({ x, y, c: addClass });
    draw();
  });
  draw();
}
