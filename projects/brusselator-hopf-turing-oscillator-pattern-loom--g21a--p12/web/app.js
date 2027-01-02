// Brusselator Hopf & Turing Chemical Oscillator Loom — Live 2D PDE + Interactive Reagent Brush
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const N = 64, du = 0.12, dv = 1.0, dt = 0.035;
let a = 2.0, b = 4.6, tick = 0, running = true, painting = false;
let u = new Float32Array(N * N), v = new Float32Array(N * N);
let u2 = new Float32Array(N * N), v2 = new Float32Array(N * N);

const off = typeof document !== "undefined" ? document.createElement("canvas") : null;
if (off) { off.width = N; off.height = N; }
const octx = off ? off.getContext("2d") : null;
const img = octx ? octx.createImageData(N, N) : null;

function reseed() {
  tick = 0;
  const u0 = a, v0 = b / a;
  for (let i = 0; i < N * N; i++) {
    u[i] = u0 + (Math.random() - 0.5) * 0.25;
    v[i] = v0 + (Math.random() - 0.5) * 0.25;
  }
  updateRegime();
  render();
}

function updateRegime() {
  if (typeof document === "undefined") return;
  const hopf = b > 1 + a * a;
  document.getElementById("mRegime").textContent = hopf ? "Hopf + Turing" : "Turing Pattern";
}

function stepPDE(iters) {
  for (let k = 0; k < iters; k++) {
    for (let y = 0; y < N; y++) {
      const yu = ((y - 1 + N) % N) * N, yd = ((y + 1) % N) * N, yc = y * N;
      for (let x = 0; x < N; x++) {
        const xl = (x - 1 + N) % N, xr = (x + 1) % N, i = yc + x;
        const lu = u[yu + x] + u[yd + x] + u[yc + xl] + u[yc + xr] - 4 * u[i];
        const lv = v[yu + x] + v[yd + x] + v[yc + xl] + v[yc + xr] - 4 * v[i];
        const u2v = u[i] * u[i] * v[i];
        u2[i] = Math.max(0, Math.min(8, u[i] + dt * (du * lu + a - (b + 1) * u[i] + u2v)));
        v2[i] = Math.max(0, Math.min(8, v[i] + dt * (dv * lv + b * u[i] - u2v)));
      }
    }
    [u, u2] = [u2, u]; [v, v2] = [v2, v];
    tick++;
  }
}

function render() {
  if (!ctx || !img) return;
  let sum = 0;
  for (let i = 0; i < N * N; i++) {
    sum += u[i];
    const t = Math.max(0, Math.min(1, (u[i] - 0.5) / 3.2));
    // Botanical teal -> parchment -> copper ramp
    img.data[i * 4] = Math.round(24 + t * 195);
    img.data[i * 4 + 1] = Math.round(82 + Math.sin(t * Math.PI) * 120 + t * 35);
    img.data[i * 4 + 2] = Math.round(112 - t * 72);
    img.data[i * 4 + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, 0, 0, cv.width, cv.height);
  document.getElementById("mTick").textContent = String(tick);
  document.getElementById("mMean").textContent = (sum / (N * N)).toFixed(2);
}

function injectAt(e) {
  const rect = cv.getBoundingClientRect();
  const gx = Math.floor(((e.clientX - rect.left) / rect.width) * N);
  const gy = Math.floor(((e.clientY - rect.top) / rect.height) * N);
  for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
    const nx = (gx + dx + N) % N, ny = (gy + dy + N) % N;
    u[ny * N + nx] = Math.min(6, u[ny * N + nx] + 1.4);
  }
  render();
}

if (cv) {
  cv.addEventListener("pointerdown", e => { painting = true; cv.setPointerCapture(e.pointerId); injectAt(e); });
  cv.addEventListener("pointermove", e => { if (painting) injectAt(e); });
  cv.addEventListener("pointerup", () => { painting = false; });
  cv.addEventListener("pointercancel", () => { painting = false; });

  document.querySelectorAll("#presetGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    a = Number(btn.dataset.a); b = Number(btn.dataset.b);
    document.getElementById("slA").value = String(a); document.getElementById("vA").textContent = a.toFixed(1);
    document.getElementById("slB").value = String(b); document.getElementById("vB").textContent = b.toFixed(1);
    reseed();
  }));
  let rafId = null;
  function tickLoop() {
    if (!running) { rafId = null; return; }
    stepPDE(4); render();
    rafId = requestAnimationFrame(tickLoop);
  }
  const clearPresets = () => document.querySelectorAll("#presetGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
  document.getElementById("slA").addEventListener("input", e => { clearPresets(); a = Number(e.target.value); document.getElementById("vA").textContent = a.toFixed(1); updateRegime(); });
  document.getElementById("slB").addEventListener("input", e => { clearPresets(); b = Number(e.target.value); document.getElementById("vB").textContent = b.toFixed(1); updateRegime(); });
  document.getElementById("btnToggle").addEventListener("click", e => {
    running = !running;
    e.target.textContent = running ? "Pause" : "Resume";
    e.target.setAttribute("aria-pressed", running ? "false" : "true");
    if (running && !rafId) rafId = requestAnimationFrame(tickLoop);
  });
  document.getElementById("btnReseed").addEventListener("click", reseed);

  reseed();
  rafId = requestAnimationFrame(tickLoop);
}
