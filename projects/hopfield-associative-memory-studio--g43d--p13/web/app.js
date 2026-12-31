const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const ruleEl = document.getElementById("rule");
const metaEl = document.getElementById("meta");

const S = 7, N = S * S;
const PATTERNS = {
  X: [
    1,-1,-1,-1,-1,-1,1,
    -1,1,-1,-1,-1,1,-1,
    -1,-1,1,-1,1,-1,-1,
    -1,-1,-1,1,-1,-1,-1,
    -1,-1,1,-1,1,-1,-1,
    -1,1,-1,-1,-1,1,-1,
    1,-1,-1,-1,-1,-1,1,
  ],
  O: [
    -1,1,1,1,1,1,-1,
    1,-1,-1,-1,-1,-1,1,
    1,-1,-1,-1,-1,-1,1,
    1,-1,-1,-1,-1,-1,1,
    1,-1,-1,-1,-1,-1,1,
    1,-1,-1,-1,-1,-1,1,
    -1,1,1,1,1,1,-1,
  ],
  T: [
    1,1,1,1,1,1,1,
    -1,-1,-1,1,-1,-1,-1,
    -1,-1,-1,1,-1,-1,-1,
    -1,-1,-1,1,-1,-1,-1,
    -1,-1,-1,1,-1,-1,-1,
    -1,-1,-1,1,-1,-1,-1,
    -1,-1,-1,1,-1,-1,-1,
  ],
};

let state = [...PATTERNS.X];
let W = [];

function train(rule) {
  W = Array.from({ length: N }, () => new Array(N).fill(0));
  const list = [PATTERNS.X, PATTERNS.O, PATTERNS.T];
  if (rule === "hebbian") {
    for (const p of list) {
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) if (i !== j) W[i][j] += (p[i] * p[j]) / N;
    }
  } else {
    for (const p of list) {
      const h = new Array(N).fill(0);
      for (let i = 0; i < N; i++) for (let k = 0; k < N; k++) if (k !== i) h[i] += W[i][k] * p[k];
      const nw = W.map((row) => row.slice());
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) if (i !== j) {
        const hij = h[i] - W[i][j] * p[j];
        const hji = h[j] - W[j][i] * p[i];
        nw[i][j] += (p[i] * p[j] - p[i] * hji - hij * p[j]) / N;
      }
      W = nw;
    }
  }
}

function energy(s) {
  let e = 0;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) e += W[i][j] * s[i] * s[j];
  return -0.5 * e;
}

function draw() {
  const cell = cv.width / S;
  ctx.clearRect(0, 0, cv.width, cv.height);
  for (let r = 0; r < S; r++) for (let c = 0; c < S; c++) {
    ctx.fillStyle = state[r * S + c] === 1 ? "#38bdf8" : "#1e293b";
    ctx.fillRect(c * cell + 2, r * cell + 2, cell - 4, cell - 4);
  }
  metaEl.textContent = `Rule: ${ruleEl.value} | Stored: 3 patterns (X, O, T) | Lyapunov Energy E = ${energy(state).toFixed(2)}`;
}

function recall() {
  for (let sweep = 0; sweep < 15; sweep++) {
    let changed = false;
    for (let i = 0; i < N; i++) {
      let f = 0;
      for (let j = 0; j < N; j++) f += W[i][j] * state[j];
      const nxt = f >= 0 ? 1 : -1;
      if (nxt !== state[i]) { state[i] = nxt; changed = true; }
    }
    if (!changed) break;
  }
  draw();
}

cv.addEventListener("click", (e) => {
  const rect = cv.getBoundingClientRect();
  const c = Math.floor(((e.clientX - rect.left) / rect.width) * S);
  const r = Math.floor(((e.clientY - rect.top) / rect.height) * S);
  if (r >= 0 && r < S && c >= 0 && c < S) { state[r * S + c] *= -1; draw(); }
});
ruleEl.addEventListener("change", () => { train(ruleEl.value); draw(); });
document.getElementById("loadX").addEventListener("click", () => { state = [...PATTERNS.X]; draw(); });
document.getElementById("loadO").addEventListener("click", () => { state = [...PATTERNS.O]; draw(); });
document.getElementById("loadT").addEventListener("click", () => { state = [...PATTERNS.T]; draw(); });
document.getElementById("noiseBtn").addEventListener("click", () => {
  for (let i = 0; i < N; i++) if (Math.random() < 0.25) state[i] *= -1;
  draw();
});
document.getElementById("recallBtn").addEventListener("click", recall);

train(ruleEl.value);
draw();
