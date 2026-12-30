const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
function runSchnakenberg(N, steps) {
  const a = 0.1, b = 0.9, du = 0.05, dv = 1.0, dt = 0.01;
  const u0 = a + b, v0 = b / (u0 * u0);
  let u = new Float64Array(N * N), v = new Float64Array(N * N);
  let u2 = new Float64Array(N * N), v2 = new Float64Array(N * N);
  for (let i = 0; i < N * N; i++) { u[i] = u0 + (Math.random() - 0.5) * 0.05; v[i] = v0 + (Math.random() - 0.5) * 0.05; }
  for (let s = 0; s < steps; s++) {
    for (let r = 0; r < N; r++) {
      const rm = ((r - 1 + N) % N) * N, rp = ((r + 1) % N) * N, r0 = r * N;
      for (let c = 0; c < N; c++) {
        const cm = (c - 1 + N) % N, cp = (c + 1) % N, idx = r0 + c;
        const lu = u[rm + c] + u[rp + c] + u[r0 + cm] + u[r0 + cp] - 4 * u[idx];
        const lv = v[rm + c] + v[rp + c] + v[r0 + cm] + v[r0 + cp] - 4 * v[idx];
        const rx = u[idx] * u[idx] * v[idx];
        u2[idx] = u[idx] + dt * (du * lu + a - u[idx] + rx);
        v2[idx] = v[idx] + dt * (dv * lv + b - rx);
      }
    }
    [u, u2] = [u2, u]; [v, v2] = [v2, v];
  }
  return u;
}
if (cv) {
  const ctx = cv.getContext("2d"), N = 64, u = runSchnakenberg(N, 500);
  const img = ctx.createImageData(N, N);
  for (let i = 0; i < N * N; i++) {
    const val = Math.max(0, Math.min(255, Math.floor((u[i] / 2.2) * 255)));
    img.data[4 * i] = val; img.data[4 * i + 1] = Math.floor(val * 0.7); img.data[4 * i + 2] = 255 - val; img.data[4 * i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
}
