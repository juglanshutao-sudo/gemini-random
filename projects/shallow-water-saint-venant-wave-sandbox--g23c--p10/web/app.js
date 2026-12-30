const N = 44, g = 9.81, dx = 1.0, cflMax = 0.42;
let h = [], hu = [], hv = [], running = true;
const cv = document.getElementById("c"), ctx = cv.getContext("2d"), hud = document.getElementById("hud");

function initGrid(mode) {
  h = Array.from({length: N}, () => new Float64Array(N).fill(1.0));
  hu = Array.from({length: N}, () => new Float64Array(N));
  hv = Array.from({length: N}, () => new Float64Array(N));
  if (mode === "drop") {
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++)
      h[y][x] += 0.7 * Math.exp(-((x - N/2)**2 + (y - N/2)**2) / 14);
  } else if (mode === "dam") {
    for (let y = 0; y < N; y++) for (let x = 0; x < Math.floor(N/3); x++) h[y][x] += 0.8;
  }
}

function step() {
  let maxSpd = 0.001;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const hi = Math.max(h[y][x], 1e-3);
    const u = hu[y][x] / hi, v = hv[y][x] / hi, c = Math.sqrt(g * hi);
    maxSpd = Math.max(maxSpd, Math.abs(u) + c, Math.abs(v) + c);
  }
  const dt = Math.min(0.05, cflMax * dx / maxSpd);
  const nh = h.map(r => new Float64Array(r)), nhu = hu.map(r => new Float64Array(r)), nhv = hv.map(r => new Float64Array(r));
  for (let y = 0; y < N; y++) {
    const ym = (y - 1 + N) % N, yp = (y + 1) % N;
    for (let x = 0; x < N; x++) {
      const xm = (x - 1 + N) % N, xp = (x + 1) % N;
      const uL = hu[y][xm]/Math.max(h[y][xm],1e-3), uR = hu[y][xp]/Math.max(h[y][xp],1e-3);
      const vD = hv[ym][x]/Math.max(h[ym][x],1e-3), vU = hv[yp][x]/Math.max(h[yp][x],1e-3);
      const fhR = hu[y][xp], fhL = hu[y][xm], ghU = hv[yp][x], ghD = hv[ym][x];
      const fhuR = hu[y][xp]*uR + 0.5*g*h[y][xp]*h[y][xp], fhuL = hu[y][xm]*uL + 0.5*g*h[y][xm]*h[y][xm];
      const ghuU = hu[yp][x]*vU, ghuD = hu[ym][x]*vD;
      const fhvR = hv[y][xp]*uR, fhvL = hv[y][xm]*uL;
      const ghvU = hv[yp][x]*vU + 0.5*g*h[yp][x]*h[yp][x], ghvD = hv[ym][x]*vD + 0.5*g*h[ym][x]*h[ym][x];
      const hNew = 0.25*(h[y][xm]+h[y][xp]+h[ym][x]+h[yp][x]) - 0.5*(dt/dx)*((fhR-fhL)+(ghU-ghD));
      const huNew = 0.25*(hu[y][xm]+hu[y][xp]+hu[ym][x]+hu[yp][x]) - 0.5*(dt/dx)*((fhuR-fhuL)+(ghuU-ghuD));
      const hvNew = 0.25*(hv[y][xm]+hv[y][xp]+hv[ym][x]+hv[yp][x]) - 0.5*(dt/dx)*((fhvR-fhvL)+(ghvU-ghvD));
      nh[y][x] = Math.max(hNew, 1e-4);
      nhu[y][x] = hNew > 1e-4 ? huNew : 0;
      nhv[y][x] = hNew > 1e-4 ? hvNew : 0;
    }
  }
  h = nh; hu = nhu; hv = nhv;
  return maxSpd * dt / dx;
}

function draw(cfl) {
  let mass = 0, maxH = 0;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    mass += h[y][x]; maxH = Math.max(maxH, h[y][x]);
    const v = Math.max(0, Math.min(255, Math.floor((h[y][x] - 0.7) * 280)));
    ctx.fillStyle = `rgb(${Math.floor(v*0.2)},${Math.floor(v*0.65)},${Math.min(255, v+60)})`;
    ctx.fillRect(x * 10, y * 10, 10, 10);
  }
  hud.textContent = `CFL: ${cfl.toFixed(2)} | Mass: ${mass.toFixed(1)} | Max h: ${maxH.toFixed(2)}`;
}

cv.addEventListener("click", (e) => {
  const r = cv.getBoundingClientRect(), gx = Math.floor((e.clientX - r.left) / 10), gy = Math.floor((e.clientY - r.top) / 10);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) h[y][x] += 0.65 * Math.exp(-((x-gx)**2+(y-gy)**2)/8);
});
document.getElementById("toggle").onclick = (e) => { running = !running; e.target.textContent = running ? "Pause" : "Play"; };
document.getElementById("stepBtn").onclick = () => { running = false; document.getElementById("toggle").textContent = "Play"; draw(step()); };
document.getElementById("resetBtn").onclick = () => { initGrid(document.getElementById("preset").value); draw(0); };
document.getElementById("preset").onchange = (e) => { initGrid(e.target.value); draw(0); };
initGrid("drop");
(function loop(){ if (running) draw(step()); requestAnimationFrame(loop); })();
