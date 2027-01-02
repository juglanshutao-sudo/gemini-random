const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
const statsEl = document.getElementById("stats");
const depthSlider = document.getElementById("depthSlider");
let pits = [4,4,4,4,4,4,0, 4,4,4,4,4,4,0];
let turn = 0, over = false, aiTimer = null;

function resize() {
  const dpr = window.devicePixelRatio || 1;
  const r = cv.getBoundingClientRect();
  cv.width = Math.max(300, Math.floor(r.width * dpr));
  cv.height = Math.max(300, Math.floor(r.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  draw();
}

function legal(p, t) {
  const b = t === 0 ? 0 : 7;
  const res = [];
  for (let i = b; i < b + 6; i++) if (p[i] > 0) res.push(i);
  return res;
}

function isTerm(p) {
  return p.slice(0, 6).every((v) => v === 0) || p.slice(7, 13).every((v) => v === 0);
}

function stepState(pIn, t, pit) {
  const p = pIn.slice();
  let stones = p[pit]; p[pit] = 0;
  const own = t === 0 ? 6 : 13, opp = t === 0 ? 13 : 6;
  let idx = pit;
  while (stones > 0) {
    idx = (idx + 1) % 14;
    if (idx === opp) continue;
    p[idx]++; stones--;
  }
  const extra = idx === own;
  const start = t === 0 ? 0 : 7;
  if (!extra && idx >= start && idx < start + 6 && p[idx] === 1 && p[12 - idx] > 0) {
    p[own] += p[12 - idx] + 1; p[12 - idx] = 0; p[idx] = 0;
  }
  if (isTerm(p)) {
    p[6] += p.slice(0, 6).reduce((a, b) => a + b, 0);
    p[13] += p.slice(7, 13).reduce((a, b) => a + b, 0);
    for (let i = 0; i < 6; i++) { p[i] = 0; p[7 + i] = 0; }
    return { pits: p, turn: t, over: true };
  }
  return { pits: p, turn: extra ? t : 1 - t, over: false };
}

function minimax(p, t, d, a, b, me) {
  if (isTerm(p)) return (me === 0 ? p[6] - p[13] : p[13] - p[6]) * 100;
  if (d === 0) return (me === 0 ? p[6] - p[13] : p[13] - p[6]);
  const moves = legal(p, t);
  if (t === me) {
    let v = -1e9;
    for (const m of moves) {
      const nxt = stepState(p, t, m);
      v = Math.max(v, minimax(nxt.pits, nxt.turn, d - 1, a, b, me));
      a = Math.max(a, v); if (a >= b) break;
    }
    return v;
  }
  let v = 1e9;
  for (const m of moves) {
    const nxt = stepState(p, t, m);
    v = Math.min(v, minimax(nxt.pits, nxt.turn, d - 1, a, b, me));
    b = Math.min(b, v); if (a >= b) break;
  }
  return v;
}

function scheduleAi() {
  if (aiTimer !== null || over || turn !== 1) return;
  aiTimer = setTimeout(() => { aiTimer = null; aiMove(); }, 220);
}

function aiMove() {
  if (over) return;
  const moves = legal(pits, turn);
  if (!moves.length) return;
  const d = parseInt(depthSlider.value, 10);
  let best = moves[0], bestV = -1e9;
  for (const m of moves) {
    const nxt = stepState(pits, turn, m);
    const v = minimax(nxt.pits, nxt.turn, d - 1, -1e9, 1e9, turn);
    if (v > bestV) { bestV = v; best = m; }
  }
  applyPit(best);
}

function applyPit(pit) {
  const nxt = stepState(pits, turn, pit);
  pits = nxt.pits; turn = nxt.turn; over = nxt.over;
  if (over) {
    statsEl.textContent = `Game Over! You ${pits[6]} : ${pits[13]} AI`;
  } else {
    statsEl.textContent = `${turn === 0 ? "Your turn" : "AI turn"} | Score You ${pits[6]} : ${pits[13]} AI`;
  }
  draw();
  if (!over && turn === 1) scheduleAi();
}

function draw() {
  const r = cv.getBoundingClientRect();
  const w = r.width, h = r.height;
  ctx.clearRect(0, 0, w, h);
  const bw = w * 0.9, bh = Math.min(h * 0.6, 260);
  const ox = (w - bw) / 2, oy = (h - bh) / 2;
  ctx.fillStyle = "#451a03";
  ctx.fillRect(ox, oy, bw, bh);
  const colW = bw / 8;
  ctx.fillStyle = "#78350f";
  ctx.fillRect(ox + 10, oy + 14, colW - 20, bh - 28);
  ctx.fillRect(ox + 7 * colW + 10, oy + 14, colW - 20, bh - 28);
  ctx.fillStyle = "#f8fafc"; ctx.font = "bold 20px ui-monospace"; ctx.textAlign = "center";
  ctx.fillText(String(pits[13]), ox + colW / 2, oy + bh / 2 + 7);
  ctx.fillText(String(pits[6]), ox + 7.5 * colW, oy + bh / 2 + 7);
  for (let i = 0; i < 6; i++) {
    const cx = ox + (i + 1.5) * colW;
    ctx.fillStyle = "#92400e";
    ctx.beginPath(); ctx.arc(cx, oy + bh * 0.28, colW * 0.34, 0, 2 * Math.PI); ctx.fill();
    ctx.fillStyle = "#fef3c7"; ctx.fillText(String(pits[12 - i]), cx, oy + bh * 0.28 + 7);
    ctx.fillStyle = turn === 0 && pits[i] > 0 ? "#b45309" : "#78350f";
    ctx.beginPath(); ctx.arc(cx, oy + bh * 0.72, colW * 0.34, 0, 2 * Math.PI); ctx.fill();
    ctx.fillStyle = "#fef3c7"; ctx.fillText(String(pits[i]), cx, oy + bh * 0.72 + 7);
  }
}

cv.addEventListener("click", (e) => {
  if (over || turn !== 0 || aiTimer !== null) return;
  const r = cv.getBoundingClientRect();
  const bw = r.width * 0.9, ox = (r.width - bw) / 2, colW = bw / 8;
  const idx = Math.floor((e.clientX - r.left - ox) / colW) - 1;
  if (idx >= 0 && idx < 6 && pits[idx] > 0) applyPit(idx);
});
depthSlider.addEventListener("input", () => { document.getElementById("dVal").textContent = depthSlider.value; });
document.getElementById("aiBtn").addEventListener("click", () => {
  if (over || aiTimer !== null) return;
  aiMove();
});
document.getElementById("resetBtn").addEventListener("click", () => {
  if (aiTimer !== null) { clearTimeout(aiTimer); aiTimer = null; }
  pits = [4,4,4,4,4,4,0, 4,4,4,4,4,4,0]; turn = 0; over = false;
  statsEl.textContent = "Bottom row (You) to play. Click pit 1-6."; draw();
});
window.addEventListener("resize", resize);
resize();
