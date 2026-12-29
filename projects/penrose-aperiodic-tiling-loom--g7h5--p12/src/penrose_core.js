const PHI = (1 + Math.sqrt(5)) / 2;

function initSunWheel(radius = 220) {
  // 10 acute Robinson triangles (type 0) around origin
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
      // Acute (36-72-72) -> 2 acute + 1 obtuse
      const P = [A[0] + (B[0] - A[0]) / PHI, A[1] + (B[1] - A[1]) / PHI];
      next.push({ type: 0, A: C, B: P, C: B });
      next.push({ type: 1, A: P, B: C, C: A });
    } else {
      // Obtuse (108-36-36) -> 1 acute + 2 obtuse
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
  let tris = initSunWheel(radius);
  for (let i = 0; i < iterations; i++) tris = deflate(tris);
  const n0 = tris.filter(t => t.type === 0).length;
  const n1 = tris.filter(t => t.type === 1).length;
  return { triangles: tris, acuteCount: n0, obtuseCount: n1, ratio: n0 > 0 ? n1 / n0 : Infinity };
}

if (typeof module !== "undefined") module.exports = { PHI, initSunWheel, deflate, generatePenrose };
