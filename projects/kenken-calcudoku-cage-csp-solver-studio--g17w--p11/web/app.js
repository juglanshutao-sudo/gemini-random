(() => {
  const PUZZLES = [
    {
      size: 4,
      cages: [
        { op: "+", target: 3, cells: [[0,0],[0,1]] },
        { op: "-", target: 2, cells: [[0,2],[1,2]] },
        { op: "=", target: 4, cells: [[0,3]] },
        { op: "*", target: 12, cells: [[1,0],[2,0]] },
        { op: "/", target: 4, cells: [[1,1],[2,1]] },
        { op: "+", target: 5, cells: [[1,3],[2,3]] },
        { op: "/", target: 2, cells: [[2,2],[3,2]] },
        { op: "+", target: 5, cells: [[3,0],[3,1]] },
        { op: "=", target: 1, cells: [[3,3]] }
      ]
    },
    {
      size: 5,
      cages: [
        { op: "=", target: 1, cells: [[0,0]] },
        { cells: [[0,1]], op: "=", target: 2 },
        { cells: [[0,2]], op: "=", target: 3 },
        { op: "*", target: 20, cells: [[0,3],[0,4]] },
        { op: "+", target: 7, cells: [[1,0],[2,0]] },
        { op: "*", target: 20, cells: [[1,1],[1,2]] },
        { op: "/", target: 2, cells: [[1,3],[1,4]] },
        { op: "-", target: 4, cells: [[2,1],[2,2]] },
        { op: "/", target: 3, cells: [[2,3],[3,3]] },
        { op: "/", target: 2, cells: [[2,4],[3,4]] },
        { op: "=", target: 5, cells: [[3,0]] },
        { op: "+", target: 9, cells: [[3,1],[3,2],[4,2]] },
        { op: "/", target: 2, cells: [[4,0],[4,1]] },
        { op: "+", target: 8, cells: [[4,3],[4,4]] }
      ]
    }
  ];

  function cageSatisfied(vals, op, target) {
    if (op === "=") return vals.length === 1 && vals[0] === target;
    if (op === "+") return vals.reduce((a, b) => a + b, 0) === target;
    if (op === "*") return vals.reduce((a, b) => a * b, 1) === target;
    if (op === "-") return vals.length === 2 && Math.abs(vals[0] - vals[1]) === target;
    if (op === "/") {
      const hi = Math.max(vals[0], vals[1]);
      const lo = Math.min(vals[0], vals[1]);
      return lo > 0 && hi % lo === 0 && hi / lo === target;
    }
    return false;
  }

  function solveKenKen(puzzle) {
    const n = puzzle.size;
    const grid = Array.from({ length: n }, () => Array(n).fill(0));
    const cellCage = Array.from({ length: n }, () => Array(n).fill(null));
    for (const cage of puzzle.cages) {
      for (const [r, c] of cage.cells) cellCage[r][c] = cage;
    }
    function valid(r, c, v) {
      for (let k = 0; k < n; k++) {
        if (grid[r][k] === v || grid[k][c] === v) return false;
      }
      const cage = cellCage[r][c];
      const vals = [];
      let empty = 0;
      for (const [cr, cc] of cage.cells) {
        if (cr === r && cc === c) vals.push(v);
        else if (grid[cr][cc] > 0) vals.push(grid[cr][cc]);
        else empty++;
      }
      if (empty === 0) return cageSatisfied(vals, cage.op, cage.target);
      if (cage.op === "+") {
        const s = vals.reduce((a, b) => a + b, 0);
        return s + empty <= cage.target && s + empty * n >= cage.target;
      }
      if (cage.op === "*") {
        const p = vals.reduce((a, b) => a * b, 1);
        return cage.target % p === 0;
      }
      return true;
    }
    function dfs(idx) {
      if (idx === n * n) return true;
      const r = Math.floor(idx / n);
      const c = idx % n;
      for (let v = 1; v <= n; v++) {
        if (valid(r, c, v)) {
          grid[r][c] = v;
          if (dfs(idx + 1)) return true;
          grid[r][c] = 0;
        }
      }
      return false;
    }
    return dfs(0) ? grid : null;
  }

  if (typeof document === "undefined") return;
  const boardEl = document.getElementById("board");
  const statusEl = document.getElementById("status");
  const selectEl = document.getElementById("puzzleSelect");
  let current = PUZZLES[0];
  let solution = solveKenKen(current);
  let inputs = [];

  function render() {
    const n = current.size;
    boardEl.style.gridTemplateColumns = `repeat(${n}, 1fr)`;
    boardEl.innerHTML = "";
    inputs = Array.from({ length: n }, () => Array(n).fill(null));
    const cageId = Array.from({ length: n }, () => Array(n).fill(-1));
    const clueAt = new Map();
    current.cages.forEach((cage, idx) => {
      cage.cells.forEach(([r, c]) => { cageId[r][c] = idx; });
      const [r0, c0] = cage.cells[0];
      clueAt.set(`${r0},${c0}`, cage.op === "=" ? `${cage.target}` : `${cage.target}${cage.op}`);
    });
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        const cell = document.createElement("div");
        cell.className = "cell";
        const cid = cageId[r][c];
        if (r === 0 || cageId[r - 1][c] !== cid) cell.style.borderTop = "3px solid #1c1917";
        if (c === 0 || cageId[r][c - 1] !== cid) cell.style.borderLeft = "3px solid #1c1917";
        if (r === n - 1 || cageId[r + 1][c] !== cid) cell.style.borderBottom = "3px solid #1c1917";
        if (c === n - 1 || cageId[r][c + 1] !== cid) cell.style.borderRight = "3px solid #1c1917";
        const clue = clueAt.get(`${r},${c}`);
        if (clue) {
          const sp = document.createElement("span");
          sp.className = "clue";
          sp.textContent = clue;
          cell.appendChild(sp);
        }
        const inp = document.createElement("input");
        inp.maxLength = 1;
        inp.addEventListener("input", () => {
          const v = parseInt(inp.value, 10);
          if (!(v >= 1 && v <= n)) inp.value = "";
        });
        cell.appendChild(inp);
        boardEl.appendChild(cell);
        inputs[r][c] = inp;
      }
    }
    statusEl.textContent = `Loaded ${n}x${n} puzzle. Enter digits 1–${n}.`;
  }

  selectEl.addEventListener("change", () => {
    current = PUZZLES[Number(selectEl.value)];
    solution = solveKenKen(current);
    render();
  });
  document.getElementById("btnReset").addEventListener("click", render);
  document.getElementById("btnSolve").addEventListener("click", () => {
    if (!solution) { statusEl.textContent = "No solution found."; return; }
    for (let r = 0; r < current.size; r++) {
      for (let c = 0; c < current.size; c++) {
        inputs[r][c].value = String(solution[r][c]);
        inputs[r][c].parentElement.classList.add("solved");
      }
    }
    statusEl.textContent = "Solved via CSP backtracking!";
  });
  document.getElementById("btnHint").addEventListener("click", () => {
    if (!solution) return;
    for (let r = 0; r < current.size; r++) {
      for (let c = 0; c < current.size; c++) {
        if (Number(inputs[r][c].value) !== solution[r][c]) {
          inputs[r][c].value = String(solution[r][c]);
          statusEl.textContent = `Hint placed at row ${r + 1}, col ${c + 1}.`;
          return;
        }
      }
    }
    statusEl.textContent = "Board is already complete!";
  });
  document.getElementById("btnCheck").addEventListener("click", () => {
    let errs = 0;
    for (let r = 0; r < current.size; r++) {
      for (let c = 0; c < current.size; c++) {
        const el = inputs[r][c].parentElement;
        el.classList.remove("conflict");
        const val = Number(inputs[r][c].value);
        if (val && solution && val !== solution[r][c]) {
          el.classList.add("conflict");
          errs++;
        }
      }
    }
    statusEl.textContent = errs === 0 ? "No conflicts detected." : `${errs} cell(s) conflict with solution.`;
  });
  render();
})();
