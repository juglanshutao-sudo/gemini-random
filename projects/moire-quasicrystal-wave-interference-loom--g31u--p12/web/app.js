const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");

function render() {
  const sym = parseInt(document.getElementById("sym").value, 10);
  const tw = parseFloat(document.getElementById("tw").value) * Math.PI / 180;
  const freq = parseFloat(document.getElementById("fr").value);
  const phase = parseFloat(document.getElementById("ph").value);
  document.getElementById("symv").textContent = String(sym);
  document.getElementById("twv").textContent = (tw * 180 / Math.PI).toFixed(1);
  document.getElementById("frv").textContent = freq.toFixed(1);
  document.getElementById("phv").textContent = phase.toFixed(1);

  const W = cv.width, H = cv.height;
  const img = ctx.createImageData(W, H);
  const step = (sym % 2 === 1) ? (2 * Math.PI / sym) : (Math.PI / sym);
  for (let py = 0; py < H; py++) {
    // V2 fix (R5 #9): symmetric [-pi, pi] grid matching np.linspace
    const y = -Math.PI + (2 * Math.PI * py) / (H - 1);
    for (let px = 0; px < W; px++) {
      const x = -Math.PI + (2 * Math.PI * px) / (W - 1);
      let acc = 0;
      for (let k = 0; k < sym; k++) {
        const a1 = k * step;
        const a2 = tw + a1;
        acc += Math.cos(freq * (x * Math.cos(a1) + y * Math.sin(a1)) + phase);
        acc += Math.cos(freq * (x * Math.cos(a2) + y * Math.sin(a2)) + phase);
      }
      const v = Math.max(0, Math.min(1, (acc / (2 * sym) + 1) * 0.5));
      const idx = (py * W + px) * 4;
      img.data[idx] = Math.floor(20 + 225 * v);
      img.data[idx + 1] = Math.floor(35 + 180 * Math.sin(v * Math.PI));
      img.data[idx + 2] = Math.floor(90 + 160 * (1 - v));
      img.data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
}

["sym", "tw", "fr", "ph"].forEach((id) => document.getElementById(id).addEventListener("input", render));
document.getElementById("export").addEventListener("click", () => {
  const a = document.createElement("a");
  a.download = "moire-quasicrystal.png";
  a.href = cv.toDataURL("image/png");
  a.click();
});
render();
