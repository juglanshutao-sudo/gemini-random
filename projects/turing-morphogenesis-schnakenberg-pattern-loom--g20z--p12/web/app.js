// Schnakenberg Activator-Inhibitor Turing Morphogenesis — Interactive Natural History Plate
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const N = 64, dv = 1.0, dt = 0.015;
let a = 0.1, b = 0.9, du = 0.05, iter = 0, running = true, painting = false;
let u = new Float64Array(N * N), v = new Float64Array(N * N);
let u2 = new Float64Array(N * N), v2 = new Float64Array(N * N);

const off = typeof document !== "undefined" ? document.createElement("canvas") : null;
if (off) { off.width = N; off.height = N; }
const octx = off ? off.getContext("2d") : null;
const img = octx ? octx.createImageData(N, N) : null;

function reseed() {
  iter = 0;
  const u0 = a + b, v0 = b / (u0 * u0);
  for (let i = 0; i < N * N; i++) {
    u[i] = u0 + (Math.random() - 0.5) * 0.08;
    v[i] = v0 + (Math.random() - 0.5) * 0.08;
  }
  stepPDE(120);
  render();
}

function stepPDE(steps) {
  for (let s = 0; s < steps; s++) {
    for (let r = 0; r < N; r++) {
      const rm = ((r - 1 + N) % N) * N, rp = ((r + 1) % N) * N, r0 = r * N;
      for (let c = 0; c < N; c++) {
        const cm = (c - 1 + N) % N, cp = (c + 1) % N, idx = r0 + c;
        const lu = u[rm + c] + u[rp + c] + u[r0 + cm] + u[r0 + cp] - 4 * u[idx];
        const lv = v[rm + c] + v[rp + c] + v[r0 + cm] + v[r0 + cp] - 4 * v[idx];
        const rx = u[idx] * u[idx] * v[idx];
        u2[idx] = Math.max(0, Math.min(6, u[idx] + dt * (du * lu + a - u[idx] + rx)));
        v2[idx] = Math.max(0, Math.min(6, v[idx] + dt * (dv * lv + b - rx)));
      }
    }
    [u, u2] = [u2, u]; [v, v2] = [v2, v];
    iter++;
  }
}

function render() {
  if (!ctx || !img) return;
  let mn = Infinity, mx = -Infinity;
  for (let i = 0; i < N * N; i++) { if (u[i] < mn) mn = u[i]; if (u[i] > mx) mx = u[i]; }
  const span = Math.max(0.2, mx - mn);
  for (let i = 0; i < N * N; i++) {
    const t = Math.max(0, Math.min(1, (u[i] - mn) / span));
    // Cream parchment -> warm ochre -> deep sepia-moss
    img.data[4 * i] = Math.round(244 - t * 198);
    img.data[4 * i + 1] = Math.round(236 - t * 172);
    img.data[4 * i + 2] = Math.round(212 - t * 178);
    img.data[4 * i + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, 0, 0, cv.width, cv.height);
  document.getElementById("mIter").textContent = String(iter);
  document.getElementById("mRange").textContent = `${mn.toFixed(2)}–${mx.toFixed(2)}`;
}

function seedAt(e) {
  const rect = cv.getBoundingClientRect();
  const gx = Math.floor(((e.clientX - rect.left) / rect.width) * N);
  const gy = Math.floor(((e.clientY - rect.top) / rect.height) * N);
  for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
    u[((gy + dy + N) % N) * N + ((gx + dx + N) % N)] += 0.7;
  }
  render();
}

if (cv) {
  cv.addEventListener("pointerdown", e => { painting = true; cv.setPointerCapture(e.pointerId); seedAt(e); });
  cv.addEventListener("pointermove", e => { if (painting) seedAt(e); });
  cv.addEventListener("pointerup", () => { painting = false; });
  cv.addEventListener("pointercancel", () => { painting = false; });

  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    a = Number(btn.dataset.a); b = Number(btn.dataset.b); du = Number(btn.dataset.du);
    document.getElementById("slB").value = String(b);
    document.getElementById("vB").textContent = b.toFixed(2);
    reseed();
  }));
  let rafId = null;
  function tickLoop() {
    if (!running) { rafId = null; return; }
    stepPDE(8); render();
    rafId = requestAnimationFrame(tickLoop);
  }
  document.getElementById("slB").addEventListener("input", e => {
    document.querySelectorAll("#presetGroup button").forEach(btn => btn.setAttribute("aria-pressed", "false"));
    b = Number(e.target.value);
    document.getElementById("vB").textContent = b.toFixed(2);
  });
  document.getElementById("btnToggle").addEventListener("click", e => {
    running = !running;
    e.target.textContent = running ? "Pause" : "Resume";
    e.target.setAttribute("aria-pressed", running ? "false" : "true");
    if (running && !rafId) rafId = requestAnimationFrame(tickLoop);
  });
  document.getElementById("btnReset").addEventListener("click", reseed);

  reseed();
  rafId = requestAnimationFrame(tickLoop);
}
