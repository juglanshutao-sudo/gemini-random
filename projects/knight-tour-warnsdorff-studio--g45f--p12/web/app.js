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
    const deg = (r, c) => MOVES.reduce((acc, [dr, dc]) => {
      const nr = r + dr, nc = c + dc;
      return acc + (nr >= 0 && nr < n && nc >= 0 && nc < n && !vis[nr][nc] ? 1 : 0);
    }, 0);
    for (let step = 1; step < n * n; step++) {
      const [r, c] = path[path.length - 1];
      let best = null;
      for (const [dr, dc] of MOVES) {
        const nr = r + dr, nc = c + dc;
        if (nr >= 0 && nr < n && nc >= 0 && nc < n && !vis[nr][nc]) {
          const d = deg(nr, nc);
          if (!best || d < best[0]) best = [d, nr, nc];
        }
      }
      if (!best) break;
      vis[best[1]][best[2]] = true;
      path.push([best[1], best[2]]);
    }
    return path;
  }

  function render() {
    const n = Math.max(5, Math.min(12, Number(nEl.value) || 8));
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
    info.textContent = `Board ${n}x${n} | Visited ${tour.length}/${n * n} squares`;
  }

  document.getElementById("runBtn").addEventListener("click", render);
  render();
})();
