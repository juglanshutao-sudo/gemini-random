// Perceptron vs Pocket vs Adaline vs Logistic Regression — Live 4-Model Linear Boundary Workbench
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const W = 540, H = 440;

function makeData(kind) {
  const pts = [];
  let s = 17;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return (s / 4294967296) * 2 - 1; };
  for (let i = 0; i < 20; i++) {
    pts.push({ x: -0.45 + rnd() * 0.38, y: -0.35 + rnd() * 0.45, yLab: -1 });
    pts.push({ x: 0.45 + rnd() * 0.38, y: 0.35 + rnd() * 0.45, yLab: 1 });
  }
  if (kind === "noisy") {
    pts.push({ x: 0.25, y: 0.2, yLab: -1 }, { x: -0.2, y: -0.15, yLab: 1 }, { x: 0.1, y: 0.35, yLab: -1 });
  } else if (kind === "outlier") {
    pts.push({ x: -0.92, y: 0.88, yLab: 1 }, { x: -0.88, y: 0.82, yLab: 1 });
  }
  return pts;
}

function acc(w, pts) {
  let ok = 0;
  for (const p of pts) if ((w[0] * p.x + w[1] * p.y + w[2] >= 0 ? 1 : -1) === p.yLab) ok++;
  return ok / Math.max(1, pts.length);
}

function trainModels(pts) {
  // 1. Perceptron & 2. Pocket
  let wp = [0.1, 0.1, 0], wPok = [...wp], bestAcc = acc(wp, pts);
  for (let ep = 0; ep < 60; ep++) {
    for (const p of pts) {
      const pred = wp[0] * p.x + wp[1] * p.y + wp[2] >= 0 ? 1 : -1;
      if (pred !== p.yLab) {
        wp[0] += 0.15 * p.yLab * p.x; wp[1] += 0.15 * p.yLab * p.y; wp[2] += 0.15 * p.yLab;
        const a = acc(wp, pts);
        if (a > bestAcc) { bestAcc = a; wPok = [...wp]; }
      }
    }
  }
  // 3. Adaline (MSE gradient descent)
  let wa = [0.1, 0.1, 0];
  for (let ep = 0; ep < 120; ep++) {
    let g0 = 0, g1 = 0, g2 = 0;
    for (const p of pts) {
      const err = (wa[0] * p.x + wa[1] * p.y + wa[2]) - p.yLab;
      g0 += err * p.x; g1 += err * p.y; g2 += err;
    }
    wa[0] -= (0.08 / pts.length) * g0; wa[1] -= (0.08 / pts.length) * g1; wa[2] -= (0.08 / pts.length) * g2;
  }
  // 4. Logistic Regression (cross-entropy)
  let wl = [0.1, 0.1, 0];
  for (let ep = 0; ep < 220; ep++) {
    let g0 = 0, g1 = 0, g2 = 0;
    for (const p of pts) {
      const z = Math.max(-15, Math.min(15, wl[0] * p.x + wl[1] * p.y + wl[2]));
      const sig = 1 / (1 + Math.exp(-z));
      const t = p.yLab === 1 ? 1 : 0;
      const err = sig - t;
      g0 += err * p.x; g1 += err * p.y; g2 += err;
    }
    wl[0] -= (0.6 / pts.length) * g0; wl[1] -= (0.6 / pts.length) * g1; wl[2] -= (0.6 / pts.length) * g2;
  }
  return [
    { name: "Perceptron", w: wp, color: "#0f766e", dash: [6, 4] },
    { name: "Pocket",     w: wPok, color: "#b45309", dash: [] },
    { name: "Adaline",    w: wa, color: "#7c3aed", dash: [3, 3] },
    { name: "Logistic",   w: wl, color: "#0f172a", dash: [] }
  ];
}

let dsKind = "sep", points = makeData("sep"), addSign = 1;

function draw() {
  if (!ctx) return;
  const models = trainModels(points);
  ctx.fillStyle = "#fbfcfe";
  ctx.fillRect(0, 0, W, H);
  // Axes
  ctx.strokeStyle = "rgba(15, 23, 42, 0.12)"; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(W / 2, 0); ctx.lineTo(W / 2, H); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke();

  const toPx = (x, y) => [((x + 1) / 2) * W, ((1 - y) / 2) * H];
  for (const m of models) {
    const [w0, w1, b] = m.w;
    if (Math.hypot(w0, w1) < 1e-6) continue;
    ctx.strokeStyle = m.color; ctx.lineWidth = 2.2; ctx.setLineDash(m.dash);
    ctx.beginPath();
    if (Math.abs(w1) > Math.abs(w0)) {
      const yL = (-b - w0 * -1.2) / w1, yR = (-b - w0 * 1.2) / w1;
      const p1 = toPx(-1.2, yL), p2 = toPx(1.2, yR);
      ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]);
    } else {
      const xB = (-b - w1 * -1.2) / w0, xT = (-b - w1 * 1.2) / w0;
      const p1 = toPx(xB, -1.2), p2 = toPx(xT, 1.2);
      ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]);
    }
    ctx.stroke();
    ctx.setLineDash([]);
  }

  for (const p of points) {
    const [px, py] = toPx(p.x, p.y);
    ctx.fillStyle = p.yLab === 1 ? "#be123c" : "#1d4ed8";
    ctx.beginPath(); ctx.arc(px, py, 5.8, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.8; ctx.stroke();
  }

  const tbody = document.getElementById("accBody");
  tbody.innerHTML = models.map(m => `<tr><td><span class="sw" style="background:${m.color}"></span>${m.name}</td><td>${Math.round(acc(m.w, points) * 100)}%</td></tr>`).join("");
}

if (cv) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = W * dpr; cv.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  document.querySelectorAll("#dsGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#dsGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    dsKind = btn.dataset.ds;
    points = makeData(dsKind);
    draw();
  }));
  document.getElementById("btnSign").addEventListener("click", e => {
    addSign = -addSign;
    e.target.textContent = addSign === 1 ? "Click Adds: +1 (Crimson)" : "Click Adds: −1 (Cobalt)";
    e.target.setAttribute("aria-pressed", addSign === -1 ? "true" : "false");
  });
  document.getElementById("btnReset").addEventListener("click", () => { points = makeData(dsKind); draw(); });
  cv.addEventListener("click", e => {
    const r = cv.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width) * 2 - 1;
    const y = 1 - ((e.clientY - r.top) / r.height) * 2;
    points.push({ x, y, yLab: addSign });
    draw();
  });
  draw();
}
