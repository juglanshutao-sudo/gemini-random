const cv = document.getElementById("cv");
const ctx = cv ? cv.getContext("2d") : null;
const pts = [[80,300],[200,100],[360,310],[520,110],[680,270]];

function drawTCB() {
  if (!ctx) return;
  const T = parseFloat(document.getElementById("T").value);
  const C = parseFloat(document.getElementById("C").value);
  const B = parseFloat(document.getElementById("B").value);
  ctx.clearRect(0, 0, cv.width, cv.height);
  const ds = [], dd = [];
  for (let i = 0; i < pts.length; i++) {
    const p = i > 0 ? [pts[i][0]-pts[i-1][0], pts[i][1]-pts[i-1][1]] : [pts[1][0]-pts[0][0], pts[1][1]-pts[0][1]];
    const n = i < pts.length-1 ? [pts[i+1][0]-pts[i][0], pts[i+1][1]-pts[i][1]] : [pts[i][0]-pts[i-1][0], pts[i][1]-pts[i-1][1]];
    ds.push([0.5*(1-T)*(1+B)*(1+C)*p[0]+0.5*(1-T)*(1-B)*(1-C)*n[0], 0.5*(1-T)*(1+B)*(1+C)*p[1]+0.5*(1-T)*(1-B)*(1-C)*n[1]]);
    dd.push([0.5*(1-T)*(1+B)*(1-C)*p[0]+0.5*(1-T)*(1-B)*(1+C)*n[0], 0.5*(1-T)*(1+B)*(1-C)*p[1]+0.5*(1-T)*(1-B)*(1+C)*n[1]]);
  }
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.5; ctx.beginPath();
  for (let i = 0; i < pts.length - 1; i++) {
    for (let s = 0; s <= 30; s++) {
      const u = s / 30, u2 = u*u, u3 = u2*u;
      const x = (2*u3-3*u2+1)*pts[i][0] + (u3-2*u2+u)*ds[i][0] + (-2*u3+3*u2)*pts[i+1][0] + (u3-u2)*dd[i+1][0];
      const y = (2*u3-3*u2+1)*pts[i][1] + (u3-2*u2+u)*ds[i][1] + (-2*u3+3*u2)*pts[i+1][1] + (u3-u2)*dd[i+1][1];
      if (i === 0 && s === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
  }
  ctx.stroke();
  ctx.fillStyle = "#f97316";
  pts.forEach(([x,y]) => { ctx.beginPath(); ctx.arc(x, y, 5, 0, Math.PI*2); ctx.fill(); });
}

if (typeof document !== "undefined" && ctx) {
  ["T","C","B"].forEach(id => document.getElementById(id).oninput = drawTCB);
  drawTCB();
}
