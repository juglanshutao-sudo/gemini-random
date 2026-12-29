class StableFluid2D {
  constructor(N = 48, diff = 0.0001, visc = 0.0001, vortEps = 2.0, decay = 0.995) {
    this.N = N;
    this.diff = diff;
    this.visc = visc;
    this.vortEps = vortEps;
    this.decay = decay;
    const sz = (N + 2) * (N + 2);
    this.u = new Float64Array(sz);
    this.v = new Float64Array(sz);
    this.u0 = new Float64Array(sz);
    this.v0 = new Float64Array(sz);
    this.d = new Float64Array(sz);
    this.d0 = new Float64Array(sz);
    this.curl = new Float64Array(sz);
  }
  idx(i, j) { return i + (this.N + 2) * j; }
  _clampCell(i, j) {
    return [Math.max(1, Math.min(this.N, Math.floor(i))), Math.max(1, Math.min(this.N, Math.floor(j)))];
  }
  addDensity(i, j, amt) {
    if (!Number.isFinite(amt)) return;
    const [ci, cj] = this._clampCell(i, j);
    this.d[this.idx(ci, cj)] = Math.max(0, this.d[this.idx(ci, cj)] + amt);
  }
  addVelocity(i, j, ux, vy) {
    if (!Number.isFinite(ux) || !Number.isFinite(vy)) return;
    const [ci, cj] = this._clampCell(i, j);
    const k = this.idx(ci, cj);
    this.u[k] += ux;
    this.v[k] += vy;
  }
  setBnd(b, x) {
    const N = this.N;
    for (let i = 1; i <= N; i++) {
      x[this.idx(0, i)]     = b === 1 ? -x[this.idx(1, i)] : x[this.idx(1, i)];
      x[this.idx(N + 1, i)] = b === 1 ? -x[this.idx(N, i)] : x[this.idx(N, i)];
      x[this.idx(i, 0)]     = b === 2 ? -x[this.idx(i, 1)] : x[this.idx(i, 1)];
      x[this.idx(i, N + 1)] = b === 2 ? -x[this.idx(i, N)] : x[this.idx(i, N)];
    }
    x[this.idx(0, 0)]         = 0.5 * (x[this.idx(1, 0)] + x[this.idx(0, 1)]);
    x[this.idx(0, N + 1)]     = 0.5 * (x[this.idx(1, N + 1)] + x[this.idx(0, N)]);
    x[this.idx(N + 1, 0)]     = 0.5 * (x[this.idx(N, 0)] + x[this.idx(N + 1, 1)]);
    x[this.idx(N + 1, N + 1)] = 0.5 * (x[this.idx(N, N + 1)] + x[this.idx(N + 1, N)]);
  }
  linSolve(b, x, x0, a, c, iters = 32) {
    const N = this.N, invC = 1.0 / c;
    for (let k = 0; k < iters; k++) {
      for (let j = 1; j <= N; j++) {
        for (let i = 1; i <= N; i++) {
          const id = this.idx(i, j);
          x[id] = (x0[id] + a * (x[id - 1] + x[id + 1] + x[id - (N + 2)] + x[id + (N + 2)])) * invC;
        }
      }
      this.setBnd(b, x);
    }
  }
  applyVorticityConfinement(dt) {
    if (this.vortEps <= 0) return;
    const N = this.N;
    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        const dvdx = 0.5 * (this.v[this.idx(i + 1, j)] - this.v[this.idx(i - 1, j)]);
        const dudy = 0.5 * (this.u[this.idx(i, j + 1)] - this.u[this.idx(i, j - 1)]);
        this.curl[this.idx(i, j)] = dvdx - dudy;
      }
    }
    for (let j = 2; j < N; j++) {
      for (let i = 2; i < N; i++) {
        const dx = Math.abs(this.curl[this.idx(i + 1, j)]) - Math.abs(this.curl[this.idx(i - 1, j)]);
        const dy = Math.abs(this.curl[this.idx(i, j + 1)]) - Math.abs(this.curl[this.idx(i, j - 1)]);
        const len = Math.hypot(dx, dy) + 1e-6;
        const nx = dx / len, ny = dy / len;
        const w = this.curl[this.idx(i, j)];
        this.u[this.idx(i, j)] += dt * this.vortEps * (ny * w);
        this.v[this.idx(i, j)] -= dt * this.vortEps * (nx * w);
      }
    }
  }
  diffuse(b, x, x0, diff, dt) {
    const a = dt * diff * this.N * this.N;
    this.linSolve(b, x, x0, a, 1 + 4 * a, 20);
  }
  advect(b, d, d0, u, v, dt) {
    const N = this.N, dt0 = dt * N;
    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        const x = Math.max(0.5, Math.min(N + 0.5, i - dt0 * u[this.idx(i, j)]));
        const y = Math.max(0.5, Math.min(N + 0.5, j - dt0 * v[this.idx(i, j)]));
        const i0 = Math.floor(x), i1 = i0 + 1, j0 = Math.floor(y), j1 = j0 + 1;
        const s1 = x - i0, s0 = 1 - s1, t1 = y - j0, t0 = 1 - t1;
        d[this.idx(i, j)] = s0 * (t0 * d0[this.idx(i0, j0)] + t1 * d0[this.idx(i0, j1)]) +
                            s1 * (t0 * d0[this.idx(i1, j0)] + t1 * d0[this.idx(i1, j1)]);
      }
    }
    this.setBnd(b, d);
  }
  project(u, v, p, div) {
    const N = this.N;
    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        div[this.idx(i, j)] = -0.5 * (u[this.idx(i + 1, j)] - u[this.idx(i - 1, j)] + v[this.idx(i, j + 1)] - v[this.idx(i, j - 1)]) / N;
        p[this.idx(i, j)] = 0;
      }
    }
    this.setBnd(0, div); this.setBnd(0, p);
    this.linSolve(0, p, div, 1, 4, 40);
    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        u[this.idx(i, j)] -= 0.5 * N * (p[this.idx(i + 1, j)] - p[this.idx(i - 1, j)]);
        v[this.idx(i, j)] -= 0.5 * N * (p[this.idx(i, j + 1)] - p[this.idx(i, j - 1)]);
      }
    }
    this.setBnd(1, u); this.setBnd(2, v);
  }
  maxDivergence() {
    const N = this.N;
    let m = 0;
    for (let j = 1; j <= N; j++) {
      for (let i = 1; i <= N; i++) {
        const dv = Math.abs(0.5 * (this.u[this.idx(i + 1, j)] - this.u[this.idx(i - 1, j)] + this.v[this.idx(i, j + 1)] - this.v[this.idx(i, j - 1)]) * N);
        if (dv > m) m = dv;
      }
    }
    return m;
  }
  step(dt = 0.05) {
    if (!Number.isFinite(dt) || dt <= 0) return;
    this.applyVorticityConfinement(dt);
    this.u0.set(this.u); this.v0.set(this.v);
    this.diffuse(1, this.u, this.u0, this.visc, dt);
    this.diffuse(2, this.v, this.v0, this.visc, dt);
    this.project(this.u, this.v, this.u0, this.v0);
    this.u0.set(this.u); this.v0.set(this.v);
    this.advect(1, this.u, this.u0, this.u0, this.v0, dt);
    this.advect(2, this.v, this.v0, this.u0, this.v0, dt);
    this.project(this.u, this.v, this.u0, this.v0);
    this.d0.set(this.d);
    this.diffuse(0, this.d, this.d0, this.diff, dt);
    this.d0.set(this.d);
    this.advect(0, this.d, this.d0, this.u, this.v, dt);
    if (this.decay < 1.0) {
      for (let i = 0; i < this.d.length; i++) this.d[i] *= this.decay;
    }
  }
}
if (typeof module !== "undefined") module.exports = { StableFluid2D };
