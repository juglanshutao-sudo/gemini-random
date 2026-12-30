function runAnt(rule = "RL", steps = 11000) {
  const c = typeof document !== "undefined" ? document.getElementById("c") : null;
  if (!c) return;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#0b1220"; ctx.fillRect(0, 0, c.width, c.height);
  const dirs = [[0,-1],[1,0],[0,1],[-1,0]], grid = new Map();
  let x = 0, y = 0, d = 0;
  for (let s = 0; s < steps; s++) {
    const key = x + "," + y, col = grid.get(key) || 0;
    d = (d + (rule[col] === "R" ? 1 : 3)) % 4;
    grid.set(key, (col + 1) % rule.length);
    x += dirs[d][0]; y += dirs[d][1];
  }
  const palette = ["#0b1220", "#38bdf8", "#f97316", "#34d399"];
  for (const [k, v] of grid.entries()) {
    const [gx, gy] = k.split(",").map(Number);
    ctx.fillStyle = palette[v % palette.length];
    ctx.fillRect(c.width / 2 + gx * 4, c.height / 2 + gy * 4, 4, 4);
  }
}
runAnt("RL", 11000);
