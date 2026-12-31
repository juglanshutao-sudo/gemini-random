const canvas = document.getElementById("scene");
const ctx = canvas.getContext("2d");
const W = canvas.width, H = canvas.height;
const segments = [
  [[0, 0], [W, 0]], [[W, 0], [W, H]], [[W, H], [0, H]], [[0, H], [0, 0]],
  [[130, 90], [230, 90]], [[230, 90], [230, 170]], [[230, 170], [130, 170]], [[130, 170], [130, 90]],
  [[380, 110], [490, 150]], [[490, 150], [440, 250]], [[440, 250], [380, 110]],
  [[170, 290], [330, 290]], [[330, 290], [330, 340]], [[330, 340], [170, 340]], [[170, 340], [170, 290]],
];
let light = [310, 220];

function rayHit(ox, oy, dx, dy, seg) {
  const [a, b] = seg;
  const sx = b[0] - a[0], sy = b[1] - a[1];
  const denom = dx * sy - dy * sx;
  if (Math.abs(denom) < 1e-10) return null;
  const qpx = a[0] - ox, qpy = a[1] - oy;
  const t = (qpx * sy - qpy * sx) / denom;
  const u = (qpx * dy - qpy * dx) / denom;
  return (t >= 0 && u >= -1e-7 && u <= 1 + 1e-7) ? t : null;
}

function draw() {
  ctx.fillStyle = "#0b1120";
  ctx.fillRect(0, 0, W, H);
  const [ox, oy] = light;
  const angles = [];
  for (const [a, b] of segments) {
    for (const p of [a, b]) {
      const ang = Math.atan2(p[1] - oy, p[0] - ox);
      angles.push(ang - 1e-4, ang, ang + 1e-4);
    }
  }
  const hits = [];
  for (const ang of angles) {
    const dx = Math.cos(ang), dy = Math.sin(ang);
    let best = Infinity;
    for (const seg of segments) {
      const t = rayHit(ox, oy, dx, dy, seg);
      if (t !== null && t < best) best = t;
    }
    if (isFinite(best)) hits.push([ang, ox + dx * best, oy + dy * best]);
  }
  hits.sort((a, b) => a[0] - b[0]);
  if (hits.length >= 3) {
    ctx.beginPath();
    ctx.moveTo(hits[0][1], hits[0][2]);
    for (let i = 1; i < hits.length; i++) ctx.lineTo(hits[i][1], hits[i][2]);
    ctx.closePath();
    ctx.fillStyle = "rgba(250, 204, 21, 0.28)";
    ctx.fill();
  }
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2;
  for (const [a, b] of segments) {
    ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
  }
  ctx.fillStyle = "#facc15";
  ctx.beginPath(); ctx.arc(ox, oy, 6, 0, Math.PI * 2); ctx.fill();
}

canvas.addEventListener("mousemove", (e) => {
  const r = canvas.getBoundingClientRect();
  light = [e.clientX - r.left, e.clientY - r.top];
  draw();
});
draw();
