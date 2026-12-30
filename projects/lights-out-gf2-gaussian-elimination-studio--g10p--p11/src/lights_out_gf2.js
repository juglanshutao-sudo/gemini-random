/**
 * Lights Out GF(2) Linear Algebra Solver (V2: strict length guards, exactMinWeight flag)
 */
export function buildToggleMatrix(rows, cols) {
  if (!Number.isInteger(rows) || !Number.isInteger(cols) || rows < 1 || cols < 1) {
    throw new Error("rows and cols must be positive integers");
  }
  const n = rows * cols;
  const mat = Array.from({ length: n }, () => new Uint8Array(n));
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const col = r * cols + c;
      const nbrs = [[r, c], [r - 1, c], [r + 1, c], [r, c - 1], [r, c + 1]];
      for (const [nr, nc] of nbrs) {
        if (nr >= 0 && nr < rows && nc >= 0 && nc < cols) {
          mat[nr * cols + nc][col] = 1;
        }
      }
    }
  }
  return mat;
}

export function applyMoves(rows, cols, board, moves) {
  if (!Number.isInteger(rows) || !Number.isInteger(cols) || rows < 1 || cols < 1) {
    throw new Error("rows and cols must be positive integers");
  }
  const n = rows * cols;
  if (!board || board.length !== n || !moves || moves.length !== n) {
    throw new Error("board and moves lengths must equal rows * cols");
  }
  const out = Uint8Array.from(board, (v) => (v ? 1 : 0));
  for (let idx = 0; idx < n; idx++) {
    if (!moves[idx]) continue;
    const r = Math.floor(idx / cols), c = idx % cols;
    const nbrs = [[r, c], [r - 1, c], [r + 1, c], [r, c - 1], [r, c + 1]];
    for (const [nr, nc] of nbrs) {
      if (nr >= 0 && nr < rows && nc >= 0 && nc < cols) {
        out[nr * cols + nc] ^= 1;
      }
    }
  }
  return out;
}

export function solveLightsOutGF2(rows, cols, board) {
  const n = rows * cols;
  if (!board || board.length !== n) throw new Error("board length must equal rows * cols");
  const A = buildToggleMatrix(rows, cols);
  const aug = A.map((row, i) => {
    const r = new Uint8Array(n + 1);
    r.set(row, 0);
    r[n] = board[i] ? 1 : 0;
    return r;
  });

  const pivotColForRow = new Int32Array(n).fill(-1);
  const pivotRowForCol = new Int32Array(n).fill(-1);
  let r = 0;
  for (let c = 0; c < n && r < n; c++) {
    let piv = -1;
    for (let i = r; i < n; i++) {
      if (aug[i][c]) { piv = i; break; }
    }
    if (piv === -1) continue;
    [aug[r], aug[piv]] = [aug[piv], aug[r]];
    pivotColForRow[r] = c;
    pivotRowForCol[c] = r;
    for (let i = 0; i < n; i++) {
      if (i !== r && aug[i][c]) {
        for (let j = c; j <= n; j++) aug[i][j] ^= aug[r][j];
      }
    }
    r++;
  }

  for (let i = r; i < n; i++) {
    if (aug[i][n]) {
      return { solvable: false, rank: r, nullity: n - r, solution: null, minWeight: null, exactMinWeight: false, nullspace: [] };
    }
  }

  const x0 = new Uint8Array(n);
  for (let i = 0; i < r; i++) {
    x0[pivotColForRow[i]] = aug[i][n];
  }

  const freeCols = [];
  for (let c = 0; c < n; c++) if (pivotRowForCol[c] === -1) freeCols.push(c);
  const nullspace = freeCols.map((fc) => {
    const v = new Uint8Array(n);
    v[fc] = 1;
    for (let i = 0; i < r; i++) {
      if (aug[i][fc]) v[pivotColForRow[i]] = 1;
    }
    return v;
  });

  let best = x0;
  let bestWeight = x0.reduce((s, v) => s + v, 0);
  const exactMinWeight = nullspace.length <= 12;
  if (nullspace.length > 0 && exactMinWeight) {
    const total = 1 << nullspace.length;
    for (let mask = 1; mask < total; mask++) {
      const cand = Uint8Array.from(x0);
      for (let b = 0; b < nullspace.length; b++) {
        if ((mask >> b) & 1) {
          const nv = nullspace[b];
          for (let j = 0; j < n; j++) cand[j] ^= nv[j];
        }
      }
      const w = cand.reduce((s, v) => s + v, 0);
      if (w < bestWeight) {
        best = cand;
        bestWeight = w;
      }
    }
  }

  return { solvable: true, rank: r, nullity: nullspace.length, solution: best, minWeight: bestWeight, exactMinWeight, nullspace };
}
