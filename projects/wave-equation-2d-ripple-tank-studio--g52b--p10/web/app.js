const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const N = 112;
let prev = new Float32Array(N * N);
let curr = new Float32Array(N * N);
let next = new Float32Array(N * N);
const walls = new Uint8Array(N * N);
const c2 = 0.20, damp = 0.992;
const off = document.createElement("canvas");
off.width = N; off.height = N;
const offCtx = off.getContext("2d");
const img = offCtx.createImageData(N, N);

function step() {
  for (let y = 1; y < N - 1; y++) {
    for (let x = 1; x < N - 1; x++) {
      const i = y * N + x;
      if (walls[i]) { next[i] = 0; continue; }
      const lap = curr[i - 1] + curr[i + 1] + curr[i - N] + curr[i + N] - 4 * curr[i];
      next[i] = (2 * curr[i] - prev[i] + c2 * lap) * damp;
    }
  }
  const tmp = prev; prev = curr; curr = next; next = tmp;
}

function render() {
  step();
  for (let i = 0; i < N * N; i++) {
    const v = Math.max(-1, Math.min(1, curr[i]));
    img.data[i * 4] = walls[i] ? 120 : Math.floor(Math.max(0, v) * 255);
    img.data[i * 4 + 1] = walls[i] ? 130 : Math.floor(Math.abs(v) * 180);
    img.data[i * 4 + 2] = walls[i] ? 150 : Math.floor(Math.max(0, -v) * 255 + 40);
    img.data[i * 4 + 3] = 255;
  }
  offCtx.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, 0, 0, canvas.width, canvas.height);
  requestAnimationFrame(render);
}
canvas.addEventListener("pointerdown", (e) => {
  const r = canvas.getBoundingClientRect();
  const x = Math.floor(((e.clientX - r.left) / r.width) * N);
  const y = Math.floor(((e.clientY - r.top) / r.height) * N);
  if (x > 1 && x < N - 2 && y > 1 && y < N - 2) curr[y * N + x] = 2.0;
});
curr[Math.floor(N / 2) * N + Math.floor(N / 2)] = 2.5;
requestAnimationFrame(render);
