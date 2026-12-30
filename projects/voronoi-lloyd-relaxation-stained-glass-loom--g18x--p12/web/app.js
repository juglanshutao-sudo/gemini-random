const cv = document.getElementById("cv");
const ctx = cv ? cv.getContext("2d") : null;
let sites = [];

function clipHP(poly, a, b, c) {
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const p1 = poly[i], p2 = poly[(i + 1) % poly.length];
    const d1 = a*p1[0] + b*p1[1] - c, d2 = a*p2[0] + b*p2[1] - c;
    if (d1 <= 1e-9) out.push(p1);
    if ((d1 <= 1e-9) !== (d2 <= 1e-9)) {
      const t = d1 / (d1 - d2);
      out.push([p1[0] + t*(p2[0]-p1[0]), p1[1] + t*(p2[1]-p1[1])]);
    }
  }
  return out;
}

function computeCells(pts, w, h) {
  return pts.map(([xi, yi], i) => {
    let poly = [[0,0],[w,0],[w,h],[0,h]];
    for (let j = 0; j < pts.length; j++) {
      if (i === j) continue;
      const [xj, yj] = pts[j];
      poly = clipHP(poly, xj-xi, yj-yi, 0.5*(xj*xj+yj*yj-xi*xi-yi*yi));
    }
    return poly;
  });
}

if (typeof document !== "undefined" && ctx) {
  function init() { sites = Array.from({length: 36}, () => [Math.random()*cv.width, Math.random()*cv.height]); draw(); }
  function draw() {
    ctx.clearRect(0, 0, cv.width, cv.height);
    const cells = computeCells(sites, cv.width, cv.height);
    cells.forEach((poly, i) => {
      if (poly.length < 3) return;
      ctx.beginPath();
      poly.forEach((p, k) => k === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1]));
      ctx.closePath();
      ctx.fillStyle = `hsl(${(i * 37) % 360}, 62%, 38%)`;
      ctx.fill();
      ctx.strokeStyle = "#0f172a"; ctx.lineWidth = 2; ctx.stroke();
    });
  }
  document.getElementById("step").onclick = () => {
    const cells = computeCells(sites, cv.width, cv.height);
    sites = cells.map((poly, i) => {
      if (poly.length < 3) return sites[i];
      let a2 = 0, cx = 0, cy = 0;
      for (let k = 0; k < poly.length; k++) {
        const [x0,y0] = poly[k], [x1,y1] = poly[(k+1)%poly.length], cr = x0*y1 - x1*y0;
        a2 += cr; cx += (x0+x1)*cr; cy += (y0+y1)*cr;
      }
      return Math.abs(a2) > 1e-6 ? [cx/(3*a2), cy/(3*a2)] : sites[i];
    });
    draw();
  };
  document.getElementById("reset").onclick = init;
  init();
}
