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
  const prefersReducedMotion =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function diode(x, m0, m1) {
    return m1 * x + 0.5 * (m0 - m1) * (Math.abs(x + 1) - Math.abs(x - 1));
  }

  function deriv(s, a, b, m0, m1) {
    const [x, y, z] = s;
    return [a * (y - x - diode(x, m0, m1)), x - y + z, -b * y];
  }

  function rk4(s, dt, a, b, m0, m1) {
    const k1 = deriv(s, a, b, m0, m1);
    const k2 = deriv(
      [s[0] + 0.5 * dt * k1[0], s[1] + 0.5 * dt * k1[1], s[2] + 0.5 * dt * k1[2]],
      a,
      b,
      m0,
      m1
    );
    const k3 = deriv(
      [s[0] + 0.5 * dt * k2[0], s[1] + 0.5 * dt * k2[1], s[2] + 0.5 * dt * k2[2]],
      a,
      b,
      m0,
      m1
    );
    const k4 = deriv(
      [s[0] + dt * k3[0], s[1] + dt * k3[1], s[2] + dt * k3[2]],
      a,
      b,
      m0,
      m1
    );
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
    const ca = Math.cos(angle);
    const sa = Math.sin(angle);
    const x1 = p[0] * ca - p[2] * sa * 0.65;
    const z1 = p[0] * sa + p[2] * ca * 0.65;
    const scale = 115;
    return [
      canvas.width * 0.40 + x1 * scale,
      canvas.height * 0.52 - (p[1] * 2.1 + z1 * 0.18) * scale,
    ];
  }

  function drawGraticule() {
    const w = canvas.width;
    const h = canvas.height;
    const stepX = w / 10;
    const stepY = h / 8;

    ctx.strokeStyle = "rgba(56, 232, 165, 0.09)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 1; i < 10; i++) {
      const x = Math.round(i * stepX) + 0.5;
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
    }
    for (let j = 1; j < 8; j++) {
      const y = Math.round(j * stepY) + 0.5;
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
    }
    ctx.stroke();

    // Primary axes ticks
    const cx = Math.round(w * 0.40) + 0.5;
    const cy = Math.round(h * 0.52) + 0.5;
    ctx.strokeStyle = "rgba(56, 232, 165, 0.22)";
    ctx.beginPath();
    ctx.moveTo(cx, 0);
    ctx.lineTo(cx, h);
    ctx.moveTo(0, cy);
    ctx.lineTo(w, cy);
    ctx.stroke();
  }

  function drawPoincareInset() {
    const iw = 186;
    const ih = 186;
    const ix = canvas.width - iw - 18;
    const iy = 18;

    ctx.fillStyle = "#08100C";
    ctx.strokeStyle = "#2E4A3E";
    ctx.lineWidth = 1.5;
    ctx.fillRect(ix, iy, iw, ih);
    ctx.strokeRect(ix, iy, iw, ih);

    // Header bar
    ctx.fillStyle = "#101B16";
    ctx.fillRect(ix + 1, iy + 1, iw - 2, 22);
    ctx.fillStyle = "#8BB3A2";
    ctx.font = '600 10px "JetBrains Mono", "IBM Plex Mono", ui-monospace, monospace';
    ctx.fillText("POINCARÉ y=0 (x vs z)", ix + 9, iy + 15);

    const gx0 = ix + 1;
    const gy0 = iy + 23;
    const gw = iw - 2;
    const gh = ih - 24;

    // Graticule lines inside inset
    ctx.strokeStyle = "rgba(56, 232, 165, 0.12)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let k = 1; k < 4; k++) {
      const lx = gx0 + (gw * k) / 4;
      const ly = gy0 + (gh * k) / 4;
      ctx.moveTo(lx, gy0);
      ctx.lineTo(lx, gy0 + gh);
      ctx.moveTo(gx0, ly);
      ctx.lineTo(gx0 + gw, ly);
    }
    ctx.stroke();

    // Center crosshair
    ctx.strokeStyle = "rgba(245, 158, 11, 0.35)";
    ctx.beginPath();
    ctx.moveTo(gx0 + gw / 2, gy0);
    ctx.lineTo(gx0 + gw / 2, gy0 + gh);
    ctx.moveTo(gx0, gy0 + gh / 2);
    ctx.lineTo(gx0 + gw, gy0 + gh / 2);
    ctx.stroke();

    // Hits in warm amber
    ctx.fillStyle = "#F59E0B";
    for (const pt of poincare) {
      const px = gx0 + gw / 2 + pt[0] * 26;
      const py = gy0 + gh / 2 - pt[1] * 18;
      if (px > gx0 + 1 && px < gx0 + gw - 2 && py > gy0 + 1 && py < gy0 + gh - 2) {
        ctx.fillRect(px - 1, py - 1, 2.5, 2.5);
      }
    }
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
          poincare.push([
            prev[0] + t * (state[0] - prev[0]),
            prev[2] + t * (state[2] - prev[2]),
          ]);
          if (poincare.length > 600) poincare.shift();
        }
      }
      if (!prefersReducedMotion) angle += 0.004;
    }

    ctx.fillStyle = "#050907";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    drawGraticule();

    // Batched path chunks blending emerald phosphor to warm amber at outer lobes
    const chunk = 60;
    ctx.lineWidth = 1.45;
    for (let start = 1; start < trail.length; start += chunk) {
      const end = Math.min(trail.length, start + chunk);
      const mid = trail[Math.floor((start + end) / 2)];
      const alphaTrail = 0.22 + 0.78 * (end / trail.length);
      if (Math.abs(mid[0]) > 1.25) {
        ctx.strokeStyle = `rgba(245, 158, 11, ${alphaTrail.toFixed(3)})`;
      } else {
        ctx.strokeStyle = `rgba(56, 232, 165, ${alphaTrail.toFixed(3)})`;
      }
      ctx.beginPath();
      const p0 = project(trail[start - 1]);
      ctx.moveTo(p0[0], p0[1]);
      for (let i = start; i < end; i++) {
        const pi = project(trail[i]);
        ctx.lineTo(pi[0], pi[1]);
      }
      ctx.stroke();
    }

    // Current beam head marker
    if (trail.length > 0) {
      const head = project(trail[trail.length - 1]);
      ctx.fillStyle = "#FBBF24";
      ctx.beginPath();
      ctx.arc(head[0], head[1], 3.2, 0, Math.PI * 2);
      ctx.fill();
    }

    drawPoincareInset();

    // Scope bottom-left scale label
    ctx.fillStyle = "#8BB3A2";
    ctx.font = '11px "JetBrains Mono", "IBM Plex Mono", ui-monospace, monospace';
    ctx.fillText(`α=${a.toFixed(1)}  β=${b.toFixed(1)}  m0=${m0.toFixed(3)}  m1=${m1.toFixed(3)}`, 16, canvas.height - 14);

    els.metrics.textContent =
      `State: (${state[0].toFixed(3)}, ${state[1].toFixed(3)}, ${state[2].toFixed(3)})\n` +
      `Trail points: ${trail.length} | Poincare hits: ${poincare.length}`;
    requestAnimationFrame(frame);
  }

  els.toggleBtn.onclick = () => {
    running = !running;
    els.toggleBtn.textContent = running ? "Pause" : "Resume";
  };
  els.resetBtn.onclick = reset;
  els.preset.onchange = () => {
    const p = els.preset.value;
    if (p === "double") {
      els.alpha.value = 15.6;
      els.beta.value = 28.0;
    } else if (p === "single") {
      els.alpha.value = 13.2;
      els.beta.value = 28.0;
    } else {
      els.alpha.value = 10.2;
      els.beta.value = 20.0;
    }
    reset();
  };
  els.exportBtn.onclick = () => {
    const pts = trail.map((p) => project(p).map((v) => v.toFixed(1)).join(",")).join(" ");
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${canvas.width}" height="${canvas.height}" style="background:#050907"><polyline fill="none" stroke="#38E8A5" stroke-width="1.2" points="${pts}"/></svg>`;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
    a.download = "chua-attractor.svg";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  requestAnimationFrame(frame);
})();
