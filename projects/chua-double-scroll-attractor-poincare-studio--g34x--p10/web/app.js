(function () {
  const canvas = document.getElementById("canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const els = {
    alpha: document.getElementById("alpha"),
    beta: document.getElementById("beta"),
    m0: document.getElementById("m0"),
    m1: document.getElementById("m1"),
    preset: document.getElementById("preset"),
    metrics: document.getElementById("metrics"),
    toggleBtn: document.getElementById("toggleBtn"),
    resetBtn: document.getElementById("resetBtn"),
    exportBtn: document.getElementById("exportBtn"),
  };

  let state = [0.7, 0.0, 0.0];
  let trail = [];
  let poincare = [];
  let angle = 0.6;
  let running = true;
  const MAX_TRAIL = 3600;

  function diode(x, m0, m1) {
    return m1 * x + 0.5 * (m0 - m1) * (Math.abs(x + 1) - Math.abs(x - 1));
  }

  function deriv(s, a, b, m0, m1) {
    const [x, y, z] = s;
    return [a * (y - x - diode(x, m0, m1)), x - y + z, -b * y];
  }

  function rk4(s, dt, a, b, m0, m1) {
    const k1 = deriv(s, a, b, m0, m1);
    const k2 = deriv([s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]], a, b, m0, m1);
    const k3 = deriv([s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]], a, b, m0, m1);
    const k4 = deriv([s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]], a, b, m0, m1);
    return [
      s[0] + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
      s[1] + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
      s[2] + (dt / 6) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]),
    ];
  }

  function reset() {
    state = [0.7, 0.0, 0.0];
    trail = [];
    poincare = [];
  }

  function project(p) {
    const ca = Math.cos(angle), sa = Math.sin(angle);
    const x1 = p[0] * ca - p[2] * sa * 0.65;
    const z1 = p[0] * sa + p[2] * ca * 0.65;
    const scale = 115;
    return [canvas.width * 0.42 + x1 * scale, canvas.height * 0.52 - (p[1] * 2.1 + z1 * 0.18) * scale];
  }

  function frame() {
    const a = parseFloat(els.alpha.value);
    const b = parseFloat(els.beta.value);
    const m0 = parseFloat(els.m0.value);
    const m1 = parseFloat(els.m1.value);
    document.getElementById("valAlpha").textContent = a.toFixed(1);
    document.getElementById("valBeta").textContent = b.toFixed(1);
    document.getElementById("valM0").textContent = m0.toFixed(3);
    document.getElementById("valM1").textContent = m1.toFixed(3);

    if (running) {
      for (let i = 0; i < 18; i++) {
        const prev = state;
        const nxt = rk4(state, 0.008, a, b, m0, m1);
        if (!nxt.every(Number.isFinite) || Math.abs(nxt[0]) > 1e4) {
          reset();
          break;
        }
        state = nxt;
        trail.push(state);
        if (trail.length > MAX_TRAIL) trail.shift();
        if (prev[1] < 0 && state[1] >= 0) {
          const t = -prev[1] / Math.max(state[1] - prev[1], 1e-9);
          poincare.push([prev[0] + t * (state[0] - prev[0]), prev[2] + t * (state[2] - prev[2])]);
          if (poincare.length > 600) poincare.shift();
        }
      }
      angle += 0.004;
    }

    ctx.fillStyle = "#070a0e";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Batched path chunks for smooth frame rate
    const chunk = 60;
    ctx.lineWidth = 1.3;
    for (let start = 1; start < trail.length; start += chunk) {
      const end = Math.min(trail.length, start + chunk);
      const mid = trail[Math.floor((start + end) / 2)];
      const hue = 190 + Math.min(120, Math.abs(mid[0]) * 45);
      ctx.strokeStyle = `hsla(${hue}, 85%, 62%, ${0.2 + 0.8 * (end / trail.length)})`;
      ctx.beginPath();
      const p0 = project(trail[start - 1]);
      ctx.moveTo(p0[0], p0[1]);
      for (let i = start; i < end; i++) {
        const pi = project(trail[i]);
        ctx.lineTo(pi[0], pi[1]);
      }
      ctx.stroke();
    }

    const ix = canvas.width - 190, iy = 20, iw = 170, ih = 170;
    ctx.fillStyle = "#0f1722";
    ctx.strokeStyle = "#334155";
    ctx.fillRect(ix, iy, iw, ih);
    ctx.strokeRect(ix, iy, iw, ih);
    ctx.fillStyle = "#94a3b8";
    ctx.font = "11px monospace";
    ctx.fillText("Poincare y=0 (x vs z)", ix + 10, iy + 16);
    ctx.fillStyle = "#f472b6";
    for (const pt of poincare) {
      const px = ix + iw / 2 + pt[0] * 26;
      const py = iy + ih / 2 - pt[1] * 18;
      if (px > ix && px < ix + iw && py > iy + 20 && py < iy + ih) {
        ctx.fillRect(px, py, 2.2, 2.2);
      }
    }

    els.metrics.textContent =
      `State: (${state[0].toFixed(3)}, ${state[1].toFixed(3)}, ${state[2].toFixed(3)})
` +
      `Trail points: ${trail.length} | Poincare hits: ${poincare.length}`;
    requestAnimationFrame(frame);
  }

  els.toggleBtn.onclick = () => { running = !running; els.toggleBtn.textContent = running ? "Pause" : "Resume"; };
  els.resetBtn.onclick = reset;
  els.preset.onchange = () => {
    const p = els.preset.value;
    if (p === "double") { els.alpha.value = 15.6; els.beta.value = 28.0; }
    else if (p === "single") { els.alpha.value = 13.2; els.beta.value = 28.0; }
    else { els.alpha.value = 10.2; els.beta.value = 20.0; }
    reset();
  };
  els.exportBtn.onclick = () => {
    const pts = trail.map(p => project(p).map(v => v.toFixed(1)).join(",")).join(" ");
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${canvas.width}" height="${canvas.height}" style="background:#070a0e"><polyline fill="none" stroke="#38bdf8" stroke-width="1.2" points="${pts}"/></svg>`;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
    a.download = "chua-attractor.svg";
    a.click();
  };
  requestAnimationFrame(frame);
})();
