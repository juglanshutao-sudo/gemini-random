// Toroidal Spatial-Hash Boids Flocking + Predator-Prey Ecological Engine (V2)
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.BoidsEngine = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  function toroidalDelta(a, b, span) {
    let d = b - a;
    if (d > span * 0.5) d -= span;
    if (d < -span * 0.5) d += span;
    return d;
  }

  function clampVec(x, y, maxMag) {
    const m = Math.hypot(x, y);
    if (m > maxMag && m > 1e-9) return [(x / m) * maxMag, (y / m) * maxMag];
    return [x, y];
  }

  class Ecosystem {
    constructor(width = 800, height = 500, nPrey = 80, nPred = 4, seed = 42) {
      this.width = width;
      this.height = height;
      this.visualRange = 55;
      this.protectedRange = 18;
      this.predatorSense = 95;
      this.captureRadius = 10;
      this.cellSize = Math.max(this.visualRange, this.predatorSense);
      this.maxSpeed = 3.6;
      this.minSpeed = 1.2;
      this.maxForce = 0.22;
      this.cols = Math.max(1, Math.ceil(width / this.cellSize));
      this.rows = Math.max(1, Math.ceil(height / this.cellSize));
      this._seed = seed >>> 0;
      this.prey = [];
      this.predators = [];
      this.stepCount = 0;
      for (let i = 0; i < nPrey; i++) {
        const ang = this._rand() * Math.PI * 2;
        this.prey.push({ x: this._rand() * width, y: this._rand() * height, vx: Math.cos(ang) * 2.2, vy: Math.sin(ang) * 2.2 });
      }
      for (let i = 0; i < nPred; i++) {
        const ang = this._rand() * Math.PI * 2;
        this.predators.push({ x: this._rand() * width, y: this._rand() * height, vx: Math.cos(ang) * 2.4, vy: Math.sin(ang) * 2.4, energy: 120 });
      }
    }
    _rand() {
      this._seed = (1664525 * this._seed + 1013904223) >>> 0;
      return this._seed / 4294967296;
    }
    _cellKey(cx, cy) {
      const wx = ((cx % this.cols) + this.cols) % this.cols;
      const wy = ((cy % this.rows) + this.rows) % this.rows;
      return wy * this.cols + wx;
    }
    buildHash(list) {
      const grid = new Map();
      for (let i = 0; i < list.length; i++) {
        const b = list[i];
        const k = this._cellKey(Math.floor(b.x / this.cellSize), Math.floor(b.y / this.cellSize));
        if (!grid.has(k)) grid.set(k, []);
        grid.get(k).push(i);
      }
      return grid;
    }
    queryNeighbors(grid, list, x, y, radius) {
      const cx = Math.floor(x / this.cellSize);
      const cy = Math.floor(y / this.cellSize);
      const span = Math.ceil(radius / this.cellSize);
      const r2 = radius * radius;
      const out = [];
      const visited = new Set();
      for (let dy = -span; dy <= span; dy++) {
        for (let dx = -span; dx <= span; dx++) {
          const k = this._cellKey(cx + dx, cy + dy);
          if (visited.has(k)) continue;
          visited.add(k);
          const bucket = grid.get(k);
          if (!bucket) continue;
          for (const idx of bucket) {
            const o = list[idx];
            const ddx = toroidalDelta(x, o.x, this.width);
            const ddy = toroidalDelta(y, o.y, this.height);
            const d2 = ddx * ddx + ddy * ddy;
            if (d2 > 1e-9 && d2 <= r2) out.push({ idx, dx: ddx, dy: ddy, dist: Math.sqrt(d2) });
          }
        }
      }
      return out;
    }
    step() {
      this.stepCount++;
      const preyGrid = this.buildHash(this.prey);
      const predGrid = this.buildHash(this.predators);

      for (let i = 0; i < this.prey.length; i++) {
        const b = this.prey[i];
        const nbs = this.queryNeighbors(preyGrid, this.prey, b.x, b.y, this.visualRange);
        let sepX = 0, sepY = 0, aliX = 0, aliY = 0, cohX = 0, cohY = 0;
        for (const nb of nbs) {
          const o = this.prey[nb.idx];
          aliX += o.vx; aliY += o.vy;
          cohX += nb.dx; cohY += nb.dy;
          if (nb.dist < this.protectedRange) { sepX -= nb.dx / nb.dist; sepY -= nb.dy / nb.dist; }
        }
        let fx = 0, fy = 0;
        if (nbs.length > 0) {
          fx += (cohX / nbs.length) * 0.008 + (aliX / nbs.length - b.vx) * 0.05 + sepX * 0.12;
          fy += (cohY / nbs.length) * 0.008 + (aliY / nbs.length - b.vy) * 0.05 + sepY * 0.12;
        }
        const threats = this.queryNeighbors(predGrid, this.predators, b.x, b.y, this.predatorSense);
        for (const th of threats) { fx -= (th.dx / th.dist) * 0.35; fy -= (th.dy / th.dist) * 0.35; }
        [fx, fy] = clampVec(fx, fy, this.maxForce);
        b.vx += fx; b.vy += fy;
        const sp = Math.hypot(b.vx, b.vy);
        if (sp > this.maxSpeed) { b.vx = (b.vx / sp) * this.maxSpeed; b.vy = (b.vy / sp) * this.maxSpeed; }
        else if (sp < this.minSpeed && sp > 1e-9) { b.vx = (b.vx / sp) * this.minSpeed; b.vy = (b.vy / sp) * this.minSpeed; }
      }

      for (const b of this.prey) {
        b.x = ((b.x + b.vx) % this.width + this.width) % this.width;
        b.y = ((b.y + b.vy) % this.height + this.height) % this.height;
      }

      // Rebuild fresh preyGrid after prey move
      const freshPreyGrid = this.buildHash(this.prey);
      const pMin = this.minSpeed * 0.9;
      const pMax = this.maxSpeed * 0.92;
      for (const p of this.predators) {
        p.energy = Math.max(0, p.energy - 0.15);
        const targets = this.queryNeighbors(freshPreyGrid, this.prey, p.x, p.y, this.predatorSense * 1.4);
        if (targets.length > 0) {
          targets.sort((a, b) => a.dist - b.dist);
          const t = targets[0];
          const [fx, fy] = clampVec((t.dx / t.dist) * 0.25, (t.dy / t.dist) * 0.25, this.maxForce * 0.9);
          p.vx += fx; p.vy += fy;
          if (t.dist <= this.captureRadius) p.energy = Math.min(200, p.energy + 25);
        }
        const sp = Math.hypot(p.vx, p.vy);
        if (sp > pMax) { p.vx = (p.vx / sp) * pMax; p.vy = (p.vy / sp) * pMax; }
        else if (sp < pMin && sp > 1e-9) { p.vx = (p.vx / sp) * pMin; p.vy = (p.vy / sp) * pMin; }
        p.x = ((p.x + p.vx) % this.width + this.width) % this.width;
        p.y = ((p.y + p.vy) % this.height + this.height) % this.height;
      }
    }
  }

  return { toroidalDelta, clampVec, Ecosystem };
}));
