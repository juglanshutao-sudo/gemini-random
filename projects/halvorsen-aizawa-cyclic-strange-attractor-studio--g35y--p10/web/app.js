const cv = document.getElementById("cv"), ctx = cv.getContext("2d");
const sysEl = document.getElementById("sys"), aEl = document.getElementById("paramA"), yawEl = document.getElementById("yaw"), statsEl = document.getElementById("stats");
function syncBounds() {
  if (sysEl.value === "halvorsen") { aEl.min = "1.2"; aEl.max = "1.9"; aEl.value = "1.4"; }
  else { aEl.min = "0.8"; aEl.max = "1.1"; aEl.value = "0.95"; }
}
function deriv(sys, x, y, z, a) {
  if (sys === "halvorsen") return [-a*x - 4*y - 4*z - y*y, -a*y - 4*z - 4*x - z*z, -a*z - 4*x - 4*y - x*x];
  const b=0.7, c=0.6, d=3.5, e=0.25, f=0.1;
  return [(z-b)*x - d*y, d*x + (z-b)*y, c + a*z - (z*z*z)/3 - (x*x+y*y)*(1+e*z) + f*z*x*x*x];
}
function stepRK4(sys, s, dt, a) {
  const k1 = deriv(sys, s[0], s[1], s[2], a);
  const k2 = deriv(sys, s[0]+0.5*dt*k1[0], s[1]+0.5*dt*k1[1], s[2]+0.5*dt*k1[2], a);
  const k3 = deriv(sys, s[0]+0.5*dt*k2[0], s[1]+0.5*dt*k2[1], s[2]+0.5*dt*k2[2], a);
  const k4 = deriv(sys, s[0]+dt*k3[0], s[1]+dt*k3[1], s[2]+dt*k3[2], a);
  return [s[0]+(dt/6)*(k1[0]+2*k2[0]+2*k3[0]+k4[0]), s[1]+(dt/6)*(k1[1]+2*k2[1]+2*k3[1]+k4[1]), s[2]+(dt/6)*(k1[2]+2*k2[2]+2*k3[2]+k4[2])];
}
function render() {
  const sys = sysEl.value, a = parseFloat(aEl.value), yaw = parseFloat(yawEl.value), dt = 0.005, N = 5000;
  let s = sys === "halvorsen" ? [-1.48, -1.51, 2.04] : [0.1, 0, 0];
  const pts = [];
  let diverged = false;
  for (let i = 0; i < N; i++) {
    s = stepRK4(sys, s, dt, a);
    if (!Number.isFinite(s[0]) || !Number.isFinite(s[1]) || !Number.isFinite(s[2])) { diverged = true; break; }
    pts.push(s);
  }
  ctx.fillStyle = "#090d12"; ctx.fillRect(0, 0, cv.width, cv.height);
  const scale = sys === "halvorsen" ? 26 : 165, cy = Math.cos(yaw), sy = Math.sin(yaw);
  for (let i = 1; i < pts.length; i++) {
    const p0 = pts[i-1], p1 = pts[i];
    const x0 = cv.width/2 + (p0[0]*cy - p0[1]*sy)*scale, y0 = cv.height/2 - (p0[2]*0.85 + (p0[0]*sy + p0[1]*cy)*0.35)*scale;
    const x1 = cv.width/2 + (p1[0]*cy - p1[1]*sy)*scale, y1 = cv.height/2 - (p1[2]*0.85 + (p1[0]*sy + p1[1]*cy)*0.35)*scale;
    ctx.strokeStyle = `hsl(${(i / pts.length) * 240 + 170}, 85%, 60%)`; ctx.lineWidth = 1.1;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
  }
  statsEl.textContent = `System=${sys} | a=${a.toFixed(2)} | pts=${pts.length}${diverged ? " (diverged)" : ""}`;
}
sysEl.onchange = () => { syncBounds(); render(); };
aEl.oninput = render; yawEl.oninput = render; document.getElementById("rerender").onclick = render;
syncBounds(); render();
