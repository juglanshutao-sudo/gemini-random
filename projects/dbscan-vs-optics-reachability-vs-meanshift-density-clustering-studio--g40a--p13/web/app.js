const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const reachCv = document.getElementById("reachCv");
const rCtx = reachCv.getContext("2d");

const algoEl = document.getElementById("algo");
const radEl = document.getElementById("rad");
const radLabel = document.getElementById("radLabel");
const radVal = document.getElementById("radVal");
const minPtsEl = document.getElementById("minPts");
const minPtsVal = document.getElementById("minPtsVal");
const statPoints = document.getElementById("statPoints");
const statClusters = document.getElementById("statClusters");
const statNoise = document.getElementById("statNoise");
const statRadius = document.getElementById("statRadius");
const reachMeta = document.getElementById("reachMeta");
const methodNote = document.getElementById("methodNote");
const canvasMeta = document.getElementById("canvasMeta");
const resetBtn = document.getElementById("resetBtn");
const undoBtn = document.getElementById("undoBtn");
const presetButtons = Array.from(document.querySelectorAll(".btn-preset"));

const LOGICAL_W = 600;
const LOGICAL_H = 380;
const REACH_W = 600;
const REACH_H = 148;

// Okabe-Ito-inspired categorical palette tuned for crisp contrast on alabaster/white
const palette = ["#0072B2", "#D55E00", "#009E73", "#8E4B8A", "#B4690E", "#0E7490"];
const NOISE_COLOR = "#64748B";

let activePreset = "rings";
let pts = [];
let hoverPt = null;

function buildPreset(name) {
  const out = [];
  if (name === "rings") {
    // Original double-ring geometry scaled gently into 600x380 frame
    for (let i = 0; i < 60; i++) {
      const a = i * 0.11;
      out.push([190 + Math.cos(a) * 65 + (i % 5) * 2, 190 + Math.sin(a) * 65 + (i % 3) * 2]);
    }
    for (let i = 0; i < 60; i++) {
      const a = i * 0.11;
      out.push([395 + Math.cos(a) * 45 + (i % 4) * 2, 190 + Math.sin(a) * 45 + (i % 3) * 2]);
    }
  } else if (name === "moons") {
    for (let i = 0; i < 55; i++) {
      const t = (i / 54) * Math.PI;
      out.push([230 + Math.cos(t) * 110 + ((i * 7) % 9) - 4, 215 - Math.sin(t) * 105 + ((i * 5) % 7) - 3]);
    }
    for (let i = 0; i < 55; i++) {
      const t = (i / 54) * Math.PI;
      out.push([345 + Math.cos(t) * 110 + ((i * 3) % 9) - 4, 165 + Math.sin(t) * 105 + ((i * 11) % 7) - 3]);
    }
    out.push([82, 84], [520, 300], [505, 68], [96, 315]);
  } else {
    // Multi-density clusters with outliers
    for (let i = 0; i < 42; i++) {
      const a = i * 2.399;
      const r = Math.sqrt(i / 42) * 32;
      out.push([145 + Math.cos(a) * r, 190 + Math.sin(a) * r]);
    }
    for (let i = 0; i < 42; i++) {
      const a = i * 2.399;
      const r = Math.sqrt(i / 42) * 62;
      out.push([320 + Math.cos(a) * r, 165 + Math.sin(a) * r]);
    }
    for (let i = 0; i < 36; i++) {
      const a = i * 2.399;
      const r = Math.sqrt(i / 36) * 44;
      out.push([480 + Math.cos(a) * r, 235 + Math.sin(a) * r]);
    }
    out.push([110, 312], [490, 74], [240, 326]);
  }
  return out;
}

function dist(a, b) {
  return Math.hypot(a[0] - b[0], a[1] - b[1]);
}

