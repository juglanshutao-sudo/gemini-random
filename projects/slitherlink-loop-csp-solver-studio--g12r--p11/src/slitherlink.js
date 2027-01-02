/**
 * Slitherlink Loop CSP Solver with Fixpoint Constraint Propagation & Backtracking.
 * Edges: H-edges [0 .. (R+1)*C - 1], V-edges [(R+1)*C .. (R+1)*C + R*(C+1) - 1].
 */
export function solveSlitherlink(clues, maxSolutions = 2) {
  const R = clues.length;
  const C = clues[0].length;
  const nH = (R + 1) * C;
  const nV = R * (C + 1);
  const nE = nH + nV;
  const nVerts = (R + 1) * (C + 1);

  const hIdx = (r, c) => r * C + c;
  const vIdx = (r, c) => nH + r * (C + 1) + c;

  const cellEdges = [];
  for (let r = 0; r < R; r++) {
    for (let c = 0; c < C; c++) {
      cellEdges.push([hIdx(r, c), hIdx(r + 1, c), vIdx(r, c), vIdx(r, c + 1)]);
    }
  }

  const vertEdges = Array.from({ length: nVerts }, () => []);
  const edgeVerts = new Array(nE);
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c < C; c++) {
      const e = hIdx(r, c);
      const u = r * (C + 1) + c;
      const v = u + 1;
      edgeVerts[e] = [u, v];
      vertEdges[u].push(e);
      vertEdges[v].push(e);
    }
  }
  for (let r = 0; r < R; r++) {
    for (let c = 0; c <= C; c++) {
      const e = vIdx(r, c);
      const u = r * (C + 1) + c;
      const v = (r + 1) * (C + 1) + c;
      edgeVerts[e] = [u, v];
      vertEdges[u].push(e);
      vertEdges[v].push(e);
    }
  }

  const state = new Int8Array(nE).fill(-1);
  const solutions = [];
  let nodes = 0;
  let propagations = 0;

  function assign(e, val, trail) {
    if (state[e] === val) return true;
    if (state[e] !== -1) return false;
    state[e] = val;
    trail.push(e);
    return true;
  }

  function propagate(trail) {
    let changed = true;
    while (changed) {
      changed = false;
      // Cell clue propagation
      for (let r = 0; r < R; r++) {
        for (let c = 0; c < C; c++) {
          const clue = clues[r][c];
          if (clue === null || clue === undefined) continue;
          const es = cellEdges[r * C + c];
          let on = 0, unk = 0;
          for (const e of es) {
            if (state[e] === 1) on++;
            else if (state[e] === -1) unk++;
          }
          if (on > clue || on + unk < clue) return false;
          if (unk > 0 && on === clue) {
            for (const e of es) if (state[e] === -1) { if (!assign(e, 0, trail)) return false; changed = true; propagations++; }
          } else if (unk > 0 && on + unk === clue) {
            for (const e of es) if (state[e] === -1) { if (!assign(e, 1, trail)) return false; changed = true; propagations++; }
          }
        }
      }
      // Vertex degree propagation (degree must be 0 or 2)
      for (let v = 0; v < nVerts; v++) {
        const es = vertEdges[v];
        let on = 0, unk = 0;
        for (const e of es) {
          if (state[e] === 1) on++;
          else if (state[e] === -1) unk++;
        }
        if (on > 2 || (on === 1 && unk === 0)) return false;
        if (unk > 0 && on === 2) {
          for (const e of es) if (state[e] === -1) { if (!assign(e, 0, trail)) return false; changed = true; propagations++; }
        } else if (unk === 1 && on === 1) {
          for (const e of es) if (state[e] === -1) { if (!assign(e, 1, trail)) return false; changed = true; propagations++; }
        } else if (unk === 1 && on === 0) {
          for (const e of es) if (state[e] === -1) { if (!assign(e, 0, trail)) return false; changed = true; propagations++; }
        }
      }
    }
    return true;
  }

  function checkSubtour(isComplete) {
    const adj = Array.from({ length: nVerts }, () => []);
    let onCount = 0;
    for (let e = 0; e < nE; e++) {
      if (state[e] === 1) {
        const [u, v] = edgeVerts[e];
        adj[u].push(v);
        adj[v].push(u);
        onCount++;
      }
    }
    if (onCount === 0) return !isComplete;
    const vis = new Uint8Array(nVerts);
    let compCount = 0;
    for (let v = 0; v < nVerts; v++) {
      if (adj[v].length > 0 && !vis[v]) {
        compCount++;
        let closed = true;
        let compEdges = 0;
        const q = [v];
        vis[v] = 1;
        while (q.length) {
          const u = q.pop();
          if (adj[u].length !== 2) closed = false;
          compEdges += adj[u].length;
          for (const w of adj[u]) {
            if (!vis[w]) { vis[w] = 1; q.push(w); }
          }
        }
        compEdges /= 2;
        if (closed && compEdges < onCount) return false;
      }
    }
    if (isComplete) return compCount === 1;
    return true;
  }

  function chooseEdge() {
    // Prefer undecided edge adjacent to a tight clue or active vertex
    let best = -1, bestScore = -1;
    for (let e = 0; e < nE; e++) {
      if (state[e] !== -1) continue;
      const [u, v] = edgeVerts[e];
      let score = 0;
      for (const oe of vertEdges[u]) if (state[oe] === 1) score += 2;
      for (const oe of vertEdges[v]) if (state[oe] === 1) score += 2;
      if (score > bestScore) { bestScore = score; best = e; }
    }
    return best;
  }

  function backtrack() {
    if (solutions.length >= maxSolutions) return;
    nodes++;
    const trail = [];
    if (!propagate(trail) || !checkSubtour(false)) {
      for (const e of trail) state[e] = -1;
      return;
    }
    const nextE = chooseEdge();
    if (nextE === -1) {
      if (checkSubtour(true)) solutions.push(Array.from(state));
      for (const e of trail) state[e] = -1;
      return;
    }
    for (const val of [1, 0]) {
      state[nextE] = val;
      backtrack();
      state[nextE] = -1;
      if (solutions.length >= maxSolutions) break;
    }
    for (const e of trail) state[e] = -1;
  }

  const t0 = performance.now();
  backtrack();
  return {
    solvable: solutions.length > 0,
    unique: solutions.length === 1,
    solutions,
    nodes,
    propagations,
    ms: performance.now() - t0,
  };
}

