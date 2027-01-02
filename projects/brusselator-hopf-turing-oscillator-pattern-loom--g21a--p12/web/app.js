function stepBrusselator(u, v, n, a, b, du, dv, dt) {
  const un = new Float32Array(n * n);
  const vn = new Float32Array(n * n);
  for (let y = 0; y < n; y++) {
    const yu = ((y - 1 + n) % n) * n, yd = ((y + 1) % n) * n, yc = y * n;
    for (let x = 0; x < n; x++) {
      const xl = (x - 1 + n) % n, xr = (x + 1) % n;
      const i = yc + x;
      const lu = u[yu + x] + u[yd + x] + u[yc + xl] + u[yc + xr] - 4 * u[i];
      const lv = v[yu + x] + v[yd + x] + v[yc + xl] + v[yc + xr] - 4 * v[i];
      const u2v = u[i] * u[i] * v[i];
      un[i] = u[i] + dt * (du * lu + a - (b + 1) * u[i] + u2v);
      vn[i] = v[i] + dt * (dv * lv + b * u[i] - u2v);
    }
  }
  return [un, vn];
}
function runDemo() {
  const c = typeof document !== "undefined" ? document.getElementById("c") : null;
  if (!c) return;
  const ctx = c.getContext("2d");
  const n = 48, img = ctx.createImageData(n, n);
  let u = new Float32Array(n * n), v = new Float32Array(n * n);
  for (let i = 0; i < n * n; i++) { u[i] = 2.0 + (Math.random() - 0.5) * 0.2; v[i] = 2.1 + (Math.random() - 0.5) * 0.2; }
  for (let t = 0; t < 120; t++) [u, v] = stepBrusselator(u, v, n, 2.0, 4.2, 0.1, 1.0, 0.04);
  for (let i = 0; i < n * n; i++) {
    const val = Math.max(0, Math.min(255, Math.floor((u[i] - 0.5) * 90)));
    img.data[i * 4] = val; img.data[i * 4 + 1] = Math.floor(val * 0.7); img.data[i * 4 + 2] = 255 - val; img.data[i * 4 + 3] = 255;
  }
  const off = document.createElement("canvas"); off.width = n; off.height = n;
  off.getContext("2d").putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(off, 0, 0, c.width, c.height);
}
runDemo();
