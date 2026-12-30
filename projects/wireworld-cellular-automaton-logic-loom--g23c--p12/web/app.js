const COLORS = ["#0f172a", "#38bdf8", "#f97316", "#facc15"];
let grid = [[0,3,3,3,0],[3,0,0,0,3],[0,1,2,3,0]];
function step(g) {
  const H = g.length, W = g[0].length;
  return g.map((row, r) => row.map((v, c) => {
    if (v === 1) return 2;
    if (v === 2) return 3;
    if (v !== 3) return 0;
    let cnt = 0;
    for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
      if (!dr && !dc) continue;
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < H && nc >= 0 && nc < W && g[nr][nc] === 1) cnt++;
    }
    return (cnt === 1 || cnt === 2) ? 1 : 3;
  }));
}
if (typeof document !== "undefined") {
  const cv = document.getElementById("c");
  if (cv) {
    const ctx = cv.getContext("2d");
    setInterval(() => {
      grid = step(grid);
      grid.forEach((row, r) => row.forEach((v, c) => { ctx.fillStyle = COLORS[v]; ctx.fillRect(c * 60 + 50, r * 60 + 30, 54, 54); }));
    }, 250);
  }
}
