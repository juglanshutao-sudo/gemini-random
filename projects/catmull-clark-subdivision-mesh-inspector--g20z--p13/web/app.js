const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
let angle = 0.4;
const CUBE_V = [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]];
const CUBE_F = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[2,3,7,6],[0,4,7,3],[1,2,6,5]];
function drawMesh(V, F) {
  if (!cv) return;
  const ctx = cv.getContext("2d");
  ctx.clearRect(0, 0, cv.width, cv.height);
  const c = Math.cos(angle), s = Math.sin(angle);
  const proj = V.map(([x, y, z]) => {
    const xr = x * c - z * s, zr = x * s + z * c;
    const sc = 260 / (zr + 4.2);
    return [cv.width / 2 + xr * sc, cv.height / 2 - y * sc];
  });
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.4;
  for (const f of F) {
    ctx.beginPath();
    f.forEach((vi, i) => i === 0 ? ctx.moveTo(...proj[vi]) : ctx.lineTo(...proj[vi]));
    ctx.closePath(); ctx.stroke();
  }
}
if (cv) { drawMesh(CUBE_V, CUBE_F); }
