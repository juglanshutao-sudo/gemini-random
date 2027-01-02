// Abelian Sandpile Fractal Loom — Seam-Free ImageData Lattice + Interactive Avalanche Drop
const N = 64;
const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
const ctx = cv ? cv.getContext("2d") : null;
const grid = new Int32Array(N * N);
const next = new Int32Array(N * N);
const RGB = [[243,237,226],[217,119,6],[15,118,110],[159,18,57],[28,25,23]];
let totalTopples = 0, running = true, rafId = null;

const off = typeof document !== "undefined" ? document.createElement("canvas") : null;
if (off) { off.width = N; off.height = N; }
const octx = off ? off.getContext("2d") : null;
const img = octx ? octx.createImageData(N, N) : null;

function countActive() {
  let active = 0;
  for (let i = 0; i < N * N; i++) if (grid[i] >= 4) active++;
  return active;
}

function stepTopple() {
  let active = 0;
  next.set(grid);
  for (let r = 0; r < N; r++) {
    const row = r * N;
    for (let c = 0; c < N; c++) {
      const i = row + c;
      if (grid[i] >= 4) {
        const q = (grid[i] / 4) | 0;
        next[i] -= 4 * q;
        totalTopples += q;
        active++;
        if (r > 0) next[i - N] += q;
        if (r + 1 < N) next[i + N] += q;
        if (c > 0) next[i - 1] += q;
        if (c + 1 < N) next[i + 1] += q;
      }
    }
  }
  grid.set(next);
  return active;
}

function draw() {
  if (!ctx || !img) return;
  for (let i = 0; i < N * N; i++) {
    const v = grid[i] >= 4 ? 4 : Math.max(0, grid[i]);
    const col = RGB[v];
    img.data[i * 4] = col[0]; img.data[i * 4 + 1] = col[1]; img.data[i * 4 + 2] = col[2]; img.data[i * 4 + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, 0, 0, cv.width, cv.height);
  document.getElementById("mTopples").textContent = totalTopples.toLocaleString();
  document.getElementById("mActive").textContent = String(countActive());
}

function tickLoop() {
  if (!running) { rafId = null; return; }
  let active = 0;
  for (let k = 0; k < 24; k++) { active = stepTopple(); if (!active) break; }
  draw();
  if (active > 0) rafId = requestAnimationFrame(tickLoop);
  else rafId = null;
}

function wake() {
  draw();
  if (running && !rafId) rafId = requestAnimationFrame(tickLoop);
}

if (cv) {
  document.getElementById("drop").addEventListener("click", () => { grid[(N >> 1) * N + (N >> 1)] += 4096; wake(); });
  document.getElementById("btnDrop1k").addEventListener("click", () => { grid[(N >> 1) * N + (N >> 1)] += 1024; wake(); });
  document.getElementById("btnToggle").addEventListener("click", e => {
    running = !running;
    e.target.textContent = running ? "Pause Cascade" : "Resume Cascade";
    e.target.setAttribute("aria-pressed", running ? "false" : "true");
    if (running && !rafId && countActive() > 0) rafId = requestAnimationFrame(tickLoop);
  });
  document.getElementById("btnClear").addEventListener("click", () => { grid.fill(0); totalTopples = 0; draw(); });
  cv.addEventListener("click", e => {
    const rect = cv.getBoundingClientRect();
    const c = Math.floor(((e.clientX - rect.left) / rect.width) * N);
    const r = Math.floor(((e.clientY - rect.top) / rect.height) * N);
    if (r >= 0 && r < N && c >= 0 && c < N) { grid[r * N + c] += 256; wake(); }
  });

  grid[(N >> 1) * N + (N >> 1)] = 4096;
  wake();
}
