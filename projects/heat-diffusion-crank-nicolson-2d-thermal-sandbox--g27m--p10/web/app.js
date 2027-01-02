const N = 48;
let grid = Array.from({ length: N }, () => new Float64Array(N));

function resetGrid() {
  for (let y = 0; y < N; y++) grid[y].fill(0);
  for (let y = 18; y < 30; y++) {
    for (let x = 18; x < 30; x++) grid[y][x] = 100.0;
  }
}

function thomas(a, b, c, d) {
  const n = b.length;
  const cp = new Float64Array(n);
  const dp = new Float64Array(n);
  const x = new Float64Array(n);
  cp[0] = n > 1 ? c[0] / b[0] : 0;
  dp[0] = d[0] / b[0];
  for (let i = 1; i < n; i++) {
    const den = b[i] - a[i] * cp[i - 1];
    cp[i] = i < n - 1 ? c[i] / den : 0;
    dp[i] = (d[i] - a[i] * dp[i - 1]) / den;
  }
  x[n - 1] = dp[n - 1];
  for (let i = n - 2; i >= 0; i--) x[i] = dp[i] - cp[i] * x[i + 1];
  return x;
}

function stepFTCS(alpha, dt) {
  const r = alpha * dt;
  const next = Array.from({ length: N }, (_, y) => new Float64Array(grid[y]));
  for (let y = 1; y < N - 1; y++) {
    for (let x = 1; x < N - 1; x++) {
      next[y][x] = grid[y][x] + r * (grid[y + 1][x] + grid[y - 1][x] + grid[y][x + 1] + grid[y][x - 1] - 4 * grid[y][x]);
    }
  }
  grid = next;
}

function stepADI(alpha, dt) {
  const r = 0.5 * alpha * dt;
  const m = N - 2;
  const a = new Float64Array(m).fill(-r);
  const b = new Float64Array(m).fill(1 + 2 * r);
  const c = new Float64Array(m).fill(-r);
  a[0] = 0;
  c[m - 1] = 0;
  const half = Array.from({ length: N }, (_, y) => new Float64Array(grid[y]));
  for (let y = 1; y < N - 1; y++) {
    const rhs = new Float64Array(m);
    for (let i = 0; i < m; i++) {
      rhs[i] = grid[y][i + 1] + r * (grid[y + 1][i + 1] - 2 * grid[y][i + 1] + grid[y - 1][i + 1]);
    }
    rhs[0] += r * grid[y][0];
    rhs[m - 1] += r * grid[y][N - 1];
    const sol = thomas(a, b, c, rhs);
    for (let i = 0; i < m; i++) half[y][i + 1] = sol[i];
  }
  const next = Array.from({ length: N }, (_, y) => new Float64Array(half[y]));
  for (let x = 1; x < N - 1; x++) {
    const rhs = new Float64Array(m);
    for (let i = 0; i < m; i++) {
      rhs[i] = half[i + 1][x] + r * (half[i + 1][x + 1] - 2 * half[i + 1][x] + half[i + 1][x - 1]);
    }
    rhs[0] += r * half[0][x];
    rhs[m - 1] += r * half[N - 1][x];
    const sol = thomas(a, b, c, rhs);
    for (let i = 0; i < m; i++) next[i + 1][x] = sol[i];
  }
  grid = next;
}

function thermalColor(temp) {
  const v = Math.max(0, Math.min(1, temp / 100.0));
  // Magma-inspired FLIR ramp: #111317 -> #9A3412 -> #F97316 -> #FDE047 -> #FEFCE8
  if (v < 0.25) {
    const t = v / 0.25;
    return [
      Math.round(17 + (154 - 17) * t),
      Math.round(19 + (52 - 19) * t),
      Math.round(23 + (18 - 23) * t)
    ];
  }
  if (v < 0.55) {
    const t = (v - 0.25) / 0.3;
    return [
      Math.round(154 + (249 - 154) * t),
      Math.round(52 + (115 - 52) * t),
      Math.round(18 + (22 - 18) * t)
    ];
  }
  if (v < 0.85) {
    const t = (v - 0.55) / 0.3;
    return [
      Math.round(249 + (253 - 249) * t),
      Math.round(115 + (224 - 115) * t),
      Math.round(22 + (71 - 22) * t)
    ];
  }
  const t = (v - 0.85) / 0.15;
  return [
    Math.round(253 + (254 - 253) * t),
    Math.round(224 + (252 - 224) * t),
    Math.round(71 + (232 - 71) * t)
  ];
}

