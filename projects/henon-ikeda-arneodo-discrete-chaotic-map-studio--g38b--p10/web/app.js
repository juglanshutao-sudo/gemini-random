(() => {
  "use strict";

  const cv = document.getElementById("cv");
  const ctx = cv.getContext("2d");
  const sel = document.getElementById("sys");
  const redrawBtn = document.getElementById("redraw");
  const sweepBtn = document.getElementById("sweepBtn");
  const exportBtn = document.getElementById("exportBtn");
  const resetParamsBtn = document.getElementById("resetParamsBtn");
  const viewportTitle = document.getElementById("viewportTitle");
  const orbitStatus = document.getElementById("orbitStatus");
  const lyapValue = document.getElementById("lyapValue");
  const pointsValue = document.getElementById("pointsValue");
  const spanXValue = document.getElementById("spanXValue");
  const spanYValue = document.getElementById("spanYValue");
  const cursorCoords = document.getElementById("cursorCoords");
  const integratorTag = document.getElementById("integratorTag");
  const equationBox = document.getElementById("equationBox");
  const systemSummary = document.getElementById("systemSummary");
  const paramsContainer = document.getElementById("paramsContainer");
  const presetsContainer = document.getElementById("presetsContainer");
  const tabBtns = Array.from(document.querySelectorAll(".tab-btn"));

  const SYSTEM_CONFIG = {
    henon: {
      title: "Hénon Strange Attractor · (xₙ, yₙ)",
      tag: "DISCRETE 2D",
      equations: ["xₙ₊₁ = 1 − a·xₙ² + yₙ", "yₙ₊₁ = b·xₙ"],
      summary: "Canonical dissipative quadratic fold map exhibiting horseshoe stretching and Cantor-set filaments.",
      defaults: { a: 1.4, b: 0.3, steps: 18000 },
      params: [
        { key: "a", label: "Nonlinearity a", min: 0.8, max: 1.45, step: 0.01 },
        { key: "b", label: "Jacobian b", min: 0.05, max: 0.4, step: 0.01 },
        { key: "steps", label: "Iterations", min: 4000, max: 40000, step: 1000 },
      ],
      presets: [
        { label: "Canonical (1.4, 0.3)", values: { a: 1.4, b: 0.3, steps: 18000 } },
        { label: "Period-2 (1.0, 0.3)", values: { a: 1.0, b: 0.3, steps: 12000 } },
        { label: "Dense Fold (1.35, 0.3)", values: { a: 1.35, b: 0.3, steps: 26000 } },
        { label: "Thin Ribbon (1.4, 0.15)", values: { a: 1.4, b: 0.15, steps: 18000 } },
      ],
    },
    ikeda: {
      title: "Ikeda Optical Cavity Map · (Re Eₙ, Im Eₙ)",
      tag: "OPTICAL 2D",
      equations: ["tₙ = 0.4 − 6 / (1 + xₙ² + yₙ²)", "zₙ₊₁ = 1 + u·zₙ·exp(i·tₙ)"],
      summary: "Ring-cavity laser model describing nonlinear phase shift of a light pulse across successive round trips.",
      defaults: { u: 0.9, steps: 18000 },
      params: [
        { key: "u", label: "Cavity coupling u", min: 0.5, max: 0.96, step: 0.01 },
        { key: "steps", label: "Iterations", min: 4000, max: 40000, step: 1000 },
      ],
      presets: [
        { label: "Canonical (u = 0.90)", values: { u: 0.9, steps: 18000 } },
        { label: "Threshold (u = 0.72)", values: { u: 0.72, steps: 16000 } },
        { label: "Spiral Band (u = 0.85)", values: { u: 0.85, steps: 22000 } },
        { label: "High Gain (u = 0.95)", values: { u: 0.95, steps: 28000 } },
      ],
    },
    arneodo: {
      title: "Arneodo 3D System · RK4 Phase Projection",
      tag: "CONTINUOUS RK4",
      equations: ["dx/dt = y,  dy/dt = z", "dz/dt = −a·x − b·y − z + c·x³"],
      summary: "Third-order jerk oscillator solved with 4th-order Runge-Kutta integration for drift-free chaotic loops.",
      defaults: { a: -5.5, b: 3.5, dt: 0.01, steps: 7000 },
      params: [
        { key: "a", label: "Coefficient a", min: -6.2, max: -4.6, step: 0.05 },
        { key: "b", label: "Damping b", min: 2.8, max: 4.2, step: 0.05 },
        { key: "dt", label: "RK4 step Δt", min: 0.005, max: 0.02, step: 0.001 },
        { key: "steps", label: "Steps", min: 2500, max: 14000, step: 500 },
      ],
      presets: [
        { label: "Canonical (−5.5, 3.5)", values: { a: -5.5, b: 3.5, dt: 0.01, steps: 7000 } },
        { label: "Deep Lobe (−5.8, 3.5)", values: { a: -5.8, b: 3.5, dt: 0.01, steps: 9000 } },
        { label: "Fine RK4 (Δt = 0.006)", values: { a: -5.5, b: 3.5, dt: 0.006, steps: 11000 } },
        { label: "Soft Damping (3.2)", values: { a: -5.5, b: 3.2, dt: 0.01, steps: 7000 } },
      ],
    },
  };

  const state = {
    mode: sel.value || "henon",
    params: {
      henon: { ...SYSTEM_CONFIG.henon.defaults },
      ikeda: { ...SYSTEM_CONFIG.ikeda.defaults },
      arneodo: { ...SYSTEM_CONFIG.arneodo.defaults },
    },
    sweepActive: false,
    rafId: null,
    viewportTransform: null,
  };

  const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function cancelSweep() {
    if (state.rafId !== null) {
      cancelAnimationFrame(state.rafId);
      state.rafId = null;
    }
  }

  function arneodoDeriv(x, y, z, a, b, c) {
    return [y, z, -a * x - b * y - z + c * x * x * x];
  }

  function drawReticle() {
    const w = cv.width;
    const h = cv.height;
    ctx.fillStyle = "#070a0f";
    ctx.fillRect(0, 0, w, h);

    ctx.strokeStyle = "rgba(57, 72, 98, 0.25)";
    ctx.lineWidth = 1;
    const step = 60;
    ctx.beginPath();
    for (let x = step; x < w; x += step) {
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
    }
    for (let y = step; y < h; y += step) {
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
    }
    ctx.stroke();

    ctx.strokeStyle = "rgba(52, 211, 153, 0.22)";
    ctx.beginPath();
    ctx.moveTo(0, h * 0.5);
    ctx.lineTo(w, h * 0.5);
    ctx.moveTo(w * 0.5, 0);
    ctx.lineTo(w * 0.5, h);
    ctx.stroke();
  }

  function computeHenon(p) {
    const pts = [];
    let x = 0.1, y = 0.1;
    let vx = 1.0, vy = 0.0;
    let lyapAcc = 0, lyapCnt = 0;
    let diverged = false;
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;

    for (let i = 0; i < p.steps; i++) {
      const nx = 1 - p.a * x * x + y;
      const ny = p.b * x;
      if (!Number.isFinite(nx) || !Number.isFinite(ny) || Math.abs(nx) > 1e6) {
        diverged = true;
        break;
      }
      if (i > 100) {
        pts.push([nx, ny]);
        if (nx < minX) minX = nx;
        if (nx > maxX) maxX = nx;
        if (ny < minY) minY = ny;
        if (ny > maxY) maxY = ny;
      }
      if (i > 200) {
        const nvx = -2 * p.a * x * vx + vy;
        const nvy = p.b * vx;
        const nrm = Math.max(Math.hypot(nvx, nvy), 1e-30);
        lyapAcc += Math.log(nrm);
        vx = nvx / nrm;
        vy = nvy / nrm;
        lyapCnt++;
      }
      x = nx;
      y = ny;
    }

    return {
      pts,
      diverged,
      lyap: lyapCnt > 0 ? lyapAcc / lyapCnt : NaN,
      minX, maxX, minY, maxY,
      ox: cv.width * 0.5, oy: cv.height * 0.5, sx: 280, sy: 680,
      color: "rgba(52, 211, 153, 0.72)",
      kind: "dots",
    };
  }

  function computeIkeda(p) {
    const pts = [];
    let x = 0.1, y = 0.1;
    let vx = 1.0, vy = 0.0;
    let lyapAcc = 0, lyapCnt = 0;
    let diverged = false;
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;

    for (let i = 0; i < p.steps; i++) {
      const r2 = x * x + y * y;
      const denom = 1 + r2;
      const t = 0.4 - 6 / denom;
      const ct = Math.cos(t), st = Math.sin(t);
      const nx = 1 + p.u * (x * ct - y * st);
      const ny = p.u * (x * st + y * ct);
      if (!Number.isFinite(nx) || !Number.isFinite(ny) || Math.abs(nx) > 1e9 || Math.abs(ny) > 1e9) {
        diverged = true;
        break;
      }
      if (i > 100) {
        pts.push([nx, ny]);
        if (nx < minX) minX = nx;
        if (nx > maxX) maxX = nx;
        if (ny < minY) minY = ny;
        if (ny > maxY) maxY = ny;
      }
      if (i > 200) {
        const dt_dx = (12 * x) / (denom * denom);
        const dt_dy = (12 * y) / (denom * denom);
        const rotX = x * ct - y * st;
        const rotY = x * st + y * ct;
        const j00 = p.u * (ct - rotY * dt_dx);
        const j01 = p.u * (-st - rotY * dt_dy);
        const j10 = p.u * (st + rotX * dt_dx);
        const j11 = p.u * (ct + rotX * dt_dy);
        const nvx = j00 * vx + j01 * vy;
        const nvy = j10 * vx + j11 * vy;
        const nrm = Math.max(Math.hypot(nvx, nvy), 1e-30);
        lyapAcc += Math.log(nrm);
        vx = nvx / nrm;
        vy = nvy / nrm;
        lyapCnt++;
      }
      x = nx;
      y = ny;
    }

    return {
      pts,
      diverged,
      lyap: lyapCnt > 0 ? lyapAcc / lyapCnt : NaN,
      minX, maxX, minY, maxY,
      ox: cv.width * 0.42, oy: cv.height * 0.55, sx: 140, sy: 140,
      color: "rgba(244, 63, 94, 0.72)",
      kind: "dots",
    };
  }

  function computeArneodo(p) {
    const pts = [];
    let x = 0.1, y = 0.0, z = 0.0;
    const dt = p.dt;
    const a = p.a, b = p.b, c = -1.0;
    let diverged = false;
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;

    for (let i = 0; i < p.steps; i++) {
      const k1 = arneodoDeriv(x, y, z, a, b, c);
      const k2 = arneodoDeriv(x + 0.5 * dt * k1[0], y + 0.5 * dt * k1[1], z + 0.5 * dt * k1[2], a, b, c);
      const k3 = arneodoDeriv(x + 0.5 * dt * k2[0], y + 0.5 * dt * k2[1], z + 0.5 * dt * k2[2], a, b, c);
      const k4 = arneodoDeriv(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2], a, b, c);
      x += (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]);
      y += (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]);
      z += (dt / 6) * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]);
      if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z) || Math.abs(x) > 1e4) {
        diverged = true;
        break;
      }
      const px = x * 0.85 + z * 0.25;
      const py = y * 0.85;
      pts.push([px, py]);
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    }

    return {
      pts,
      diverged,
      lyap: NaN,
      minX, maxX, minY, maxY,
      ox: cv.width * 0.5, oy: cv.height * 0.5, sx: 95, sy: 95,
      color: "#34d399",
      kind: "line",
    };
  }

  function updateTelemetry(result) {
    orbitStatus.textContent = result.diverged ? "DIVERGED" : "CONVERGED";
    orbitStatus.classList.toggle("is-diverged", result.diverged);
    pointsValue.textContent = result.pts.length.toLocaleString("en-US");

    if (Number.isFinite(result.lyap)) {
      const sign = result.lyap >= 0 ? "+" : "";
      lyapValue.textContent = `${sign}${result.lyap.toFixed(3)}`;
      lyapValue.classList.toggle("metric-emerald", result.lyap > 0);
      lyapValue.classList.toggle("metric-ruby", result.lyap <= 0);
    } else {
      lyapValue.textContent = state.mode === "arneodo" ? "3D RK4" : "—";
      lyapValue.classList.remove("metric-ruby");
      lyapValue.classList.add("metric-emerald");
    }

    if (Number.isFinite(result.minX) && Number.isFinite(result.maxX)) {
      spanXValue.textContent = `[${result.minX.toFixed(2)}, ${result.maxX.toFixed(2)}]`;
      spanYValue.textContent = `[${result.minY.toFixed(2)}, ${result.maxY.toFixed(2)}]`;
    } else {
      spanXValue.textContent = "—";
      spanYValue.textContent = "—";
    }
  }

  function drawSegment(result, startIdx, endIdx) {
    if (result.kind === "dots") {
      ctx.fillStyle = result.color;
      for (let i = startIdx; i < endIdx; i++) {
        const [x, y] = result.pts[i];
        ctx.fillRect(result.ox + x * result.sx, result.oy - y * result.sy, 1.5, 1.5);
      }
      if (endIdx > 0 && endIdx === result.pts.length) {
        const [lx, ly] = result.pts[endIdx - 1];
        ctx.fillStyle = "#f43f5e";
        ctx.beginPath();
        ctx.arc(result.ox + lx * result.sx, result.oy - ly * result.sy, 3.2, 0, Math.PI * 2);
        ctx.fill();
      }
    } else {
      ctx.strokeStyle = result.color;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      const s = Math.max(0, startIdx - 1);
      for (let i = s; i < endIdx; i++) {
        const [px, py] = result.pts[i];
        const sx = result.ox + px * result.sx;
        const sy = result.oy - py * result.sy;
        if (i === s) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      }
      ctx.stroke();
    }
  }

  function render(animate = state.sweepActive && !prefersReducedMotion) {
    cancelSweep();
    const p = state.params[state.mode];
    const result = state.mode === "henon"
      ? computeHenon(p)
      : state.mode === "ikeda"
        ? computeIkeda(p)
        : computeArneodo(p);

    state.viewportTransform = { ox: result.ox, oy: result.oy, sx: result.sx, sy: result.sy };
    drawReticle();
    updateTelemetry(result);

    if (!result.pts.length) return;

    if (!animate) {
      drawSegment(result, 0, result.pts.length);
      return;
    }

    let cursor = 0;
    const chunk = Math.max(80, Math.ceil(result.pts.length / 70));
    function step() {
      const next = Math.min(result.pts.length, cursor + chunk);
      drawSegment(result, cursor, next);
      cursor = next;
      if (cursor < result.pts.length) {
        state.rafId = requestAnimationFrame(step);
      } else {
        state.rafId = null;
      }
    }
    state.rafId = requestAnimationFrame(step);
  }

  function syncTabs() {
    tabBtns.forEach((btn) => {
      const active = btn.dataset.sys === state.mode;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });
    sel.value = state.mode;
  }

  function buildPanel() {
    const cfg = SYSTEM_CONFIG[state.mode];
    viewportTitle.textContent = cfg.title;
    integratorTag.textContent = cfg.tag;
    equationBox.innerHTML = cfg.equations.map((line) => `<code>${line}</code>`).join("");
    systemSummary.textContent = cfg.summary;

    paramsContainer.innerHTML = "";
    cfg.params.forEach((spec) => {
      const row = document.createElement("div");
      row.className = "param-row";
      const id = `param-${spec.key}`;
      const val = state.params[state.mode][spec.key];
      const decimals = spec.step < 0.01 ? 3 : (spec.step < 1 ? 2 : 0);

      row.innerHTML = `
        <div class="param-top">
          <label for="${id}">${spec.label}</label>
          <span class="param-val" id="${id}-val">${Number(val).toFixed(decimals)}</span>
        </div>
        <input id="${id}" type="range" min="${spec.min}" max="${spec.max}" step="${spec.step}" value="${val}">
      `;
      const input = row.querySelector("input");
      const valEl = row.querySelector(".param-val");
      input.addEventListener("input", () => {
        const num = parseFloat(input.value);
        state.params[state.mode][spec.key] = num;
        valEl.textContent = num.toFixed(decimals);
        render(false);
      });
      paramsContainer.appendChild(row);
    });

    presetsContainer.innerHTML = "";
    cfg.presets.forEach((preset) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "preset-btn";
      btn.textContent = preset.label;
      btn.addEventListener("click", () => {
        state.params[state.mode] = { ...preset.values };
        buildPanel();
        render();
      });
      presetsContainer.appendChild(btn);
    });
  }

  function setMode(nextMode) {
    if (!SYSTEM_CONFIG[nextMode]) return;
    state.mode = nextMode;
    syncTabs();
    buildPanel();
    render();
  }

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => setMode(btn.dataset.sys));
  });

  sel.addEventListener("change", () => setMode(sel.value));
  redrawBtn.addEventListener("click", () => render());

  sweepBtn.addEventListener("click", () => {
    state.sweepActive = !state.sweepActive;
    sweepBtn.setAttribute("aria-pressed", state.sweepActive ? "true" : "false");
    render(state.sweepActive && !prefersReducedMotion);
  });

  resetParamsBtn.addEventListener("click", () => {
    state.params[state.mode] = { ...SYSTEM_CONFIG[state.mode].defaults };
    buildPanel();
    render();
  });

  exportBtn.addEventListener("click", () => {
    cv.toBlob((blob) => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${state.mode}-attractor.png`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }, "image/png");
  });

  cv.addEventListener("pointermove", (e) => {
    const tf = state.viewportTransform;
    if (!tf) return;
    const rect = cv.getBoundingClientRect();
    const cx = (e.clientX - rect.left) * (cv.width / rect.width);
    const cy = (e.clientY - rect.top) * (cv.height / rect.height);
    const x = (cx - tf.ox) / tf.sx;
    const y = (tf.oy - cy) / tf.sy;
    cursorCoords.textContent = `x: ${x.toFixed(3)} · y: ${y.toFixed(3)}`;
  });

  cv.addEventListener("pointerleave", () => {
    cursorCoords.textContent = "x: — · y: —";
  });

  syncTabs();
  buildPanel();
  render(false);
})();
