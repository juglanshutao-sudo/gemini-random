(() => {
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const modeEl = document.getElementById("mode");
  const pEl = document.getElementById("param");
  const pVal = document.getElementById("pval");

  function draw() {
    const mode = modeEl.value;
    const raw = parseFloat(pEl.value);
    ctx.fillStyle = "#090d16";
    ctx.fillRect(0, 0, cv.width, cv.height);
    if (mode === "chirikov") {
      pVal.textContent = `K = ${raw.toFixed(2)}`;
      const twoPi = 2 * Math.PI;
      for (let oi = 0; oi < 24; oi++) {
        let p = (oi + 0.5) * twoPi / 24;
        let th = 0.5 + oi * 0.21;
        ctx.fillStyle = `hsl(${(oi * 15) % 360}, 82%, 62%)`;
        for (let s = 0; s < 500; s++) {
          p = (p + raw * Math.sin(th)) % twoPi;
          if (p < 0) p += twoPi;
          th = (th + p) % twoPi;
          if (th < 0) th += twoPi;
          ctx.fillRect((th / twoPi) * cv.width, cv.height - (p / twoPi) * cv.height, 1.5, 1.5);
        }
      }
    } else if (mode === "tinkerbell") {
      const a = Math.max(0.55, Math.min(0.95, 0.55 + raw * 0.14));
      pVal.textContent = `a = ${a.toFixed(2)}`;
      let x = -0.72, y = -0.64;
      ctx.fillStyle = "#38bdf8";
      for (let s = 0; s < 14000; s++) {
        const xn = x * x - y * y + a * x - 0.6013 * y;
        const yn = 2 * x * y + 2.0 * x + 0.5 * y;
        if (!Number.isFinite(xn) || !Number.isFinite(yn) || Math.abs(xn) > 10 || Math.abs(yn) > 10) break;
        x = xn; y = yn;
        if (s > 100) ctx.fillRect((x + 1.5) / 2.8 * cv.width, (1.6 - y) / 3.0 * cv.height, 1.3, 1.3);
      }
    } else {
      const a = Math.max(0.8, Math.min(1.8, 0.8 + raw * 0.35));
      pVal.textContent = `a = ${a.toFixed(2)}`;
      let x = 0.0, y = 0.0;
      ctx.fillStyle = "#f472b6";
      for (let s = 0; s < 12000; s++) {
        const xn = 1.0 - a * Math.abs(x) + y;
        const yn = 0.5 * x;
        if (!Number.isFinite(xn) || !Number.isFinite(yn) || Math.abs(xn) > 10 || Math.abs(yn) > 10) break;
        x = xn; y = yn;
        if (s > 100) ctx.fillRect((x + 1.6) / 3.2 * cv.width, (1.0 - y) / 2.0 * cv.height, 1.3, 1.3);
      }
    }
  }
  modeEl.addEventListener("change", draw);
  pEl.addEventListener("input", draw);
  draw();
})();
