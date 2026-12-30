const COLORS = ["#090d16", "#38bdf8", "#ef4444", "#facc15"];
const PRESETS = {
  clock: () => [[0,3,3,3,0],[1,0,0,0,3],[0,2,3,3,0]],
  diode_fwd: () => [[0,0,0,3,3,0,0,0,0],[2,1,3,3,0,3,3,3,3],[0,0,0,3,3,0,0,0,0]],
  diode_rev: () => [[0,0,0,3,3,0,0,0,0],[3,3,3,3,0,3,3,1,2],[0,0,0,3,3,0,0,0,0]],
  or_ab: () => [[2,1,3,3,0,0,0,0],[0,0,0,0,3,0,0,0],[0,0,0,3,3,3,3,3],[0,0,0,0,3,0,0,0],[3,3,3,3,0,0,0,0]],
};
let g = PRESETS.clock(), tick = 0, running = true;
const cv = document.getElementById("c"), ctx = cv.getContext("2d"), hud = document.getElementById("hud");

function step() {
  const H = g.length, W = g[0].length;
  g = g.map((row, r) => row.map((v, c) => {
    if (v === 0) return 0; if (v === 1) return 2; if (v === 2) return 3;
    let h = 0;
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++)
      if ((dr || dc) && g[r+dr]?.[c+dc] === 1) h++;
    return (h === 1 || h === 2) ? 1 : 3;
  }));
  tick++;
}

function draw() {
  ctx.fillStyle = "#090d16"; ctx.fillRect(0, 0, cv.width, cv.height);
  const H = g.length, W = g[0].length;
  const s = Math.min(Math.floor((cv.width - 20) / W), Math.floor((cv.height - 20) / H));
  const ox = Math.floor((cv.width - W * s) / 2), oy = Math.floor((cv.height - H * s) / 2);
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    ctx.fillStyle = COLORS[g[r][c]];
    ctx.fillRect(ox + c * s + 1, oy + r * s + 1, s - 2, s - 2);
  }
  hud.textContent = `Tick: ${tick} (Click cell to cycle state)`;
}

cv.onclick = (e) => {
  const rect = cv.getBoundingClientRect(), H = g.length, W = g[0].length;
  const s = Math.min(Math.floor((cv.width - 20) / W), Math.floor((cv.height - 20) / H));
  const ox = Math.floor((cv.width - W * s) / 2), oy = Math.floor((cv.height - H * s) / 2);
  const c = Math.floor((e.clientX - rect.left - ox) / s), r = Math.floor((e.clientY - rect.top - oy) / s);
  if (r >= 0 && r < H && c >= 0 && c < W) { g[r][c] = (g[r][c] + 1) % 4; draw(); }
};
document.getElementById("toggle").onclick = (e) => { running = !running; e.target.textContent = running ? "Pause" : "Play"; };
document.getElementById("stepBtn").onclick = () => { running = false; document.getElementById("toggle").textContent = "Play"; step(); draw(); };
document.getElementById("resetBtn").onclick = () => { g = PRESETS[document.getElementById("preset").value](); tick = 0; draw(); };
document.getElementById("preset").onchange = (e) => { g = PRESETS[e.target.value](); tick = 0; draw(); };
draw();
setInterval(() => { if (running) { step(); draw(); } }, 260);
