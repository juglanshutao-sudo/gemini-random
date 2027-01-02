(function () {
  "use strict";

  const cv = document.getElementById("attr-cv");
  const ctx = cv.getContext("2d");
  const azSl = document.getElementById("az-sl");
  const elSl = document.getElementById("el-sl");
  const ptsSl = document.getElementById("pts-sl");
  const azV = document.getElementById("az-v");
  const elV = document.getElementById("el-v");
  const ptsV = document.getElementById("pts-v");
  const sysPill = document.getElementById("sys-pill");
  const eqNote = document.getElementById("eq-note");

  const SYSTEMS = {
    chen: {
      name: "Chen Attractor",
      note: "a = 35, b = 3, c = 28 · dt = 0.003",
      dt: 0.003,
      init: [-10, 0, 37],
      deriv: (x, y, z) => [35 * (y - x), (28 - 35) * x - x * z + 28 * y, x * y - 3 * z]
    },
    lu: {
      name: "Lü Attractor",
      note: "a = 36, b = 3, c = 20 · dt = 0.003",
      dt: 0.003,
      init: [0.1, 0.3, -0.6],
      deriv: (x, y, z) => [36 * (y - x), -x * z + 20 * y, x * y - 3 * z]
    },
    dadras: {
      name: "Dadras Multi-Scroll",
      note: "a = 3, b = 2.7, c = 1.7, d = 2, e = 9 · dt = 0.008",
      dt: 0.008,
      init: [1.1, 2.1, -2.0],
      deriv: (x, y, z) => [y - 3 * x + 2.7 * y * z, 1.7 * y - x * z + z, 2 * x * y - 9 * z]
    }
  };

  let curSys = "chen";
  let traj = [];

  function integrate() {
    const S = SYSTEMS[curSys];
    const N = parseInt(ptsSl.value, 10);
    const dt = S.dt;
    let [x, y, z] = S.init;
    // Burn-in
    for (let i = 0; i < 400; i++) {
      const [k1x, k1y, k1z] = S.deriv(x, y, z);
      const [k2x, k2y, k2z] = S.deriv(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y, z + 0.5 * dt * k1z);
      const [k3x, k3y, k3z] = S.deriv(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y, z + 0.5 * dt * k2z);
      const [k4x, k4y, k4z] = S.deriv(x + dt * k3x, y + dt * k3y, z + dt * k3z);
      x += (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
      y += (dt / 6) * (k1y + 2 * k2y + 2 * k3y + k4y);
      z += (dt / 6) * (k1z + 2 * k2z + 2 * k3z + k4z);
    }
    traj = [];
    for (let i = 0; i < N; i++) {
      traj.push([x, y, z]);
      const [k1x, k1y, k1z] = S.deriv(x, y, z);
      const [k2x, k2y, k2z] = S.deriv(x + 0.5 * dt * k1x, y + 0.5 * dt * k1y, z + 0.5 * dt * k1z);
      const [k3x, k3y, k3z] = S.deriv(x + 0.5 * dt * k2x, y + 0.5 * dt * k2y, z + 0.5 * dt * k2z);
      const [k4x, k4y, k4z] = S.deriv(x + dt * k3x, y + dt * k3y, z + dt * k3z);
      x += (dt / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
      y += (dt / 6) * (k1y + 2 * k2y + 2 * k3y + k4y);
      z += (dt / 6) * (k1z + 2 * k2z + 2 * k3z + k4z);
    }
  }

  function render() {
    const S = SYSTEMS[curSys];
    const az = parseFloat(azSl.value) * Math.PI / 180;
    const el = parseFloat(elSl.value) * Math.PI / 180;
    azV.textContent = `${azSl.value}°`;
    elV.textContent = `${elSl.value}°`;
    ptsV.textContent = ptsSl.value;
    sysPill.textContent = `${S.name} · RK4`;
    eqNote.textContent = S.note;

    const W = cv.width, H = cv.height;
    ctx.fillStyle = "#050B09";
    ctx.fillRect(0, 0, W, H);

    // Oscilloscope graticule
    ctx.strokeStyle = "rgba(52, 211, 153, 0.1)";
    ctx.lineWidth = 1;
    for (let x = 66; x < W; x += 66) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 50; y < H; y += 50) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

    // Center & auto-scale projected points
    const ca = Math.cos(az), sa = Math.sin(az);
    const ce = Math.cos(el), se = Math.sin(el);
    let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
    const proj = traj.map(([x, y, z]) => {
      const rx = x * ca - y * sa;
      const ry = x * sa + y * ca;
      const py = ry * se + z * ce;
      if (rx < minX) minX = rx; if (rx > maxX) maxX = rx;
      if (py < minY) minY = py; if (py > maxY) maxY = py;
      return [rx, py];
    });
    const span = Math.max(maxX - minX, maxY - minY, 1e-6);
    const scale = (Math.min(W, H) * 0.84) / span;
    const midX = (minX + maxX) / 2, midY = (minY + maxY) / 2;

    ctx.strokeStyle = "rgba(52, 211, 153, 0.72)";
    ctx.lineWidth = 1.1;
    ctx.beginPath();
    proj.forEach(([rx, py], i) => {
      const sx = W / 2 + (rx - midX) * scale;
      const sy = H / 2 - (py - midY) * scale;
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    });
    ctx.stroke();
  }

  document.querySelectorAll(".s-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".s-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      curSys = btn.dataset.sys;
      integrate();
      render();
    });
  });

  ptsSl.addEventListener("input", () => { integrate(); render(); });
  azSl.addEventListener("input", render);
  elSl.addEventListener("input", render);

  integrate();
  render();
})();
