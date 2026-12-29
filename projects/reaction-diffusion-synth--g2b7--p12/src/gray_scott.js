// P12: Gray-Scott 2D Reaction-Diffusion PDE Solver (Float32Array ping-pong + 9-point Laplacian)
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.GrayScottEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  const PRESETS = {
    coral: { f: 0.0545, k: 0.062, name: 'Coral Growth' },
    mitosis: { f: 0.0367, k: 0.0649, name: 'Mitosis Cells' },
    fingerprint: { f: 0.037, k: 0.060, name: 'Fingerprint Mazes' },
    solitons: { f: 0.030, k: 0.062, name: 'Moving Solitons' },
  };

  class GrayScottGrid {
    constructor(width = 96, height = 96) {
      this.w = width;
      this.h = height;
      const n = width * height;
      this.u = new Float32Array(n);
      this.v = new Float32Array(n);
      this.uNext = new Float32Array(n);
      this.vNext = new Float32Array(n);
      this.Du = 0.16;
      this.Dv = 0.08;
      this.f = PRESETS.coral.f;
      this.k = PRESETS.coral.k;
      this.reset();
    }

    reset() {
      this.u.fill(1.0);
      this.v.fill(0.0);
      this.seedDisk(Math.floor(this.w / 2), Math.floor(this.h / 2), Math.max(4, Math.floor(this.w * 0.09)));
    }

    seedDisk(cx, cy, r) {
      for (let y = -r; y <= r; y++) {
        for (let x = -r; x <= r; x++) {
          if (x * x + y * y <= r * r) {
            const gx = (cx + x + this.w) % this.w;
            const gy = (cy + y + this.h) % this.h;
            const idx = gy * this.w + gx;
            this.u[idx] = 0.50;
            this.v[idx] = 0.25;
          }
        }
      }
    }

    step(dt = 1.0) {
      // CFL safety clamp for explicit Euler on 9-point Laplacian (Du <= 0.2 -> dt <= 1.0 safe)
      const maxDt = Math.min(1.0, 0.25 / Math.max(this.Du, this.Dv, 1e-4));
      const safeDt = Math.min(Math.max(dt, 0.01), maxDt);
      const { w, h, u, v, uNext, vNext, Du, Dv, f, k } = this;
      for (let y = 0; y < h; y++) {
        const ym = ((y - 1 + h) % h) * w;
        const y0 = y * w;
        const yp = ((y + 1) % h) * w;
        for (let x = 0; x < w; x++) {
          const xm = (x - 1 + w) % w;
          const xp = (x + 1) % w;
          const idx = y0 + x;
          const uc = u[idx], vc = v[idx];

          // 9-point isotropic Laplacian (weights: center -1, orthogonal 0.2, diagonal 0.05)
          const lapU = -uc
            + 0.2 * (u[y0 + xm] + u[y0 + xp] + u[ym + x] + u[yp + x])
            + 0.05 * (u[ym + xm] + u[ym + xp] + u[yp + xm] + u[yp + xp]);
          const lapV = -vc
            + 0.2 * (v[y0 + xm] + v[y0 + xp] + v[ym + x] + v[yp + x])
            + 0.05 * (v[ym + xm] + v[ym + xp] + v[yp + xm] + v[yp + xp]);

          const uvv = uc * vc * vc;
          let nu = uc + (Du * lapU - uvv + f * (1.0 - uc)) * safeDt;
          let nv = vc + (Dv * lapV + uvv - (f + k) * vc) * safeDt;
          uNext[idx] = nu < 0 ? 0 : (nu > 1 ? 1 : nu);
          vNext[idx] = nv < 0 ? 0 : (nv > 1 ? 1 : nv);
        }
      }
      this.u = uNext; this.uNext = u;
      this.v = vNext; this.vNext = v;
    }

    computeAudioFeatures() {
      // Compute spatial mean, variance & Shannon histogram entropy of V field for smooth WebAudio mapping
      const n = this.v.length;
      const bins = new Int32Array(16);
      let sum = 0, sumSq = 0;
      for (let i = 0; i < n; i++) {
        const val = this.v[i];
        sum += val;
        sumSq += val * val;
        const b = Math.min(15, Math.floor(val * 16));
        bins[b]++;
      }
      const mean = sum / n;
      const variance = Math.max(0, sumSq / n - mean * mean);
      let entropy = 0;
      for (let b = 0; b < 16; b++) {
        if (bins[b] > 0) {
          const p = bins[b] / n;
          entropy -= p * Math.log2(p);
        }
      }
      return { meanV: mean, stdV: Math.sqrt(variance), entropyBits: entropy };
    }
  }

  return { GrayScottGrid, PRESETS };
});
