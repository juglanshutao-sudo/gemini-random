(function () {
  "use strict";

  const canvas = document.getElementById("wt-canvas");
  const ctx = canvas.getContext("2d");
  const machSlider = document.getElementById("mach-slider");
  const pulsesSlider = document.getElementById("pulses-slider");
  const machVal = document.getElementById("mach-val");
  const pulsesVal = document.getElementById("pulses-val");
  const badgeEl = document.getElementById("regime-badge");
  const tAngle = document.getElementById("t-angle");
  const tAhead = document.getElementById("t-ahead");
  const tBehind = document.getElementById("t-behind");
  const tSpeed = document.getElementById("t-speed");
  const btnPlay = document.getElementById("btn-play");

  let phase = 0;
  let rafId = null;
  let lastTs = 0;

  function draw() {
    const M = parseFloat(machSlider.value);
    const count = parseInt(pulsesSlider.value, 10);
    machVal.textContent = M.toFixed(2);
    pulsesVal.textContent = String(count);

    const regime = M < 0.95 ? "Subsonic" : (M <= 1.05 ? "Transonic" : "Supersonic");
    badgeEl.textContent = `${regime} · M = ${M.toFixed(2)}`;
    tSpeed.textContent = `${Math.round(M * 343)} m/s`;
    tBehind.textContent = `${(1 / (1 + M)).toFixed(2)}×`;
    if (M < 0.995) {
      tAngle.textContent = "None (M < 1)";
      tAhead.textContent = `${(1 / (1 - M)).toFixed(2)}×`;
    } else if (M <= 1.005) {
      tAngle.textContent = "90.0° (Sonic Wall)";
      tAhead.textContent = "∞ (Sonic Boom)";
    } else {
      const mu = Math.asin(1 / M);
      tAngle.textContent = `${(mu * 180 / Math.PI).toFixed(1)}°`;
      tAhead.textContent = "Shock Envelope";
    }

    const W = canvas.width, H = canvas.height;
    const cy = H / 2;
    const srcX = M > 1.2 ? W * 0.72 : W * 0.62;
    const dtStep = 14;
    const cPx = 1.0;

    ctx.fillStyle = "#070C15";
    ctx.fillRect(0, 0, W, H);

    // Subtle wind-tunnel coordinate grid
    ctx.strokeStyle = "rgba(56, 189, 248, 0.08)";
    ctx.lineWidth = 1;
    for (let x = 40; x < W; x += 40) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
    }
    for (let y = 40; y < H; y += 40) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
    }

    // Wavefront rings emitted in the past
    for (let i = 0; i < count; i++) {
      const age = (i + phase) * dtStep;
      const r = age * cPx;
      const cx = srcX - M * r;
      const fade = Math.max(0.12, 1 - i / (count + 2));
      ctx.strokeStyle = `rgba(56, 189, 248, ${(fade * 0.85).toFixed(2)})`;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Mach cone tangent lines when M > 1
    if (M > 1.005) {
      const mu = Math.asin(1 / M);
      const len = W * 0.9;
      ctx.strokeStyle = "#F59E0B";
      ctx.lineWidth = 2.2;
      ctx.setLineDash([8, 6]);
      ctx.beginPath();
      ctx.moveTo(srcX, cy);
      ctx.lineTo(srcX - Math.cos(mu) * len, cy - Math.sin(mu) * len);
      ctx.moveTo(srcX, cy);
      ctx.lineTo(srcX - Math.cos(mu) * len, cy + Math.sin(mu) * len);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Moving acoustic emitter marker
    ctx.fillStyle = "#F59E0B";
    ctx.beginPath();
    ctx.arc(srcX, cy, 6.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#FFFFFF";
    ctx.lineWidth = 2;
    ctx.stroke();
  }

  function stopAnim() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
      btnPlay.textContent = "Animate";
    }
  }

  function tick(ts) {
    if (!lastTs) lastTs = ts;
    const dt = (ts - lastTs) / 1000;
    lastTs = ts;
    phase = (phase + dt * 2.2) % 1;
    draw();
    rafId = requestAnimationFrame(tick);
  }

  document.querySelectorAll(".p-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".p-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      machSlider.value = btn.dataset.m;
      draw();
    });
  });

  machSlider.addEventListener("input", draw);
  pulsesSlider.addEventListener("input", draw);

  btnPlay.addEventListener("click", () => {
    if (rafId !== null) stopAnim();
    else {
      lastTs = 0;
      btnPlay.textContent = "Pause";
      rafId = requestAnimationFrame(tick);
    }
  });

  document.getElementById("btn-step").addEventListener("click", () => {
    stopAnim();
    phase = (phase + 0.25) % 1;
    draw();
  });

  draw();
})();
