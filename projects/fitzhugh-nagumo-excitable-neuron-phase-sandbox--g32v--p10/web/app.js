const phaseCanvas = document.getElementById("phaseCanvas");
const timeCanvas = document.getElementById("timeCanvas");
const pctx = phaseCanvas.getContext("2d");
const tctx = timeCanvas.getContext("2d");

const state = { a: 0.7, b: 0.8, eps: 0.08, i_ext: 0.5, pulseAmp: 0.0, seeds: [[-1.0, -0.5]] };

function rhs(v, w, ip = 0) {
  return [v - (v * v * v) / 3 - w + state.i_ext + ip, state.eps * (v + state.a - state.b * w)];
}

function integrate(v0, w0, dt = 0.05, steps = 1600) {
  const pts = [[v0, w0]];
  let v = v0, w = w0;
  for (let k = 0; k < steps; k++) {
    const tk = k * dt;
    const ip = (state.pulseAmp !== 0 && tk >= 15 && tk <= 21) ? state.pulseAmp : 0;
    const [k1v, k1w] = rhs(v, w, ip);
    const [k2v, k2w] = rhs(v + 0.5 * dt * k1v, w + 0.5 * dt * k1w, ip);
    const [k3v, k3w] = rhs(v + 0.5 * dt * k2v, w + 0.5 * dt * k2w, ip);
    const [k4v, k4w] = rhs(v + dt * k3v, w + dt * k3w, ip);
    v += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    w += (dt / 6) * (k1w + 2 * k2w + 2 * k3w + k4w);
    pts.push([v, w]);
  }
  return pts;
}

function findEquilibria() {
  const eqs = [];
  const f = (v) => v - (v * v * v) / 3 - (v + state.a) / state.b + state.i_ext;
  for (let v = -2.6; v < 2.6; v += 0.02) {
    const f1 = f(v), f2 = f(v + 0.02);
    if (f1 * f2 <= 0) {
      let lo = v, hi = v + 0.02;
      for (let it = 0; it < 20; it++) {
        const mid = 0.5 * (lo + hi);
        if (f(lo) * f(mid) <= 0) hi = mid; else lo = mid;
      }
      const vs = 0.5 * (lo + hi), ws = (vs + state.a) / state.b;
      const tr = (1 - vs * vs) - state.eps * state.b;
      const det = state.eps * (1 - state.b * (1 - vs * vs));
      eqs.push({ v: vs, w: ws, tr, det, stable: det > 0 && tr < 0 });
    }
  }
  return eqs;
}

function toPX(v) { return ((v + 2.6) / 5.2) * phaseCanvas.width; }
function toPY(w) { return phaseCanvas.height - ((w + 1.5) / 4.0) * phaseCanvas.height; }

function drawGraticule(ctx, w, h, cols, rows) {
  ctx.strokeStyle = "#162233";
  ctx.lineWidth = 1;
  for (let i = 1; i < cols; i++) {
    const x = (i / cols) * w;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
  }
  for (let j = 1; j < rows; j++) {
    const y = (j / rows) * h;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
  }
}

