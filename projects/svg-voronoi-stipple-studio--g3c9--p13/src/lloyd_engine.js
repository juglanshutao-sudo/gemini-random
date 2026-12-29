// Weighted Voronoi / Lloyd Relaxation Stippling Engine (V2)
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LloydEngine = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  class StippleStudio {
    constructor(width, height, densityFn, numPoints = 120, seed = 42) {
      this.width = Math.max(1, Math.floor(width));
      this.height = Math.max(1, Math.floor(height));
      this.densityFn = densityFn;
      this.n = Math.max(1, Math.floor(numPoints));
      this._seed = seed >>> 0;
      this.iter = 0;
      this.points = new Float64Array(this.n * 2);
      for (let i = 0; i < this.n; i++) {
        this.points[2 * i] = this._rand() * this.width;
        this.points[2 * i + 1] = this._rand() * this.height;
      }
    }
    _rand() {
      this._seed = (1664525 * this._seed + 1013904223) >>> 0;
      return this._seed / 4294967296;
    }
    computeEnergy(stride = 2) {
      const step = Math.max(1, Math.floor(Number.isFinite(stride) ? stride : 1));
      let energy = 0;
      for (let y = 0; y < this.height; y += step) {
        for (let x = 0; x < this.width; x += step) {
          const w = Math.max(0, this.densityFn(x, y));
          if (w <= 1e-9) continue;
          let bestD2 = Infinity;
          for (let i = 0; i < this.n; i++) {
            const dx = x - this.points[2 * i], dy = y - this.points[2 * i + 1];
            const d2 = dx * dx + dy * dy;
            if (d2 < bestD2) bestD2 = d2;
          }
          energy += w * bestD2;
        }
      }
      return energy;
    }
    relaxStep(omega = 1.4, stride = 2) {
      const step = Math.max(1, Math.floor(Number.isFinite(stride) ? stride : 1));
      const om = Number.isFinite(omega) ? Math.max(0, Math.min(2.0, omega)) : 1.0;
      this.iter++;
      const cx = new Float64Array(this.n);
      const cy = new Float64Array(this.n);
      const sw = new Float64Array(this.n);
      const activeCoords = [];

      for (let y = 0; y < this.height; y += step) {
        for (let x = 0; x < this.width; x += step) {
          const w = Math.max(0, this.densityFn(x, y));
          if (w <= 1e-9) continue;
          activeCoords.push([x, y]);
          let best = 0, bestD2 = Infinity;
          for (let i = 0; i < this.n; i++) {
            const dx = x - this.points[2 * i], dy = y - this.points[2 * i + 1];
            const d2 = dx * dx + dy * dy;
            if (d2 < bestD2) { bestD2 = d2; best = i; }
          }
          cx[best] += x * w; cy[best] += y * w; sw[best] += w;
        }
      }

      const jitter = Math.pow(this.iter + 1, -0.8) * 0.5;
      for (let i = 0; i < this.n; i++) {
        if (sw[i] > 1e-9) {
          const tx = cx[i] / sw[i], ty = cy[i] / sw[i];
          let nx = this.points[2 * i] + (tx - this.points[2 * i]) * om + (this._rand() - 0.5) * jitter;
          let ny = this.points[2 * i + 1] + (ty - this.points[2 * i + 1]) * om + (this._rand() - 0.5) * jitter;
          this.points[2 * i] = Math.max(0.5, Math.min(this.width - 0.5, nx));
          this.points[2 * i + 1] = Math.max(0.5, Math.min(this.height - 0.5, ny));
        } else if (activeCoords.length > 0) {
          // Rescue stranded zero-weight stipple into a live high-density sample
          const pick = activeCoords[Math.floor(this._rand() * activeCoords.length)];
          this.points[2 * i] = Math.max(0.5, Math.min(this.width - 0.5, pick[0] + (this._rand() - 0.5)));
          this.points[2 * i + 1] = Math.max(0.5, Math.min(this.height - 0.5, pick[1] + (this._rand() - 0.5)));
        }
      }
      return { iter: this.iter, energy: this.computeEnergy(step) };
    }
    toSVG(radius = 2.2) {
      const r = Number.isFinite(radius) && radius > 0 ? radius : 2.0;
      const circles = [];
      for (let i = 0; i < this.n; i++) {
        circles.push(`  <circle cx="${this.points[2 * i].toFixed(2)}" cy="${this.points[2 * i + 1].toFixed(2)}" r="${r}" fill="#111827"/>`);
      }
      return `<svg xmlns="http://www.w3.org/2000/svg" width="${this.width}" height="${this.height}" viewBox="0 0 ${this.width} ${this.height}">\n  <rect width="100%" height="100%" fill="#ffffff"/>\n${circles.join('\n')}\n</svg>`;
    }
  }

  return { StippleStudio };
}));
