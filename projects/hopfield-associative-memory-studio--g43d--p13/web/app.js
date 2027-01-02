const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const energyCv = document.getElementById("energyCv");
const eCtx = energyCv.getContext("2d");
const ruleEl = document.getElementById("rule");
const metaEl = document.getElementById("meta");
const readoutRule = document.getElementById("readoutRule");
const readoutEnergy = document.getElementById("readoutEnergy");
const sweepCountEl = document.getElementById("sweepCount");

const barX = document.getElementById("barX");
const barO = document.getElementById("barO");
const barT = document.getElementById("barT");
const valX = document.getElementById("valX");
const valO = document.getElementById("valO");
const valT = document.getElementById("valT");

const THEME = {
  slate: "#1B222C",
  socket: "#2B3646",
  copper: "#C2410C",
  copperRim: "#F97316",
  teal: "#2DD4BF",
  tealFill: "rgba(13, 148, 136, 0.2)",
  grid: "rgba(244, 241, 234, 0.12)",
  text: "#CBD5E1",
};

const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const S = 7;
const N = S * S;
const PATTERNS = {
  X: [
    1, -1, -1, -1, -1, -1, 1,
    -1, 1, -1, -1, -1, 1, -1,
    -1, -1, 1, -1, 1, -1, -1,
    -1, -1, -1, 1, -1, -1, -1,
    -1, -1, 1, -1, 1, -1, -1,
    -1, 1, -1, -1, -1, 1, -1,
    1, -1, -1, -1, -1, -1, 1,
  ],
  O: [
    -1, 1, 1, 1, 1, 1, -1,
    1, -1, -1, -1, -1, -1, 1,
    1, -1, -1, -1, -1, -1, 1,
    1, -1, -1, -1, -1, -1, 1,
    1, -1, -1, -1, -1, -1, 1,
    1, -1, -1, -1, -1, -1, 1,
    -1, 1, 1, 1, 1, 1, -1,
  ],
  T: [
    1, 1, 1, 1, 1, 1, 1,
    -1, -1, -1, 1, -1, -1, -1,
    -1, -1, -1, 1, -1, -1, -1,
    -1, -1, -1, 1, -1, -1, -1,
    -1, -1, -1, 1, -1, -1, -1,
    -1, -1, -1, 1, -1, -1, -1,
    -1, -1, -1, 1, -1, -1, -1,
  ],
};

let state = [...PATTERNS.X];
let W = [];
let energyHist = [];
let sweeps = 0;
let recallRafId = null;

function cancelRecallAnim() {
  if (recallRafId !== null) {
    cancelAnimationFrame(recallRafId);
    recallRafId = null;
  }
}

function train(rule) {
  W = Array.from({ length: N }, () => new Array(N).fill(0));
  const list = [PATTERNS.X, PATTERNS.O, PATTERNS.T];
  if (rule === "hebbian") {
    for (const p of list) {
      for (let i = 0; i < N; i++) {
        for (let j = 0; j < N; j++) {
          if (i !== j) W[i][j] += (p[i] * p[j]) / N;
        }
      }
    }
  } else {
    for (const p of list) {
      const h = new Array(N).fill(0);
      for (let i = 0; i < N; i++) {
        for (let k = 0; k < N; k++) {
          if (k !== i) h[i] += W[i][k] * p[k];
        }
      }
      const nw = W.map((row) => row.slice());
      for (let i = 0; i < N; i++) {
        for (let j = 0; j < N; j++) {
          if (i !== j) {
            const hij = h[i] - W[i][j] * p[j];
            const hji = h[j] - W[j][i] * p[i];
            nw[i][j] += (p[i] * p[j] - p[i] * hji - hij * p[j]) / N;
          }
        }
      }
      W = nw;
    }
  }
}

function energy(s) {
  let e = 0;
  for (let i = 0; i < N; i++) {
    for (let j = 0; j < N; j++) {
      e += W[i][j] * s[i] * s[j];
    }
  }
  return -0.5 * e;
}