function runDBSCAN(eps, minPts) {
  const n = pts.length;
  const labels = Array(n).fill(-2);
  let cid = 0;
  for (let i = 0; i < n; i++) {
    if (labels[i] !== -2) continue;
    const nbrs = [];
    for (let j = 0; j < n; j++) if (dist(pts[i], pts[j]) <= eps) nbrs.push(j);
    if (nbrs.length < minPts) {
      labels[i] = -1;
      continue;
    }
    labels[i] = cid;
    for (let k = 0; k < nbrs.length; k++) {
      const q = nbrs[k];
      if (labels[q] === -1) labels[q] = cid;
      if (labels[q] !== -2) continue;
      labels[q] = cid;
      const qn = [];
      for (let j = 0; j < n; j++) if (dist(pts[q], pts[j]) <= eps) qn.push(j);
      if (qn.length >= minPts) nbrs.push(...qn);
    }
    cid++;
  }
  return labels;
}

function runOPTICS(eps, minPts) {
  const n = pts.length;
  const proc = Array(n).fill(false);
  const reach = Array(n).fill(Infinity);
  const labels = Array(n).fill(-1);
  const order = [];
  let cid = 0;
  for (let i = 0; i < n; i++) {
    if (proc[i]) continue;
    const seeds = [i];
    let inCluster = false;
    while (seeds.length) {
      seeds.sort((a, b) => reach[a] - reach[b]);
      const p = seeds.shift();
      if (proc[p]) continue;
      proc[p] = true;
      order.push(p);
      const ds = pts.map((q) => dist(pts[p], q)).filter((d) => d <= eps).sort((a, b) => a - b);
      const cd = ds.length >= minPts ? ds[minPts - 1] : Infinity;
      if (reach[p] <= eps * 0.7 || cd < Infinity) {
        labels[p] = cid;
        inCluster = true;
      }
      if (cd < Infinity) {
        for (let q = 0; q < n; q++) {
          if (!proc[q]) {
            const d = dist(pts[p], pts[q]);
            if (d <= eps) {
              const nr = Math.max(cd, d);
              if (nr < reach[q]) {
                reach[q] = nr;
                if (!seeds.includes(q)) seeds.push(q);
              }
            }
          }
        }
      }
    }
    if (inCluster) cid++;
  }
  return { labels, reach, order };
}

function runMeanShift(bw) {
  const cur = pts.map((p) => [p[0], p[1]]);
  const inv = 1 / (2 * bw * bw);
  for (let it = 0; it < 15; it++) {
    for (let i = 0; i < cur.length; i++) {
      let sx = 0, sy = 0, sw = 0;
      for (let j = 0; j < pts.length; j++) {
        const dx = cur[i][0] - pts[j][0];
        const dy = cur[i][1] - pts[j][1];
        const w = Math.exp(-(dx * dx + dy * dy) * inv);
        sx += w * pts[j][0];
        sy += w * pts[j][1];
        sw += w;
      }
      cur[i][0] = sx / sw;
      cur[i][1] = sy / sw;
    }
  }
  const modes = [];
  const labels = [];
  for (const p of cur) {
    let f = -1;
    for (let k = 0; k < modes.length; k++) {
      if (dist(p, modes[k]) < bw * 0.5) { f = k; break; }
    }
    if (f === -1) { modes.push(p); f = modes.length - 1; }
    labels.push(f);
  }
  return { labels, modes };
}

function drawGraticule(c, w, h, step) {
  c.strokeStyle = "#E8EEF5";
  c.lineWidth = 1;
  c.beginPath();
  for (let x = step; x < w; x += step) {
    c.moveTo(x + 0.5, 0);
    c.lineTo(x + 0.5, h);
  }
  for (let y = step; y < h; y += step) {
    c.moveTo(0, y + 0.5);
    c.lineTo(w, y + 0.5);
  }
  c.stroke();
}

