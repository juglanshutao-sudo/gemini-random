(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const nEl = document.getElementById("nInput");
  const info = document.getElementById("info");
  let sols = [], idx = 0;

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
    const n = Math.max(4, Math.min(12, Number(nEl.value) || 8));
    const cell = cv.width / n;
    ctx.clearRect(0, 0, cv.width, cv.height);
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        ctx.fillStyle = (r + c) % 2 === 0 ? "#1e293b" : "#0f172a";
        ctx.fillRect(c * cell, r * cell, cell, cell);
      }
    }
    const board = sols[idx] || [];
    ctx.fillStyle = "#f59e0b";
    ctx.font = `bold ${Math.floor(cell * 0.6)}px sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    board.forEach((c, r) => ctx.fillText("♛", (c + 0.5) * cell, (r + 0.5) * cell));
    info.textContent = `N=${n} | Showing solution ${idx + 1} / ${sols.length} (cap 200)`;
  }

  function reload() {
    const n = Math.max(4, Math.min(12, Number(nEl.value) || 8));
    sols = enumerate(n, 200);
    idx = 0;
    render();
  }
  nEl.addEventListener("change", reload);
  document.getElementById("prevBtn").addEventListener("click", () => { if (sols.length) { idx = (idx - 1 + sols.length) % sols.length; render(); } });
  document.getElementById("nextBtn").addEventListener("click", () => { if (sols.length) { idx = (idx + 1) % sols.length; render(); } });
  reload();
})();
