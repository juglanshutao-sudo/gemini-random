// Slitherlink (Fences) Single-Loop Constraint Propagation & Backtracking Solver
export function solveSlitherlink(clues, maxSolutions = 2) {
  if (!Array.isArray(clues) || clues.length === 0 || !Array.isArray(clues[0]) || clues[0].length === 0) {
    throw new RangeError("clues must be a non-empty 2D array");
  }
  const R = clues.length;
  const C = clues[0].length;
  for (let r = 0; r < R; r++) {
    if (!Array.isArray(clues[r]) || clues[r].length !== C) throw new RangeError("Rectangular clues grid required");
    for (let c = 0; c < C; c++) {
      const v = clues[r][c];
      if (v !== null && v !== undefined && (!Number.isInteger(v) || v < 0 || v > 3)) {
        throw new RangeError(`Invalid clue ${v} at (${r},${c}); expected null or 0..3`);
      }
    }
  }

  // Edges: horizontal H(r,c) for r in 0..R, c in 0..C-1; vertical V(r,c) for r in 0..R-1, c in 0..C
  const nH = (R + 1) * C;
  const nV = R * (C + 1);
  const nE = nH + nV;
  const hIdx = (r, c) => r * C + c;
  const vIdx = (r, c) => nH + r * (C + 1) + c;

  // Map edges to incident cells and vertices
  const cellEdges = [];
  for (let r = 0; r < R; r++) {
    for (let c = 0; c < C; c++) {
      cellEdges.push([hIdx(r, c), hIdx(r + 1, c), vIdx(r, c), vIdx(r, c + 1)]);
    }
  }
  const nVerts = (R + 1) * (C + 1);
  const vertEdges = Array.from({ length: nVerts }, () => []);
  const edgeVerts = new Array(nE);
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c < C; c++) {
      const e = hIdx(r, c);
      const u = r * (C + 1) + c, v = u + 1;
      edgeVerts[e] = [u, v];
      vertEdges[u].push(e); vertEdges[v].push(e);
    }
  }
  for (let r = 0; r < R; r++) {
    for (let c = 0; c <= C; c++) {
      const e = vIdx(r, c);
      const u = r * (C + 1) + c, v = (r + 1) * (C + 1) + c;
      edgeVerts[e] = [u, v];
      vertEdges[u].push(e); vertEdges[v].push(e);
    }
  }

  // Edge state: -1 undecided, 0 off, 1 on
  const state = new Int8Array(nE).fill(-1);
  const solutions = [];
  let nodes = 0;

  function isSingleLoop(complete) {
    let onCount = 0;
    const adj = Array.from({ length: nVerts }, () => []);
    for (let e = 0; e < nE; e++) {
      if (state[e] === 1) {
        onCount++;
        const [u, v] = edgeVerts[e];
        adj[u].push(v); adj[v].push(u);
      }
    }
    if (complete && onCount === 0) return false;
    if (onCount === 0) return true;
    const vis = new Uint8Array(nVerts);
    let loops = 0;
    for (let v = 0; v < nVerts; v++) {
      if (adj[v].length === 0 || vis[v]) continue;
      // BFS component
      const q = [v]; vis[v] = 1;
      let compVerts = 0, deg2 = 0;
      while (q.length) {
        const cur = q.pop();
        compVerts++;
        if (adj[cur].length === 2) deg2++;
        for (const nxt of adj[cur]) {
          if (!vis[nxt]) { vis[nxt] = 1; q.push(nxt); }
        }
      }
      if (deg2 === compVerts) {
        loops++;
        if (complete && compVerts < onCount) return false; // premature subtour
        if (!complete) {
          // If a closed loop formed while other clues still need edges or other edges exist -> reject subtour
          if (compVerts < onCount) return false;
        }
      }
    }
    return complete ? loops === 1 : loops <= 1;
  }

  function checkLocalFeasible() {
    for (let r = 0; r < R; r++) {
      for (let c = 0; c < C; c++) {
        const clue = clues[r][c];
        if (clue === null || clue === undefined) continue;
        let on = 0, unk = 0;
        for (const e of cellEdges[r * C + c]) {
          if (state[e] === 1) on++;
          else if (state[e] === -1) unk++;
        }
        if (on > clue || on + unk < clue) return false;
      }
    }
    for (let v = 0; v < nVerts; v++) {
      let on = 0, unk = 0;
      for (const e of vertEdges[v]) {
        if (state[e] === 1) on++;
        else if (state[e] === -1) unk++;
      }
      if (on > 2) return false;
      if (on === 1 && unk === 0) return false;
    }
    return true;
  }

  function backtrack(eIdx) {
    if (solutions.length >= maxSolutions) return;
    nodes++;
    // Find next undecided edge
    while (eIdx < nE && state[eIdx] !== -1) eIdx++;
    if (eIdx === nE) {
      if (checkLocalFeasible() && isSingleLoop(true)) {
        solutions.push(Array.from(state));
      }
      return;
    }
    for (const val of [1, 0]) {
      state[eIdx] = val;
      if (checkLocalFeasible() && isSingleLoop(false)) {
        backtrack(eIdx + 1);
      }
      state[eIdx] = -1;
    }
  }

  backtrack(0);
  return { solvable: solutions.length > 0, unique: solutions.length === 1, solutions, nodes, R, C, nH };
}

export function renderSlitherlinkSVG(clues, sol, cellSize = 48) {
  const R = clues.length, C = clues[0].length, pad = 20;
  const W = C * cellSize + 2 * pad, H = R * cellSize + 2 * pad;
  const nH = (R + 1) * C;
  let els = [];
  for (let r = 0; r < R; r++) {
    for (let c = 0; c < C; c++) {
      if (clues[r][c] !== null && clues[r][c] !== undefined) {
        els.push(`<text x="${pad + (c + 0.5) * cellSize}" y="${pad + (r + 0.65) * cellSize}" fill="#e2e8f0" font-size="18" text-anchor="middle">${clues[r][c]}</text>`);
      }
    }
  }
  if (sol) {
    for (let r = 0; r <= R; r++) {
      for (let c = 0; c < C; c++) {
        if (sol[r * C + c] === 1) {
          els.push(`<line x1="${pad + c * cellSize}" y1="${pad + r * cellSize}" x2="${pad + (c + 1) * cellSize}" y2="${pad + r * cellSize}" stroke="#38bdf8" stroke-width="4" stroke-linecap="round"/>`);
        }
      }
    }
    for (let r = 0; r < R; r++) {
      for (let c = 0; c <= C; c++) {
        if (sol[nH + r * (C + 1) + c] === 1) {
          els.push(`<line x1="${pad + c * cellSize}" y1="${pad + r * cellSize}" x2="${pad + c * cellSize}" y2="${pad + (r + 1) * cellSize}" stroke="#38bdf8" stroke-width="4" stroke-linecap="round"/>`);
        }
      }
    }
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="${W}" height="${H}" fill="#0f172a"/>${els.join("")}</svg>`;
}