function render() {
  const pw = phaseCanvas.width;
  const ph = phaseCanvas.height;
  pctx.fillStyle = "#0B111A";
  pctx.fillRect(0, 0, pw, ph);
  drawGraticule(pctx, pw, ph, 8, 6);

  // Zero axes
  pctx.strokeStyle = "#293B54";
  pctx.lineWidth = 1.1;
  pctx.beginPath();
  pctx.moveTo(toPX(0), 0); pctx.lineTo(toPX(0), ph);
  pctx.moveTo(0, toPY(0)); pctx.lineTo(pw, toPY(0));
  pctx.stroke();

  // Vector field
  pctx.strokeStyle = "rgba(147,164,188,0.28)";
  pctx.lineWidth = 1;
  for (let v = -2.4; v <= 2.4; v += 0.35) {
    for (let w = -1.2; w <= 2.2; w += 0.3) {
      const [dv, dw] = rhs(v, w, 0);
      const mag = Math.hypot(dv, dw) || 1;
      const x = toPX(v), y = toPY(w);
      pctx.beginPath();
      pctx.moveTo(x, y);
      pctx.lineTo(x + (dv / mag) * 11, y - (dw / mag) * 11);
      pctx.stroke();
    }
  }

  // v-nullcline (coral)
  pctx.strokeStyle = "#FB7185";
  pctx.lineWidth = 2.1;
  pctx.beginPath();
  for (let v = -2.5; v <= 2.5; v += 0.05) {
    const w = v - (v * v * v) / 3 + state.i_ext;
    const x = toPX(v), y = toPY(w);
    if (v === -2.5) pctx.moveTo(x, y); else pctx.lineTo(x, y);
  }
  pctx.stroke();

  // w-nullcline (lime)
  pctx.strokeStyle = "#A3E635";
  pctx.lineWidth = 2.1;
  pctx.beginPath();
  pctx.moveTo(toPX(-2.5), toPY((-2.5 + state.a) / state.b));
  pctx.lineTo(toPX(2.5), toPY((2.5 + state.a) / state.b));
  pctx.stroke();

  // Equilibria
  const eqs = findEquilibria();
  for (const eq of eqs) {
    pctx.beginPath();
    pctx.arc(toPX(eq.v), toPY(eq.w), 5.5, 0, Math.PI * 2);
    pctx.fillStyle = eq.stable ? "#A3E635" : "#FB7185";
    pctx.fill();
    pctx.strokeStyle = "#0B111A";
    pctx.lineWidth = 1.6;
    pctx.stroke();
  }

  // Trajectories
  let lastPts = [];
  const palette = ["#38BDF8", "#FBBF24", "#C084FC", "#2DD4BF"];
  state.seeds.forEach(([v0, w0], idx) => {
    const pts = integrate(v0, w0);
    lastPts = pts;
    pctx.strokeStyle = palette[idx % palette.length];
    pctx.lineWidth = 2.1;
    pctx.beginPath();
    pts.forEach(([v, w], k) => {
      const x = toPX(v), y = toPY(w);
      if (k === 0) pctx.moveTo(x, y); else pctx.lineTo(x, y);
    });
    pctx.stroke();
    // Seed marker
    pctx.fillStyle = palette[idx % palette.length];
    pctx.beginPath();
    pctx.arc(toPX(v0), toPY(w0), 3.2, 0, Math.PI * 2);
    pctx.fill();
  });

  // Axis labels on phase plane
  pctx.fillStyle = "#93A4BC";
  pctx.font = "11px ui-monospace, Menlo, monospace";
  pctx.fillText("v →", pw - 28, toPY(0) - 6);
  pctx.fillText("w ↑", toPX(0) + 6, 15);

  // Time series oscilloscope
  const tw = timeCanvas.width;
  const th = timeCanvas.height;
  tctx.fillStyle = "#0B111A";
  tctx.fillRect(0, 0, tw, th);
  drawGraticule(tctx, tw, th, 8, 6);

  // Threshold line v = 0.5
  const yThr = th - ((0.5 + 2.5) / 5.0) * th;
  tctx.strokeStyle = "rgba(251, 113, 133, 0.55)";
  tctx.setLineDash([5, 4]);
  tctx.beginPath();
  tctx.moveTo(0, yThr);
  tctx.lineTo(tw, yThr);
  tctx.stroke();
  tctx.setLineDash([]);

  // Pulse window highlight
  if (state.pulseAmp !== 0) {
    const px1 = (15 / 80) * tw;
    const px2 = (21 / 80) * tw;
    tctx.fillStyle = "rgba(163, 230, 53, 0.08)";
    tctx.fillRect(px1, 0, px2 - px1, th);
  }

  if (lastPts.length) {
    const drawSeries = (idx, color) => {
      tctx.strokeStyle = color;
      tctx.lineWidth = 2.1;
      tctx.beginPath();
      lastPts.forEach((pt, k) => {
        const x = (k / (lastPts.length - 1)) * tw;
        const y = th - ((pt[idx] + 2.5) / 5.0) * th;
        if (k === 0) tctx.moveTo(x, y); else tctx.lineTo(x, y);
      });
      tctx.stroke();
    };
    drawSeries(0, "#38BDF8");
    drawSeries(1, "#FB7185");
    tctx.fillStyle = "#E6EDF7";
    tctx.font = "11px ui-monospace, Menlo, monospace";
    tctx.fillText("v(t) cyan  |  w(t) coral  |  v=0.5 threshold", 12, 18);

    let spikes = 0, armed = true;
    for (let k = 0; k < lastPts.length; k++) {
      if (armed && lastPts[k][0] >= 0.5) { spikes++; armed = false; }
      else if (!armed && lastPts[k][0] <= 0.0) { armed = true; }
    }
    const eqInfo = eqs.map((e) => `(${e.v.toFixed(2)},${e.w.toFixed(2)} ${e.stable ? "stable" : "unstable"})`).join(" ");
    document.getElementById("readout").textContent =
      `I_ext=${state.i_ext.toFixed(2)}  pulse=${state.pulseAmp.toFixed(2)}\nSpikes=${spikes}  |  Seeds=${state.seeds.length}\nEq: ${eqInfo}`;
  }

  const pulseBtn = document.getElementById("btn-pulse");
  pulseBtn.classList.toggle("is-active", state.pulseAmp > 0);
  pulseBtn.textContent = state.pulseAmp > 0 ? "Pulse Active" : "Inject Pulse";
}

