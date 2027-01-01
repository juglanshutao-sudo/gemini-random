const PRESETS = {
  coral: { f: 0.0545, k: 0.0620 },
  mitosis: { f: 0.0367, k: 0.0649 },
  labyrinth: { f: 0.0290, k: 0.0570 },
  spots: { f: 0.0300, k: 0.0620 }
};
const N = 128;
let U = new Float32Array(N * N), V = new Float32Array(N * N);
let U2 = new Float32Array(N * N), V2 = new Float32Array(N * N);
let running = true, params = PRESETS.coral;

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
  for (let y = N / 2 - 6; y < N / 2 + 6; y++) {
    for (let x = N / 2 - 6; x < N / 2 + 6; x++) {
      U[y * N + x] = 0.5;
      V[y * N + x] = 0.25;
    }
  }
}

function stepSim() {
  const { f, k } = params;
  for (let y = 0; y < N; y++) {
    const ym = ((y - 1 + N) % N) * N, y0 = y * N, yp = ((y + 1) % N) * N;
    for (let x = 0; x < N; x++) {
      const xm = (x - 1 + N) % N, xp = (x + 1) % N;
      const i = y0 + x;
      const lu = 0.2 * (U[y0 + xm] + U[y0 + xp] + U[ym + x] + U[yp + x]) + 0.05 * (U[ym + xm] + U[ym + xp] + U[yp + xm] + U[yp + xp]) - U[i];
      const lv = 0.2 * (V[y0 + xm] + V[y0 + xp] + V[ym + x] + V[yp + x]) + 0.05 * (V[ym + xm] + V[ym + xp] + V[yp + xm] + V[yp + xp]) - V[i];
      const uvv = U[i] * V[i] * V[i];
      U2[i] = Math.max(0, Math.min(1, U[i] + 0.16 * lu - uvv + f * (1 - U[i])));
      V2[i] = Math.max(0, Math.min(1, V[i] + 0.08 * lv + uvv - (f + k) * V[i]));
    }
  }
  [U, U2] = [U2, U];
  [V, V2] = [V2, V];
}

if (typeof document !== "undefined") {
  const cv = document.getElementById("cv");
  const ctx = syncHiDPI(cv, 512, 512);
  resetGrid();
  document.getElementById("preset").onchange = (e) => { params = PRESETS[e.target.value]; resetGrid(); };
  document.getElementById("resetBtn").onclick = resetGrid;
  document.getElementById("toggleBtn").onclick = (e) => { running = !running; e.target.textContent = running ? "Pause" : "Resume"; };
  function loop() {
    if (running) { for (let s = 0; s < 4; s++) stepSim(); }
    for (let y = 0; y < N; y++) {
      for (let x = 0; x < N; x++) {
        const c = Math.floor((1 - Math.min(1, V[y * N + x] * 2.5)) * 255);
        ctx.fillStyle = `rgb(${c},${Math.floor(c * 0.92)},255)`;
        ctx.fillRect(x * 4, y * 4, 4, 4);
      }
    }
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
}