export function renderSlitherlinkSVG(clues, sol) {
  const R = clues.length, C = clues[0].length, step = 48, pad = 24;
  const nH = (R + 1) * C, nE = nH + R * (C + 1);
  if (sol && sol.length !== nE) throw new RangeError("Solution length mismatch");
  const W = C * step + 2 * pad, H = R * step + 2 * pad;
  const parts = [`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">`];
  parts.push(`<rect width="100%" height="100%" fill="#0f172a"/>`);
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c < C; c++) {
      const on = sol && sol[r * C + c] === 1;
      parts.push(`<line x1="${pad + c * step}" y1="${pad + r * step}" x2="${pad + (c + 1) * step}" y2="${pad + r * step}" stroke="${on ? "#38bdf8" : "#334155"}" stroke-width="${on ? 4 : 1.5}"/>`);
    }
  }
  for (let r = 0; r < R; r++) {
    for (let c = 0; c <= C; c++) {
      const on = sol && sol[nH + r * (C + 1) + c] === 1;
      parts.push(`<line x1="${pad + c * step}" y1="${pad + r * step}" x2="${pad + c * step}" y2="${pad + (r + 1) * step}" stroke="${on ? "#38bdf8" : "#334155"}" stroke-width="${on ? 4 : 1.5}"/>`);
    }
  }
  for (let r = 0; r <= R; r++) {
    for (let c = 0; c <= C; c++) {
      parts.push(`<circle cx="${pad + c * step}" cy="${pad + r * step}" r="3" fill="#94a3b8"/>`);
    }
  }
  for (let r = 0; r < R; r++) {
    for (let c = 0; c < C; c++) {
      if (clues[r][c] !== null && clues[r][c] !== undefined) {
        parts.push(`<text x="${pad + (c + 0.5) * step}" y="${pad + (r + 0.62) * step}" text-anchor="middle" fill="#f8fafc" font-size="18" font-family="monospace">${clues[r][c]}</text>`);
      }
    }
  }
  parts.push("</svg>");
  return parts.join("");
}

export const SAMPLE_PUZZLE = [
  [2, 1, 2],
  [1, 0, 1],
  [2, 1, 2],
];
