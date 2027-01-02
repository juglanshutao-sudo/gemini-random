const W = 120, H = 90;
const COLORS = ["#0f172a", "#eab308", "#38bdf8", "#64748b", "#92400e", "#f97316"];
let grid = new Uint8Array(W * H);
let brush = 1, drawing = false;
const canvas = typeof document !== "undefined" ? document.getElementById("c") : null;
const ctx = canvas ? canvas.getContext("2d") : null;
function step() {
  for (let r = H - 2; r >= 0; r--) {
    for (let c = 0; c < W; c++) {
      const i = r * W + c, v = grid[i];
      if (v === 1) {
        if (grid[i + W] === 0 || grid[i + W] === 2) { const t = grid[i + W]; grid[i + W] = 1; grid[i] = t; }
        else if (c > 0 && grid[i + W - 1] === 0) { grid[i + W - 1] = 1; grid[i] = 0; }
        else if (c + 1 < W && grid[i + W + 1] === 0) { grid[i + W + 1] = 1; grid[i] = 0; }
      } else if (v === 2) {
        if (grid[i + W] === 0) { grid[i + W] = 2; grid[i] = 0; }
        else if (c > 0 && grid[i - 1] === 0 && Math.random() < 0.5) { grid[i - 1] = 2; grid[i] = 0; }
        else if (c + 1 < W && grid[i + 1] === 0) { grid[i + 1] = 2; grid[i] = 0; }
      }
    }
  }
}
function render() {
  if (!ctx) return;
  const sx = canvas.width / W, sy = canvas.height / H;
  for (let r = 0; r < H; r++) {
    for (let c = 0; c < W; c++) {
      ctx.fillStyle = COLORS[grid[r * W + c]];
      ctx.fillRect(c * sx, r * sy, sx + 0.5, sy + 0.5);
    }
  }
}
if (canvas) {
  canvas.addEventListener("pointerdown", () => { drawing = true; });
  canvas.addEventListener("pointerup", () => { drawing = false; });
  canvas.addEventListener("pointermove", (e) => {
    if (!drawing) return;
    const rect = canvas.getBoundingClientRect();
    const cx = Math.floor(((e.clientX - rect.left) / rect.width) * W);
    const cy = Math.floor(((e.clientY - rect.top) / rect.height) * H);
    for (let dr = -2; dr <= 2; dr++) for (let dc = -2; dc <= 2; dc++) {
      const nr = cy + dr, nc = cx + dc;
      if (nr >= 0 && nr < H && nc >= 0 && nc < W) grid[nr * W + nc] = brush;
    }
  });
  setInterval(() => { step(); render(); }, 33);
}
