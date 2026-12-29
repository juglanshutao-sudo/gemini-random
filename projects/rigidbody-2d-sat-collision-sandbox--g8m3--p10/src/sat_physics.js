// 2D Convex Polygon Rigid-Body Engine with SAT Collision & Averaged Contact Manifold (V2)
export function vecAdd(a, b) { return { x: a.x + b.x, y: a.y + b.y }; }
export function vecSub(a, b) { return { x: a.x - b.x, y: a.y - b.y }; }
export function vecDot(a, b) { return a.x * b.x + a.y * b.y; }
export function vecCross(a, b) { return a.x * b.y - a.y * b.x; }
export function vecScale(a, s) { return { x: a.x * s, y: a.y * s }; }
export function vecLen(a) { return Math.hypot(a.x, a.y); }
export function vecNorm(a) {
  const l = vecLen(a);
  return l > 1e-12 ? { x: a.x / l, y: a.y / l } : { x: 0, y: 0 };
}

export function makeBoxVertices(w, h) {
  const hw = w / 2, hh = h / 2;
  return [{ x: -hw, y: -hh }, { x: hw, y: -hh }, { x: hw, y: hh }, { x: -hw, y: hh }];
}

export function makeRegularPolygon(sides, radius) {
  const verts = [];
  for (let i = 0; i < sides; i++) {
    const a = (2 * Math.PI * i) / sides;
    verts.push({ x: Math.cos(a) * radius, y: Math.sin(a) * radius });
  }
  return verts;
}

export class RigidBody {
  constructor({ x = 0, y = 0, angle = 0, vertices, mass = 1, restitution = 0.2, friction = 0.5, isStatic = false }) {
    this.pos = { x, y };
    this.vel = { x: 0, y: 0 };
    this.angle = angle;
    this.angVel = 0;
    this.localVerts = vertices;
    this.isStatic = isStatic || mass <= 0;
    this.restitution = restitution;
    this.friction = friction;
    if (this.isStatic) {
      this.mass = 0; this.invMass = 0; this.inertia = 0; this.invInertia = 0;
    } else {
      this.mass = mass; this.invMass = 1 / mass;
      let r2 = 0;
      for (const v of vertices) r2 += v.x * v.x + v.y * v.y;
      this.inertia = Math.max(1e-4, (mass * r2) / Math.max(vertices.length, 1));
      this.invInertia = 1 / this.inertia;
    }
  }

  worldVertices() {
    const c = Math.cos(this.angle), s = Math.sin(this.angle);
    return this.localVerts.map(v => ({
      x: this.pos.x + v.x * c - v.y * s,
      y: this.pos.y + v.x * s + v.y * c,
    }));
  }
}

function projectVerts(verts, axis) {
  let min = vecDot(verts[0], axis), max = min;
  for (let i = 1; i < verts.length; i++) {
    const p = vecDot(verts[i], axis);
    if (p < min) min = p;
    if (p > max) max = p;
  }
  return { min, max };
}

function supportAverage(verts, dir) {
  let bestDot = -Infinity;
  for (const v of verts) bestDot = Math.max(bestDot, vecDot(v, dir));
  let sx = 0, sy = 0, cnt = 0;
  for (const v of verts) {
    if (Math.abs(vecDot(v, dir) - bestDot) <= 1e-4) { sx += v.x; sy += v.y; cnt++; }
  }
  return { x: sx / cnt, y: sy / cnt };
}

export function satCollide(bodyA, bodyB) {
  const vertsA = bodyA.worldVertices();
  const vertsB = bodyB.worldVertices();
  let minOverlap = Infinity;
  let bestAxis = null;
  let refOwner = "A";

  const checkAxes = (verts, owner) => {
    for (let i = 0; i < verts.length; i++) {
      const p1 = verts[i], p2 = verts[(i + 1) % verts.length];
      const edge = vecSub(p2, p1);
      const axis = vecNorm({ x: -edge.y, y: edge.x });
      const projA = projectVerts(vertsA, axis);
      const projB = projectVerts(vertsB, axis);
      const overlap = Math.min(projA.max, projB.max) - Math.max(projA.min, projB.min);
      if (overlap <= 0) return false;
      if (overlap < minOverlap) {
        minOverlap = overlap;
        bestAxis = axis;
        refOwner = owner;
      }
    }
    return true;
  };

  if (!checkAxes(vertsA, "A") || !checkAxes(vertsB, "B")) return null;

  const centerDelta = vecSub(bodyB.pos, bodyA.pos);
  if (vecDot(centerDelta, bestAxis) < 0) bestAxis = vecScale(bestAxis, -1);

  // Pick incident polygon's support average (e.g., small box on wide floor -> box bottom center, zero spurious torque!)
  const contact = refOwner === "B"
    ? supportAverage(vertsA, bestAxis)
    : supportAverage(vertsB, vecScale(bestAxis, -1));

  return { normal: bestAxis, depth: minOverlap, contact };
}

