(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const rowsEl = document.getElementById("rows");
  const colsEl = document.getElementById("cols");
  const msgEl = document.getElementById("msg");
  const memo = new Map();
  let boardRows = 4;
  let boardCols = 5;
  let state = Array(boardRows).fill(boardCols);
  let hint = null;

  function clamp(val, lo, hi, fallback) {
    const n = Math.trunc(Number(val));
    if (!Number.isFinite(n)) return fallback;
    return Math.max(lo, Math.min(hi, n));
  }

  function bite(st, r, c) {
    const out = [];
    for (let i = 0; i < st.length; i++) {
      const nl = i < r ? st[i] : Math.min(st[i], c);
      if (nl > 0) out.push(nl);
    }
    return out;
  }

  function winning(st) {
    const key = st.join(",");
    if (key === "1") return false;
    if (memo.has(key)) return memo.get(key);
    for (let r = 0; r < st.length; r++) {
      for (let c = 0; c < st[r]; c++) {
        if (r === 0 && c === 0) continue;
        if (!winning(bite(st, r, c))) { memo.set(key, true); return true; }
      }
    }
    memo.set(key, false);
    return false;
  }

  function bestMove(st) {
    for (let r = 0; r < st.length; r++) {
      for (let c = 0; c < st[r]; c++) {
        if (r === 0 && c === 0) continue;
        if (!winning(bite(st, r, c))) return [r, c];
      }
    }
    return null;
  }

  function draw() {
    const pad = 28;
    const cell = Math.min((cv.width - 2 * pad) / boardCols, (cv.height - 2 * pad) / boardRows);
    ctx.clearRect(0, 0, cv.width, cv.height);
    for (let r = 0; r < state.length; r++) {
      for (let c = 0; c < state[r]; c++) {
        const x = pad + c * cell, y = pad + r * cell;
        ctx.fillStyle = (r === 0 && c === 0) ? "#dc2626" : (hint && hint[0] === r && hint[1] === c ? "#22c55e" : "#78350f");
        ctx.fillRect(x + 2, y + 2, cell - 4, cell - 4);
        ctx.strokeStyle = "#fde68a";
        ctx.strokeRect(x + 2, y + 2, cell - 4, cell - 4);
      }
    }
    msgEl.textContent = state.join(",") === "1" ? "Only poison (0,0) remains!" : (winning(state) ? "Current state: Winning (N-position)" : "Current state: Losing (P-position)");
  }

  cv.addEventListener("click", (e) => {
    const rect = cv.getBoundingClientRect();
    const pad = 28;
    const cell = Math.min((cv.width - 2 * pad) / boardCols, (cv.height - 2 * pad) / boardRows);
    const scaleX = cv.width / rect.width;
    const scaleY = cv.height / rect.height;
    const c = Math.floor(((e.clientX - rect.left) * scaleX - pad) / cell);
    const r = Math.floor(((e.clientY - rect.top) * scaleY - pad) / cell);
    if (r >= 0 && r < state.length && c >= 0 && c < state[r] && !(r === 0 && c === 0)) {
      state = bite(state, r, c);
      hint = null;
      draw();
    }
  });
  document.getElementById("resetBtn").addEventListener("click", () => {
    boardRows = clamp(rowsEl.value, 2, 6, 4);
    boardCols = clamp(colsEl.value, 2, 7, 5);
    rowsEl.value = String(boardRows);
    colsEl.value = String(boardCols);
    state = Array(boardRows).fill(boardCols);
    hint = null;
    draw();
  });
  document.getElementById("hintBtn").addEventListener("click", () => { hint = bestMove(state); draw(); });
  draw();
})();
