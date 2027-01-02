(() => {
  const waveCanvas = typeof document !== "undefined" ? document.getElementById("waveCanvas") : null;
  const specCanvas = typeof document !== "undefined" ? document.getElementById("specCanvas") : null;

  const THEME = {
    paper: "#F8F4EC",
    rule: "#C7BBA3",
    bridge: "#4A4038",
    stringBlue: "#2B6CB0",
    brass: "#B47B2B",
    brassDark: "#8A5B18",
    ink: "#231F1E",
    muted: "#5C5249",
  };

  class OscillatorSim {
    constructor(n = 14, k = 28, damping = 0, boundary = "fixed") {
      this.n = n;
      this.k = k;
      this.damping = damping;
      this.boundary = boundary;
      this.x = new Float64Array(n);
      this.v = new Float64Array(n);
      this.t = 0;
      this.dt = 0.004;
      this.exciteMode(1);
    }

    exciteMode(mode1) {
      const m = Math.max(1, Math.min(this.n, mode1));
      this.x.fill(0);
      this.v.fill(0);
      for (let i = 0; i < this.n; i++) {
        if (this.boundary === "fixed") {
          this.x[i] = Math.sin((m * Math.PI * (i + 1)) / (this.n + 1));
        } else {
          this.x[i] = Math.cos(((m - 1) * Math.PI * (i + 0.5)) / this.n);
        }
      }
      this.t = 0;
    }

    exciteBeat() {
      this.x.fill(0);
      this.v.fill(0);
      for (let i = 0; i < this.n; i++) {
        if (this.boundary === "fixed") {
          this.x[i] =
            0.6 * Math.sin((Math.PI * (i + 1)) / (this.n + 1)) +
            0.6 * Math.sin((2 * Math.PI * (i + 1)) / (this.n + 1));
        } else {
          this.x[i] =
            0.6 * Math.cos((Math.PI * (i + 0.5)) / this.n) +
            0.6 * Math.cos((2 * Math.PI * (i + 0.5)) / this.n);
        }
      }
      this.t = 0;
    }

    pluck(idx, amp = 1.1) {
      this.x.fill(0);
      this.v.fill(0);
      if (idx >= 0 && idx < this.n) this.x[idx] = amp;
      this.t = 0;
    }

    accel(x, v) {
      const a = new Float64Array(this.n);
      for (let i = 0; i < this.n; i++) {
        let f = 0;
        if (i > 0) f += this.k * (x[i - 1] - x[i]);
        else if (this.boundary === "fixed") f += this.k * (0 - x[i]);
        if (i < this.n - 1) f += this.k * (x[i + 1] - x[i]);
        else if (this.boundary === "fixed") f += this.k * (0 - x[i]);
        a[i] = f - this.damping * v[i];
      }
      return a;
    }

    step(substeps = 4) {
      const dt = this.dt;
      for (let s = 0; s < substeps; s++) {
        const a0 = this.accel(this.x, this.v);
        const xn = new Float64Array(this.n);
        for (let i = 0; i < this.n; i++) {
          xn[i] = this.x[i] + this.v[i] * dt + 0.5 * a0[i] * dt * dt;
        }
        const aEl = this.accel(xn, new Float64Array(this.n));
        const denom = 1 + 0.5 * this.damping * dt;
        for (let i = 0; i < this.n; i++) {
          this.v[i] = (this.v[i] + 0.5 * (a0[i] + aEl[i]) * dt) / denom;
          this.x[i] = xn[i];
        }
        this.t += dt;
      }
    }

    energies() {
      let ke = 0;
      let pe = 0;
      for (let i = 0; i < this.n; i++) {
        ke += 0.5 * this.v[i] * this.v[i];
        if (i < this.n - 1) {
          const d = this.x[i + 1] - this.x[i];
          pe += 0.5 * this.k * d * d;
        }
      }
      if (this.boundary === "fixed") {
        pe += 0.5 * this.k * (this.x[0] * this.x[0] + this.x[this.n - 1] * this.x[this.n - 1]);
      }
      return { ke, pe, total: ke + pe };
    }

    modalSpectrum() {
      const spec = new Float64Array(this.n);
      for (let m = 1; m <= this.n; m++) {
        let q = 0;
        let qd = 0;
        let norm2 = 0;
        for (let i = 0; i < this.n; i++) {
          const phi =
            this.boundary === "fixed"
              ? Math.sin((m * Math.PI * (i + 1)) / (this.n + 1))
              : Math.cos(((m - 1) * Math.PI * (i + 0.5)) / this.n);
          q += phi * this.x[i];
          qd += phi * this.v[i];
          norm2 += phi * phi;
        }
        const omega =
          this.boundary === "fixed"
            ? 2 * Math.sqrt(this.k) * Math.sin((m * Math.PI) / (2 * (this.n + 1)))
            : 2 * Math.sqrt(this.k) * Math.sin(((m - 1) * Math.PI) / (2 * this.n));
        spec[m - 1] = 0.5 * ((qd * qd + omega * omega * q * q) / Math.max(norm2, 1e-9));
      }
      return spec;
    }
  }

  if (!waveCanvas || !specCanvas) return;

  const wctx = waveCanvas.getContext("2d");
  const sctx = specCanvas.getContext("2d");
  let sim = new OscillatorSim();
  let paused = false;

  const nSlider = document.getElementById("nSlider");
  const kSlider = document.getElementById("kSlider");
  const dSlider = document.getElementById("dSlider");
  const mSlider = document.getElementById("mSlider");
  const bcSelect = document.getElementById("bcSelect");
  const modeButtons = Array.from(document.querySelectorAll(".mode-btn"));

  function syncModeButtons(activeMode) {
    const maxN = Number(nSlider.value);
    for (const btn of modeButtons) {
      const m = Number(btn.dataset.mode);
      btn.disabled = m > maxN;
      btn.classList.toggle("is-active", m === activeMode);
    }
  }

  function syncUI() {
    document.getElementById("nVal").textContent = nSlider.value;
    document.getElementById("kVal").textContent = kSlider.value;
    document.getElementById("dVal").textContent = Number(dSlider.value).toFixed(2);
    mSlider.max = nSlider.value;
    if (Number(mSlider.value) > Number(nSlider.value)) mSlider.value = nSlider.value;
    const activeMode = Number(mSlider.value);
    document.getElementById("mVal").textContent = String(activeMode);
    syncModeButtons(activeMode);
  }

  function rebuild() {
    syncUI();
    sim = new OscillatorSim(
      Number(nSlider.value),
      Number(kSlider.value),
      Number(dSlider.value),
      bcSelect.value
    );
    sim.exciteMode(Number(mSlider.value));
  }

  nSlider.addEventListener("input", rebuild);
  kSlider.addEventListener("input", () => {
    sim.k = Number(kSlider.value);
    syncUI();
  });
  dSlider.addEventListener("input", () => {
    sim.damping = Number(dSlider.value);
    syncUI();
  });
  bcSelect.addEventListener("change", rebuild);
  mSlider.addEventListener("input", syncUI);

  for (const btn of modeButtons) {
    btn.addEventListener("click", () => {
      const m = Number(btn.dataset.mode);
      if (m <= sim.n) {
        mSlider.value = String(m);
        syncUI();
        sim.exciteMode(m);
      }
    });
  }

  document.getElementById("btnMode").addEventListener("click", () => sim.exciteMode(Number(mSlider.value)));
  document.getElementById("btnPluck").addEventListener("click", () => sim.pluck(Math.floor(sim.n / 2), 1.2));
  document.getElementById("btnBeat").addEventListener("click", () => sim.exciteBeat());
  document.getElementById("btnPause").addEventListener("click", (e) => {
    paused = !paused;
    e.target.textContent = paused ? "Resume" : "Pause";
  });

  waveCanvas.addEventListener("click", (ev) => {
    const rect = waveCanvas.getBoundingClientRect();
    const px = ((ev.clientX - rect.left) / rect.width) * waveCanvas.width;
    const py = ((ev.clientY - rect.top) / rect.height) * waveCanvas.height;
    const pad = 56;
    const span = waveCanvas.width - 2 * pad;
    const idx = Math.round(((px - pad) / span) * (sim.n + 1) - 1);
    const amp = Math.max(-1.4, Math.min(1.4, (waveCanvas.height / 2 - py) / 95));
    if (idx >= 0 && idx < sim.n) sim.pluck(idx, amp);
  });

  function draw() {
    if (!paused) sim.step(4);
    const W = waveCanvas.width;
    const H = waveCanvas.height;
    wctx.fillStyle = THEME.paper;
    wctx.fillRect(0, 0, W, H);

    const pad = 56;
    const midY = H / 2;
    const dx = (W - 2 * pad) / (sim.n + 1);

    // Subtle spruce grain / staff guide lines
    wctx.strokeStyle = "#E7DFCF";
    wctx.lineWidth = 1;
    wctx.beginPath();
    wctx.moveTo(pad, midY - 95);
    wctx.lineTo(W - pad, midY - 95);
    wctx.moveTo(pad, midY + 95);
    wctx.lineTo(W - pad, midY + 95);
    wctx.stroke();

    // Equilibrium centerline
    wctx.save();
    wctx.setLineDash([5, 5]);
    wctx.strokeStyle = THEME.rule;
    wctx.beginPath();
    wctx.moveTo(pad, midY);
    wctx.lineTo(W - pad, midY);
    wctx.stroke();
    wctx.restore();

    // Luthier nut / bridge posts for fixed ends
    if (sim.boundary === "fixed") {
      wctx.fillStyle = THEME.bridge;
      wctx.fillRect(pad - 6, midY - 38, 8, 76);
      wctx.fillRect(W - pad - 2, midY - 38, 8, 76);
    }

    // Steel string curve
    wctx.strokeStyle = THEME.stringBlue;
    wctx.lineWidth = 2.5;
    wctx.beginPath();
    if (sim.boundary === "fixed") wctx.moveTo(pad, midY);
    for (let i = 0; i < sim.n; i++) {
      const cx = pad + (i + 1) * dx;
      const cy = midY - sim.x[i] * 95;
      if (i === 0 && sim.boundary === "free") wctx.moveTo(cx, cy);
      else wctx.lineTo(cx, cy);
    }
    if (sim.boundary === "fixed") wctx.lineTo(W - pad, midY);
    wctx.stroke();

    // Brass-ringed masses
    for (let i = 0; i < sim.n; i++) {
      const cx = pad + (i + 1) * dx;
      const cy = midY - sim.x[i] * 95;
      wctx.fillStyle = THEME.brass;
      wctx.beginPath();
      wctx.arc(cx, cy, 8, 0, Math.PI * 2);
      wctx.fill();
      wctx.lineWidth = 2;
      wctx.strokeStyle = THEME.ink;
      wctx.stroke();
    }

    const e = sim.energies();
    const spec = sim.modalSpectrum();
    let maxIdx = 0;
    let maxVal = -1;
    for (let i = 0; i < spec.length; i++) {
      if (spec[i] > maxVal) {
        maxVal = spec[i];
        maxIdx = i;
      }
    }
    document.getElementById("stE").textContent = e.total.toFixed(3);
    document.getElementById("stKP").textContent = `${e.ke.toFixed(2)} / ${e.pe.toFixed(2)}`;
    document.getElementById("stDom").textContent = `k = ${maxIdx + 1}`;
    document.getElementById("stT").textContent = sim.t.toFixed(2);

    const SW = specCanvas.width;
    const SH = specCanvas.height;
    sctx.fillStyle = THEME.paper;
    sctx.fillRect(0, 0, SW, SH);

    // Baseline rule
    sctx.strokeStyle = THEME.rule;
    sctx.lineWidth = 1;
    sctx.beginPath();
    sctx.moveTo(36, SH - 28);
    sctx.lineTo(SW - 36, SH - 28);
    sctx.stroke();

    const barW = (SW - 80) / spec.length;
    const scale = Math.max(maxVal, 1e-3);
    for (let i = 0; i < spec.length; i++) {
      const bh = ((SH - 50) * spec[i]) / scale;
      sctx.fillStyle = i === maxIdx ? THEME.brassDark : THEME.stringBlue;
      sctx.fillRect(40 + i * barW + 4, SH - 28 - bh, Math.max(4, barW - 8), bh);
      sctx.fillStyle = i === maxIdx ? THEME.ink : THEME.muted;
      sctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      sctx.textAlign = "center";
      sctx.fillText(String(i + 1), 40 + i * barW + barW * 0.5, SH - 11);
    }

    requestAnimationFrame(draw);
  }

  syncUI();
  requestAnimationFrame(draw);
})();
