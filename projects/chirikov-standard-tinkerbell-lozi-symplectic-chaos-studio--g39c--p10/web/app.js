const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const mapSel = document.getElementById("map");
const pInput = document.getElementById("param");
const pVal = document.getElementById("pval");

function draw() {
  const mode = mapSel.value;
  const K = parseFloat(pInput.value);
  pVal.textContent = K.toFixed(2);
  ctx.fillStyle = "#06090f";
  ctx.fillRect(0, 0, cv.width, cv.height);
  const twoPi = 2 * Math.PI;
  if (mode === "chirikov") {
    for (let s = 0; s < 24; s++) {
      let th = (s * 0.26) % twoPi, p = ((s * 0.37) + 0.1) % twoPi;
      ctx.fillStyle = `hsl(${(s * 15) % 360}, 80%, 62%)`;
      for (let i = 0; i < 600; i++) {
        p = ((p + K * Math.sin(th)) % twoPi + twoPi) % twoPi;
        th = ((th + p) % twoPi + twoPi) % twoPi;
        ctx.fillRect((th / twoPi) * cv.width, cv.height - (p / twoPi) * cv.height, 1.5, 1.5);
      }
    }
  } else if (mode === "tinkerbell") {
    let x = -0.72, y = -0.64;
    ctx.fillStyle = "#38bdf8";
    for (let i = 0; i < 12000; i++) {
      const xn = x * x - y * y + 0.9 * x - 0.6013 * y;
      const yn = 2 * x * y + 2.0 * x + 0.5 * y;
      if (!Number.isFinite(xn) || Math.abs(xn) > 10) break;
      x = xn; y = yn;
      if (i > 100) ctx.fillRect(((x + 1.4) / 2.2) * cv.width, cv.height - ((y + 1.6) / 2.4) * cv.height, 1.2, 1.2);
    }
  } else {
    let x = 0.1, y = 0.0;
    const a = Math.min(1.8, Math.max(0.8, K));
    ctx.fillStyle = "#f472b6";
    for (let i = 0; i < 10000; i++) {
      const xn = 1 - a * Math.abs(x) + y;
      const yn = 0.5 * x;
      if (!Number.isFinite(xn) || Math.abs(xn) > 10) break;
      x = xn; y = yn;
      if (i > 100) ctx.fillRect(((x + 1.8) / 3.4) * cv.width, cv.height - ((y + 1.0) / 2.0) * cv.height, 1.2, 1.2);
    }
  }
}
document.getElementById("render").addEventListener("click", draw);
pInput.addEventListener("input", draw);
mapSel.addEventListener("change", draw);
draw();
