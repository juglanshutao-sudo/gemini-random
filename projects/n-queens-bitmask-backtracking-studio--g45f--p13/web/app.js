(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const nEl = document.getElementById("nInput");
  const info = document.getElementById("info");
  let sols = [], idx = 0, curN = 8, hoverRow = -1;

  function enumerate(n, limit) {
    const out = [], full = (1 << n) - 1, cur = [];
    function dfs(cols, d1, d2) {
      if (out.length >= limit) return;
      if (cols === full) { out.push(cur.slice()); return; }
      let avail = full & ~(cols | d1 | d2);
      while (avail) {
        const bit = avail & -avail;
        avail ^= bit;
        cur.push(Math.clz32(bit) ^ 31);
        dfs(cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1);
        cur.pop();
        if (out.length >= limit) return;
      }
    }
    dfs(0, 0, 0);
    return out;
  }

  function render() {
    const n = curN;
    const cell = cv.width / n;
    const board = sols[idx] || [];
    const hCol = hoverRow >= 0 && hoverRow < board.length ? board[hoverRow] : -1;
    ctx.clearRect(0, 0, cv.width, cv.height);
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        const attacked = hCol >= 0 && (r === hoverRow || c === hCol || Math.abs(r - hoverRow) === Math.abs(c - hCol));
        ctx.fillStyle = attacked ? "#334155" : ((r + c) % 2 === 0 ? "#1e293b" : "#0f172a");
        ctx.fillRect(c * cell, r * cell, cell, cell);
      }
    }
    ctx.fillStyle = "#f59e0b";
    ctx.font = `bold ${Math.floor(cell * 0.6)}px sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    board.forEach((c, r) => ctx.fillText("♛", (c + 0.5) * cell, (r + 0.5) * cell));
    info.textContent = `N=${n} | Showing solution ${idx + 1} / ${sols.length} (cap 200) | Hover a queen to inspect attack rays`;
  }

  function reload() {
    curN = Math.max(4, Math.min(12, Math.trunc(Number(nEl.value)) || 8));
    nEl.value = String(curN);
    sols = enumerate(curN, 200);
    idx = 0;
    hoverRow = -1;
    render();
  }
  cv.addEventListener("mousemove", (e) => {
    const rect = cv.getBoundingClientRect();
    const cell = cv.width / curN;
    const r = Math.floor(((e.clientY - rect.top) * (cv.height / rect.height)) / cell);
    const c = Math.floor(((e.clientX - rect.left) * (cv.width / rect.width)) / cell);
    const board = sols[idx] || [];
    const nextHover = (r >= 0 && r < board.length && board[r] === c) ? r : -1;
    if (nextHover !== hoverRow) { hoverRow = nextHover; render(); }
  });
  cv.addEventListener("mouseleave", () => { if (hoverRow !== -1) { hoverRow = -1; render(); } });
  nEl.addEventListener("change", reload);
  document.getElementById("prevBtn").addEventListener("click", () => { if (sols.length) { idx = (idx - 1 + sols.length) % sols.length; hoverRow = -1; render(); } });
  document.getElementById("nextBtn").addEventListener("click", () => { if (sols.length) { idx = (idx + 1) % sols.length; hoverRow = -1; render(); } });
  reload();
})();