if (typeof document !== "undefined") {
  const canvas = document.getElementById("heatCanvas");
  const ctx = canvas.getContext("2d");
  const solverEl = document.getElementById("solver");
  const dtEl = document.getElementById("dt");
  const alphaEl = document.getElementById("alpha");
  const dtValEl = document.getElementById("dtVal");
  const alphaValEl = document.getElementById("alphaVal");
  const badge = document.getElementById("cflBadge");
  const tMaxEl = document.getElementById("tMax");
  const tMeanEl = document.getElementById("tMean");
  const tProbeEl = document.getElementById("tProbe");
  const tStepEl = document.getElementById("tStep");
  const modeHotBtn = document.getElementById("modeHot");
  const modeColdBtn = document.getElementById("modeCold");
  const toggleRunBtn = document.getElementById("toggleRun");

  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let running = !reducedMotion;
  let probeMode = "hot";
  let stepCount = 0;
  let hoverCell = null;
  let rafId = null;

  resetGrid();
  toggleRunBtn.textContent = running ? "Pause" : "Resume";

  function setProbeMode(mode) {
    probeMode = mode;
    const isHot = mode === "hot";
    modeHotBtn.classList.toggle("is-active", isHot);
    modeHotBtn.setAttribute("aria-pressed", String(isHot));
    modeColdBtn.classList.toggle("is-active", !isHot);
    modeColdBtn.setAttribute("aria-pressed", String(!isHot));
  }

  modeHotBtn.addEventListener("click", () => setProbeMode("hot"));
  modeColdBtn.addEventListener("click", () => setProbeMode("cold"));

  function paintAt(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const gx = Math.floor(((clientX - rect.left) / rect.width) * N);
    const gy = Math.floor(((clientY - rect.top) / rect.height) * N);
    if (gx > 0 && gx < N - 1 && gy > 0 && gy < N - 1) {
      const target = probeMode === "hot" ? 100.0 : 0.0;
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const nx = gx + dx;
          const ny = gy + dy;
          if (nx > 0 && nx < N - 1 && ny > 0 && ny < N - 1) {
            grid[ny][nx] = target;
          }
        }
      }
      hoverCell = { x: gx, y: gy };
      renderField();
    }
  }

  let painting = false;
  canvas.addEventListener("pointerdown", (e) => {
    painting = true;
    canvas.setPointerCapture(e.pointerId);
    paintAt(e.clientX, e.clientY);
  });
  canvas.addEventListener("pointermove", (e) => {
    const rect = canvas.getBoundingClientRect();
    const gx = Math.floor(((e.clientX - rect.left) / rect.width) * N);
    const gy = Math.floor(((e.clientY - rect.top) / rect.height) * N);
    if (gx >= 0 && gx < N && gy >= 0 && gy < N) {
      hoverCell = { x: gx, y: gy };
      tProbeEl.textContent = `${grid[gy][gx].toFixed(1)}°`;
    }
    if (painting) paintAt(e.clientX, e.clientY);
  });
  function stopPaint() {
    painting = false;
  }
  canvas.addEventListener("pointerup", stopPaint);
  canvas.addEventListener("pointercancel", stopPaint);
  canvas.addEventListener("pointerleave", () => {
    hoverCell = null;
    tProbeEl.textContent = "—";
  });

  function renderField() {
    const cell = canvas.width / N;
    let maxT = -Infinity;
    let sumT = 0;

    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const val = grid[y][x];
        if (Number.isFinite(val)) {
          if (val > maxT) maxT = val;
          sumT += val;
        }
        const [r, g, b] = thermalColor(val);
        ctx.fillStyle = `rgb(${r},${g},${b})`;
        ctx.fillRect(x * cell, y * cell, cell + 0.4, cell + 0.4);
      }
    }

    if (hoverCell) {
      ctx.strokeStyle = probeMode === "hot" ? "#FDE047" : "#38BDF8";
      ctx.lineWidth = 1.4;
      ctx.strokeRect(hoverCell.x * cell - 1, hoverCell.y * cell - 1, cell + 2, cell + 2);
      tProbeEl.textContent = `${grid[hoverCell.y][hoverCell.x].toFixed(1)}°`;
    }

    tMaxEl.textContent = Number.isFinite(maxT) ? `${maxT.toFixed(1)}°` : "NaN";
    tMeanEl.textContent = Number.isFinite(sumT) ? `${(sumT / (N * N)).toFixed(1)}°` : "NaN";
    tStepEl.textContent = String(stepCount);
  }

  function updateStatus() {
    const dt = parseFloat(dtEl.value);
    const alpha = parseFloat(alphaEl.value);
    dtValEl.textContent = dt.toFixed(2);
    alphaValEl.textContent = alpha.toFixed(1);
    const r = alpha * dt;
    const unstable = r > 0.25 && solverEl.value === "ftcs";
    badge.textContent = `r = ${r.toFixed(2)} ${unstable ? "(CFL UNSTABLE!)" : "(Stable)"}`;
    badge.classList.toggle("is-unstable", unstable);
  }

  function stopLoop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function loop() {
    if (!running) {
      rafId = null;
      return;
    }
    const dt = parseFloat(dtEl.value);
    const alpha = parseFloat(alphaEl.value);
    updateStatus();
    if (solverEl.value === "adi") stepADI(alpha, dt);
    else stepFTCS(alpha, dt);
    stepCount++;
    renderField();
    rafId = requestAnimationFrame(loop);
  }

  function startLoop() {
    stopLoop();
    if (running) rafId = requestAnimationFrame(loop);
  }

  toggleRunBtn.addEventListener("click", () => {
    running = !running;
    toggleRunBtn.textContent = running ? "Pause" : "Resume";
    if (running) startLoop();
    else stopLoop();
  });

  document.getElementById("resetBtn").addEventListener("click", () => {
    resetGrid();
    stepCount = 0;
    renderField();
  });

  solverEl.addEventListener("change", updateStatus);
  dtEl.addEventListener("input", updateStatus);
  alphaEl.addEventListener("input", updateStatus);

  updateStatus();
  renderField();
  startLoop();
}
