(() => {
  "use strict";

  const canvas = document.getElementById("c");
  const ctx = canvas.getContext("2d");
  const specCanvas = document.getElementById("specCanvas");
  const specCtx = specCanvas.getContext("2d");

  const kSlider = document.getElementById("kSlider");
  const kVal = document.getElementById("kVal");
  const speedSlider = document.getElementById("speedSlider");
  const speedVal = document.getElementById("speedVal");
  const chkOrbits = document.getElementById("chkOrbits");
  const chkGhost = document.getElementById("chkGhost");
  const chkLoop = document.getElementById("chkLoop");
  const btnToggle = document.getElementById("btnToggle");
  const btnClearTrace = document.getElementById("btnClearTrace");
  const btnExport = document.getElementById("btnExport");
  const spectrumBadge = document.getElementById("badgeVal");
  const phaseReadout = document.getElementById("phaseReadout");
  const energyReadout = document.getElementById("energyReadout");
  const modeHint = document.getElementById("modeHint");
  const presetBtns = Array.from(document.querySelectorAll(".preset-btn"));

  const prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function makePreset(name) {
    const N = 64;
    if (name === "star") {
      return Array.from({ length: N }, (_, i) => {
        const a = (2 * Math.PI * i) / N;
        const r = 112 + 44 * Math.cos(5 * a);
        return { x: r * Math.cos(a), y: r * Math.sin(a) };
      });
    }
    if (name === "heart") {
      return Array.from({ length: N }, (_, i) => {
        const a = (2 * Math.PI * i) / N;
        const x = 16 * Math.pow(Math.sin(a), 3);
        const y = -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a));
        return { x: x * 8.2, y: y * 8.2 + 12 };
      });
    }
    if (name === "lissajous") {
      return Array.from({ length: N }, (_, i) => {
        const a = (2 * Math.PI * i) / N;
        return { x: 148 * Math.sin(2 * a + Math.PI / 4), y: 122 * Math.sin(3 * a) };
      });
    }
    if (name === "crescent") {
      const pts = [];
      for (let i = 0; i < 36; i++) {
        const a = -0.85 * Math.PI + (1.7 * Math.PI * i) / 35;
        pts.push({ x: 130 * Math.cos(a), y: 130 * Math.sin(a) });
      }
      for (let i = 0; i < 28; i++) {
        const a = 0.72 * Math.PI - (1.44 * Math.PI * i) / 27;
        pts.push({ x: 88 * Math.cos(a) + 46, y: 88 * Math.sin(a) });
      }
      return resampleContour(pts, N, true);
    }
    // square
    const sq = [
      { x: -120, y: -120 },
      { x: 120, y: -120 },
      { x: 120, y: 120 },
      { x: -120, y: 120 }
    ];
    return resampleContour(sq, N, true);
  }

  let targetPts = makePreset("star");
  let coeffs = complexDFT(targetPts);
  let K = 24;
  let speed = 1.0;
  let t = 0;
  let path = [];
  let running = !prefersReduced;
  let rafId = null;

  let isDrawing = false;
  let rawSketch = [];

  function syncHarmonicUI() {
    kSlider.max = String(coeffs.length);
    if (K > coeffs.length) K = coeffs.length;
    kSlider.value = String(K);
    kVal.textContent = String(K);
    spectrumBadge.textContent = `K = ${K} / ${coeffs.length}`;

    let totalE = 0;
    let keptE = 0;
    for (let i = 0; i < coeffs.length; i++) {
      const e = coeffs[i].amp * coeffs[i].amp;
      totalE += e;
      if (i < K) keptE += e;
    }
    const pct = totalE > 0 ? (keptE / totalE) * 100 : 100;
    energyReadout.textContent = `Energy: ${pct.toFixed(1)}%`;
    drawSpectrum();
  }

  function drawSpectrum() {
    const W = specCanvas.width;
    const H = specCanvas.height;
    specCtx.clearRect(0, 0, W, H);
    const bars = Math.min(24, coeffs.length);
    const maxAmp = Math.max(1e-6, ...coeffs.slice(0, bars).map((c) => c.amp));
    const padX = 10;
    const usableW = W - padX * 2;
    const step = usableW / bars;
    const barW = Math.max(6, step - 6);

    for (let i = 0; i < bars; i++) {
      const c = coeffs[i];
      const h = Math.max(3, (c.amp / maxAmp) * (H - 22));
      const x = padX + i * step + (step - barW) / 2;
      const y = H - 8 - h;
      specCtx.fillStyle = i < K ? "#E5C07B" : "rgba(147, 164, 186, 0.25)";
      specCtx.fillRect(x, y, barW, h);
    }
  }

  function loadContour(pts) {
    targetPts = pts;
    coeffs = complexDFT(targetPts);
    t = 0;
    path = [];
    syncHarmonicUI();
    renderFrame();
  }

  function drawCrosshair(cx, cy, W, H) {
    ctx.save();
    ctx.strokeStyle = "rgba(147, 164, 186, 0.14)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, cy + 0.5);
    ctx.lineTo(W, cy + 0.5);
    ctx.moveTo(cx + 0.5, 0);
    ctx.lineTo(cx + 0.5, H);
    ctx.stroke();

    ctx.strokeStyle = "rgba(229, 192, 123, 0.08)";
    ctx.setLineDash([3, 6]);
    ctx.beginPath();
    ctx.arc(cx, cy, 120, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  function renderFrame() {
    const W = canvas.width;
    const H = canvas.height;
    const cx = W / 2;
    const cy = H / 2;

    ctx.fillStyle = "#0B0F19";
    ctx.fillRect(0, 0, W, H);
    drawCrosshair(cx, cy, W, H);

    // If user is sketching, show live raw stroke
    if (isDrawing && rawSketch.length > 1) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.strokeStyle = "#FB7185";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      rawSketch.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.stroke();
      ctx.restore();
      return;
    }

    // Target ghost contour
    if (chkGhost.checked && targetPts.length > 1) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.strokeStyle = "rgba(147, 164, 186, 0.25)";
      ctx.lineWidth = 1.25;
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      targetPts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.stroke();
      ctx.restore();
    }

    // Compute epicycle chain & endpoint using src/epicycle_dft.js reconstructPoint
    let x = 0;
    let y = 0;
    const limit = Math.min(K, coeffs.length);

    if (chkOrbits.checked) {
      ctx.save();
      ctx.translate(cx, cy);
      for (let i = 0; i < limit; i++) {
        const prevX = x;
        const prevY = y;
        const c = coeffs[i];
        const angle = 2 * Math.PI * c.freq * t + c.phase;
        x += c.amp * Math.cos(angle);
        y += c.amp * Math.sin(angle);

        if (c.amp > 1.2) {
          ctx.strokeStyle = i < 4 ? "rgba(229, 192, 123, 0.42)" : "rgba(229, 192, 123, 0.2)";
          ctx.lineWidth = i === 0 ? 1.3 : 1;
          ctx.beginPath();
          ctx.arc(prevX, prevY, c.amp, 0, Math.PI * 2);
          ctx.stroke();

          ctx.strokeStyle = "rgba(229, 192, 123, 0.68)";
          ctx.lineWidth = 1.1;
          ctx.beginPath();
          ctx.moveTo(prevX, prevY);
          ctx.lineTo(x, y);
          ctx.stroke();
        }
      }
      ctx.restore();
    }

    const pt = reconstructPoint(coeffs, t, limit);

    // Traced coral contour
    if (path.length > 1) {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.strokeStyle = "#FB7185";
      ctx.lineWidth = 2.4;
      ctx.lineJoin = "round";
      ctx.beginPath();
      path.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.stroke();
      ctx.restore();
    }

    // Tracing nib dot
    ctx.save();
    ctx.translate(cx, cy);
    ctx.fillStyle = "#FB7185";
    ctx.strokeStyle = "#EEF2F7";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, 4.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    phaseReadout.textContent = `t = ${t.toFixed(3)}`;
  }

  function step() {
    if (!isDrawing) {
      const pt = reconstructPoint(coeffs, t, Math.min(K, coeffs.length));
      path.push(pt);
      const maxLen = chkLoop.checked ? 260 : 140;
      if (path.length > maxLen) path.shift();
      t = (t + 0.004 * speed) % 1;
    }
    renderFrame();
  }

  function loop() {
    if (!running) {
      rafId = null;
      return;
    }
    step();
    rafId = requestAnimationFrame(loop);
  }

  function setRunning(next) {
    running = next;
    btnToggle.textContent = running ? "Pause" : "Play";
    btnToggle.setAttribute("aria-label", running ? "Pause epicycle orbit" : "Resume epicycle orbit");
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (running) {
      rafId = requestAnimationFrame(loop);
    }
  }

  function pointerLocal(e) {
    const rect = canvas.getBoundingClientRect();
    const sx = canvas.width / Math.max(1, rect.width);
    const sy = canvas.height / Math.max(1, rect.height);
    return {
      x: (e.clientX - rect.left) * sx - canvas.width / 2,
      y: (e.clientY - rect.top) * sy - canvas.height / 2
    };
  }

  canvas.addEventListener("pointerdown", (e) => {
    isDrawing = true;
    rawSketch = [pointerLocal(e)];
    canvas.setPointerCapture(e.pointerId);
    modeHint.textContent = "SKETCHING… RELEASE TO COMPUTE DFT";
    renderFrame();
  });

  canvas.addEventListener("pointermove", (e) => {
    if (!isDrawing) return;
    const pt = pointerLocal(e);
    const last = rawSketch[rawSketch.length - 1];
    if (!last || Math.hypot(pt.x - last.x, pt.y - last.y) > 4) {
      rawSketch.push(pt);
      renderFrame();
    }
  });

  function finishSketch() {
    if (!isDrawing) return;
    isDrawing = false;
    modeHint.textContent = "DRAG ANYWHERE TO SKETCH A CLOSED CONTOUR";
    if (rawSketch.length >= 4) {
      const resampled = resampleContour(rawSketch, 64, true);
      presetBtns.forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-pressed", "false");
      });
      loadContour(resampled);
    } else {
      renderFrame();
    }
  }

  canvas.addEventListener("pointerup", finishSketch);
  canvas.addEventListener("pointercancel", finishSketch);

  presetBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      presetBtns.forEach((b) => {
        const active = b === btn;
        b.classList.toggle("active", active);
        b.setAttribute("aria-pressed", String(active));
      });
      loadContour(makePreset(btn.dataset.preset));
    });
  });

  kSlider.addEventListener("input", () => {
    K = parseInt(kSlider.value, 10);
    path = [];
    syncHarmonicUI();
    renderFrame();
  });

  speedSlider.addEventListener("input", () => {
    speed = parseFloat(speedSlider.value);
    speedVal.textContent = `${speed.toFixed(1)}x`;
  });

  [chkOrbits, chkGhost, chkLoop].forEach((el) => el.addEventListener("change", renderFrame));

  btnToggle.addEventListener("click", () => setRunning(!running));
  btnClearTrace.addEventListener("click", () => {
    path = [];
    t = 0;
    renderFrame();
  });

  btnExport.addEventListener("click", () => {
    canvas.toBlob((blob) => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `fourier-epicycles-k${K}.png`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "image/png");
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden && rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    } else if (!document.hidden && running && rafId === null) {
      rafId = requestAnimationFrame(loop);
    }
  });

  syncHarmonicUI();
  if (!running) {
    // Pre-populate a crisp partial trace for reduced-motion users
    for (let i = 0; i < 250; i++) {
      path.push(reconstructPoint(coeffs, i / 250, Math.min(K, coeffs.length)));
    }
    btnToggle.textContent = "Play";
    btnToggle.setAttribute("aria-label", "Resume epicycle orbit");
    renderFrame();
  } else {
    rafId = requestAnimationFrame(loop);
  }
})();
