const phaseCanvas = document.getElementById("phaseCanvas");
const timeCanvas = document.getElementById("timeCanvas");
const pctx = phaseCanvas.getContext("2d");
const tctx = timeCanvas.getContext("2d");

const state = { a: 0.7, b: 0.8, eps: 0.08, i_ext: 0.5, seeds: [[-1.0, -0.5]] };

function rhs(v, w) {
  return [v - (v * v * v) / 3 - w + state.i_ext, state.eps * (v + state.a - state.b * w)];
}

function integrate(v0, w0, dt = 0.05, steps = 1600) {
  const pts = [[v0, w0]];
  let v = v0, w = w0;
  for (let k = 0; k < steps; k++) {
    const [k1v, k1w] = rhs(v, w);
    const [k2v, k2w] = rhs(v + 0.5 * dt * k1v, w + 0.5 * dt * k1w);
    const [k3v, k3w] = rhs(v + 0.5 * dt * k2v, w + 0.5 * dt * k2w);
    const [k4v, k4w] = rhs(v + dt * k3v, w + dt * k3w);
    v += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    w += (dt / 6) * (k1w + 2 * k2w + 2 * k3w + k4w);
    pts.push([v, w]);
  }
  return pts;
}

function toPX(v) { return ((v + 2.6) / 5.2) * phaseCanvas.width; }
function toPY(w) { return phaseCanvas.height - ((w + 1.5) / 4.0) * phaseCanvas.height; }

function render() {
  pctx.clearRect(0, 0, phaseCanvas.width, phaseCanvas.height);
  // Vector field
  pctx.strokeStyle = "rgba(148,163,184,0.28)";
  pctx.lineWidth = 1;
  for (let v = -2.4; v <= 2.4; v += 0.35) {
    for (let w = -1.2; w <= 2.2; w += 0.3) {
      const [dv, dw] = rhs(v, w);
      const mag = Math.hypot(dv, dw) || 1;
      const x = toPX(v), y = toPY(w);
      pctx.beginPath();
      pctx.moveTo(x, y);
      pctx.lineTo(x + (dv / mag) * 11, y - (dw / mag) * 11);
      pctx.stroke();
    }
  }
  // v-nullcline: w = v - v^3/3 + I_ext
  pctx.strokeStyle = "#f43f5e"; pctx.lineWidth = 2; pctx.beginPath();
  for (let v = -2.5; v <= 2.5; v += 0.05) {
    const w = v - (v * v * v) / 3 + state.i_ext;
    const x = toPX(v), y = toPY(w);
    if (v === -2.5) pctx.moveTo(x, y); else pctx.lineTo(x, y);
  }
  pctx.stroke();
  // w-nullcline: w = (v + a) / b
  pctx.strokeStyle = "#22c55e"; pctx.lineWidth = 2; pctx.beginPath();
  pctx.moveTo(toPX(-2.5), toPY((-2.5 + state.a) / state.b));
  pctx.lineTo(toPX(2.5), toPY((2.5 + state.a) / state.b));
  pctx.stroke();

  let lastPts = [];
  const palette = ["#38bdf8", "#facc15", "#c084fc", "#fb923c"];
  state.seeds.forEach(([v0, w0], idx) => {
    const pts = integrate(v0, w0);
    lastPts = pts;
    pctx.strokeStyle = palette[idx % palette.length];
    pctx.lineWidth = 2;
    pctx.beginPath();
    pts.forEach(([v, w], k) => {
      const x = toPX(v), y = toPY(w);
      if (k === 0) pctx.moveTo(x, y); else pctx.lineTo(x, y);
    });
    pctx.stroke();
  });

  // Time series for last trajectory
  tctx.clearRect(0, 0, timeCanvas.width, timeCanvas.height);
  if (lastPts.length) {
    const drawSeries = (idx, color) => {
      tctx.strokeStyle = color; tctx.lineWidth = 2; tctx.beginPath();
      lastPts.forEach((pt, k) => {
        const x = (k / (lastPts.length - 1)) * timeCanvas.width;
        const y = timeCanvas.height - ((pt[idx] + 2.5) / 5.0) * timeCanvas.height;
        if (k === 0) tctx.moveTo(x, y); else tctx.lineTo(x, y);
      });
      tctx.stroke();
    };
    drawSeries(0, "#38bdf8");
    drawSeries(1, "#facc15");
    let spikes = 0;
    for (let k = 1; k < lastPts.length; k++) {
      if (lastPts[k - 1][0] <= 0.5 && lastPts[k][0] > 0.5) spikes++;
    }
    document.getElementById("readout").textContent =
      `I_ext=${state.i_ext.toFixed(2)} a=${state.a.toFixed(2)} b=${state.b.toFixed(2)} eps=${state.eps.toFixed(2)} | Spikes=${spikes}`;
  }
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

function setPreset(a, b, eps, i_ext) {
  Object.assign(state, { a, b, eps, i_ext });
  document.getElementById("sl-a").value = a; document.getElementById("val-a").textContent = a.toFixed(2);
  document.getElementById("sl-b").value = b; document.getElementById("val-b").textContent = b.toFixed(2);
  document.getElementById("sl-e").value = eps; document.getElementById("val-e").textContent = eps.toFixed(2);
  document.getElementById("sl-i").value = i_ext; document.getElementById("val-i").textContent = i_ext.toFixed(2);
  render();
}
document.getElementById("btn-excitable").onclick = () => setPreset(0.7, 0.8, 0.08, 0.25);
document.getElementById("btn-tonic").onclick = () => setPreset(0.7, 0.8, 0.08, 0.55);
document.getElementById("btn-relax").onclick = () => setPreset(0.7, 0.8, 0.02, 0.50);
document.getElementById("btn-pulse").onclick = () => { state.seeds = [[-0.2, -0.5]]; render(); };
document.getElementById("btn-clear").onclick = () => { state.seeds = [[-1.0, -0.5]]; render(); };
render();
