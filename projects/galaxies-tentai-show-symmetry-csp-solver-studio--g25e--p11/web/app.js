(() => {
  const COLORS = ["#38bdf8", "#f472b6", "#34d399", "#fbbf24", "#a78bfa", "#fb7185", "#2dd4bf"];
  const PUZZLES = [
    { name: "4x4 Starter Quartet", rows: 4, cols: 4, centers: [[1, 1], [1, 5], [5, 1], [5, 5]] },
    { name: "5x5 Spiral Cross", rows: 5, cols: 5, centers: [[4, 4], [0, 3], [3, 8], [8, 5], [5, 0]] },
    { name: "6x6 Nebulae", rows: 6, cols: 6, centers: [[1, 2], [2, 7], [3, 10], [5, 2], [9, 1], [8, 7], [9, 10], [9, 4]] },
  ];

  const boardEl = document.getElementById("board");
  const selectEl = document.getElementById("puzzle-select");
  const paletteEl = document.getElementById("star-palette");
  const logEl = document.getElementById("validation-log");
  const pillEl = document.getElementById("status-pill");

  let puzzle = PUZZLES[0];
  let activeG = 0;
  let grid = [];
  let locked = new Set();

  function centerCells(cr2, cc2) {
    const rs = cr2 % 2 === 0 ? [cr2 / 2] : [Math.floor(cr2 / 2), Math.floor(cr2 / 2) + 1];
    const cs = cc2 % 2 === 0 ? [cc2 / 2] : [Math.floor(cc2 / 2), Math.floor(cc2 / 2) + 1];
    const out = [];
    rs.forEach((r) => cs.forEach((c) => out.push([r, c])));
    return out;
  }

  function initGrid() {
    grid = Array.from({ length: puzzle.rows }, () => Array(puzzle.cols).fill(-1));
    locked = new Set();
    puzzle.centers.forEach(([cr2, cc2], g) => {
      centerCells(cr2, cc2).forEach(([r, c]) => {
        grid[r][c] = g;
        locked.add(`${r},${c}`);
      });
    });
  }

  function renderPalette() {
    paletteEl.innerHTML = "";
    puzzle.centers.forEach((_, g) => {
      const btn = document.createElement("button");
      btn.className = "swatch" + (g === activeG ? " active" : "");
      btn.style.background = COLORS[g % COLORS.length];
      btn.textContent = String(g + 1);
      btn.addEventListener("click", () => { activeG = g; renderPalette(); });
      paletteEl.appendChild(btn);
    });
  }

  function renderBoard() {
    boardEl.innerHTML = "";
    boardEl.style.gridTemplateColumns = `repeat(${puzzle.cols}, 1fr)`;
    boardEl.style.gridTemplateRows = `repeat(${puzzle.rows}, 1fr)`;

    for (let r = 0; r < puzzle.rows; r++) {
      for (let c = 0; c < puzzle.cols; c++) {
        const cell = document.createElement("div");
        cell.className = "cell";
        const g = grid[r][c];
        if (g >= 0) cell.style.background = COLORS[g % COLORS.length];
        cell.addEventListener("click", () => {
          if (locked.has(`${r},${c}`)) {
            logEl.textContent = `Cell (${r},${c}) is a fixed galaxy center cell.`;
            return;
          }
          const [cr2, cc2] = puzzle.centers[activeG];
          const pr = cr2 - r;
          const pc = cc2 - c;
          if (pr >= 0 && pr < puzzle.rows && pc >= 0 && pc < puzzle.cols && !locked.has(`${pr},${pc}`)) {
            grid[r][c] = activeG;
            grid[pr][pc] = activeG;
            renderBoard();
          } else {
            logEl.textContent = `Cell (${r},${c}) cannot pair symmetrically for Star ${activeG + 1}.`;
          }
        });
        boardEl.appendChild(cell);
      }
    }

    puzzle.centers.forEach(([cr2, cc2], g) => {
      const star = document.createElement("div");
      star.className = "star";
      star.style.background = "#ffffff";
      star.style.left = `${((cc2 / 2 + 0.5) / puzzle.cols) * 100}%`;
      star.style.top = `${((cr2 / 2 + 0.5) / puzzle.rows) * 100}%`;
      star.title = `Galaxy ${g + 1}`;
      boardEl.appendChild(star);
    });
  }

  // V2 Fix (R5 P0): Full validation including center-ownership, 180-deg symmetry, and BFS orthogonal connectivity
  function validate() {
    const { rows, cols, centers } = puzzle;
    const byG = Array.from({ length: centers.length }, () => []);
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const g = grid[r][c];
        if (g < 0 || g >= centers.length) return { ok: false, msg: `Cell (${r},${c}) is unassigned.` };
        byG[g].push([r, c]);
        const [cr2, cc2] = centers[g];
        const pr = cr2 - r, pc = cc2 - c;
        if (pr < 0 || pr >= rows || pc < 0 || pc >= cols || grid[pr][pc] !== g) {
          return { ok: false, msg: `Symmetry broken at (${r},${c}) for Galaxy ${g + 1}.` };
        }
      }
    }
    for (let g = 0; g < centers.length; g++) {
      for (const [r0, c0] of centerCells(centers[g][0], centers[g][1])) {
        if (grid[r0][c0] !== g) return { ok: false, msg: `Center cell (${r0},${c0}) not owned by Galaxy ${g + 1}.` };
      }
      const cells = byG[g];
      if (cells.length === 0) return { ok: false, msg: `Galaxy ${g + 1} is empty.` };
      const cellSet = new Set(cells.map(([r, c]) => `${r},${c}`));
      const q = [cells[0]];
      const seen = new Set([`${cells[0][0]},${cells[0][1]}`]);
      while (q.length > 0) {
        const [cr, cc] = q.shift();
        for (const [dr, dc] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const k = `${cr + dr},${cc + dc}`;
          if (cellSet.has(k) && !seen.has(k)) { seen.add(k); q.push([cr + dr, cc + dc]); }
        }
      }
      if (seen.size !== cells.length) return { ok: false, msg: `Galaxy ${g + 1} is disconnected.` };
    }
    return { ok: true, msg: "Valid! Full coverage, 180° symmetry, and orthogonal connectivity verified." };
  }

  function solveCSP() {
    initGrid();
    const { rows, cols, centers } = puzzle;
    function dfs() {
      let pick = null;
      let best = null;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          if (grid[r][c] !== -1) continue;
          const opts = [];
          for (let g = 0; g < centers.length; g++) {
            const pr = centers[g][0] - r, pc = centers[g][1] - c;
            if (pr >= 0 && pr < rows && pc >= 0 && pc < cols && (grid[pr][pc] === -1 || (pr === r && pc === c))) {
              opts.push(g);
            }
          }
          if (opts.length === 0) return false;
          if (!best || opts.length < best.length) { best = opts; pick = [r, c]; }
        }
      }
      if (!pick) return validate().ok;
      const [r, c] = pick;
      for (const g of best) {
        const pr = centers[g][0] - r, pc = centers[g][1] - c;
        grid[r][c] = g; grid[pr][pc] = g;
        if (dfs()) return true;
        grid[r][c] = -1; grid[pr][pc] = -1;
      }
      return false;
    }
    const solved = dfs();
    renderBoard();
    pillEl.textContent = solved ? "Solved by CSP" : "No solution found";
    logEl.textContent = solved ? "Exact 180° symmetric connected partition found." : "Backtracker exhausted.";
  }

  PUZZLES.forEach((p, idx) => {
    const opt = document.createElement("option");
    opt.value = String(idx);
    opt.textContent = p.name;
    selectEl.appendChild(opt);
  });
  selectEl.addEventListener("change", () => {
    puzzle = PUZZLES[Number(selectEl.value)];
    activeG = 0;
    initGrid(); renderPalette(); renderBoard();
  });
  document.getElementById("btn-solve").addEventListener("click", solveCSP);
  document.getElementById("btn-check").addEventListener("click", () => {
    const res = validate();
    pillEl.textContent = res.ok ? "Valid Solution" : "Incomplete / Invalid";
    logEl.textContent = res.msg;
  });
  document.getElementById("btn-clear").addEventListener("click", () => {
    initGrid(); renderBoard(); logEl.textContent = "Reset to forced star centers.";
  });

  initGrid(); renderPalette(); renderBoard();
})();
