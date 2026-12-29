// Velocity-Verlet 2D N-Body Gravity Slingshot & Hohmann Transfer Engine
class OrbitalWorld {
  constructor(G = 1.0, softening = 1e-3) {
    this.G = G;
    this.softening = softening;
    this.bodies = [];
    this.time = 0;
  }

  addBody({ name, x, y, vx, vy, mass, fixed = false }) {
    this.bodies.push({ name, x, y, vx, vy, mass, fixed, ax: 0, ay: 0 });
    this._computeAccelerations();
  }

  _computeAccelerations() {
    const n = this.bodies.length;
    const eps2 = this.softening * this.softening;
    for (let i = 0; i < n; i++) {
      this.bodies[i].ax = 0;
      this.bodies[i].ay = 0;
    }
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const bi = this.bodies[i], bj = this.bodies[j];
        const dx = bj.x - bi.x, dy = bj.y - bi.y;
        const dist2 = dx * dx + dy * dy + eps2;
        const invDist3 = 1.0 / (dist2 * Math.sqrt(dist2));
        const fx = this.G * dx * invDist3;
        const fy = this.G * dy * invDist3;
        if (!bi.fixed) { bi.ax += fx * bj.mass; bi.ay += fy * bj.mass; }
        if (!bj.fixed) { bj.ax -= fx * bi.mass; bj.ay -= fy * bi.mass; }
      }
    }
  }

  step(dt) {
    if (!(dt > 0)) throw new RangeError("dt must be positive");
    for (const b of this.bodies) {
      if (b.fixed) continue;
      b.x += b.vx * dt + 0.5 * b.ax * dt * dt;
      b.y += b.vy * dt + 0.5 * b.ay * dt * dt;
      b.vx += 0.5 * b.ax * dt;
      b.vy += 0.5 * b.ay * dt;
    }
    this._computeAccelerations();
    for (const b of this.bodies) {
      if (b.fixed) continue;
      b.vx += 0.5 * b.ax * dt;
      b.vy += 0.5 * b.ay * dt;
    }
    this.time += dt;
  }

  totalEnergy() {
    let ke = 0, pe = 0;
    const n = this.bodies.length;
    const eps2 = this.softening * this.softening;
    for (let i = 0; i < n; i++) {
      const bi = this.bodies[i];
      ke += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy);
      for (let j = i + 1; j < n; j++) {
        const bj = this.bodies[j];
        const dx = bj.x - bi.x, dy = bj.y - bi.y;
        pe -= this.G * bi.mass * bj.mass / Math.sqrt(dx * dx + dy * dy + eps2);
      }
    }
    return ke + pe;
  }
}

function hohmannDeltaV(mu, r1, r2) {
  if (!(mu > 0 && r1 > 0 && r2 > 0)) throw new RangeError("mu, r1, r2 must be positive");
  const v1 = Math.sqrt(mu / r1);
  const v2 = Math.sqrt(mu / r2);
  const a = 0.5 * (r1 + r2);
  const vp = Math.sqrt(mu * (2 / r1 - 1 / a));
  const va = Math.sqrt(mu * (2 / r2 - 1 / a));
  const dv1 = Math.abs(vp - v1);
  const dv2 = Math.abs(v2 - va);
  const transferTime = Math.PI * Math.sqrt((a * a * a) / mu);
  return { dv1, dv2, totalDv: dv1 + dv2, transferTime };
}

if (typeof module !== "undefined") module.exports = { OrbitalWorld, hohmannDeltaV };
