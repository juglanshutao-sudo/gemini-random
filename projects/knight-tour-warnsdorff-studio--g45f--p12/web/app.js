(function () {
  const cv = document.getElementById("cv");
  if (!cv) return;
  const ctx = cv.getContext("2d");
  const nEl = document.getElementById("nInput");
  const info = document.getElementById("info");
  const MOVES = [[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]];

  function solve(n) {
    const vis = Array.from({ length: n }, () => Array(n).fill(false));
    const path = [[0, 0]];
    vis[0][0] = true;
    const total = n * n;
    const mid = (n - 1) / 2;
    let nodes = 0;
    const maxNodes = 50000;

    function deg(r, c) {
      let acc = 0;
      for (const [dr, dc] of MOVES) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < n && nc >= 0 && nc < n && !vis[nr][nc]) acc++;
      }
      return acc;
    }

    function dfs(r, c) {
      const step = path.length;
      if (step === total) return true;
      if (++nodes > maxNodes) return false;
      const cands = [];
      for (const [dr, dc] of MOVES) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < n && nc >= 0 && nc < n && !vis[nr][nc]) {
          const d = deg(nr, nc);
          if (d === 0 && step + 1 < total) continue;
          const dist = -((nr - mid) * (nr - mid) + (nc - mid) * (nc - mid));
          cands.push([d, dist, nr, nc]);
        }
      }
      cands.sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]));
      for (const [, , nr, nc] of cands) {
        vis[nr][nc] = true;
        path.push([nr, nc]);
        if (dfs(nr, nc)) return true;
        path.pop();
        vis[nr][nc] = false;
      }
      return false;
    }

    dfs(0, 0);
    return path;
  }

  function render() {
    const n = Math.max(5, Math.min(12, Math.trunc(Number(nEl.value)) || 8));
    nEl.value = String(n);
    const tour = solve(n);
    const cell = cv.width / n;
    ctx.clearRect(0, 0, cv.width, cv.height);
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        ctx.fillStyle = (r + c) % 2 === 0 ? "#1e293b" : "#0f172a";
        ctx.fillRect(c * cell, r * cell, cell, cell);
      }
    }
    ctx.beginPath();
    tour.forEach(([r, c], idx) => {
      const x = (c + 0.5) * cell, y = (r + 0.5) * cell;
      if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = "#f8fafc";
    ctx.font = "11px monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    tour.forEach(([r, c], idx) => ctx.fillText(String(idx + 1), (c + 0.5) * cell, (r + 0.5) * cell));
    const complete = tour.length === n * n;
    info.textContent = complete
      ? `Board ${n}x${n} | Complete tour: ${tour.length}/${n * n} squares`
      : `Board ${n}x${n} | Incomplete (${tour.length}/${n * n} squares, node limit reached)`;
  }

  document.getElementById("runBtn").addEventListener("click", render);
  render();
})();
