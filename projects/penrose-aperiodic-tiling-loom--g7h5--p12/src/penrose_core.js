const PHI = (1 + Math.sqrt(5)) / 2;

function initSunWheel(radius = 220) {
  if (!Number.isFinite(radius) || radius <= 0) throw new RangeError("radius must be positive finite");
  const tris = [];
  for (let i = 0; i < 10; i++) {
    const a1 = (2 * i - 1) * Math.PI / 10;
    const a2 = (2 * i + 1) * Math.PI / 10;
    const B = [radius * Math.cos(a1), radius * Math.sin(a1)];
    const C = [radius * Math.cos(a2), radius * Math.sin(a2)];
    tris.push(i % 2 === 0 ? { type: 0, A: [0, 0], B, C } : { type: 0, A: [0, 0], B: C, C: B });
  }
  return tris;
}

function deflate(tris) {
  const next = [];
  for (const t of tris) {
    const { type, A, B, C } = t;
    if (type === 0) {
      // P3 thin half-rhomb (36-72-72): subdivides into 1 thin (0) + 1 thick (1)
      const P = [A[0] + (B[0] - A[0]) / PHI, A[1] + (B[1] - A[1]) / PHI];
      next.push({ type: 0, A: C, B: P, C: B });
      next.push({ type: 1, A: P, B: C, C: A });
    } else {
      // P3 thick half-rhomb (108-36-36): subdivides into 1 thin (0) + 2 thick (1)
      const Q = [B[0] + (A[0] - B[0]) / PHI, B[1] + (A[1] - B[1]) / PHI];
      const R = [B[0] + (C[0] - B[0]) / PHI, B[1] + (C[1] - B[1]) / PHI];
      next.push({ type: 1, A: R, B: C, C: A });
      next.push({ type: 1, A: Q, B: R, C: B });
      next.push({ type: 0, A: R, B: Q, C: A });
    }
  }
  return next;
}

function generatePenrose(iterations = 4, radius = 220) {
  if (!Number.isInteger(iterations) || iterations < 0 || iterations > 9) {
    throw new RangeError("iterations must be an integer in [0, 9]");
  }
  let tris = initSunWheel(radius);
  for (let i = 0; i < iterations; i++) tris = deflate(tris);
  const n0 = tris.filter(t => t.type === 0).length;
  const n1 = tris.filter(t => t.type === 1).length;
  return { triangles: tris, acuteCount: n0, obtuseCount: n1, ratio: n0 > 0 ? n1 / n0 : Infinity };
}

if (typeof module !== "undefined") module.exports = { PHI, initSunWheel, deflate, generatePenrose };
