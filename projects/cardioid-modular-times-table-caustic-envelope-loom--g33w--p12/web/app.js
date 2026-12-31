const canvas = document.getElementById("loom");
const ctx = canvas.getContext("2d");
const nEl = document.getElementById("nPts");
const mEl = document.getElementById("mult");
let playing = true;

function draw() {
  const N = parseInt(nEl.value, 10);
  let m = parseFloat(mEl.value);
  if (playing) {
    m = m + 0.004;
    if (m > 12) m = 1.5;
    mEl.value = m.toFixed(3);
  }
  document.getElementById("nVal").textContent = String(N);
  document.getElementById("mVal").textContent = m.toFixed(2);
  ctx.fillStyle = "#090d16";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const cx = canvas.width / 2, cy = canvas.height / 2, R = 235;
  ctx.strokeStyle = "#1f2937";
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
  const step = (Math.PI * 2) / N;
  for (let i = 0; i < N; i++) {
    const a1 = i * step, a2 = m * i * step;
    ctx.strokeStyle = `hsla(${(i / N) * 360}, 85%, 62%, 0.55)`;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx + R * Math.cos(a1), cy + R * Math.sin(a1));
    ctx.lineTo(cx + R * Math.cos(a2), cy + R * Math.sin(a2));
    ctx.stroke();
  }
  requestAnimationFrame(draw);
}
document.getElementById("playBtn").onclick = (e) => { playing = !playing; e.target.textContent = playing ? "Pause" : "Play"; };
document.getElementById("svgBtn").onclick = () => {
  const N = parseInt(nEl.value, 10), m = parseFloat(mEl.value), R = 220, cx = 250, cy = 250, step = (Math.PI * 2) / N;
  const parts = [`<svg xmlns="http://www.w3.org/2000/svg" width="500" height="500" style="background:#090d16">`];
  for (let i = 0; i < N; i++) {
    const a1 = i * step, a2 = m * i * step;
    parts.push(`<line x1="${(cx+R*Math.cos(a1)).toFixed(2)}" y1="${(cy+R*Math.sin(a1)).toFixed(2)}" x2="${(cx+R*Math.cos(a2)).toFixed(2)}" y2="${(cy+R*Math.sin(a2)).toFixed(2)}" stroke="hsl(${Math.round((i/N)*360)},85%,62%)" stroke-opacity="0.6"/>`);
  }
  parts.push("</svg>");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([parts.join("\\n")], { type: "image/svg+xml" }));
  a.download = `caustic_N${N}_m${m.toFixed(2)}.svg`;
  a.click();
};
requestAnimationFrame(draw);
