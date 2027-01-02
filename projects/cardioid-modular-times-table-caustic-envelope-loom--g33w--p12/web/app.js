const canvas = document.getElementById("loom");
const ctx = canvas.getContext("2d");
const nEl = document.getElementById("n");
const mEl = document.getElementById("m");
const nVal = document.getElementById("nVal");
const mVal = document.getElementById("mVal");
let anim = true;

function draw() {
  const N = parseInt(nEl.value, 10);
  const M = parseFloat(mEl.value);
  nVal.textContent = N;
  mVal.textContent = M.toFixed(2);
  ctx.fillStyle = "#020617";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const cx = canvas.width / 2, cy = canvas.height / 2, R = 250;
  ctx.strokeStyle = "#334155";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.stroke();
  for (let i = 0; i < N; i++) {
    const a1 = (2 * Math.PI * i) / N;
    const a2 = (2 * Math.PI * ((M * i) % N)) / N;
    ctx.strokeStyle = `hsla(${(i / N) * 320 + 180}, 85%, 65%, 0.48)`;
    ctx.lineWidth = 1.0;
    ctx.beginPath();
    ctx.moveTo(cx + R * Math.cos(a1), cy + R * Math.sin(a1));
    ctx.lineTo(cx + R * Math.cos(a2), cy + R * Math.sin(a2));
    ctx.stroke();
  }
}

function tick() {
  if (anim) {
    let m = parseFloat(mEl.value) + 0.015;
    if (m > 12) m = 2;
    mEl.value = m.toFixed(2);
  }
  draw();
  requestAnimationFrame(tick);
}

document.getElementById("anim").onclick = () => { anim = !anim; };
document.getElementById("svg").onclick = () => {
  const N = parseInt(nEl.value, 10), M = parseFloat(mEl.value), R = 250, cx = 290, cy = 290;
  const parts = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="580" height="580" viewBox="0 0 580 580">`,
    `<rect width="100%" height="100%" fill="#020617"/>`,
    `<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="#334155" stroke-width="1"/>`,
  ];
  for (let i = 0; i < N; i++) {
    const a1 = (2 * Math.PI * i) / N, a2 = (2 * Math.PI * ((M * i) % N)) / N;
    parts.push(`<line x1="${(cx + R * Math.cos(a1)).toFixed(2)}" y1="${(cy + R * Math.sin(a1)).toFixed(2)}" x2="${(cx + R * Math.cos(a2)).toFixed(2)}" y2="${(cy + R * Math.sin(a2)).toFixed(2)}" stroke="#38bdf8" stroke-opacity="0.5"/>`);
  }
  parts.push("</svg>");
  const url = URL.createObjectURL(new Blob([parts.join("\n")], { type: "image/svg+xml" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `caustic_N${N}_M${M.toFixed(2)}.svg`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
requestAnimationFrame(tick);
