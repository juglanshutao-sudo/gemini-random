(function () {
  const canvas = document.getElementById("canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const statusEl = document.getElementById("status");
  const presetEl = document.getElementById("preset");

  const PRESETS = {
    diamond_4x4: [[0,0,0,0],[0,14,0,0],[0,0,0,0],[0,0,0,10]],
    corridor_5x5: [[10,0,0,0,10],[0,0,12,0,0],[0,0,0,0,0],[0,12,0,0,0],[10,0,0,0,10]],
  };

  let puzzle = PRESETS.diamond_4x4.map(r => r.slice());
  let grid = puzzle.map(r => r.slice());
  const isBlack = v => v === -1 || v >= 10;

  function draw() {
    const H = grid.length, W = grid[0].length;
    const cell = Math.floor(Math.min(canvas.width, canvas.height) / Math.max(H, W));
    const ox = (canvas.width - cell * W) / 2, oy = (canvas.height - cell * H) / 2;
    ctx.fillStyle = "#070a0e";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    for (let r = 0; r < H; r++) {
      for (let c = 0; c < W; c++) {
        const x = ox + c * cell, y = oy + r * cell, v = grid[r][c];
        ctx.fillStyle = isBlack(v) ? "#111827" : "#f8fafc";
        ctx.fillRect(x, y, cell, cell);
        if (v >= 1 && v <= 4) {
          ctx.fillStyle = "#1e293b";
          ctx.beginPath();
          if (v === 1) { ctx.moveTo(x, y); ctx.lineTo(x + cell, y); ctx.lineTo(x, y + cell); }
          if (v === 2) { ctx.moveTo(x, y); ctx.lineTo(x + cell, y); ctx.lineTo(x + cell, y + cell); }
          if (v === 3) { ctx.moveTo(x + cell, y); ctx.lineTo(x + cell, y + cell); ctx.lineTo(x, y + cell); }
          if (v === 4) { ctx.moveTo(x, y); ctx.lineTo(x + cell, y + cell); ctx.lineTo(x, y + cell); }
          ctx.closePath();
          ctx.fill();
        }
        ctx.strokeStyle = "#475569";
        ctx.lineWidth = 1.5;
        ctx.strokeRect(x, y, cell, cell);
        if (v >= 10) {
          ctx.fillStyle = "#38bdf8";
          ctx.font = `bold ${Math.floor(cell * 0.42)}px monospace`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(String(v - 10), x + cell / 2, y + cell / 2);
        }
      }
    }
  }

  function validate() {
    const H = grid.length, W = grid[0].length;
    for (let r = 0; r < H; r++) {
      for (let c = 0; c < W; c++) {
        if (grid[r][c] >= 10) {
          let cnt = 0;
          for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
            const nr = r + dr, nc = c + dc;
            if (nr >= 0 && nr < H && nc >= 0 && nc < W && grid[nr][nc] >= 1 && grid[nr][nc] <= 4) cnt++;
          }
          if (cnt !== grid[r][c] - 10) return { ok: false, msg: `Clue (${r},${c}) expects ${grid[r][c]-10}, got ${cnt}` };
        }
      }
    }
    return { ok: true, msg: "All numeric clues satisfied!" };
  }

  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    const H = grid.length, W = grid[0].length;
    const cell = Math.floor(Math.min(canvas.width, canvas.height) / Math.max(H, W));
    const ox = (canvas.width - cell * W) / 2, oy = (canvas.height - cell * H) / 2;
    const c = Math.floor(((e.clientX - rect.left) * (canvas.width / rect.width) - ox) / cell);
    const r = Math.floor(((e.clientY - rect.top) * (canvas.height / rect.height) - oy) / cell);
    if (r >= 0 && r < H && c >= 0 && c < W && !isBlack(grid[r][c])) {
      grid[r][c] = (grid[r][c] + 1) % 5;
      draw();
    }
  });

  document.getElementById("checkBtn").onclick = () => {
    const res = validate();
    statusEl.textContent = res.msg;
  };
  document.getElementById("clearBtn").onclick = () => {
    grid = puzzle.map(r => r.slice());
    draw();
    statusEl.textContent = "Board cleared.";
  };
  document.getElementById("solveBtn").onclick = () => {
    // Simple clue-driven greedy/backtracking solver in browser
    const H = grid.length, W = grid[0].length;
    const whites = [];
    for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) if (!isBlack(puzzle[r][c])) whites.push([r, c]);
    grid = puzzle.map(r => r.slice());
    let steps = 0;
    function dfs(i) {
      if (++steps > 60000) return false;
      if (i === whites.length) return validate().ok;
      const [r, c] = whites[i];
      for (let v = 0; v <= 4; v++) {
        grid[r][c] = v;
        if (dfs(i + 1)) return true;
      }
      grid[r][c] = 0;
      return false;
    }
    const solved = dfs(0);
    draw();
    statusEl.textContent = solved ? `Solved in ${steps} search nodes.` : "Search limit reached.";
  };
  presetEl.onchange = () => {
    puzzle = PRESETS[presetEl.value].map(r => r.slice());
    grid = puzzle.map(r => r.slice());
    draw();
  };
  draw();
})();
