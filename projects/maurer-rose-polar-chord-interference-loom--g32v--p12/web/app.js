const canvas = document.getElementById("loom");
const ctx = canvas.getContext("2d");
let n = 6, d = 71, showRose = true, animating = false;

function gcd(a, b) { return b === 0 ? a : gcd(b, a % b); }

function render() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const cx = canvas.width / 2, cy = canvas.height / 2, R = canvas.width * 0.44;
  let totalLen = 0, prev = null;
  for (let k = 0; k <= 360; k++) {
    const th = (k * d * Math.PI) / 180;
    const r = Math.sin(n * th) * R;
    const x = cx + r * Math.cos(th), y = cy - r * Math.sin(th);
    if (prev) {
      ctx.strokeStyle = `hsl(${(k * 1.1) % 360}, 85%, 62%)`;
      ctx.lineWidth = 1.15;
      ctx.beginPath(); ctx.moveTo(prev[0], prev[1]); ctx.lineTo(x, y); ctx.stroke();
      totalLen += Math.hypot(x - prev[0], y - prev[1]) / R;
    }
    prev = [x, y];
  }
  if (showRose) {
    ctx.strokeStyle = "rgba(255,255,255,0.65)"; ctx.lineWidth = 2; ctx.beginPath();
    for (let i = 0; i <= 720; i++) {
      const th = (2 * Math.PI * i) / 720;
      const r = Math.sin(n * th) * R;
      const x = cx + r * Math.cos(th), y = cy - r * Math.sin(th);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  document.getElementById("info").textContent =
    `n=${n}, d=${d}° | Period=${360 / gcd(360, d)} | Total Normalized Chord Length=${totalLen.toFixed(2)}`;
}

document.getElementById("sn").oninput = (e) => { n = Number(e.target.value); document.getElementById("vn").textContent = n; render(); };
document.getElementById("sd").oninput = (e) => { d = Number(e.target.value); document.getElementById("vd").textContent = d; render(); };
document.getElementById("showRose").onchange = (e) => { showRose = e.target.checked; render(); };
document.getElementById("btn-anim").onclick = (e) => {
  animating = !animating;
  e.target.textContent = animating ? "Pause d" : "Play d";
  if (animating) {
    const tick = () => {
      if (!animating) return;
      d = (d % 359) + 1;
      document.getElementById("sd").value = d;
      document.getElementById("vd").textContent = d;
      render();
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
};
document.getElementById("btn-svg").onclick = () => {
  const pts = [];
  for (let k = 0; k <= 360; k++) {
    const th = (k * d * Math.PI) / 180;
    const r = Math.sin(n * th) * 260;
    pts.push(`${(300 + r * Math.cos(th)).toFixed(2)},${(300 - r * Math.sin(th)).toFixed(2)}`);
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600"><rect width="100%" height="100%" fill="#090d16"/><polyline fill="none" stroke="#38bdf8" stroke-width="1.2" points="${pts.join(" ")}"/></svg>`;
  const blob = new Blob([svg], { type: "image/svg+xml" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `maurer-n${n}-d${d}.svg`;
  a.click();
};
render();
