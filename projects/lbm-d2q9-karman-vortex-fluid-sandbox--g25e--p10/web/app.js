(() => {
  const NX = 180;
  const NY = 72;
  const CX = [0, 1, 0, -1, 0, 1, -1, -1, 1];
  const CY = [0, 0, 1, 0, -1, 1, 1, -1, -1];
  const W = [4 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 9, 1 / 36, 1 / 36, 1 / 36, 1 / 36];
  const OPP = [0, 3, 4, 1, 2, 7, 8, 5, 6];

  const canvas = document.getElementById("fluid-canvas");
  const ctx = canvas.getContext("2d");
  const off = document.createElement("canvas");
  off.width = NX;
  off.height = NY;
  const offCtx = off.getContext("2d");
  const imgData = offCtx.createImageData(NX, NY);

  const reSlider = document.getElementById("re-slider");
  const u0Slider = document.getElementById("u0-slider");
  const radSlider = document.getElementById("rad-slider");
  const modeSelect = document.getElementById("mode-select");
  const btnToggle = document.getElementById("btn-toggle");
  const btnReset = document.getElementById("btn-reset");

  let re = Number(reSlider.value);
  let u0 = Number(u0Slider.value);
  let cylR = Number(radSlider.value);
  let cylX = 42;
  let cylY = Math.floor(NY / 2);
  let running = true;
  let stepCount = 0;

  let f = new Float64Array(9 * NX * NY);
  let fNext = new Float64Array(9 * NX * NY);
  let rho = new Float64Array(NX * NY);
  let ux = new Float64Array(NX * NY);
  let uy = new Float64Array(NX * NY);
  let obstacle = new Uint8Array(NX * NY);

  function idx(x, y) { return y * NX + x; }
  function fIdx(q, x, y) { return (q * NY + y) * NX + x; }

  function buildObstacle() {
    for (let y = 0; y < NY; y++) {
      for (let x = 0; x < NX; x++) {
        const id = idx(x, y);
        const dx = x - cylX;
        const dy = y - cylY;
        const wasObs = obstacle[id];
        const isObs = (dx * dx + dy * dy <= cylR * cylR) ? 1 : 0;
        obstacle[id] = isObs;
        if (wasObs && !isObs) {
          rho[id] = 1.0; ux[id] = u0; uy[id] = 0.0;
          const u2 = u0 * u0;
          for (let q = 0; q < 9; q++) {
            const cu = CX[q] * u0;
            f[fIdx(q, x, y)] = W[q] * (1 + 3 * cu + 4.5 * cu * cu - 1.5 * u2);
          }
        }
      }
    }
  }

  function resetFlow() {
    stepCount = 0;
    buildObstacle();
    for (let y = 0; y < NY; y++) {
      for (let x = 0; x < NX; x++) {
        const id = idx(x, y);
        const r = 1.0;
        const vx = obstacle[id] ? 0 : u0;
        const vy = obstacle[id] ? 0 : 1e-4 * Math.sin((2 * Math.PI * y) / NY);
        rho[id] = r;
        ux[id] = vx;
        uy[id] = vy;
        const u2 = vx * vx + vy * vy;
        for (let q = 0; q < 9; q++) {
          const cu = CX[q] * vx + CY[q] * vy;
          f[fIdx(q, x, y)] = W[q] * r * (1 + 3 * cu + 4.5 * cu * cu - 1.5 * u2);
        }
      }
    }
  }

  function stepLBM() {
    const nu = Math.max((u0 * 2 * cylR) / Math.max(re, 1), 0.002);
    const omega = 1.0 / (3.0 * nu + 0.5);

    for (let y = 0; y < NY; y++) {
      for (let x = 0; x < NX; x++) {
        const id = idx(x, y);
        let r = 0, mx = 0, my = 0;
        for (let q = 0; q < 9; q++) {
          const val = f[fIdx(q, x, y)];
          r += val;
          mx += val * CX[q];
          my += val * CY[q];
        }
        if (x === 0 && !obstacle[id]) {
          const f0 = f[fIdx(0, 0, y)], f2 = f[fIdx(2, 0, y)], f4 = f[fIdx(4, 0, y)];
          const f3 = f[fIdx(3, 0, y)], f6 = f[fIdx(6, 0, y)], f7 = f[fIdx(7, 0, y)];
          r = (f0 + f2 + f4 + 2 * (f3 + f6 + f7)) / Math.max(1 - u0, 1e-6);
          f[fIdx(1, 0, y)] = f3 + (2 / 3) * r * u0;
          f[fIdx(5, 0, y)] = f7 - 0.5 * (f2 - f4) + (1 / 6) * r * u0;
          f[fIdx(8, 0, y)] = f6 + 0.5 * (f2 - f4) + (1 / 6) * r * u0;
          rho[id] = r; ux[id] = u0; uy[id] = 0;
        } else if (obstacle[id]) {
          rho[id] = 1.0; ux[id] = 0; uy[id] = 0;
        } else {
          const safeR = Math.max(r, 1e-6); rho[id] = safeR; ux[id] = mx / safeR; uy[id] = my / safeR;
        }

        const vx = ux[id], vy = uy[id], u2 = vx * vx + vy * vy;
        for (let q = 0; q < 9; q++) {
          const nx = (x + CX[q] + NX) % NX;
          const ny = (y + CY[q] + NY) % NY;
          let post;
          if (obstacle[id]) {
            post = f[fIdx(OPP[q], x, y)];
          } else {
            const cu = CX[q] * vx + CY[q] * vy;
            const feq = W[q] * rho[id] * (1 + 3 * cu + 4.5 * cu * cu - 1.5 * u2);
            post = f[fIdx(q, x, y)] - omega * (f[fIdx(q, x, y)] - feq);
          }
          fNext[fIdx(q, nx, ny)] = post;
        }
      }
    }

    for (let y = 0; y < NY; y++) {
      fNext[fIdx(3, NX - 1, y)] = fNext[fIdx(3, NX - 2, y)];
      fNext[fIdx(6, NX - 1, y)] = fNext[fIdx(6, NX - 2, y)];
      fNext[fIdx(7, NX - 1, y)] = fNext[fIdx(7, NX - 2, y)];
    }

    const tmp = f; f = fNext; fNext = tmp;
    stepCount++;
  }

  function render() {
    const mode = modeSelect.value;
    const data = imgData.data;
    let maxVort = 0;

    for (let y = 0; y < NY; y++) {
      const ym = (y - 1 + NY) % NY;
      const yp = (y + 1) % NY;
      for (let x = 0; x < NX; x++) {
        const xm = Math.max(0, x - 1);
        const xp = Math.min(NX - 1, x + 1);
        const id = idx(x, y);
        const p = id * 4;

        if (obstacle[id]) {
          data[p] = 226; data[p + 1] = 232; data[p + 2] = 240; data[p + 3] = 255;
          continue;
        }

        const curl = 0.5 * (uy[idx(xp, y)] - uy[idx(xm, y)]) - 0.5 * (ux[idx(x, yp)] - ux[idx(x, ym)]);
        const absCurl = Math.abs(curl);
        if (absCurl > maxVort) maxVort = absCurl;

        let r = 12, g = 18, b = 36;
        if (mode === "vorticity") {
          const t = Math.max(-1, Math.min(1, curl * 32));
          if (t >= 0) {
            r = Math.round(15 + 240 * t);
            g = Math.round(23 + 120 * t);
            b = Math.round(42 * (1 - t));
          } else {
            const s = -t;
            r = Math.round(15 * (1 - s));
            g = Math.round(23 + 175 * s);
            b = Math.round(42 + 213 * s);
          }
        } else if (mode === "speed") {
          const spd = Math.hypot(ux[id], uy[id]) / Math.max(u0 * 1.8, 0.01);
          const t = Math.max(0, Math.min(1, spd));
          r = Math.round(255 * Math.pow(t, 0.8));
          g = Math.round(220 * Math.pow(t, 1.4));
          b = Math.round(90 + 165 * (1 - t));
        } else {
          const t = Math.max(-1, Math.min(1, (rho[id] - 1.0) * 60));
          r = Math.round(128 + 127 * t);
          g = Math.round(128 + 50 * Math.abs(t));
          b = Math.round(128 - 127 * t);
        }
        data[p] = r; data[p + 1] = g; data[p + 2] = b; data[p + 3] = 255;
      }
    }

    offCtx.putImageData(imgData, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(off, 0, 0, canvas.width, canvas.height);

    document.getElementById("stat-step").textContent = String(stepCount);
    document.getElementById("stat-re").textContent = String(re);
    document.getElementById("stat-vort").textContent = maxVort.toFixed(4);
  }

  let dragging = false;
  function updateCylinderFromEvent(e) {
    const rect = canvas.getBoundingClientRect();
    const gx = Math.round(((e.clientX - rect.left) / rect.width) * NX);
    const gy = Math.round(((e.clientY - rect.top) / rect.height) * NY);
    cylX = Math.max(cylR + 4, Math.min(NX - cylR - 10, gx));
    cylY = Math.max(cylR + 2, Math.min(NY - cylR - 2, gy));
    buildObstacle();
  }
  canvas.addEventListener("pointerdown", (e) => { dragging = true; updateCylinderFromEvent(e); });
  window.addEventListener("pointermove", (e) => { if (dragging) updateCylinderFromEvent(e); });
  window.addEventListener("pointerup", () => { dragging = false; });

  reSlider.addEventListener("input", () => {
    re = Number(reSlider.value);
    document.getElementById("re-val").textContent = String(re);
  });
  u0Slider.addEventListener("input", () => {
    u0 = Number(u0Slider.value);
    document.getElementById("u0-val").textContent = u0.toFixed(3);
  });
  radSlider.addEventListener("input", () => {
    cylR = Number(radSlider.value);
    document.getElementById("rad-val").textContent = String(cylR);
    buildObstacle();
  });
  btnToggle.addEventListener("click", () => {
    running = !running;
    btnToggle.textContent = running ? "Pause" : "Resume";
  });
  btnReset.addEventListener("click", resetFlow);

  resetFlow();
  function loop() {
    if (running) {
      for (let k = 0; k < 4; k++) stepLBM();
    }
    render();
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
})();
