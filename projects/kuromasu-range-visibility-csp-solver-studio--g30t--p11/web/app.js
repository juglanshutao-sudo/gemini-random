(function () {
  const PRESETS = [
    { size: 5, clues: { "0,0": 2, "0,3": 3, "1,1": 6, "2,2": 6, "3,4": 5, "4,1": 7 } },
    { size: 5, clues: { "0,0": 2, "1,1": 6, "2,2": 6, "3,4": 5 } }
  ];
  let cur = 0, grid = [];
  const boardEl = document.getElementById("board");
  const statusEl = document.getElementById("status");

  function init(idx) {
    cur = idx;
    const n = PRESETS[cur].size;
    grid = Array.from({ length: n }, () => Array(n).fill(0));
    Object.keys(PRESETS[cur].clues).forEach((k) => {
      const [r, c] = k.split(",").map(Number);
      grid[r][c] = 1;
    });
    statusEl.textContent = "";
    draw();
  }

  function draw() {
    const n = PRESETS[cur].size;
    boardEl.style.gridTemplateColumns = `repeat(${n}, 58px)`;
    boardEl.innerHTML = "";
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        const div = document.createElement("div");
        const key = `${r},${c}`;
        const v = grid[r][c];
        div.className = "cell " + (v === 0 ? "u" : v === 1 ? "w" : "b");
        if (PRESETS[cur].clues[key]) div.textContent = String(PRESETS[cur].clues[key]);
        div.onclick = () => {
          if (PRESETS[cur].clues[key]) return;
          grid[r][c] = (grid[r][c] + 1) % 3;
          draw();
        };
        boardEl.appendChild(div);
      }
    }
  }

  function validate(g) {
    const n = g.length, clues = PRESETS[cur].clues;
    const dirs = [[-1, 0], [1, 0], [0, -1], [0, 1]];
    let start = null, nonBlack = 0;
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        if (g[r][c] === 2) {
          for (const [dr, dc] of dirs) {
            const nr = r + dr, nc = c + dc;
            if (nr >= 0 && nr < n && nc >= 0 && nc < n && g[nr][nc] === 2) return false;
          }
        } else {
          nonBlack++;
          if (!start) start = [r, c];
        }
      }
    }
    if (start) {
      const q = [start], seen = new Set([start.join(",")]);
      while (q.length) {
        const [r, c] = q.shift();
        for (const [dr, dc] of dirs) {
          const nr = r + dr, nc = c + dc, kk = `${nr},${nc}`;
          if (nr >= 0 && nr < n && nc >= 0 && nc < n && g[nr][nc] !== 2 && !seen.has(kk)) {
            seen.add(kk); q.push([nr, nc]);
          }
        }
      }
      if (seen.size !== nonBlack) return false;
    }
    for (const [k, target] of Object.entries(clues)) {
      const [r, c] = k.split(",").map(Number);
      if (g[r][c] !== 1) return false;
      let vis = 1;
      for (const [dr, dc] of dirs) {
        let nr = r + dr, nc = c + dc;
        while (nr >= 0 && nr < n && nc >= 0 && nc < n && g[nr][nc] !== 2) {
          vis++; nr += dr; nc += dc;
        }
      }
      if (vis !== target) return false;
    }
    return true;
  }

  function solveCSP() {
    const n = PRESETS[cur].size, clues = PRESETS[cur].clues;
    const g = Array.from({ length: n }, () => Array(n).fill(1));
    function bt(idx) {
      if (idx === n * n) return validate(g);
      const r = Math.floor(idx / n), c = idx % n;
      if (clues[`${r},${c}`]) return bt(idx + 1);
      g[r][c] = 1; if (bt(idx + 1)) return true;
      g[r][c] = 2;
      if (!((r > 0 && g[r - 1][c] === 2) || (c > 0 && g[r][c - 1] === 2))) {
        if (bt(idx + 1)) return true;
      }
      g[r][c] = 1;
      return false;
    }
    if (bt(0)) { grid = g; draw(); statusEl.textContent = "Solved!"; }
    else statusEl.textContent = "No solution found.";
  }

  if (boardEl) {
    document.getElementById("presetSelect").onchange = (e) => init(Number(e.target.value));
    document.getElementById("solveBtn").onclick = solveCSP;
    document.getElementById("resetBtn").onclick = () => init(cur);
    document.getElementById("checkBtn").onclick = () => {
      if (grid.some((row) => row.includes(0))) { statusEl.textContent = "Board incomplete (unknown cells remain)."; return; }
      statusEl.textContent = validate(grid) ? "Valid Kuromasu solution!" : "Rule violation detected.";
    };
    init(0);
  }
})();