function overlap(s, p) {
  let dot = 0;
  for (let i = 0; i < N; i++) dot += s[i] * p[i];
  return dot / N;
}

function resetHistory() {
  sweeps = 0;
  energyHist = [energy(state)];
}

function drawMatrix() {
  const cell = cv.width / S;
  ctx.fillStyle = THEME.slate;
  ctx.fillRect(0, 0, cv.width, cv.height);

  for (let r = 0; r < S; r++) {
    for (let c = 0; c < S; c++) {
      const x = c * cell + 3;
      const y = r * cell + 3;
      const size = cell - 6;
      const active = state[r * S + c] === 1;

      ctx.fillStyle = active ? THEME.copper : THEME.socket;
      ctx.fillRect(x, y, size, size);

      // Subtle core-memory ring detail
      const cx = x + size / 2;
      const cy = y + size / 2;
      ctx.beginPath();
      ctx.arc(cx, cy, size * 0.24, 0, Math.PI * 2);
      ctx.strokeStyle = active ? THEME.copperRim : "rgba(203, 213, 225, 0.22)";
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(cx, cy, size * 0.08, 0, Math.PI * 2);
      ctx.fillStyle = active ? "#F4F1EA" : "#1B222C";
      ctx.fill();
    }
  }
}

function drawEnergyChart() {
  const w = energyCv.width;
  const h = energyCv.height;
  const padL = 48;
  const padR = 16;
  const padT = 18;
  const padB = 26;

  eCtx.fillStyle = THEME.slate;
  eCtx.fillRect(0, 0, w, h);

  eCtx.strokeStyle = THEME.grid;
  eCtx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const gy = padT + (i / 4) * (h - padT - padB);
    eCtx.beginPath();
    eCtx.moveTo(padL, gy);
    eCtx.lineTo(w - padR, gy);
    eCtx.stroke();
  }

  const minE = Math.min(...energyHist, -20);
  const maxE = Math.max(...energyHist, 5);
  const span = Math.max(1, maxE - minE);

  const toX = (idx) => {
    if (energyHist.length <= 1) return padL + (w - padL - padR) * 0.1;
    return padL + (idx / (energyHist.length - 1)) * (w - padL - padR);
  };
  const toY = (val) => padT + ((maxE - val) / span) * (h - padT - padB);

  // Fill under curve
  eCtx.beginPath();
  energyHist.forEach((v, i) => {
    const px = toX(i);
    const py = toY(v);
    if (i === 0) eCtx.moveTo(px, py);
    else eCtx.lineTo(px, py);
  });
  if (energyHist.length > 1) {
    eCtx.lineTo(toX(energyHist.length - 1), h - padB);
    eCtx.lineTo(toX(0), h - padB);
    eCtx.closePath();
    eCtx.fillStyle = THEME.tealFill;
    eCtx.fill();
  }

  // Curve stroke
  eCtx.beginPath();
  energyHist.forEach((v, i) => {
    const px = toX(i);
    const py = toY(v);
    if (i === 0) eCtx.moveTo(px, py);
    else eCtx.lineTo(px, py);
  });
  eCtx.strokeStyle = THEME.teal;
  eCtx.lineWidth = 2.2;
  eCtx.stroke();

  // Endpoint marker
  const lastIdx = energyHist.length - 1;
  const lx = toX(lastIdx);
  const ly = toY(energyHist[lastIdx]);
  eCtx.beginPath();
  eCtx.arc(lx, ly, 4.5, 0, Math.PI * 2);
  eCtx.fillStyle = THEME.copperRim;
  eCtx.fill();

  // Axis labels
  eCtx.fillStyle = THEME.text;
  eCtx.font = "11px ui-monospace, SFMono-Regular, monospace";
  eCtx.fillText(maxE.toFixed(0), 8, padT + 4);
  eCtx.fillText(minE.toFixed(0), 8, h - padB + 4);
  eCtx.fillText("Step 0", padL, h - 7);
  eCtx.fillText(`Step ${lastIdx}`, w - 62, h - 7);
}

