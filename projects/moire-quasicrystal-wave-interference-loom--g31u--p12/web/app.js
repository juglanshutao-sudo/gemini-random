function render() {
  const sym = parseInt(document.getElementById("sym").value, 10);
  const twist = parseFloat(document.getElementById("twist").value) * Math.PI / 180;
  document.getElementById("sval").textContent = sym;
  document.getElementById("tval").textContent = (twist * 180 / Math.PI).toFixed(1);
  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const img = ctx.createImageData(cv.width, cv.height);
  const W = cv.width, H = cv.height, freq = 10.0;
  const angles = [];
  for (let k = 0; k < sym; k++) angles.push(k * Math.PI / sym);
  for (let py = 0; py < H; py++) {
    const y = (py / H - 0.5) * 2 * Math.PI;
    for (let px = 0; px < W; px++) {
      const x = (px / W - 0.5) * 2 * Math.PI;
      let acc = 0;
      for (let k = 0; k < sym; k++) {
        const th = angles[k];
        acc += Math.cos(freq * (x * Math.cos(th) + y * Math.sin(th)));
        acc += Math.cos(freq * (x * Math.cos(th + twist) + y * Math.sin(th + twist)));
      }
      const val = Math.max(0, Math.min(255, Math.floor(127.5 * (1 + acc / (2 * sym)))));
      const idx = 4 * (py * W + px);
      img.data[idx] = val;
      img.data[idx + 1] = Math.floor(val * 0.85);
      img.data[idx + 2] = 255 - Math.floor(val * 0.5);
      img.data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
}
if (typeof document !== "undefined") {
  document.getElementById("sym").addEventListener("input", render);
  document.getElementById("twist").addEventListener("input", render);
  render();
}
