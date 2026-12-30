// Knuth Algorithm X with Dancing Links (DLX) for exact-cover Sudoku + uniqueness check

export function solveSudokuDLX(gridStr, maxSolutions = 2) {
  if (typeof gridStr !== "string" || gridStr.length !== 81) {
    throw new Error("gridStr must be an 81-character string of 0-9 or '.'");
  }
  const grid = [...gridStr].map(ch => (ch === "." ? 0 : Number(ch)));
  if (grid.some(v => !Number.isInteger(v) || v < 0 || v > 9)) {
    throw new Error("Invalid character in Sudoku grid");
  }

  // Exact cover columns: 324 constraints (81 cell + 81 row-digit + 81 col-digit + 81 box-digit)
  const NCOLS = 324;
  const header = { id: -1, size: 0 };
  header.L = header.R = header;
  const cols = [];
  for (let c = 0; c < NCOLS; c++) {
    const col = { id: c, size: 0, L: header.L, R: header };
    col.U = col.D = col;
    header.L.R = col;
    header.L = col;
    cols.push(col);
  }

  function addRow(rowId, colIndices) {
    let first = null;
    for (const ci of colIndices) {
      const col = cols[ci];
      const node = { rowId, C: col, U: col.U, D: col };
      col.U.D = node;
      col.U = node;
      col.size++;
      if (!first) {
        first = node;
        node.L = node.R = node;
      } else {
        node.L = first.L;
        node.R = first;
        first.L.R = node;
        first.L = node;
      }
    }
  }

  for (let r = 0; r < 9; r++) {
    for (let c = 0; c < 9; c++) {
      const given = grid[r * 9 + c];
      const b = Math.floor(r / 3) * 3 + Math.floor(c / 3);
      for (let d = 1; d <= 9; d++) {
        if (given !== 0 && given !== d) continue;
        const rowId = r * 81 + c * 9 + (d - 1);
        addRow(rowId, [
          r * 9 + c,
          81 + r * 9 + (d - 1),
          162 + c * 9 + (d - 1),
          243 + b * 9 + (d - 1),
        ]);
      }
    }
  }

  function cover(col) {
    col.R.L = col.L;
    col.L.R = col.R;
    for (let i = col.D; i !== col; i = i.D) {
      for (let j = i.R; j !== i; j = j.R) {
        j.D.U = j.U;
        j.U.D = j.D;
        j.C.size--;
      }
    }
  }

  function uncover(col) {
    for (let i = col.U; i !== col; i = i.U) {
      for (let j = i.L; j !== i; j = j.L) {
        j.C.size++;
        j.D.U = j;
        j.U.D = j;
      }
    }
    col.R.L = col;
    col.L.R = col;
  }

  const solutions = [];
  const chosen = [];
  let nodesVisited = 0;

  function search() {
    if (solutions.length >= maxSolutions) return;
    if (header.R === header) {
      const out = new Array(81).fill(0);
      for (const rid of chosen) {
        const r = Math.floor(rid / 81);
        const c = Math.floor((rid % 81) / 9);
        const d = (rid % 9) + 1;
        out[r * 9 + c] = d;
      }
      solutions.push(out.join(""));
      return;
    }
    // MRV heuristic: smallest column
    let best = header.R;
    for (let c = header.R; c !== header; c = c.R) {
      if (c.size < best.size) best = c;
      if (best.size === 0) return;
    }
    cover(best);
    for (let r = best.D; r !== best; r = r.D) {
      nodesVisited++;
      chosen.push(r.rowId);
      for (let j = r.R; j !== r; j = j.R) cover(j.C);
      search();
      for (let j = r.L; j !== r; j = j.L) uncover(j.C);
      chosen.pop();
      if (solutions.length >= maxSolutions) break;
    }
    uncover(best);
  }

  search();
  return {
    solved: solutions.length > 0,
    unique: solutions.length === 1,
    solutionCount: solutions.length,
    solutions,
    nodesVisited,
  };
}
