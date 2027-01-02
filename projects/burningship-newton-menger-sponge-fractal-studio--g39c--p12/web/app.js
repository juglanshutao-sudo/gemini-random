(function () {
  "use strict";

  const cv = document.getElementById("frac-cv");
  const ctx = cv.getContext("2d");
  const iterSl = document.getElementById("iter-sl");
  const iterV = document.getElementById("iter-v");
  const modePill = document.getElementById("mode-pill");

  let mode = "ship";
  let cx = -0.45, cy = -0.5, scale = 3.2, zoom = 1.0;

  function resetView() {
    zoom = 1.0;
    if (mode === "ship") { cx = -0.45; cy = -0.5; scale = 3.2; }
    else if (mode === "newton") { cx = 0; cy = 0; scale = 3.0; }
    render();
  }

  function render() {
    const maxIter = parseInt(iterSl.value, 10);
    iterV.textContent = String(maxIter);
    cv.style.cursor = mode === "menger" ? "default" : "zoom-in";
    const W = cv.width, H = cv.height;

    if (mode === "menger") {
      modePill.textContent = `Menger Carpet · Depth ${Math.min(5, Math.max(1, Math.floor(maxIter / 22)))}`;
      const depth = Math.min(5, Math.max(1, Math.floor(maxIter / 22)));
      ctx.fillStyle = "#0E0D11";
      ctx.fillRect(0, 0, W, H);
      const size = Math.min(W, H) - 24;
      const ox = (W - size) / 2, oy = (H - size) / 2;
      ctx.fillStyle = "#F0A854";
      ctx.fillRect(ox, oy, size, size);

      function carve(x, y, s, d) {
        if (d === 0 || s < 3) return;
        const sub = s / 3;
        ctx.fillStyle = "#0E0D11";
        ctx.fillRect(x + sub, y + sub, sub, sub);
        for (let r = 0; r < 3; r++) {
          for (let c = 0; c < 3; c++) {
            if (r === 1 && c === 1) continue;
            carve(x + c * sub, y + r * sub, sub, d - 1);
          }
        }
      }
      carve(ox, oy, size, depth);
      return;
    }

    const img = ctx.createImageData(W, H);
    const d = img.data;
    const aspect = W / H;

    if (mode === "ship") {
      modePill.textContent = `Burning Ship · ${zoom.toFixed(1)}×`;
      for (let py = 0; py < H; py++) {
        const y0 = cy + ((py / H) - 0.5) * scale;
        for (let px = 0; px < W; px++) {
          const x0 = cx + ((px / W) - 0.5) * scale * aspect;
          let x = 0, y = 0, it = 0;
          while (x * x + y * y <= 4 && it < maxIter) {
            const xt = x * x - y * y + x0;
            y = Math.abs(2 * x * y) + y0;
            x = xt;
            it++;
          }
          const o = (py * W + px) * 4;
          if (it === maxIter) {
            d[o] = 14; d[o + 1] = 13; d[o + 2] = 17; d[o + 3] = 255;
          } else {
            const t = it / maxIter;
            d[o] = Math.min(255, Math.floor(35 + 220 * Math.pow(t, 0.6)));
            d[o + 1] = Math.min(255, Math.floor(20 + 160 * t));
            d[o + 2] = Math.min(255, Math.floor(15 + 75 * t * t));
            d[o + 3] = 255;
          }
        }
      }
    } else {
      modePill.textContent = `Newton z³ − 1 · ${zoom.toFixed(1)}×`;
      const roots = [[1, 0], [-0.5, 0.8660254], [-0.5, -0.8660254]];
      const cols = [[240, 168, 84], [56, 189, 248], [217, 70, 95]];
      for (let py = 0; py < H; py++) {
        const y0 = cy + ((py / H) - 0.5) * scale;
        for (let px = 0; px < W; px++) {
          let zr = cx + ((px / W) - 0.5) * scale * aspect;
          let zi = y0;
          let it = 0, rootIdx = 0;
          for (; it < maxIter; it++) {
            const r2 = zr * zr, i2 = zi * zi;
            const fR = zr * (r2 - 3 * i2) - 1;
            const fI = zi * (3 * r2 - i2);
            const dfR = 3 * (r2 - i2);
            const dfI = 6 * zr * zi;
            const den = dfR * dfR + dfI * dfI + 1e-12;
            const dr = (fR * dfR + fI * dfI) / den;
            const di = (fI * dfR - fR * dfI) / den;
            zr -= dr; zi -= di;
            if (dr * dr + di * di < 1e-6) break;
          }
          let bestD = 1e9;
          for (let k = 0; k < 3; k++) {
            const dd = Math.hypot(zr - roots[k][0], zi - roots[k][1]);
            if (dd < bestD) { bestD = dd; rootIdx = k; }
          }
          const shade = Math.max(0.2, 1 - it / maxIter);
          const o = (py * W + px) * 4;
          d[o] = Math.floor(cols[rootIdx][0] * shade);
          d[o + 1] = Math.floor(cols[rootIdx][1] * shade);
          d[o + 2] = Math.floor(cols[rootIdx][2] * shade);
          d[o + 3] = 255;
        }
      }
    }
    ctx.putImageData(img, 0, 0);
  }

  cv.addEventListener("click", (e) => {
    if (mode === "menger") return;
    const r = cv.getBoundingClientRect();
    const fx = (e.clientX - r.left) / r.width;
    const fy = (e.clientY - r.top) / r.height;
    const aspect = cv.width / cv.height;
    cx += (fx - 0.5) * scale * aspect;
    cy += (fy - 0.5) * scale;
    scale /= 2.2;
    zoom *= 2.2;
    render();
  });

  document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      mode = btn.dataset.mode;
      resetView();
    });
  });

  iterSl.addEventListener("input", render);
  document.getElementById("btn-reset").addEventListener("click", resetView);

  resetView();
})();
