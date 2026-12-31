const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const nInput = document.getElementById("nInput");
const nLabel = document.getElementById("nLabel");
const metaEl = document.getElementById("meta");

let n = 6, pegs = [[], [], [], []], moves = [], stepIdx = 0, timer = null, bestSplit = 1;

function buildTable(maxN) {
  const dp = new Array(maxN + 1).fill(0);
  const sp = new Array(maxN + 1).fill(0);
  if (maxN >= 1) dp[1] = 1;
  for (let m = 2; m <= maxN; m++) {
    let best = Infinity, bk = 1;
    for (let k = 1; k < m; k++) {
      const c = 2 * dp[k] + ((1 << (m - k)) - 1);
      if (c < best) { best = c; bk = k; }
    }
    dp[m] = best; sp[m] = bk;
  }
  return { dp, sp };
}

function h3(m, s, d, a, out) {
  if (m <= 0) return;
  h3(m - 1, s, a, d, out);
  out.push([s, d]);
  h3(m - 1, a, d, s, out);
}

function solve4(total) {
  const { dp, sp } = buildTable(total);
  const out = [];
  function rec(m, s, d, a1, a2) {
    if (m === 0) return;
    if (m === 1) { out.push([s, d]); return; }
    const k = sp[m];
    rec(k, s, a1, a2, d);
    h3(m - k, s, d, a2, out);
    rec(k, a1, d, s, a2);
  }
  rec(total, 0, 3, 1, 2);
  return { moves: out, opt: dp[total], split: sp[total] };
}

function reset() {
  if (timer) { clearInterval(timer); timer = null; }
  n = parseInt(nInput.value, 10);
  nLabel.textContent = n;
  pegs = [[], [], [], []];
  for (let d = n; d >= 1; d--) pegs[0].push(d);
  const res = solve4(n);
  moves = res.moves; bestSplit = res.split;
  stepIdx = 0;
  metaEl.textContent = `4-Peg Optimal: ${res.opt} moves (k*=${res.split}) vs 3-Peg: ${(1 << n) - 1} moves | Step: 0/${moves.length}`;
  draw();
}

function doStep() {
  if (stepIdx >= moves.length) {
    if (timer) { clearInterval(timer); timer = null; }
    return;
  }
  const [u, v] = moves[stepIdx++];
  pegs[v].push(pegs[u].pop());
  metaEl.textContent = `4-Peg Optimal: ${moves.length} moves (k*=${bestSplit}) vs 3-Peg: ${(1 << n) - 1} moves | Step: ${stepIdx}/${moves.length}`;
  draw();
}

function draw() {
  ctx.clearRect(0, 0, cv.width, cv.height);
  const baseY = 345, pegSpacing = cv.width / 4;
  ctx.fillStyle = "#334155";
  ctx.fillRect(30, baseY, cv.width - 60, 12);
  for (let p = 0; p < 4; p++) {
    const cx = pegSpacing * (p + 0.5);
    ctx.fillStyle = "#64748b";
    ctx.fillRect(cx - 5, 90, 10, baseY - 90);
    ctx.fillStyle = "#94a3b8";
    ctx.font = "13px system-ui";
    ctx.textAlign = "center";
    ctx.fillText(`Peg ${p + 1}`, cx, baseY + 32);
    pegs[p].forEach((disk, idx) => {
      const w = 32 + (disk / n) * 120;
      const h = 19;
      const y = baseY - (idx + 1) * (h + 2);
      ctx.fillStyle = `hsl(${(disk * 31) % 360}, 75%, 56%)`;
      ctx.fillRect(cx - w / 2, y, w, h);
    });
  }
}

nInput.addEventListener("input", reset);
document.getElementById("resetBtn").addEventListener("click", reset);
document.getElementById("stepBtn").addEventListener("click", doStep);
document.getElementById("playBtn").addEventListener("click", () => {
  if (timer) { clearInterval(timer); timer = null; return; }
  timer = setInterval(doStep, 220);
});
reset();
