const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
const famEl = document.getElementById("fam");
const ordEl = document.getElementById("ord");
const RULES = { koch: ["F+F--F+F", 60], cesaro: ["F+F--F+F", 85], minkowski: ["F+F-F-FF+F+F-F", 90] };
function draw() {
  const [rule, deg] = RULES[famEl.value];
  const ord = parseInt(ordEl.value, 10);
  let seq = "F";
  for (let i = 0; i < ord; i++) seq = seq.replace(/F/g, rule);
  let x = 0, y = 0, ang = 0, rad = deg * Math.PI / 180;
  const pts = [[0, 0]];
  for (const ch of seq) {
    if (ch === "F") { x += Math.cos(ang); y += Math.sin(ang); pts.push([x, y]); }
    else if (ch === "+") ang += rad;
    else if (ch === "-") ang -= rad;
  }
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const minx = Math.min(...xs), maxx = Math.max(...xs), miny = Math.min(...ys), maxy = Math.max(...ys);
  const scale = Math.min((canvas.width - 40) / Math.max(maxx - minx, 1e-6), (canvas.height - 40) / Math.max(maxy - miny, 1e-6));
  const ox = (canvas.width - (maxx - minx) * scale) / 2 - minx * scale;
  const oy = (canvas.height - (maxy - miny) * scale) / 2 + maxy * scale;
  ctx.fillStyle = "#020617"; ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.beginPath();
  pts.forEach(([px, py], i) => { const sx = px * scale + ox, sy = oy - py * scale; if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy); });
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.6; ctx.stroke();
}
famEl.addEventListener("change", draw);
ordEl.addEventListener("input", draw);
draw();
