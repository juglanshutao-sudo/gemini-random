(function () {
  "use strict";

  const canvas = document.getElementById("loom-canvas");
  const ctx = canvas.getContext("2d");
  const kSlider = document.getElementById("k-slider");
  const nSlider = document.getElementById("n-slider");
  const aSlider = document.getElementById("alpha-slider");
  const kVal = document.getElementById("k-val");
  const nVal = document.getElementById("n-val");
  const aVal = document.getElementById("alpha-val");
  const formulaPill = document.getElementById("formula-pill");
  const tCusps = document.getElementById("t-cusps");
  const tChords = document.getElementById("t-chords");
  const tFamily = document.getElementById("t-family");
  const btnSweep = document.getElementById("btn-sweep");

  let rafId = null;
  let lastTs = 0;

  function familyName(k) {
    if (Math.abs(k - 2) < 0.08) return "Cardioid";
    if (Math.abs(k - 3) < 0.08) return "Nephroid";
    if (Math.abs(k - 4) < 0.08) return "3-Cusp Epicycloid";
    if (Math.abs(k - Math.round(k)) < 0.08) return `${Math.round(k) - 1}-Cusp Epicycloid`;
    return "Transitional Caustic";
  }

  function draw() {
    const k = parseFloat(kSlider.value);
    const N = parseInt(nSlider.value, 10);
    const alpha = parseFloat(aSlider.value);

    kVal.textContent = k.toFixed(2);
    nVal.textContent = String(N);
    aVal.textContent = alpha.toFixed(2);
    formulaPill.textContent = `i → (${k.toFixed(2)} · i) mod ${N}`;
    tCusps.textContent = (k - 1).toFixed(2);
    tChords.textContent = String(N);
    tFamily.textContent = familyName(k);

    const W = canvas.width, H = canvas.height;
    const cx = W / 2, cy = H / 2, R = W * 0.44;

    ctx.fillStyle = "#090B10";
    ctx.fillRect(0, 0, W, H);

    // Outer brass ring
    ctx.strokeStyle = "rgba(232, 185, 84, 0.35)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, Math.PI * 2);
    ctx.stroke();

    ctx.lineWidth = 1.05;
    for (let i = 0; i < N; i++) {
      const a1 = (i / N) * Math.PI * 2 + Math.PI;
      const a2 = (((i * k) % N) / N) * Math.PI * 2 + Math.PI;
      const x1 = cx + Math.cos(a1) * R;
      const y1 = cy + Math.sin(a1) * R;
      const x2 = cx + Math.cos(a2) * R;
      const y2 = cy + Math.sin(a2) * R;
      const hue = 36 + (i / N) * 18;
      ctx.strokeStyle = `hsla(${hue}, 82%, 64%, ${alpha})`;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    }
  }

  function stopSweep() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
      btnSweep.textContent = "Sweep k";
    }
  }

  function stepSweep(ts) {
    if (!lastTs) lastTs = ts;
    const dt = (ts - lastTs) / 1000;
    lastTs = ts;
    let next = parseFloat(kSlider.value) + dt * 0.65;
    if (next > 12) next = 1;
    kSlider.value = next.toFixed(2);
    draw();
    rafId = requestAnimationFrame(stepSweep);
  }

  document.querySelectorAll(".p-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      stopSweep();
      document.querySelectorAll(".p-btn").forEach(b => b.classList.remove("is-active"));
      btn.classList.add("is-active");
      kSlider.value = btn.dataset.k;
      nSlider.value = btn.dataset.n;
      draw();
    });
  });

  kSlider.addEventListener("input", () => { stopSweep(); draw(); });
  nSlider.addEventListener("input", draw);
  aSlider.addEventListener("input", draw);

  btnSweep.addEventListener("click", () => {
    if (rafId !== null) {
      stopSweep();
    } else {
      lastTs = 0;
      btnSweep.textContent = "Pause Sweep";
      rafId = requestAnimationFrame(stepSweep);
    }
  });

  document.getElementById("btn-reset").addEventListener("click", () => {
    stopSweep();
    kSlider.value = "2";
    nSlider.value = "200";
    aSlider.value = "0.48";
    draw();
  });

  draw();
})();
