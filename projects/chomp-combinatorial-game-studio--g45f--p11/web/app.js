(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const rowsEl = document.getElementById("rows");
  const colsEl = document.getElementById("cols");
  const msgEl = document.getElementById("msg");
  const memo = new Map();
  let state = [5, 5, 5, 5];
  let hint = null;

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
    const R = Number(rowsEl.value), C = Number(colsEl.value);
    const pad = 28, cell = Math.min((cv.width - 2 * pad) / C, (cv.height - 2 * pad) / R);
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
    const R = Number(rowsEl.value), C = Number(colsEl.value);
    const pad = 28, cell = Math.min((cv.width - 2 * pad) / C, (cv.height - 2 * pad) / R);
    const c = Math.floor((e.clientX - rect.left - pad) / cell);
    const r = Math.floor((e.clientY - rect.top - pad) / cell);
    if (r >= 0 && r < state.length && c >= 0 && c < state[r] && !(r === 0 && c === 0)) {
      state = bite(state, r, c);
      hint = null;
      draw();
    }
  });
  document.getElementById("resetBtn").addEventListener("click", () => {
    state = Array(Number(rowsEl.value)).fill(Number(colsEl.value));
    hint = null;
    draw();
  });
  document.getElementById("hintBtn").addEventListener("click", () => { hint = bestMove(state); draw(); });
  draw();
})();