function updateOverlaps() {
  const ox = Math.abs(overlap(state, PATTERNS.X));
  const oo = Math.abs(overlap(state, PATTERNS.O));
  const ot = Math.abs(overlap(state, PATTERNS.T));

  barX.style.width = `${Math.round(ox * 100)}%`;
  barO.style.width = `${Math.round(oo * 100)}%`;
  barT.style.width = `${Math.round(ot * 100)}%`;
  valX.textContent = ox.toFixed(2);
  valO.textContent = oo.toFixed(2);
  valT.textContent = ot.toFixed(2);
}

function draw() {
  const curE = energy(state);
  drawMatrix();
  drawEnergyChart();
  updateOverlaps();
  readoutRule.textContent = ruleEl.value.toUpperCase();
  readoutEnergy.textContent = curE.toFixed(2);
  sweepCountEl.textContent = `Sweeps: ${sweeps}`;
  metaEl.textContent = `Rule: ${ruleEl.value} | Stored: 3 patterns (X, O, T) | Lyapunov Energy E = ${curE.toFixed(2)}`;
}

function runOneSweep() {
  let changed = false;
  for (let i = 0; i < N; i++) {
    let f = 0;
    for (let j = 0; j < N; j++) f += W[i][j] * state[j];
    const nxt = f >= 0 ? 1 : -1;
    if (nxt !== state[i]) {
      state[i] = nxt;
      changed = true;
    }
  }
  sweeps++;
  energyHist.push(energy(state));
  return changed;
}

function recall() {
  cancelRecallAnim();
  if (prefersReducedMotion) {
    for (let sweep = 0; sweep < 15; sweep++) {
      if (!runOneSweep()) break;
    }
    draw();
    return;
  }

  let count = 0;
  let lastStep = performance.now();
  const tick = (now) => {
    if (now - lastStep >= 130) {
      lastStep = now;
      const changed = runOneSweep();
      count++;
      draw();
      if (!changed || count >= 15) {
        recallRafId = null;
        return;
      }
    }
    recallRafId = requestAnimationFrame(tick);
  };
  recallRafId = requestAnimationFrame(tick);
}

cv.addEventListener("click", (e) => {
  cancelRecallAnim();
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((e.clientX - rect.left) / rect.width) * S);
  const r = Math.floor(((e.clientY - rect.top) / rect.height) * S);
  if (r >= 0 && r < S && c >= 0 && c < S) {
    state[r * S + c] *= -1;
    energyHist.push(energy(state));
    draw();
  }
});

ruleEl.addEventListener("change", () => {
  cancelRecallAnim();
  train(ruleEl.value);
  resetHistory();
  draw();
});

document.getElementById("loadX").addEventListener("click", () => {
  cancelRecallAnim();
  state = [...PATTERNS.X];
  resetHistory();
  draw();
});
document.getElementById("loadO").addEventListener("click", () => {
  cancelRecallAnim();
  state = [...PATTERNS.O];
  resetHistory();
  draw();
});
document.getElementById("loadT").addEventListener("click", () => {
  cancelRecallAnim();
  state = [...PATTERNS.T];
  resetHistory();
  draw();
});
document.getElementById("noiseBtn").addEventListener("click", () => {
  cancelRecallAnim();
  for (let i = 0; i < N; i++) {
    if (Math.random() < 0.25) state[i] *= -1;
  }
  energyHist.push(energy(state));
  draw();
});
document.getElementById("stepBtn").addEventListener("click", () => {
  cancelRecallAnim();
  runOneSweep();
  draw();
});
document.getElementById("recallBtn").addEventListener("click", recall);

window.addEventListener("beforeunload", cancelRecallAnim);

train(ruleEl.value);
resetHistory();
draw();
