let V = [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]];
let F = [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]];
function draw(angle = 0.5) {
  const c = typeof document !== "undefined" ? document.getElementById("c") : null;
  if (!c) return;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#0b1220";
  ctx.fillRect(0, 0, c.width, c.height);
  const ca = Math.cos(angle), sa = Math.sin(angle);
  const proj = p => [c.width / 2 + (p[0] * ca - p[2] * sa) * 140, c.height / 2 + p[1] * 140];
  ctx.strokeStyle = "#38bdf8";
  for (const [a, b, d] of F) {
    const p1 = proj(V[a]), p2 = proj(V[b]), p3 = proj(V[d]);
    ctx.beginPath(); ctx.moveTo(...p1); ctx.lineTo(...p2); ctx.lineTo(...p3); ctx.closePath(); ctx.stroke();
  }
}
draw(0.6);
