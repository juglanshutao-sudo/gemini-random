// 2D Acoustic Ripple Tank Interference Studio — FDTD Wave Equation + Double-Slit Diffraction
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const N = 96;
let prev = new Float32Array(N * N), curr = new Float32Array(N * N), next = new Float32Array(N * N);
const wall = new Uint8Array(N * N);
let t = 0, freq = 0.26, damp = 0.992, mode = "dual", running = true, dragging = false;

const off = typeof document !== "undefined" ? document.createElement("canvas") : null;
if (off) { off.width = N; off.height = N; }
const octx = off ? off.getContext("2d") : null;
const img = octx ? octx.createImageData(N, N) : null;

function setMode(m) {
  mode = m;
  prev.fill(0); curr.fill(0); next.fill(0); wall.fill(0);
  if (m === "slit") {
    const bx = 40;
    for (let y = 0; y < N; y++) {
      const open1 = y >= 34 && y <= 40, open2 = y >= 55 && y <= 61;
      if (!open1 && !open2) { wall[y * N + bx] = 1; wall[y * N + bx + 1] = 1; }
    }
  }
  const labels = { dual: "Dual Source", slit: "Double Slit", free: "Free Tank" };
  document.getElementById("mMode").textContent = labels[m];
  render();
}

function stepWave() {
  t += freq;
  if (mode === "dual") {
    curr[48 * N + 30] = Math.sin(t) * 1.4;
    curr[48 * N + 66] = Math.sin(t) * 1.4;
  } else if (mode === "slit") {
    for (let y = 4; y < N - 4; y++) curr[y * N + 8] = Math.sin(t) * 1.1;
  }
  for (let y = 1; y < N - 1; y++) {
    for (let x = 1; x < N - 1; x++) {
      const i = y * N + x;
      if (wall[i]) { next[i] = 0; continue; }
      const lap = curr[i - 1] + curr[i + 1] + curr[i - N] + curr[i + N] - 4 * curr[i];
      next[i] = (2 * curr[i] - prev[i] + 0.18 * lap) * damp;
    }
  }
  const tmp = prev; prev = curr; curr = next; next = tmp;
}

function render() {
  if (!ctx || !img) return;
  let peak = 0;
  for (let i = 0; i < N * N; i++) {
    if (wall[i]) {
      img.data[i * 4] = 148; img.data[i * 4 + 1] = 163; img.data[i * 4 + 2] = 184; img.data[i * 4 + 3] = 255;
      continue;
    }
    const raw = Math.abs(curr[i]);
    if (raw > peak) peak = raw;
    const v = Math.max(-1, Math.min(1, curr[i]));
    img.data[i * 4] = v > 0 ? Math.round(18 + v * 228) : 14;
    img.data[i * 4 + 1] = Math.round(28 + Math.abs(v) * 165);
    img.data[i * 4 + 2] = v < 0 ? Math.round(45 + -v * 208) : 48;
    img.data[i * 4 + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  ctx.drawImage(off, 0, 0, cv.width, cv.height);
  document.getElementById("mPeak").textContent = peak.toFixed(2);
}

function impulseAt(e) {
  const rect = cv.getBoundingClientRect();
  const gx = Math.floor(((e.clientX - rect.left) / rect.width) * N);
  const gy = Math.floor(((e.clientY - rect.top) / rect.height) * N);
  for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
    const nx = gx + dx, ny = gy + dy;
    if (nx > 1 && nx < N - 1 && ny > 1 && ny < N - 1 && !wall[ny * N + nx]) curr[ny * N + nx] = 1.6;
  }
  render();
}

if (cv) {
  cv.addEventListener("pointerdown", e => { dragging = true; cv.setPointerCapture(e.pointerId); impulseAt(e); });
  cv.addEventListener("pointermove", e => { if (dragging) impulseAt(e); });
  cv.addEventListener("pointerup", () => { dragging = false; });
  cv.addEventListener("pointercancel", () => { dragging = false; });

  document.querySelectorAll("#modeGroup button").forEach(btn => btn.addEventListener("click", () => {
    document.querySelectorAll("#modeGroup button").forEach(b => b.setAttribute("aria-pressed", "false"));
    btn.setAttribute("aria-pressed", "true");
    setMode(btn.dataset.mode);
  }));
  document.getElementById("slFreq").addEventListener("input", e => { freq = Number(e.target.value); document.getElementById("vFreq").textContent = freq.toFixed(2); });
  document.getElementById("slDamp").addEventListener("input", e => { damp = Number(e.target.value); document.getElementById("vDamp").textContent = damp.toFixed(3); });
  let rafId = null;
  function tickLoop() {
    if (!running) { rafId = null; return; }
    stepWave(); render();
    rafId = requestAnimationFrame(tickLoop);
  }
  document.getElementById("toggle").addEventListener("click", e => {
    running = !running;
    e.target.textContent = running ? "Pause" : "Resume";
    e.target.setAttribute("aria-pressed", running ? "false" : "true");
    if (running && !rafId) rafId = requestAnimationFrame(tickLoop);
  });
  document.getElementById("clear").addEventListener("click", () => { prev.fill(0); curr.fill(0); next.fill(0); render(); });

  setMode("dual");
  rafId = requestAnimationFrame(tickLoop);
}
