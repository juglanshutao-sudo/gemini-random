const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), isoEl = document.getElementById("iso");
const balls = [{x:140,y:160,vx:1.8,vy:1.2,r:48},{x:300,y:180,vx:-1.4,vy:1.5,r:54},{x:220,y:110,vx:1.1,vy:-1.7,r:42}];
function tick() {
  const iso = +isoEl.value, step = 12, cols = cv.width / step, rows = cv.height / step;
  for (const b of balls) { b.x += b.vx; b.y += b.vy; if (b.x < 40 || b.x > cv.width - 40) b.vx *= -1; if (b.y < 40 || b.y > cv.height - 40) b.vy *= -1; }
  const field = Array.from({ length: rows + 1 }, (_, j) => Array.from({ length: cols + 1 }, (_, i) => {
    const x = i * step, y = j * step;
    let s = 0; for (const b of balls) s += (b.r * b.r) / ((x - b.x) ** 2 + (y - b.y) ** 2 + 1);
    return s;
  }));
  ctx.fillStyle = "#0b1020"; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2; ctx.beginPath();
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    const v00 = field[j][i], v10 = field[j][i+1], v11 = field[j+1][i+1], v01 = field[j+1][i];
    const x = i * step, y = j * step, pts = [];
    const mix = (a, b, p, q) => p + ((iso - a) / (b - a + 1e-9)) * (q - p);
    if ((v00 >= iso) !== (v10 >= iso)) pts.push([mix(v00, v10, x, x + step), y]);
    if ((v10 >= iso) !== (v11 >= iso)) pts.push([x + step, mix(v10, v11, y, y + step)]);
    if ((v11 >= iso) !== (v01 >= iso)) pts.push([mix(v11, v01, x + step, x), y + step]);
    if ((v01 >= iso) !== (v00 >= iso)) pts.push([x, mix(v01, v00, y + step, y)]);
    for (let k = 0; k + 1 < pts.length; k += 2) { ctx.moveTo(pts[k][0], pts[k][1]); ctx.lineTo(pts[k+1][0], pts[k+1][1]); }
  }
  ctx.stroke(); requestAnimationFrame(tick);
}
tick();