function bindSlider(id, key, lbl) {
  const el = document.getElementById(id);
  el.addEventListener("input", () => {
    state[key] = parseFloat(el.value);
    document.getElementById(lbl).textContent = state[key].toFixed(2);
    render();
  });
}
bindSlider("sl-i", "i_ext", "val-i");
bindSlider("sl-a", "a", "val-a");
bindSlider("sl-b", "b", "val-b");
bindSlider("sl-e", "eps", "val-e");

phaseCanvas.addEventListener("click", (e) => {
  const rect = phaseCanvas.getBoundingClientRect();
  const v = ((e.clientX - rect.left) / rect.width) * 5.2 - 2.6;
  const w = (1 - (e.clientY - rect.top) / rect.height) * 4.0 - 1.5;
  state.seeds.push([v, w]);
  if (state.seeds.length > 6) state.seeds.shift();
  render();
});

function setPreset(a, b, eps, i_ext, pulseAmp = 0.0) {
  Object.assign(state, { a, b, eps, i_ext, pulseAmp });
  document.getElementById("sl-a").value = a; document.getElementById("val-a").textContent = a.toFixed(2);
  document.getElementById("sl-b").value = b; document.getElementById("val-b").textContent = b.toFixed(2);
  document.getElementById("sl-e").value = eps; document.getElementById("val-e").textContent = eps.toFixed(2);
  document.getElementById("sl-i").value = i_ext; document.getElementById("val-i").textContent = i_ext.toFixed(2);
  render();
}
document.getElementById("btn-excitable").onclick = () => setPreset(0.7, 0.8, 0.08, 0.25, 0.0);
document.getElementById("btn-tonic").onclick = () => setPreset(0.7, 0.8, 0.08, 0.55, 0.0);
document.getElementById("btn-relax").onclick = () => setPreset(0.7, 0.8, 0.02, 0.50, 0.0);
document.getElementById("btn-pulse").onclick = () => { state.pulseAmp = state.pulseAmp > 0 ? 0.0 : 0.65; render(); };
document.getElementById("btn-clear").onclick = () => { state.pulseAmp = 0.0; state.seeds = [[-1.0, -0.5]]; render(); };
render();
