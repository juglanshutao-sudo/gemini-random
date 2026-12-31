const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const modeEl = document.getElementById("mode");

function drawCantor(x, y, s, d) {
  if (d === 0) { ctx.fillRect(x, y, s, s); return; }
  const ns = s / 3;
  drawCantor(x, y, ns, d - 1);
  drawCantor(x + 2 * ns, y, ns, d - 1);
  drawCantor(x, y + 2 * ns, ns, d - 1);
  drawCantor(x + 2 * ns, y + 2 * ns, ns, d - 1);
}

function render() {
  const m = modeEl.value;
  if (m === "cantor") {
    ctx.fillStyle = "#090d16"; ctx.fillRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = "#38bdf8";
    drawCantor(140, 20, 440, 4);
    return;
  }
  const img = ctx.createImageData(cv.width, cv.height);
  const maxIter = 56;
  for (let py = 0; py < cv.height; py++) {
    for (let px = 0; px < cv.width; px++) {
      let zr = m === "mandelbrot" ? 0 : (px / cv.width) * 3.4 - 1.7;
      let zi = m === "mandelbrot" ? 0 : (py / cv.height) * 2.4 - 1.2;
      const cr = m === "mandelbrot" ? (px / cv.width) * 3.0 - 2.1 : -0.7;
      const ci = m === "mandelbrot" ? (py / cv.height) * 2.2 - 1.1 : 0.27015;
      let k = 0;
      while (zr * zr + zi * zi <= 4 && k < maxIter) {
        const nr = zr * zr - zi * zi + cr;
        zi = 2 * zr * zi + ci;
        zr = nr; k++;
      }
      const idx = (py * cv.width + px) * 4;
      const v = k === maxIter ? 0 : Math.floor((k / maxIter) * 255);
      img.data[idx] = v; img.data[idx + 1] = Math.floor(v * 0.7); img.data[idx + 2] = 255 - v; img.data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
}
modeEl.addEventListener("change", render);
render();