export class PhysicsWorld {
  constructor({ gravity = 9.81, solverIterations = 10 } = {}) {
    this.gravity = gravity;
    this.solverIterations = solverIterations;
    this.bodies = [];
    this.lastContacts = [];
  }

  addBody(body) { this.bodies.push(body); return body; }

  step(dt = 1 / 60) {
    if (!Number.isFinite(dt) || dt <= 0) throw new RangeError("dt must be a finite positive number");
    for (const b of this.bodies) {
      if (b.isStatic) continue;
      b.vel.y += this.gravity * dt;
      b.pos.x += b.vel.x * dt;
      b.pos.y += b.vel.y * dt;
      b.angle += b.angVel * dt;
    }

    const contacts = [];
    for (let i = 0; i < this.bodies.length; i++) {
      for (let j = i + 1; j < this.bodies.length; j++) {
        const A = this.bodies[i], B = this.bodies[j];
        if (A.isStatic && B.isStatic) continue;
        const m = satCollide(A, B);
        if (m) contacts.push({ A, B, ...m, totalJn: 0 });
      }
    }
    this.lastContacts = contacts;

    for (let it = 0; it < this.solverIterations; it++) {
      for (const c of contacts) {
        const { A, B, normal, contact } = c;
        const rA = vecSub(contact, A.pos);
        const rB = vecSub(contact, B.pos);
        const vA = { x: A.vel.x - A.angVel * rA.y, y: A.vel.y + A.angVel * rA.x };
        const vB = { x: B.vel.x - B.angVel * rB.y, y: B.vel.y + B.angVel * rB.x };
        const rv = vecSub(vB, vA);
        const velAlongNormal = vecDot(rv, normal);
        if (velAlongNormal > 0) continue;

        const e = Math.abs(velAlongNormal) < 0.5 ? 0 : Math.min(A.restitution, B.restitution);
        const rAxN = vecCross(rA, normal), rBxN = vecCross(rB, normal);
        const invMassSum = A.invMass + B.invMass + rAxN * rAxN * A.invInertia + rBxN * rBxN * B.invInertia;
        if (invMassSum <= 1e-12) continue;

        const jn = (-(1 + e) * velAlongNormal) / invMassSum;
        c.totalJn += jn;
        const impulse = vecScale(normal, jn);
        A.vel.x -= impulse.x * A.invMass; A.vel.y -= impulse.y * A.invMass; A.angVel -= rAxN * jn * A.invInertia;
        B.vel.x += impulse.x * B.invMass; B.vel.y += impulse.y * B.invMass; B.angVel += rBxN * jn * B.invInertia;

        const tangent = vecNorm(vecSub(rv, vecScale(normal, velAlongNormal)));
        const rAxT = vecCross(rA, tangent), rBxT = vecCross(rB, tangent);
        const invMassT = A.invMass + B.invMass + rAxT * rAxT * A.invInertia + rBxT * rBxT * B.invInertia;
        if (invMassT > 1e-12) {
          let jt = -vecDot(rv, tangent) / invMassT;
          const mu = Math.sqrt(A.friction * B.friction);
          jt = Math.max(-c.totalJn * mu, Math.min(c.totalJn * mu, jt));
          const fImp = vecScale(tangent, jt);
          A.vel.x -= fImp.x * A.invMass; A.vel.y -= fImp.y * A.invMass; A.angVel -= rAxT * jt * A.invInertia;
          B.vel.x += fImp.x * B.invMass; B.vel.y += fImp.y * B.invMass; B.angVel += rBxT * jt * B.invInertia;
        }
      }
    }

    const percent = 0.4, slop = 0.01;
    for (const c of contacts) {
      const { A, B, normal, depth } = c;
      const invMass = A.invMass + B.invMass;
      if (invMass <= 0) continue;
      const corr = (Math.max(depth - slop, 0) / invMass) * percent;
      A.pos.x -= normal.x * corr * A.invMass; A.pos.y -= normal.y * corr * A.invMass;
      B.pos.x += normal.x * corr * B.invMass; B.pos.y += normal.y * corr * B.invMass;
    }
  }
}
