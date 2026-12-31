const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const modeSel = document.getElementById("mode");

function render() {
  const mode = modeSel.value;
  const w = cv.width, h = cv.height;
  if (mode === "menger") {
    ctx.fillStyle = "#38bdf8";
    ctx.fillRect(0, 0, w, h);
    const s = Math.min(w, h) - 20;
    const ox = (w - s) / 2, oy = (h - s) / 2;
    ctx.fillStyle = "#0f172a";
    function carve(x, y, sz, d) {
      if (d <= 0) return;
      const t = sz / 3;
      ctx.fillRect(x + t, y + t, t, t);
      for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
        if (r === 1 && c === 1) continue;
        carve(x + c * t, y + r * t, t, d - 1);
      }
    }
    carve(ox, oy, s, 4);
    return;
  }
  const img = ctx.createImageData(w, h);
  for (let py = 0; py < h; py++) {
    for (let px = 0; px < w; px++) {
      const idx = (py * w + px) * 4;
      if (mode === "ship") {
        const cx = -1.8 + (px / w) * 0.25, cy = -0.08 + (py / h) * 0.16;
        let zx = 0, zy = 0, it = 0;
        for (; it < 64; it++) {
          const ax = Math.abs(zx), ay = Math.abs(zy);
          zx = ax * ax - ay * ay + cx;
          zy = 2 * ax * ay + cy;
          if (zx * zx + zy * zy > 16) break;
        }
        const v = it === 64 ? 0 : Math.floor((it / 64) * 255);
        img.data[idx] = v; img.data[idx + 1] = Math.floor(v * 0.6); img.data[idx + 2] = 255 - v; img.data[idx + 3] = 255;
      } else {
        let xr = -1.8 + (px / w) * 3.6, yi = -1.35 + (py / h) * 2.7;
        let it = 0;
        for (; it < 28; it++) {
          const r2 = xr * xr + yi * yi;
          if (r2 < 1e-10) break;
          // z - (z^3 - 1)/(3 z^2) = (2/3)z + 1/(3 z^2)
          const denom = 3 * r2 * r2;
          const zr2 = xr * xr - yi * yi, zi2 = 2 * xr * yi;
          xr = (2 * xr) / 3 + zr2 / denom;
          yi = (2 * yi) / 3 - zi2 / denom;
        }
        const col = xr > 0.2 ? [56, 189, 248] : (yi > 0 ? [244, 114, 182] : [52, 211, 153]);
        img.data[idx] = col[0]; img.data[idx + 1] = col[1]; img.data[idx + 2] = col[2]; img.data[idx + 3] = 255;
      }
    }
  }
  ctx.putImageData(img, 0, 0);
}
document.getElementById("go").addEventListener("click", render);
modeSel.addEventListener("change", render);
render();
