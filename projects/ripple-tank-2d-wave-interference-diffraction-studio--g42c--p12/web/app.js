const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const N = 88;
let prev = new Float32Array(N * N), curr = new Float32Array(N * N), next = new Float32Array(N * N);
let t = 0;
const off = document.createElement("canvas");
off.width = N; off.height = N;
const octx = off.getContext("2d");
const img = octx.createImageData(N, N);

function step() {
  t += 0.25;
  curr[44 * N + 26] = Math.sin(t) * 1.5;
  curr[44 * N + 62] = Math.sin(t) * 1.5;
  for (let y = 1; y < N - 1; y++) {
    for (let x = 1; x < N - 1; x++) {
      const i = y * N + x;
      const lap = curr[i - 1] + curr[i + 1] + curr[i - N] + curr[i + N] - 4 * curr[i];
      next[i] = (2 * curr[i] - prev[i] + 0.16 * lap) * 0.992;
    }
  }
  const tmp = prev; prev = curr; curr = next; next = tmp;
  for (let i = 0; i < N * N; i++) {
    const v = Math.max(-1, Math.min(1, curr[i]));
    img.data[i * 4] = v > 0 ? Math.floor(v * 240) : 10;
    img.data[i * 4 + 1] = Math.floor(Math.abs(v) * 180) + 20;
    img.data[i * 4 + 2] = v < 0 ? Math.floor(-v * 255) : 50;
    img.data[i * 4 + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  ctx.drawImage(off, 0, 0, cv.width, cv.height);
  requestAnimationFrame(step);
}
document.getElementById("clear").addEventListener("click", () => { prev.fill(0); curr.fill(0); next.fill(0); });
requestAnimationFrame(step);
