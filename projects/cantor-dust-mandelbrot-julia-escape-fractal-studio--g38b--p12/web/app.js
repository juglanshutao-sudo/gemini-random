(function () {
  "use strict";

  const cv = document.getElementById("gal-cv");
  const ctx = cv.getContext("2d");
  const crSl = document.getElementById("cr-sl");
  const ciSl = document.getElementById("ci-sl");
  const itSl = document.getElementById("it-sl");
  const crV = document.getElementById("cr-v");
  const ciV = document.getElementById("ci-v");
  const itV = document.getElementById("it-v");
  const seedPill = document.getElementById("seed-pill");

  let mode = "mandelbrot";

  function render() {
    const cr = parseFloat(crSl.value);
    const ci = parseFloat(ciSl.value);
    const maxIt = parseInt(itSl.value, 10);
    crV.textContent = cr.toFixed(2);
    ciV.textContent = ci.toFixed(2);
    itV.textContent = String(maxIt);

    const W = cv.width, H = cv.height;

    if (mode === "cantor") {
      const depth = Math.min(5, Math.max(1, Math.floor(maxIt / 25)));
      seedPill.textContent = `2D Cantor Dust · Level ${depth} (4^${depth} squares)`;
      ctx.fillStyle = "#080C1A";
      ctx.fillRect(0, 0, W, H);
      const size = Math.min(W, H) - 24;
      const ox = (W - size) / 2, oy = (H - size) / 2;
      ctx.fillStyle = "#60A5FA";
      function dust(x, y, s, d) {
        if (d === 0 || s < 1.5) { ctx.fillRect(x, y, Math.max(1, s), Math.max(1, s)); return; }
        const sub = s / 3;
        dust(x, y, sub, d - 1);
        dust(x + 2 * sub, y, sub, d - 1);
        dust(x, y + 2 * sub, sub, d - 1);
        dust(x + 2 * sub, y + 2 * sub, sub, d - 1);
      }
      dust(ox, oy, size, depth);
      return;
    }

    seedPill.textContent = mode === "mandelbrot" ? "Mandelbrot Set" : `Julia c = ${cr.toFixed(2)} ${ci >= 0 ? "+" : "−"} ${Math.abs(ci).toFixed(2)}i`;
    const img = ctx.createImageData(W, H);
    const d = img.data;
    const aspect = W / H;

    for (let py = 0; py < H; py++) {
      for (let px = 0; px < W; px++) {
        let zr, zi, kr, ki;
        if (mode === "mandelbrot") {
          kr = -0.5 + ((px / W) - 0.5) * 2.8 * aspect;
          ki = ((py / H) - 0.5) * 2.8;
          zr = 0; zi = 0;
        } else {
          zr = ((px / W) - 0.5) * 3.0 * aspect;
          zi = ((py / H) - 0.5) * 3.0;
          kr = cr; ki = ci;
        }
        let it = 0;
        while (zr * zr + zi * zi <= 4 && it < maxIt) {
          const nt = zr * zr - zi * zi + kr;
          zi = 2 * zr * zi + ki;
          zr = nt;
          it++;
        }
        const o = (py * W + px) * 4;
        if (it === maxIt) {
          d[o] = 8; d[o + 1] = 12; d[o + 2] = 26; d[o + 3] = 255;
        } else {
          const t = it / maxIt;
          d[o] = Math.floor(20 + 180 * Math.pow(t, 0.7));
          d[o + 1] = Math.floor(45 + 190 * Math.pow(t, 0.55));
          d[o + 2] = Math.floor(110 + 145 * Math.pow(t, 0.4));
          d[o + 3] = 255;
        }
      }
    }
    ctx.putImageData(img, 0, 0);
  }

  cv.addEventListener("click", (e) => {
    if (mode !== "mandelbrot") return;
    const r = cv.getBoundingClientRect();
    const fx = (e.clientX - r.left) / r.width;
    const fy = (e.clientY - r.top) / r.height;
    const aspect = cv.width / cv.height;
    const kr = Math.max(-2.0, Math.min(0.8, -0.5 + (fx - 0.5) * 2.8 * aspect));
    const ki = Math.max(-1.0, Math.min(1.0, (fy - 0.5) * 2.8));
    crSl.value = kr.toFixed(2);
    ciSl.value = ki.toFixed(2);
    mode = "julia";
    document.querySelectorAll(".m-btn").forEach(b => b.classList.toggle("is-active", b.dataset.mode === "julia"));
    render();
  });

  document.querySelectorAll(".m-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".m-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      mode = btn.dataset.mode;
      render();
    });
  });

  [crSl, ciSl, itSl].forEach(el => el.addEventListener("input", render));
  render();
})();
