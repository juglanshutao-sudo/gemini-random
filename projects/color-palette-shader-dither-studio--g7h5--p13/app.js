(function () {
  "use strict";

  const W = 240, H = 180;
  const PALETTES = {
    mac: { dark: [20, 20, 20], light: [248, 246, 240] },
    gameboy: { dark: [15, 56, 15], light: [155, 188, 15] },
    amber: { dark: [22, 16, 10], light: [245, 176, 65] }
  };

  const sceneSel = document.getElementById("scene-select");
  const palSel = document.getElementById("palette-select");
  const contrastEl = document.getElementById("contrast-slider");
  const biasEl = document.getElementById("bias-slider");
  const contrastVal = document.getElementById("contrast-val");
  const biasVal = document.getElementById("bias-val");

  const cvBayer = document.getElementById("cv-bayer").getContext("2d");
  const cvFs = document.getElementById("cv-fs").getContext("2d");
  const cvAtk = document.getElementById("cv-atk").getContext("2d");
  const stBayer = document.getElementById("stat-bayer");
  const stFs = document.getElementById("stat-fs");
  const stAtk = document.getElementById("stat-atk");

  function buildGrayscale(scene, contrast, bias) {
    const g = new Uint8Array(W * H);
    const cx = W * 0.5, cy = H * 0.5;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        let v = 128;
        if (scene === "sphere") {
          const dx = (x - cx) / 72, dy = (y - cy) / 72;
          const r2 = dx * dx + dy * dy;
          if (r2 <= 1) {
            const dz = Math.sqrt(1 - r2);
            const diff = Math.max(0, dx * -0.45 + dy * -0.55 + dz * 0.7);
            const spec = Math.pow(Math.max(0, dz * 0.85 - dx * 0.35 - dy * 0.4), 10) * 0.55;
            v = (0.12 + diff * 0.85 + spec) * 255;
          } else {
            v = (0.18 + 0.52 * (1 - y / H)) * 255;
          }
        } else if (scene === "gradient") {
          const lin = (x / W) * 255;
          const rad = Math.max(0, 1 - Math.hypot(x - cx, y - cy) / 110) * 255;
          v = y < H * 0.45 ? lin : rad;
        } else if (scene === "waves") {
          const d1 = Math.hypot(x - W * 0.35, y - H * 0.45);
          const d2 = Math.hypot(x - W * 0.68, y - H * 0.58);
          const w = 0.5 + 0.25 * Math.sin(d1 * 0.22) + 0.25 * Math.cos(d2 * 0.19);
          v = w * 255;
        } else {
          // Geometric bust silhouette with lighting
          const head = Math.hypot((x - cx) / 36, (y - H * 0.38) / 42) < 1;
          const shoulders = Math.hypot((x - cx) / 78, (y - H * 0.92) / 52) < 1;
          if (head || shoulders) {
            const lx = (x - cx) / 60;
            const ly = (y - H * 0.35) / 60;
            v = (0.62 - lx * 0.38 - ly * 0.18) * 255;
          } else {
            v = (0.2 + 0.6 * (x / W)) * 255;
          }
        }
        const adj = (v - 127.5) * contrast + 127.5 + bias;
        g[y * W + x] = Math.max(0, Math.min(255, Math.round(adj)));
      }
    }
    return g;
  }

  function paint(ctx, bits, pal) {
    const img = ctx.createImageData(W, H);
    const d = img.data;
    let darkCount = 0;
    for (let i = 0; i < bits.length; i++) {
      const isLight = bits[i] >= 128;
      if (!isLight) darkCount++;
      const rgb = isLight ? pal.light : pal.dark;
      const o = i * 4;
      d[o] = rgb[0];
      d[o + 1] = rgb[1];
      d[o + 2] = rgb[2];
      d[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    return ((darkCount / bits.length) * 100).toFixed(1) + "% ink";
  }

  function renderAll() {
    const contrast = parseFloat(contrastEl.value);
    const bias = parseFloat(biasEl.value);
    contrastVal.textContent = contrast.toFixed(2);
    biasVal.textContent = (bias > 0 ? "+" : "") + bias;

    const gray = buildGrayscale(sceneSel.value, contrast, bias);
    const pal = PALETTES[palSel.value];

    stBayer.textContent = paint(cvBayer, bayerDither(gray, W, H), pal);
    stFs.textContent = paint(cvFs, floydSteinbergDither(gray, W, H), pal);
    stAtk.textContent = paint(cvAtk, atkinsonDither(gray, W, H), pal);
  }

  sceneSel.addEventListener("change", renderAll);
  palSel.addEventListener("change", renderAll);
  contrastEl.addEventListener("input", renderAll);
  biasEl.addEventListener("input", renderAll);

  renderAll();
})();
