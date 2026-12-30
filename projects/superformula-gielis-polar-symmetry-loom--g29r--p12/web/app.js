const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const ids = ["m", "n1", "n2", "n3", "a", "b"];
let lastPts = [];

function getParams() {
  const vals = Object.fromEntries(ids.map(id => [id, +document.getElementById(id).value]));
  ids.forEach(id => { document.getElementById("v" + id).textContent = id === "m" ? String(vals[id]) : vals[id].toFixed(1); });
  return vals;
}

function draw() {
  const { m, n1, n2, n3, a, b } = getParams();
  ctx.clearRect(0, 0, cv.width, cv.height);
  const pts = [];
  let maxR = 1e-6;
  for (let i = 0; i <= 720; i++) {
    const phi = (Math.PI * 2 * i) / 720;
    const s = Math.pow(Math.abs(Math.cos((m * phi) / 4) / a), n2) + Math.pow(Math.abs(Math.sin((m * phi) / 4) / b), n3);
    const r = (s > 1e-12 && Number.isFinite(s)) ? Math.pow(s, -1 / n1) : 0;
    const rf = Number.isFinite(r) ? r : 0;
    if (rf > maxR) maxR = rf;
    pts.push([rf * Math.cos(phi), rf * Math.sin(phi)]);
  }
  lastPts = pts.map(([x, y]) => [x / maxR, y / maxR]);
  const sc = (cv.width * 0.42) / maxR;
  ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.2; ctx.beginPath();
  pts.forEach(([x, y], i) => {
    const px = cv.width / 2 + x * sc, py = cv.height / 2 - y * sc;
    i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
  });
  ctx.closePath(); ctx.stroke();
}

document.getElementById("exportSvg").addEventListener("click", () => {
  const coords = lastPts.map(([x, y]) => `${(150 + x * 120).toFixed(2)},${(150 - y * 120).toFixed(2)}`).join(" ");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300"><polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${coords}"/></svg>`;
  const blob = new Blob([svg], { type: "image/svg+xml" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a"); link.href = url; link.download = "superformula.svg"; link.click();
  URL.revokeObjectURL(url);
});
ids.forEach(id => document.getElementById(id).addEventListener("input", draw));
draw();
