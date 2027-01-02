(() => {
  "use strict";

  const N = 64;
  const fluid = new StableFluid2D(N, 0.00005, 0.00005, 2.0, 0.995);

  const canvas = document.getElementById("c");
  const ctx = canvas.getContext("2d");

  const offscreen = document.createElement("canvas");
  offscreen.width = N;
  offscreen.height = N;
  const offCtx = offscreen.getContext("2d");
  const imgData = offCtx.createImageData(N, N);

  const simStatus = document.getElementById("simStatus");
  const simStatusText = document.getElementById("simStatusText");
  const modeBadge = document.getElementById("modeBadge");
  const btnToggle = document.getElementById("btnToggle");
  const btnStep = document.getElementById("btnStep");
  const btnClear = document.getElementById("btnClear");
  const btnExport = document.getElementById("btnExport");
  const chkVectors = document.getElementById("chkVectors");
  const chkNozzle = document.getElementById("chkNozzle");

  const telGrid = document.getElementById("telGrid");
  const telDiv = document.getElementById("telDiv");
  const telRe = document.getElementById("telRe");
  const telCurl = document.getElementById("telCurl");
  const telMass = document.getElementById("telMass");
  const telVisc = document.getElementById("telVisc");

  const viscSlider = document.getElementById("viscSlider");
  const diffSlider = document.getElementById("diffSlider");
  const vortSlider = document.getElementById("vortSlider");
  const decaySlider = document.getElementById("decaySlider");
  const dtSlider = document.getElementById("dtSlider");
  const forceSlider = document.getElementById("forceSlider");

  const viscVal = document.getElementById("viscVal");
  const diffVal = document.getElementById("diffVal");
  const vortVal = document.getElementById("vortVal");
  const decayVal = document.getElementById("decayVal");
  const dtVal = document.getElementById("dtVal");
  const forceVal = document.getElementById("forceVal");

  const segBtns = Array.from(document.querySelectorAll(".seg-btn"));
  const presetBtns = Array.from(document.querySelectorAll(".preset-btn"));

  const prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let mode = "schlieren";
  let dt = parseFloat(dtSlider.value);
  let impulse = parseFloat(forceSlider.value);
  let running = !prefersReduced;
  let rafId = null;
  let frameCount = 0;

  let dragging = false;
  let prevX = 0;
  let prevY = 0;

  telGrid.textContent = `${N} × ${N}`;

  function clearFluid() {
    fluid.u.fill(0);
    fluid.v.fill(0);
    fluid.u0.fill(0);
    fluid.v0.fill(0);
    fluid.d.fill(0);
    fluid.d0.fill(0);
    fluid.curl.fill(0);
  }

  function applyPreset(name) {
    clearFluid();
    const mid = Math.floor(N / 2);
    if (name === "dipole") {
      for (let d = -4; d <= 4; d++) {
        fluid.addDensity(16, mid + d, 26);
        fluid.addVelocity(16, mid + d, 12.0, d * 0.25);
        fluid.addDensity(N - 15, mid + d, 26);
        fluid.addVelocity(N - 15, mid + d, -12.0, -d * 0.25);
      }
    } else if (name === "shear") {
      for (let i = 6; i < N - 6; i += 2) {
        fluid.addDensity(i, mid - 3, 18);
        fluid.addVelocity(i, mid - 3, 8.0, 0.3 * Math.sin(i * 0.4));
        fluid.addDensity(i, mid + 3, 18);
        fluid.addVelocity(i, mid + 3, -8.0, 0.3 * Math.cos(i * 0.4));
      }
    } else if (name === "jet") {
      for (let k = -3; k <= 3; k++) {
        fluid.addDensity(mid + k, N - 8, 34);
        fluid.addVelocity(mid + k, N - 8, Math.sin(k * 0.7) * 1.4, -15.0);
      }
    } else if (name === "cross") {
      for (let k = -2; k <= 2; k++) {
        fluid.addDensity(10, 18 + k, 32);
        fluid.addVelocity(10, 18 + k, 11.5, 5.5);
        fluid.addDensity(10, N - 17 + k, 32);
        fluid.addVelocity(10, N - 17 + k, 11.5, -5.5);
      }
    }
    render();
    updateTelemetry();
  }

  function injectNozzle(t) {
    if (!chkNozzle.checked) return;
    const cy = Math.floor(N / 2) + Math.round(Math.sin(t * 0.04) * 3);
    for (let dy = -2; dy <= 2; dy++) {
      fluid.addDensity(4, cy + dy, 3.6);
      fluid.addVelocity(4, cy + dy, 4.2, Math.cos(t * 0.06 + dy) * 0.35);
    }
  }

  function computeCurlField() {
    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        const dvdx = 0.5 * (fluid.v[fluid.idx(i + 1, j)] - fluid.v[fluid.idx(i - 1, j)]);
        const dudy = 0.5 * (fluid.u[fluid.idx(i, j + 1)] - fluid.u[fluid.idx(i, j - 1)]);
        fluid.curl[fluid.idx(i, j)] = dvdx - dudy;
      }
    }
  }

  function render() {
    computeCurlField();
    const data = imgData.data;

    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        const k = fluid.idx(i, j);
        const dens = Math.max(0, Math.min(1, fluid.d[k] / 8.0));
        const w = fluid.curl[k];
        const wMag = Math.min(1, Math.abs(w) * 1.15);
        const p = ((j - 1) * N + (i - 1)) * 4;

        let r = 10;
        let g = 13;
        let b = 18;

        if (mode === "smoke") {
          const s = Math.pow(dens, 0.85);
          r = 10 + s * 165;
          g = 13 + s * 205;
          b = 18 + s * 235;
        } else if (mode === "vorticity") {
          if (w >= 0) {
            r = 10 + wMag * 235;
            g = 13 + wMag * 145;
            b = 18 + wMag * 12;
          } else {
            r = 10 + wMag * 60;
            g = 13 + wMag * 150;
            b = 18 + wMag * 232;
          }
          r = Math.min(255, r + dens * 28);
          g = Math.min(255, g + dens * 36);
          b = Math.min(255, b + dens * 44);
        } else {
          // Schlieren composite: silver-blue plumes + vorticity amber highlight
          const s = Math.pow(dens, 0.82);
          r = 10 + s * 140 + wMag * 205;
          g = 13 + s * 184 + wMag * 112;
          b = 18 + s * 235 + wMag * 8;
        }

        data[p] = Math.min(255, Math.round(r));
        data[p + 1] = Math.min(255, Math.round(g));
        data[p + 2] = Math.min(255, Math.round(b));
        data[p + 3] = 255;
      }
    }

    offCtx.putImageData(imgData, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(offscreen, 0, 0, canvas.width, canvas.height);

    if (chkVectors.checked) {
      drawVectors();
    }
  }

  function drawVectors() {
    const stride = 4;
    const cellW = canvas.width / N;
    const cellH = canvas.height / N;
    ctx.save();
    ctx.strokeStyle = "rgba(232, 238, 245, 0.42)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let j = 2; j <= N - 1; j += stride) {
      for (let i = 2; i <= N - 1; i += stride) {
        const k = fluid.idx(i, j);
        const ux = fluid.u[k];
        const vy = fluid.v[k];
        const mag = Math.hypot(ux, vy);
        if (mag < 0.08) continue;
        const sx = (i - 0.5) * cellW;
        const sy = (j - 0.5) * cellH;
        const len = Math.min(18, mag * 6.5);
        ctx.moveTo(sx, sy);
        ctx.lineTo(sx + (ux / mag) * len, sy + (vy / mag) * len);
      }
    }
    ctx.stroke();
    ctx.restore();
  }

  function updateTelemetry() {
    const div = fluid.maxDivergence();
    let maxCurl = 0;
    let maxSpeed = 0;
    let totalMass = 0;

    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        const k = fluid.idx(i, j);
        totalMass += fluid.d[k];
        const c = Math.abs(fluid.curl[k]);
        if (c > maxCurl) maxCurl = c;
        const sp = Math.hypot(fluid.u[k], fluid.v[k]);
        if (sp > maxSpeed) maxSpeed = sp;
      }
    }

    const effVisc = Math.max(fluid.visc, 1e-6);
    const re = Math.round((maxSpeed * 1.0) / effVisc);

    telDiv.textContent = div.toFixed(3);
    telCurl.textContent = maxCurl.toFixed(2);
    telMass.textContent = totalMass.toFixed(1);
    telRe.textContent = re > 999999 ? ">1e6" : re.toLocaleString("en-US");
    telVisc.textContent = fluid.visc.toExponential(1);
  }

  function stepOnce() {
    frameCount++;
    injectNozzle(frameCount);
    fluid.step(dt);
    render();
    if (frameCount % 3 === 0 || !running) {
      updateTelemetry();
    }
  }

  function loop() {
    if (!running) {
      rafId = null;
      return;
    }
    stepOnce();
    rafId = requestAnimationFrame(loop);
  }

  function setRunning(next) {
    running = next;
    simStatus.classList.toggle("paused", !running);
    simStatusText.textContent = running ? "RUNNING" : "PAUSED";
    btnToggle.textContent = running ? "Pause" : "Play";
    btnToggle.setAttribute("aria-label", running ? "Pause simulation" : "Resume simulation");

    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (running) {
      rafId = requestAnimationFrame(loop);
    }
  }

  function pointerToCanvas(e) {
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / Math.max(1, rect.width);
    const scaleY = canvas.height / Math.max(1, rect.height);
    return {
      x: (e.clientX - rect.left) * scaleX,
      y: (e.clientY - rect.top) * scaleY
    };
  }

  function injectAt(x, y, dx, dy) {
    const i = Math.max(1, Math.min(N, Math.floor((x / canvas.width) * N) + 1));
    const j = Math.max(1, Math.min(N, Math.floor((y / canvas.height) * N) + 1));
    fluid.addDensity(i, j, 36);
    fluid.addDensity(i + 1, j, 12);
    fluid.addDensity(i, j + 1, 12);
    fluid.addVelocity(i, j, dx * impulse, dy * impulse);
    if (!running) {
      render();
      updateTelemetry();
    }
  }

  canvas.addEventListener("pointerdown", (e) => {
    dragging = true;
    canvas.setPointerCapture(e.pointerId);
    const pt = pointerToCanvas(e);
    prevX = pt.x;
    prevY = pt.y;
    injectAt(pt.x, pt.y, 0, -2);
  });

  canvas.addEventListener("pointermove", (e) => {
    if (!dragging) return;
    const pt = pointerToCanvas(e);
    injectAt(pt.x, pt.y, pt.x - prevX, pt.y - prevY);
    prevX = pt.x;
    prevY = pt.y;
  });

  function stopDrag() {
    dragging = false;
  }

  canvas.addEventListener("pointerup", stopDrag);
  canvas.addEventListener("pointercancel", stopDrag);
  canvas.addEventListener("pointerleave", stopDrag);

  segBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      mode = btn.dataset.mode;
      modeBadge.textContent = mode.toUpperCase();
      segBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-pressed", String(active));
      });
      render();
    });
  });

  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });

  btnToggle.addEventListener("click", () => setRunning(!running));
  btnStep.addEventListener("click", () => {
    if (running) setRunning(false);
    stepOnce();
  });
  btnClear.addEventListener("click", () => {
    clearFluid();
    render();
    updateTelemetry();
  });

  btnExport.addEventListener("click", () => {
    canvas.toBlob((blob) => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `schlieren-chamber-${mode}.png`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "image/png");
  });

  chkVectors.addEventListener("change", render);

  viscSlider.addEventListener("input", () => {
    fluid.visc = parseFloat(viscSlider.value);
    viscVal.textContent = fluid.visc.toFixed(5);
    telVisc.textContent = fluid.visc.toExponential(1);
  });

  diffSlider.addEventListener("input", () => {
    fluid.diff = parseFloat(diffSlider.value);
    diffVal.textContent = fluid.diff.toFixed(5);
  });

  vortSlider.addEventListener("input", () => {
    fluid.vortEps = parseFloat(vortSlider.value);
    vortVal.textContent = fluid.vortEps.toFixed(1);
  });

  decaySlider.addEventListener("input", () => {
    fluid.decay = parseFloat(decaySlider.value);
    decayVal.textContent = fluid.decay.toFixed(3);
  });

  dtSlider.addEventListener("input", () => {
    dt = parseFloat(dtSlider.value);
    dtVal.textContent = dt.toFixed(3);
  });

  forceSlider.addEventListener("input", () => {
    impulse = parseFloat(forceSlider.value);
    forceVal.textContent = impulse.toFixed(2);
  });

  window.addEventListener("keydown", (e) => {
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
    if (e.code === "Space") {
      e.preventDefault();
      setRunning(!running);
    } else if (e.key === "r" || e.key === "R") {
      clearFluid();
      applyPreset("dipole");
    } else if (e.key === "v" || e.key === "V") {
      chkVectors.checked = !chkVectors.checked;
      render();
    }
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden && rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    } else if (!document.hidden && running && rafId === null) {
      rafId = requestAnimationFrame(loop);
    }
  });

  applyPreset("dipole");
  if (!running) {
    simStatus.classList.add("paused");
    simStatusText.textContent = "PAUSED";
    btnToggle.textContent = "Play";
    btnToggle.setAttribute("aria-label", "Resume simulation");
  } else {
    rafId = requestAnimationFrame(loop);
  }
})();
