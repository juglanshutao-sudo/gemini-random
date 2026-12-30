const POLY = [[80,80],[260,140],[440,80],[390,340],[260,240],[120,340]];
function draw() {
  const c = typeof document !== "undefined" ? document.getElementById("c") : null;
  if (!c) return;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#0b1220"; ctx.fillRect(0, 0, c.width, c.height);
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
  ctx.beginPath();
  POLY.forEach((p, i) => i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
  ctx.closePath(); ctx.stroke();
}
draw();
