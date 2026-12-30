const N = 48, g = 9.81, dt = 0.06, dx = 1.0;
let h = Array.from({ length: N }, (_, y) => Array.from({ length: N }, (_, x) => 1 + 0.4 * Math.exp(-((x - 24) ** 2 + (y - 24) ** 2) / 10)));
let hu = Array.from({ length: N }, () => Array(N).fill(0));
let hv = Array.from({ length: N }, () => Array(N).fill(0));
function step() {
  const nh = h.map(r => [...r]), nhu = hu.map(r => [...r]), nhv = hv.map(r => [...r]);
  for (let y = 0; y < N; y++) {
    const yp = (y + 1) % N, ym = (y + N - 1) % N;
    for (let x = 0; x < N; x++) {
      const xp = (x + 1) % N, xm = (x + N - 1) % N;
      nh[y][x] = 0.25 * (h[yp][x] + h[ym][x] + h[y][xp] + h[y][xm]) - (dt / (2 * dx)) * ((hu[y][xp] - hu[y][xm]) + (hv[yp][x] - hv[ym][x]));
      nhu[y][x] = 0.25 * (hu[yp][x] + hu[ym][x] + hu[y][xp] + hu[y][xm]) - (dt / (2 * dx)) * (0.5 * g * (h[y][xp] ** 2 - h[y][xm] ** 2));
      nhv[y][x] = 0.25 * (hv[yp][x] + hv[ym][x] + hv[y][xp] + hv[y][xm]) - (dt / (2 * dx)) * (0.5 * g * (h[yp][x] ** 2 - h[ym][x] ** 2));
    }
  }
  h = nh; hu = nhu; hv = nhv;
}
if (typeof document !== "undefined") {
  const cv = document.getElementById("c");
  if (cv) {
    const ctx = cv.getContext("2d"), s = cv.width / N;
    cv.onclick = e => {
      const rect = cv.getBoundingClientRect();
      const cx = Math.floor((e.clientX - rect.left) / s), cy = Math.floor((e.clientY - rect.top) / s);
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) h[y][x] += 0.35 * Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 6);
    };
    (function loop() {
      step();
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        const c = Math.max(0, Math.min(255, Math.floor(120 + (h[y][x] - 1) * 380)));
        ctx.fillStyle = `rgb(15, ${Math.floor(c * 0.7)}, ${c})`;
        ctx.fillRect(x * s, y * s, s, s);
      }
      requestAnimationFrame(loop);
    })();
  }
}