function drawReachability(optics, eps) {
  rCtx.clearRect(0, 0, REACH_W, REACH_H);
  rCtx.fillStyle = "#FFFFFF";
  rCtx.fillRect(0, 0, REACH_W, REACH_H);

  const padL = 40, padR = 14, padT = 14, padB = 24;
  const plotW = REACH_W - padL - padR;
  const plotH = REACH_H - padT - padB;

  const maxCap = Math.max(eps * 1.15, 25);
  const { order, reach, labels } = optics;

  // Axes
  rCtx.strokeStyle = "#CBD5E1";
  rCtx.lineWidth = 1;
  rCtx.beginPath();
  rCtx.moveTo(padL, padT);
  rCtx.lineTo(padL, padT + plotH);
  rCtx.lineTo(padL + plotW, padT + plotH);
  rCtx.stroke();

  // Y labels
  rCtx.fillStyle = "#475569";
  rCtx.font = "11px ui-monospace, Menlo, monospace";
  rCtx.textAlign = "right";
  rCtx.textBaseline = "middle";
  rCtx.fillText(Math.round(maxCap).toString(), padL - 6, padT + 4);
  rCtx.fillText("0", padL - 6, padT + plotH);

  // Bars
  const bw = Math.max(1.5, plotW / Math.max(order.length, 1));
  order.forEach((ptIdx, pos) => {
    const r = Number.isFinite(reach[ptIdx]) ? Math.min(reach[ptIdx], maxCap) : maxCap;
    const bh = (r / maxCap) * plotH;
    const x = padL + pos * bw;
    const y = padT + plotH - bh;
    const lbl = labels[ptIdx];
    rCtx.fillStyle = lbl < 0 ? NOISE_COLOR : palette[lbl % palette.length];
    rCtx.globalAlpha = Number.isFinite(reach[ptIdx]) ? 0.9 : 0.3;
    rCtx.fillRect(x, y, Math.max(1, bw - 0.8), bh);
  });
  rCtx.globalAlpha = 1;

  // Cutoff line at eps * 0.7
  const cut = eps * 0.7;
  const cutY = padT + plotH - (Math.min(cut, maxCap) / maxCap) * plotH;
  rCtx.strokeStyle = "#0F4C81";
  rCtx.lineWidth = 1.5;
  rCtx.setLineDash([4, 3]);
  rCtx.beginPath();
  rCtx.moveTo(padL, cutY);
  rCtx.lineTo(padL + plotW, cutY);
  rCtx.stroke();
  rCtx.setLineDash([]);

  rCtx.fillStyle = "#0F4C81";
  rCtx.textAlign = "left";
  rCtx.textBaseline = "bottom";
  rCtx.fillText(`cutoff ${cut.toFixed(1)} px`, padL + 6, Math.max(padT + 12, cutY - 3));

  rCtx.fillStyle = "#475569";
  rCtx.textAlign = "center";
  rCtx.textBaseline = "top";
  rCtx.fillText("OPTICS Visit Order (n = " + order.length + ")", padL + plotW / 2, padT + plotH + 7);
}

