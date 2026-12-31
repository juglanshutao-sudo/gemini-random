const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), toggleBtn = document.getElementById("toggle");
const N = 88;
let prev = new Float32Array(N * N), curr = new Float32Array(N * N), next = new Float32Array(N * N);
let t = 0, running = true, rafId = null;
function step() {
  t += 0.25;
  curr[44 * N + 26] = Math.sin(t) * 1.6;
  curr[44 * N + 62] = Math.sin(t) * 1.6;
  for (let r = 1; r < N - 1; r++) for (let c = 1; c < N - 1; c++) {
    const i = r * N + c;
    const lap = curr[i-1] + curr[i+1] + curr[i-N] + curr[i+N] - 4 * curr[i];
    next[i] = (2 * curr[i] - prev[i] + 0.2 * lap) * 0.992;
  }
  const tmp = prev; prev = curr; curr = next; next = tmp;
  const img = ctx.createImageData(N, N);
  for (let i = 0; i < N * N; i++) {
    const v = Math.max(-1, Math.min(1, curr[i]));
    img.data[i*4] = v > 0 ? Math.floor(v * 255) : 15;
    img.data[i*4+1] = Math.floor(Math.abs(v) * 180) + 20;
    img.data[i*4+2] = v < 0 ? Math.floor(-v * 255) : 45;
    img.data[i*4+3] = 255;
  }
  const off = document.createElement("canvas"); off.width = N; off.height = N;
  off.getContext("2d").putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, 0, 0, cv.width, cv.height);
  if (running) rafId = requestAnimationFrame(step);
}
cv.onclick = (ev) => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((ev.clientX - rect.left) / rect.width) * N);
  const r = Math.floor(((ev.clientY - rect.top) / rect.height) * N);
  if (r > 1 && r < N - 1 && c > 1 && c < N - 1) curr[r * N + c] = 3.0;
};
document.getElementById("clear").onclick = () => { prev.fill(0); curr.fill(0); next.fill(0); };
toggleBtn.onclick = () => { running = !running; toggleBtn.textContent = running ? "Pause" : "Play"; if (running) rafId = requestAnimationFrame(step); else if (rafId) cancelAnimationFrame(rafId); };
window.addEventListener("beforeunload", () => { if (rafId) cancelAnimationFrame(rafId); });
rafId = requestAnimationFrame(step);
