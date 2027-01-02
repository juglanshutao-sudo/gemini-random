// Halftone & Weighted Stippling Press — AM Halftone, Bayer 4x4, Floyd-Steinberg, Weighted Lloyd Stippling
const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5]
];

const state = { mode: "halftone", plate: "sphere", density: 10, contrast: 1.0, iters: 4 };
const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
const BASE_W = 600, BASE_H = 450;
let pendingRaf = null;
function setupCanvas() {
  if (!canvas || !ctx) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (canvas.width !== BASE_W * dpr || canvas.height !== BASE_H * dpr) {
    canvas.width = BASE_W * dpr;
    canvas.height = BASE_H * dpr;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function scheduleRender() {
  if (state.mode !== "stipple") { render(); return; }
  if (pendingRaf) cancelAnimationFrame(pendingRaf);
  pendingRaf = requestAnimationFrame(() => { pendingRaf = null; render(); });
}

function sampleTone(nx, ny) {
  let lum = 0.5;
  if (state.plate === "sphere") {
    const dx = nx - 0.5, dy = ny - 0.5, r2 = dx * dx + dy * dy;
    if (r2 < 0.14) {
      const nz = Math.sqrt(Math.max(0, 0.14 - r2));
      lum = Math.max(0.05, Math.min(0.98, 0.2 + 2.1 * (dx * -0.45 + dy * -0.55 + nz * 0.72)));
    } else {
      lum = 0.86 - 0.25 * ny;
    }
  } else if (state.plate === "waves") {
    lum = 0.5 + 0.44 * Math.sin(nx * Math.PI * 5) * Math.cos(ny * Math.PI * 4);
  } else if (state.plate === "arch") {
    const inArch = Math.abs(nx - 0.5) < 0.24 && ny > 0.35 && (ny > 0.52 || Math.hypot(nx - 0.5, ny - 0.52) < 0.24);
    lum = inArch ? 0.15 + 0.25 * ny : 0.9 - 0.35 * Math.abs(nx - 0.5);
  } else {
    const d = Math.hypot(nx - 0.5, ny - 0.5);
    lum = 0.5 + 0.45 * Math.cos(d * 26);
  }
  const adj = 0.5 + (lum - 0.5) * state.contrast;
  return Math.max(0.02, Math.min(0.98, adj));
}

function render() {
  if (!ctx) return;
  setupCanvas();
  const iterEl = document.getElementById("sliderIter");
  if (iterEl) {
    const isStipple = state.mode === "stipple";
    iterEl.disabled = !isStipple;
    if (iterEl.parentElement) iterEl.parentElement.style.opacity = isStipple ? "1" : "0.52";
  }
  const t0 = performance.now();
  const W = 600, H = 450;
  ctx.fillStyle = "#fbf9f3";
  ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = "#18181b";
  let marks = 0;

  if (state.mode === "halftone") {
    const step = state.density;
    for (let y = step / 2; y < H; y += step) {
      for (let x = step / 2; x < W; x += step) {
        const lum = sampleTone(x / W, y / H);
        const rad = (1 - lum) * (step * 0.48);
        if (rad > 0.4) {
          ctx.beginPath(); ctx.arc(x, y, rad, 0, Math.PI * 2); ctx.fill();
          marks++;
        }
      }
    }
  } else if (state.mode === "bayer") {
    const cell = Math.max(3, Math.round(state.density * 0.5));
    for (let gy = 0; gy * cell < H; gy++) {
      for (let gx = 0; gx * cell < W; gx++) {
        const lum = sampleTone((gx * cell) / W, (gy * cell) / H);
        const thresh = (BAYER4[gy & 3][gx & 3] + 0.5) / 16;
        if (lum < thresh) {
          ctx.fillRect(gx * cell, gy * cell, cell, cell);
          marks++;
        }
      }
    }
  } else if (state.mode === "floyd") {
    const cell = Math.max(3, Math.round(state.density * 0.5));
    const cols = Math.ceil(W / cell), rows = Math.ceil(H / cell);
    const buf = Array.from({ length: rows }, (_, r) =>
      Array.from({ length: cols }, (_, c) => sampleTone((c * cell) / W, (r * cell) / H))
    );
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const old = buf[r][c];
        const nv = old < 0.5 ? 0 : 1;
        const err = old - nv;
        if (nv === 0) { ctx.fillRect(c * cell, r * cell, cell, cell); marks++; }
        if (c + 1 < cols) buf[r][c + 1] += err * (7 / 16);
        if (r + 1 < rows) {
          if (c > 0) buf[r + 1][c - 1] += err * (3 / 16);
          buf[r + 1][c] += err * (5 / 16);
          if (c + 1 < cols) buf[r + 1][c + 1] += err * (1 / 16);
        }
      }
    }
  } else {
    // Weighted Lloyd Stippling on coarse 75x56 tonal grid
    const gw = 75, gh = 56;
    const weights = new Float32Array(gw * gh);
    for (let y = 0; y < gh; y++)
      for (let x = 0; x < gw; x++)
        weights[y * gw + x] = Math.max(0.02, 1 - sampleTone(x / gw, y / gh));

    const nPts = Math.round(1600 / (state.density * 0.28));
    let seed = 1337;
    const rand = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    const pts = [];
    while (pts.length < nPts) {
      const px = rand() * gw, py = rand() * gh;
      if (rand() < weights[Math.floor(py) * gw + Math.floor(px)]) pts.push([px, py]);
    }
    for (let it = 0; it < state.iters; it++) {
      const sx = new Float64Array(nPts), sy = new Float64Array(nPts), sw = new Float64Array(nPts);
      for (let y = 0; y < gh; y++) {
        for (let x = 0; x < gw; x++) {
          const w = weights[y * gw + x];
          let best = 0, bestD = Infinity;
          for (let i = 0; i < nPts; i++) {
            const dx = x - pts[i][0], dy = y - pts[i][1], d = dx * dx + dy * dy;
            if (d < bestD) { bestD = d; best = i; }
          }
          sx[best] += x * w; sy[best] += y * w; sw[best] += w;
        }
      }
      for (let i = 0; i < nPts; i++) {
        if (sw[i] > 0) { pts[i][0] = sx[i] / sw[i]; pts[i][1] = sy[i] / sw[i]; }
      }
    }
    for (const [px, py] of pts) {
      ctx.beginPath();
      ctx.arc((px / gw) * W, (py / gh) * H, 2.1, 0, Math.PI * 2);
      ctx.fill();
      marks++;
    }
  }

  const names = { halftone: "AM Halftone", bayer: "Bayer 4×4", floyd: "Floyd-Steinberg", stipple: "Lloyd Stippling" };
  document.getElementById("mMethod").textContent = names[state.mode];
  document.getElementById("mMarks").textContent = String(marks);
  document.getElementById("mMs").textContent = `${(performance.now() - t0).toFixed(1)} ms`;
  document.getElementById("valDensity").textContent = String(state.density);
  document.getElementById("valContrast").textContent = state.contrast.toFixed(1);
  document.getElementById("valIter").textContent = String(state.iters);
}

if (canvas) {
  document.querySelectorAll("#modeGrid button").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#modeGrid button").forEach(b => b.setAttribute("aria-pressed", "false"));
      btn.setAttribute("aria-pressed", "true");
      state.mode = btn.dataset.mode;
      render();
    });
  });
  document.querySelectorAll("#plateGrid button").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#plateGrid button").forEach(b => b.setAttribute("aria-pressed", "false"));
      btn.setAttribute("aria-pressed", "true");
      state.plate = btn.dataset.plate;
      render();
    });
  });
  document.getElementById("sliderDensity").addEventListener("input", e => { state.density = Number(e.target.value); scheduleRender(); });
  document.getElementById("sliderContrast").addEventListener("input", e => { state.contrast = Number(e.target.value); scheduleRender(); });
  document.getElementById("sliderIter").addEventListener("input", e => { state.iters = Number(e.target.value); scheduleRender(); });
  document.getElementById("btnExport").addEventListener("click", () => {
    const a = document.createElement("a");
    a.href = canvas.toDataURL("image/png");
    a.download = `proof-${state.mode}-${state.plate}.png`;
    a.click();
  });
  render();
}
