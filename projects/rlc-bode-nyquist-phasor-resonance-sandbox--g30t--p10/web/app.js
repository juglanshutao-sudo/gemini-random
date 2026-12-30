(function () {
  const rEl = document.getElementById("rSlider");
  const lEl = document.getElementById("lSlider");
  const cEl = document.getElementById("cSlider");
  const fEl = document.getElementById("fSlider");
  const topEl = document.getElementById("topology");
  const readout = document.getElementById("readout");
  let phaseAnim = 0;

  function evalH(R, L, C, f, topo) {
    const w = 2 * Math.PI * f;
    const lc = L * C;
    const denomRe = 1 - lc * w * w;
    const denomIm = R * C * w;
    const d2 = denomRe * denomRe + denomIm * denomIm + 1e-18;
    if (topo === "series_lowpass") return { re: denomRe / d2, im: -denomIm / d2 };
    if (topo === "series_bandpass") return { re: (denomIm * denomIm) / d2, im: (denomIm * denomRe) / d2 };
    if (topo === "series_highpass") {
      const nRe = -lc * w * w;
      return { re: (nRe * denomRe) / d2, im: (-nRe * denomIm) / d2 };
    }
    const pRe = 1 / (L * C) - w * w;
    const pIm = w / (R * C);
    const pd2 = pRe * pRe + pIm * pIm + 1e-18;
    return { re: (pIm * pIm) / pd2, im: (pIm * pRe) / pd2 };
  }

  function render() {
    const R = parseFloat(rEl.value);
    const L = parseFloat(lEl.value) * 1e-3;
    const C = parseFloat(cEl.value) * 1e-9;
    const fRatio = parseFloat(fEl.value);
    const topo = topEl.value;
    document.getElementById("rVal").textContent = R.toFixed(0);
    document.getElementById("lVal").textContent = (L * 1e3).toFixed(0);
    document.getElementById("cVal").textContent = (C * 1e9).toFixed(0);
    document.getElementById("fVal").textContent = fRatio.toFixed(2);

    const w0 = 1 / Math.sqrt(L * C);
    const f0 = w0 / (2 * Math.PI);
    const Q = topo.startsWith("parallel") ? R * Math.sqrt(C / L) : (1 / R) * Math.sqrt(L / C);
    const zeta = 1 / (2 * Q);
    const bw = f0 / Q;
    const fDrive = f0 * fRatio;
    const Hdrive = evalH(R, L, C, fDrive, topo);
    const magDrive = Math.hypot(Hdrive.re, Hdrive.im);
    const phDrive = Math.atan2(Hdrive.im, Hdrive.re) * 180 / Math.PI;
    readout.innerHTML =
      `f0 = ${(f0 / 1000).toFixed(2)} kHz<br>Q  = ${Q.toFixed(2)} (zeta=${zeta.toFixed(3)})<br>` +
      `BW = ${(bw / 1000).toFixed(2)} kHz<br>|H(f)| = ${magDrive.toFixed(3)} (${(20 * Math.log10(Math.max(magDrive, 1e-6))).toFixed(1)} dB)<br>` +
      `Phase = ${phDrive.toFixed(1)} deg`;

    // Bode
    const bc = document.getElementById("bodeCanvas").getContext("2d");
    const W = 480, H = 240;
    bc.clearRect(0, 0, W, H);
    bc.strokeStyle = "#1e293b";
    for (let y = 30; y < H; y += 40) { bc.beginPath(); bc.moveTo(0, y); bc.lineTo(W, y); bc.stroke(); }
    bc.strokeStyle = "#38bdf8"; bc.lineWidth = 2; bc.beginPath();
    for (let i = 0; i < 200; i++) {
      const f = (f0 / 20) * Math.pow(400, i / 199);
      const hv = evalH(R, L, C, f, topo);
      const db = Math.max(-50, Math.min(25, 20 * Math.log10(Math.max(Math.hypot(hv.re, hv.im), 1e-6))));
      const x = (i / 199) * (W - 20) + 10;
      const y = H - 20 - ((db + 50) / 75) * (H - 40);
      if (i === 0) bc.moveTo(x, y); else bc.lineTo(x, y);
    }
    bc.stroke();
    bc.strokeStyle = "#f59e0b"; bc.lineWidth = 1.5; bc.beginPath();
    for (let i = 0; i < 200; i++) {
      const f = (f0 / 20) * Math.pow(400, i / 199);
      const hv = evalH(R, L, C, f, topo);
      const ph = Math.atan2(hv.im, hv.re) * 180 / Math.PI;
      const x = (i / 199) * (W - 20) + 10;
      const y = H / 2 - (ph / 180) * (H / 2 - 20);
      if (i === 0) bc.moveTo(x, y); else bc.lineTo(x, y);
    }
    bc.stroke();

    // Nyquist
    const nc = document.getElementById("nyquistCanvas").getContext("2d");
    nc.clearRect(0, 0, W, H);
    nc.strokeStyle = "#334155";
    nc.beginPath(); nc.moveTo(W / 2, 0); nc.lineTo(W / 2, H); nc.moveTo(0, H / 2); nc.lineTo(W, H / 2); nc.stroke();
    const scaleN = Math.min(90, 90 / Math.max(1, Q * 0.6));
    nc.strokeStyle = "#10b981"; nc.lineWidth = 2; nc.beginPath();
    for (let i = 0; i < 220; i++) {
      const f = (f0 / 25) * Math.pow(625, i / 219);
      const hv = evalH(R, L, C, f, topo);
      const x = W / 2 + hv.re * scaleN;
      const y = H / 2 - hv.im * scaleN;
      if (i === 0) nc.moveTo(x, y); else nc.lineTo(x, y);
    }
    nc.stroke();
    nc.fillStyle = "#ef4444";
    nc.beginPath(); nc.arc(W / 2 + Hdrive.re * scaleN, H / 2 - Hdrive.im * scaleN, 5, 0, Math.PI * 2); nc.fill();

    // Phasor
    const pc = document.getElementById("phasorCanvas").getContext("2d");
    pc.clearRect(0, 0, W, H);
    const cx = W / 2, cy = H / 2, rad = 85;
    pc.strokeStyle = "#334155"; pc.beginPath(); pc.arc(cx, cy, rad, 0, Math.PI * 2); pc.stroke();
    const inX = cx + rad * Math.cos(phaseAnim), inY = cy - rad * Math.sin(phaseAnim);
    const outAng = phaseAnim + Math.atan2(Hdrive.im, Hdrive.re);
    const outLen = Math.min(105, rad * magDrive);
    const outX = cx + outLen * Math.cos(outAng), outY = cy - outLen * Math.sin(outAng);
    pc.strokeStyle = "#94a3b8"; pc.lineWidth = 2.5; pc.beginPath(); pc.moveTo(cx, cy); pc.lineTo(inX, inY); pc.stroke();
    pc.strokeStyle = "#38bdf8"; pc.lineWidth = 3; pc.beginPath(); pc.moveTo(cx, cy); pc.lineTo(outX, outY); pc.stroke();

    // Step response
    const sc = document.getElementById("stepCanvas").getContext("2d");
    sc.clearRect(0, 0, W, H);
    sc.strokeStyle = "#334155"; sc.beginPath(); sc.moveTo(10, H - 100); sc.lineTo(W - 10, H - 100); sc.stroke();
    sc.strokeStyle = "#a855f7"; sc.lineWidth = 2; sc.beginPath();
    const tEnd = zeta > 1.001 ? 8 / Math.max(w0 * (zeta - Math.sqrt(Math.max(zeta * zeta - 1, 0))), 1e-9) : 10 / (w0 * Math.max(zeta, 0.05));
    for (let i = 0; i < 180; i++) {
      const t = tEnd * i / 179;
      let yv = 1;
      if (zeta < 0.999) {
        const wd = w0 * Math.sqrt(1 - zeta * zeta);
        yv = 1 - (Math.exp(-zeta * w0 * t) / Math.sqrt(1 - zeta * zeta)) * Math.sin(wd * t + Math.acos(zeta));
      } else if (zeta <= 1.001) {
        yv = 1 - Math.exp(-w0 * t) * (1 + w0 * t);
      } else {
        const s1 = -w0 * (zeta - Math.sqrt(zeta * zeta - 1));
        const s2 = -w0 * (zeta + Math.sqrt(zeta * zeta - 1));
        yv = 1 + (s2 * Math.exp(s1 * t) - s1 * Math.exp(s2 * t)) / (s1 - s2);
      }
      const x = 10 + (i / 179) * (W - 20);
      const y = H - 25 - yv * 75;
      if (i === 0) sc.moveTo(x, y); else sc.lineTo(x, y);
    }
    sc.stroke();
  }

  function tick() {
    phaseAnim = (phaseAnim + 0.04) % (Math.PI * 2);
    render();
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(tick);
  }
  [rEl, lEl, cEl, fEl, topEl].forEach((el) => el && el.addEventListener("input", render));
  if (rEl) tick();
})();
