const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const ordEl = document.getElementById("ord"), angEl = document.getElementById("ang"), infoEl = document.getElementById("info");
let lastPts = [];
function expand(order) {
  let s = "A";
  for (let i = 0; i < order; i++) {
    let nxt = "";
    for (const ch of s) nxt += ch === "A" ? "A-B--B+A++AA+B-" : (ch === "B" ? "+A-BB--B-A++A+B" : ch);
    s = nxt;
  }
  return s;
}
function genPoints(order, deg) {
  const s = expand(order), rad = deg * Math.PI / 180;
  let x = 0, y = 0, h = 0; const pts = [[0, 0]];
  for (const ch of s) {
    if (ch === "A" || ch === "B") { x += Math.cos(h); y += Math.sin(h); pts.push([x, y]); }
    else if (ch === "+") h += rad;
    else if (ch === "-") h -= rad;
  }
  return pts;
}
function draw() {
  const ord = parseInt(ordEl.value, 10), deg = parseFloat(angEl.value);
  lastPts = genPoints(ord, deg);
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [x, y] of lastPts) { if (x<minX) minX=x; if (x>maxX) maxX=x; if (y<minY) minY=y; if (y>maxY) maxY=y; }
  const span = Math.max(maxX - minX, maxY - minY, 1e-9), pad = 28, sc = Math.min(cv.width - 2*pad, cv.height - 2*pad) / span;
  ctx.fillStyle = "#090d12"; ctx.fillRect(0, 0, cv.width, cv.height);
  for (let i = 1; i < lastPts.length; i++) {
    ctx.strokeStyle = `hsl(${(i / lastPts.length) * 280 + 160}, 85%, 60%)`; ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(pad + (lastPts[i-1][0] - minX) * sc, pad + (lastPts[i-1][1] - minY) * sc);
    ctx.lineTo(pad + (lastPts[i][0] - minX) * sc, pad + (lastPts[i][1] - minY) * sc);
    ctx.stroke();
  }
  infoEl.textContent = `Order=${ord} | Angle=${deg}° | Segments=${lastPts.length - 1}`;
}
document.getElementById("exportSvg").onclick = () => {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [x, y] of lastPts) { if (x<minX) minX=x; if (x>maxX) maxX=x; if (y<minY) minY=y; if (y>maxY) maxY=y; }
  const span = Math.max(maxX - minX, maxY - minY, 1e-9), sc = 752 / span;
  const poly = lastPts.map(([x, y]) => `${(24 + (x - minX)*sc).toFixed(2)},${(24 + (y - minY)*sc).toFixed(2)}`).join(" ");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800"><rect width="100%" height="100%" fill="#090d12"/><polyline fill="none" stroke="#58a6ff" stroke-width="1.4" points="${poly}"/></svg>`;
  const blob = new Blob([svg], {type: "image/svg+xml;charset=utf-8"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "gosper_flowsnake.svg"; a.click();
};
ordEl.oninput = draw; angEl.oninput = draw; draw();
