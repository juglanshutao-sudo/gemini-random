// P11: Thermal Bridge Truss Sim — 2D Direct Stiffness Method (Ku = f) + Thermal Load + Euler Buckling
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.TrussSolver = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  // Default steel properties (SI units: Pa, m^2, m^4, 1/K)
  const DEFAULT_MAT = {
    E: 200e9,          // Young's modulus (Pa)
    A: 1.2e-3,         // Cross-section area (m^2)
    I: 1.2e-7,         // Second moment of area (m^4) for Euler buckling
    alpha: 1.2e-5,     // Thermal expansion coefficient (1/K)
    sigmaYield: 250e6, // Yield stress (Pa)
  };

  function solveLinearSystem(A, b) {
    const n = b.length;
    const M = A.map((row, i) => [...row, b[i]]);
    let maxAbs = 0;
    for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) maxAbs = Math.max(maxAbs, Math.abs(M[r][c]));
    const tol = Math.max(1e-18, maxAbs * 1e-12);
    for (let col = 0; col < n; col++) {
      let pivot = col;
      for (let r = col + 1; r < n; r++) {
        if (Math.abs(M[r][col]) > Math.abs(M[pivot][col])) pivot = r;
      }
      if (Math.abs(M[pivot][col]) < tol) {
        return { singular: true, singularDof: col, x: null };
      }
      [M[col], M[pivot]] = [M[pivot], M[col]];
      const diag = M[col][col];
      for (let j = col; j <= n; j++) M[col][j] /= diag;
      for (let r = 0; r < n; r++) {
        if (r === col) continue;
        const factor = M[r][col];
        for (let j = col; j <= n; j++) M[r][j] -= factor * M[col][j];
      }
    }
    return { singular: false, x: M.map(row => row[n]) };
  }

  /**
   * Solve 2D truss with external point loads and uniform temperature change deltaT (K).
   * nodes: [{ x, y, fixX, fixY, fx, fy }]
   * members: [{ i, j, E?, A?, I?, alpha?, sigmaYield? }]
   */
  function solveTruss(nodes, members, deltaT = 0) {
    const nNodes = nodes.length;
    const nDof = nNodes * 2;
    const K = Array.from({ length: nDof }, () => new Array(nDof).fill(0));
    const F = new Array(nDof).fill(0);

    for (let idx = 0; idx < nNodes; idx++) {
      F[2 * idx] += nodes[idx].fx || 0;
      F[2 * idx + 1] += nodes[idx].fy || 0;
    }

    const memberMeta = [];
    for (const m of members) {
      const ni = nodes[m.i], nj = nodes[m.j];
      const dx = nj.x - ni.x, dy = nj.y - ni.y;
      const L = Math.hypot(dx, dy);
      if (L < 1e-9) return { ok: false, reason: 'zero_length_member' };
      const c = dx / L, s = dy / L;
      const E = m.E ?? DEFAULT_MAT.E;
      const A = m.A ?? DEFAULT_MAT.A;
      const I = m.I ?? DEFAULT_MAT.I;
      const alpha = m.alpha ?? DEFAULT_MAT.alpha;
      const sigmaYield = m.sigmaYield ?? DEFAULT_MAT.sigmaYield;
      const k = (E * A) / L;

      const dofs = [2 * m.i, 2 * m.i + 1, 2 * m.j, 2 * m.j + 1];
      const v = [c, s, -c, -s];
      for (let a = 0; a < 4; a++) {
        for (let b = 0; b < 4; b++) {
          K[dofs[a]][dofs[b]] += k * v[a] * v[b];
        }
      }

      // Equivalent thermal nodal force: clamped deltaT > 0 pushes outward on nodes -> compression in bar!
      // f_th = E*A*alpha*deltaT * [-c, -s, c, s]^T
      if (deltaT !== 0) {
        const fTh = E * A * alpha * deltaT;
        F[dofs[0]] += -fTh * c;
        F[dofs[1]] += -fTh * s;
        F[dofs[2]] += fTh * c;
        F[dofs[3]] += fTh * s;
      }
      memberMeta.push({ m, L, c, s, E, A, I, alpha, sigmaYield });
    }

    // Partition free DOFs
    const freeDofs = [];
    for (let idx = 0; idx < nNodes; idx++) {
      if (!nodes[idx].fixX) freeDofs.push(2 * idx);
      if (!nodes[idx].fixY) freeDofs.push(2 * idx + 1);
    }

    const Kff = freeDofs.map(r => freeDofs.map(c => K[r][c]));
    const Ff = freeDofs.map(r => F[r]);
    const sol = solveLinearSystem(Kff, Ff);
    if (sol.singular) {
      return {
        ok: false,
        reason: 'singular_mechanism',
        unstableNode: Math.floor(freeDofs[sol.singularDof] / 2),
      };
    }

    const U = new Array(nDof).fill(0);
    freeDofs.forEach((dof, k) => { U[dof] = sol.x[k]; });

    // Member axial forces (+ tension, - compression), stress, and Euler buckling ratio
    const results = [];
    let maxUtil = 0;
    let failedCount = 0;
    for (const meta of memberMeta) {
      const { m, L, c, s, E, A, I, alpha, sigmaYield } = meta;
      const du = (U[2 * m.j] - U[2 * m.i]) * c + (U[2 * m.j + 1] - U[2 * m.i + 1]) * s;
      // N = E*A*(du/L - alpha*deltaT) -> positive = tension, negative = compression
      const axialForce = E * A * (du / L - alpha * deltaT);
      const stress = axialForce / A;
      const eulerPcr = (Math.PI * Math.PI * E * I) / (L * L);
      const yieldLimit = sigmaYield * A;
      let util = 0;
      let failureMode = 'ok';
      if (axialForce >= 0) {
        util = axialForce / yieldLimit;
        if (util > 1.0) failureMode = 'tension_yield';
      } else {
        const comp = -axialForce;
        const yieldU = comp / yieldLimit;
        const buckleU = comp / eulerPcr;
        util = Math.max(yieldU, buckleU);
        if (buckleU > 1.0 && buckleU >= yieldU) failureMode = 'euler_buckling';
        else if (yieldU > 1.0) failureMode = 'compression_yield';
      }
      if (util > maxUtil) maxUtil = util;
      if (failureMode !== 'ok') failedCount++;
      results.push({
        i: m.i, j: m.j, length: L, axialForce, stress, eulerPcr, utilization: util, failureMode,
      });
    }

    const displacements = nodes.map((_, idx) => ({ dx: U[2 * idx], dy: U[2 * idx + 1] }));
    return {
      ok: true,
      stable: failedCount === 0,
      maxUtilization: maxUtil,
      failedCount,
      displacements,
      members: results,
    };
  }

  return { solveTruss, DEFAULT_MAT };
});