function draw() {
  const r = Number(radEl.value);
  const minPts = Number(minPtsEl.value);
  const algo = algoEl.value;
  const opticsEps = r * 1.4;

  radVal.textContent = `${r} px`;
  minPtsVal.textContent = String(minPts);
  radLabel.textContent = algo === "meanshift" ? "Bandwidth (h)" : "Radius (eps)";

  const opticsResult = runOPTICS(opticsEps, minPts);
  let labels = [];
  let modes = [];

  if (algo === "dbscan") {
    labels = runDBSCAN(r, minPts);
    statRadius.textContent = `${r} px`;
    methodNote.textContent = "DBSCAN expands connected core neighborhoods where at least MinPts fall within eps.";
  } else if (algo === "optics") {
    labels = opticsResult.labels;
    statRadius.textContent = `${opticsEps.toFixed(0)} px`;
    methodNote.textContent = "OPTICS orders points by reachability distance (eps = radius × 1.4) to reveal nested density valleys.";
  } else {
    const ms = runMeanShift(r);
    labels = ms.labels;
    modes = ms.modes;
    statRadius.textContent = `${r} px`;
    methodNote.textContent = "Mean-Shift iteratively shifts points up a Gaussian density kernel (15 iterations) toward stationary modes.";
  }

  reachMeta.textContent = `Cutoff: ${(opticsEps * 0.7).toFixed(1)} px (eps ${opticsEps.toFixed(0)})`;

  // Spatial plot
  ctx.clearRect(0, 0, LOGICAL_W, LOGICAL_H);
  ctx.fillStyle = "#FFFFFF";
  ctx.fillRect(0, 0, LOGICAL_W, LOGICAL_H);
  drawGraticule(ctx, LOGICAL_W, LOGICAL_H, 40);

  // Axis frame marks
  ctx.fillStyle = "#64748B";
  ctx.font = "10px ui-monospace, Menlo, monospace";
  ctx.textAlign = "left";
  ctx.textBaseline = "top";
  for (let x = 80; x < LOGICAL_W; x += 80) {
    ctx.fillText(String(x), x + 3, 4);
  }

  // Hover radius halo
  if (hoverPt) {
    const activeR = algo === "optics" ? opticsEps : r;
    ctx.strokeStyle = "rgba(15, 76, 129, 0.35)";
    ctx.fillStyle = "rgba(15, 76, 129, 0.06)";
    ctx.lineWidth = 1.25;
    ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.arc(hoverPt[0], hoverPt[1], activeR, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Points
  pts.forEach((p, i) => {
    const lbl = labels[i];
    const c = lbl < 0 ? NOISE_COLOR : palette[lbl % palette.length];
    ctx.fillStyle = c;
    ctx.beginPath();
    ctx.arc(p[0], p[1], 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#FFFFFF";
    ctx.lineWidth = 1.2;
    ctx.stroke();
  });

  // Mean-Shift mode crosshairs
  if (algo === "meanshift" && modes.length) {
    modes.forEach((m, i) => {
      const c = palette[i % palette.length];
      ctx.strokeStyle = "#141C2B";
      ctx.fillStyle = c;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(m[0], m[1], 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    });
  }

  // Reachability profile
  drawReachability(opticsResult, opticsEps);

  // Metrics
  const uniqueClusters = new Set(labels.filter((l) => l >= 0)).size;
  const noiseCount = labels.filter((l) => l < 0).length;
  statPoints.textContent = String(pts.length);
  statClusters.textContent = String(uniqueClusters);
  statNoise.textContent = String(noiseCount);
}

function getCanvasCoords(e) {
  const rect = cv.getBoundingClientRect();
  return [
    (e.clientX - rect.left) * (LOGICAL_W / rect.width),
    (e.clientY - rect.top) * (LOGICAL_H / rect.height),
  ];
}

cv.addEventListener("click", (e) => {
  const [x, y] = getCanvasCoords(e);
  pts.push([x, y]);
  canvasMeta.textContent = `Added point (${Math.round(x)}, ${Math.round(y)})`;
  draw();
});

cv.addEventListener("mousemove", (e) => {
  hoverPt = getCanvasCoords(e);
  draw();
});

cv.addEventListener("mouseleave", () => {
  hoverPt = null;
  draw();
});

presetButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    activePreset = btn.dataset.preset;
    presetButtons.forEach((b) => b.classList.toggle("is-active", b === btn));
    pts = buildPreset(activePreset);
    canvasMeta.textContent = "Click canvas to add a point";
    draw();
  });
});

resetBtn.addEventListener("click", () => {
  pts = buildPreset(activePreset);
  canvasMeta.textContent = "Dataset reset";
  draw();
});

undoBtn.addEventListener("click", () => {
  if (pts.length > 1) {
    pts.pop();
    canvasMeta.textContent = "Removed last point";
    draw();
  }
});

algoEl.addEventListener("change", draw);
radEl.addEventListener("input", draw);
minPtsEl.addEventListener("input", draw);

pts = buildPreset(activePreset);
draw();
