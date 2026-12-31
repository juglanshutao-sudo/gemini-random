(function () {
  const canvas = document.getElementById("canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const statusEl = document.getElementById("status");
  const presetEl = document.getElementById("preset");

  const PRESETS = {
    dual_diamond_4x4: [[11,0,0,11],[0,0,0,0],[0,0,0,0],[11,0,0,11]],
    diamond_4x4: [[0,0,0,0],[0,0,0,0],[0,11,0,0],[0,-1,0,0]],
  };

  let puzzle = PRESETS.dual_diamond_4x4.map(r => r.slice());
  let grid = puzzle.map(r => r.slice());
  const isBlack = v => v === -1 || v >= 10;
  const whiteSides = v => {
    if (isBlack(v)) return [];
    if (v === 0) return ["N","S","E","W"];
    return ({1:["S","E"], 2:["S","W"], 3:["N","W"], 4:["N","E"]})[v] || [];
  };
  const OPP = {N:"S", S:"N", E:"W", W:"E"};
  const DELTAS = {N:[-1,0], S:[1,0], E:[0,1], W:[0,-1]};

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

  function validateRectangles() {
    const H = grid.length, W = grid[0].length;
    const vis = Array.from({length: H}, () => new Array(W).fill(false));
    for (let r = 0; r < H; r++) {
      for (let c = 0; c < W; c++) {
        if (vis[r][c] || isBlack(grid[r][c])) continue;
        const comp = [], q = [[r, c]];
        vis[r][c] = true;
        while (q.length) {
          const [cr, cc] = q.shift();
          comp.push([cr, cc]);
          for (const d of whiteSides(grid[cr][cc])) {
            const [dr, dc] = DELTAS[d];
            const nr = cr + dr, nc = cc + dc;
            if (nr >= 0 && nr < H && nc >= 0 && nc < W && !vis[nr][nc] && !isBlack(grid[nr][nc])) {
              if (whiteSides(grid[nr][nc]).includes(OPP[d])) {
                vis[nr][nc] = true;
                q.push([nr, nc]);
              }
            }
          }
        }
        const allEmpty = comp.every(([cr, cc]) => grid[cr][cc] === 0);
        if (allEmpty) {
          const rs = comp.map(p => p[0]), cs = comp.map(p => p[1]);
          const area = (Math.max(...rs) - Math.min(...rs) + 1) * (Math.max(...cs) - Math.min(...cs) + 1);
          if (comp.length !== area) return {ok: false, msg: "Non-rectangular axis-aligned white region"};
        } else {
          const nws = comp.filter(([a,b]) => grid[a][b] === 1);
          const nes = comp.filter(([a,b]) => grid[a][b] === 2);
          const ses = comp.filter(([a,b]) => grid[a][b] === 3);
          const sws = comp.filter(([a,b]) => grid[a][b] === 4);
          if (!nws.length || !nes.length || !ses.length || !sws.length) return {ok: false, msg: "Incomplete rotated rectangle borders"};
          const uMin = Math.min(...nws.map(([a,b]) => a + b)), uMax = Math.max(...ses.map(([a,b]) => a + b));
          const vMin = Math.min(...nes.map(([a,b]) => a - b)), vMax = Math.max(...sws.map(([a,b]) => a - b));
          if (!nws.every(([a,b]) => a+b === uMin) || !ses.every(([a,b]) => a+b === uMax) ||
              !nes.every(([a,b]) => a-b === vMin) || !sws.every(([a,b]) => a-b === vMax)) {
            return {ok: false, msg: "Diagonal triangle edges are not collinear"};
          }
          let expCount = 0;
          for (let u = uMin; u <= uMax; u++) for (let v = vMin; v <= vMax; v++) {
            if ((u + v) % 2 !== 0) continue;
            const onU = (u === uMin || u === uMax), onV = (v === vMin || v === vMax);
            if (onU && onV) return {ok: false, msg: "Invalid rotated corner parity"};
            expCount++;
          }
          if (comp.length !== expCount) return {ok: false, msg: "Rotated region is not a solid rectangle"};
        }
      }
    }
    return {ok: true, msg: "Valid Shakashaka solution (all clues & white rectangles verified)!"};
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
    return validateRectangles();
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

  document.getElementById("checkBtn").onclick = () => { statusEl.textContent = validate().msg; };
  document.getElementById("clearBtn").onclick = () => { grid = puzzle.map(r => r.slice()); draw(); statusEl.textContent = "Board cleared."; };
  document.getElementById("solveBtn").onclick = () => {
    const H = grid.length, W = grid[0].length;
    const whites = [], clues = [];
    const assigned = Array.from({length: H}, (_, r) => Array.from({length: W}, (_, c) => isBlack(puzzle[r][c])));
    for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
      if (!isBlack(puzzle[r][c])) whites.push([r, c]);
      else if (puzzle[r][c] >= 10) clues.push([r, c, puzzle[r][c] - 10]);
    }
    grid = puzzle.map(r => r.slice());
    let steps = 0;
    function cluesOk() {
      for (const [r, c, tgt] of clues) {
        let p = 0, u = 0;
        for (const [dr, dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
          const nr = r + dr, nc = c + dc;
          if (nr >= 0 && nr < H && nc >= 0 && nc < W && !isBlack(grid[nr][nc])) {
            if (assigned[nr][nc]) { if (grid[nr][nc] >= 1 && grid[nr][nc] <= 4) p++; }
            else u++;
          }
        }
        if (p > tgt || p + u < tgt) return false;
      }
      return true;
    }
    function localOk(r, c) {
      const v = grid[r][c];
      if (v >= 1 && v <= 4) {
        for (const d of whiteSides(v)) {
          const [dr, dc] = DELTAS[d];
          const nr = r + dr, nc = c + dc;
          if (nr < 0 || nr >= H || nc < 0 || nc >= W || isBlack(grid[nr][nc])) return false;
          if (assigned[nr][nc] && !whiteSides(grid[nr][nc]).includes(OPP[d])) return false;
        }
      }
      return true;
    }
    function dfs(i) {
      if (++steps > 80000) return false;
      if (i === whites.length) return validate().ok;
      const [r, c] = whites[i];
      assigned[r][c] = true;
      for (let v = 0; v <= 4; v++) {
        grid[r][c] = v;
        if (localOk(r, c) && cluesOk() && dfs(i + 1)) return true;
      }
      grid[r][c] = 0;
      assigned[r][c] = false;
      return false;
    }
    const solved = dfs(0);
    draw();
    statusEl.textContent = solved ? `Solved & verified in ${steps} nodes!` : "Search limit reached.";
  };
  presetEl.onchange = () => {
    puzzle = PRESETS[presetEl.value].map(r => r.slice());
    grid = puzzle.map(r => r.slice());
    draw();
  };
  draw();
})();
