const PRESETS = {
  coral: { f: 0.0545, k: 0.0620 },
  mitosis: { f: 0.0367, k: 0.0649 },
  labyrinth: { f: 0.0290, k: 0.0570 },
  spots: { f: 0.0300, k: 0.0620 }
};

const N = 128;
let U = new Float32Array(N * N);
let V = new Float32Array(N * N);
let U2 = new Float32Array(N * N);
let V2 = new Float32Array(N * N);
let running = true;
let params = PRESETS.coral;
let stepCount = 0;
let rafId = null;

function syncHiDPI(canvas, logicalW, logicalH) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(logicalW * dpr);
  canvas.height = Math.round(logicalH * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return ctx;
}

function resetGrid() {
  U.fill(1.0);
  V.fill(0.0);
  stepCount = 0;
  for (let y = N / 2 - 6; y < N / 2 + 6; y++) {
    for (let x = N / 2 - 6; x < N / 2 + 6; x++) {
      U[y * N + x] = 0.5;
      V[y * N + x] = 0.25;
    }
  }
}

function seedAt(gx, gy, radius = 4) {
  for (let dy = -radius; dy <= radius; dy++) {
    for (let dx = -radius; dx <= radius; dx++) {
      if (dx * dx + dy * dy > radius * radius) continue;
      const x = (gx + dx + N) % N;
      const y = (gy + dy + N) % N;
      const i = y * N + x;
      U[i] = 0.48;
      V[i] = 0.28;
    }
  }
}

function stepSim() {
  const { f, k } = params;
  for (let y = 0; y < N; y++) {
    const ym = ((y - 1 + N) % N) * N;
    const y0 = y * N;
    const yp = ((y + 1) % N) * N;
    for (let x = 0; x < N; x++) {
      const xm = (x - 1 + N) % N;
      const xp = (x + 1) % N;
      const i = y0 + x;
      const lu = 0.2 * (U[y0 + xm] + U[y0 + xp] + U[ym + x] + U[yp + x]) +
                 0.05 * (U[ym + xm] + U[ym + xp] + U[yp + xm] + U[yp + xp]) - U[i];
      const lv = 0.2 * (V[y0 + xm] + V[y0 + xp] + V[ym + x] + V[yp + x]) +
                 0.05 * (V[ym + xm] + V[ym + xp] + V[yp + xm] + V[yp + xp]) - V[i];
      const uvv = U[i] * V[i] * V[i];
      U2[i] = Math.max(0, Math.min(1, U[i] + 0.16 * lu - uvv + f * (1 - U[i])));
      V2[i] = Math.max(0, Math.min(1, V[i] + 0.08 * lv + uvv - (f + k) * V[i]));
    }
  }
  [U, U2] = [U2, U];
  [V, V2] = [V2, V];
  stepCount++;
}

function colorForV(v) {
  const t = Math.max(0, Math.min(1, v * 2.6));
  if (t < 0.35) {
    const s = t / 0.35;
    return [
      Math.round(9 + (14 - 9) * s),
      Math.round(17 + (79 - 17) * s),
      Math.round(24 + (102 - 24) * s)
    ];
  } else if (t < 0.72) {
    const s = (t - 0.35) / 0.37;
    return [
      Math.round(14 + (34 - 14) * s),
      Math.round(79 + (211 - 79) * s),
      Math.round(102 + (238 - 102) * s)
    ];
  } else {
    const s = (t - 0.72) / 0.28;
    return [
      Math.round(34 + (244 - 34) * s),
      Math.round(211 + (114 - 211) * s),
      Math.round(238 + (182 - 238) * s)
    ];
  }
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const ctx = syncHiDPI(cv, 512, 512);
  const offscreen = document.createElement("canvas");
  offscreen.width = N;
  offscreen.height = N;
  const offCtx = offscreen.getContext("2d");
  const imgData = offCtx.createImageData(N, N);
  const pixels = imgData.data;

  const presetEl = document.getElementById("preset");
  const resetBtn = document.getElementById("resetBtn");
  const toggleBtn = document.getElementById("toggleBtn");
  const simStatus = document.getElementById("simStatus");
  const valF = document.getElementById("valF");
  const valK = document.getElementById("valK");
  const valSteps = document.getElementById("valSteps");
  const valMeanV = document.getElementById("valMeanV");
  const swatchButtons = Array.from(document.querySelectorAll(".swatch-btn"));

  let painting = false;

  function applyPreset(name) {
    if (!PRESETS[name]) return;
    params = PRESETS[name];
    presetEl.value = name;
    valF.textContent = params.f.toFixed(4);
    valK.textContent = params.k.toFixed(4);
    for (const btn of swatchButtons) {
      const active = btn.dataset.preset === name;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
    resetGrid();
    renderFrame();
  }

  function renderFrame() {
    let sumV = 0;
    for (let i = 0; i < N * N; i++) {
      const v = V[i];
      sumV += v;
      const [r, g, b] = colorForV(v);
      const p = i * 4;
      pixels[p] = r;
      pixels[p + 1] = g;
      pixels[p + 2] = b;
      pixels[p + 3] = 255;
    }
    offCtx.putImageData(imgData, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(offscreen, 0, 0, 512, 512);

    valSteps.textContent = String(stepCount);
    valMeanV.textContent = (sumV / (N * N)).toFixed(3);
  }

  function stopLoop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function loop() {
    if (running) {
      for (let s = 0; s < 4; s++) stepSim();
    }
    renderFrame();
    if (running) {
      rafId = requestAnimationFrame(loop);
    } else {
      rafId = null;
    }
  }

  function startLoop() {
    stopLoop();
    rafId = requestAnimationFrame(loop);
  }

  function pointerToGrid(e) {
    const rect = cv.getBoundingClientRect();
    const x = Math.floor(((e.clientX - rect.left) / rect.width) * N);
    const y = Math.floor(((e.clientY - rect.top) / rect.height) * N);
    return {
      x: Math.max(0, Math.min(N - 1, x)),
      y: Math.max(0, Math.min(N - 1, y))
    };
  }

  cv.addEventListener("pointerdown", (e) => {
    painting = true;
    const { x, y } = pointerToGrid(e);
    seedAt(x, y);
    renderFrame();
  });

  cv.addEventListener("pointermove", (e) => {
    if (!painting) return;
    const { x, y } = pointerToGrid(e);
    seedAt(x, y);
    if (!running) renderFrame();
  });

  window.addEventListener("pointerup", () => { painting = false; });

  presetEl.addEventListener("change", (e) => applyPreset(e.target.value));
  for (const btn of swatchButtons) {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  }

  resetBtn.addEventListener("click", () => {
    resetGrid();
    renderFrame();
  });

  toggleBtn.addEventListener("click", () => {
    running = !running;
    toggleBtn.textContent = running ? "Pause" : "Resume";
    simStatus.textContent = running ? "Running" : "Paused";
    simStatus.classList.toggle("is-paused", !running);
    if (running) startLoop();
    else stopLoop();
  });

  window.addEventListener("beforeunload", stopLoop);

  resetGrid();
  renderFrame();
  startLoop();
}
