const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
function renderHalftone() {
  if (!ctx) return;
  const W = canvas.width, H = canvas.height, step = 12;
  ctx.fillStyle = "#f8fafc"; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = "#0f172a";
  for (let y = step / 2; y < H; y += step) {
    for (let x = step / 2; x < W; x += step) {
      const lum = 0.5 + 0.45 * Math.sin(x * 0.02) * Math.cos(y * 0.02);
      const rad = (1 - lum) * (step * 0.48);
      ctx.beginPath(); ctx.arc(x, y, rad, 0, Math.PI * 2); ctx.fill();
    }
  }
}
if (canvas) renderHalftone();
