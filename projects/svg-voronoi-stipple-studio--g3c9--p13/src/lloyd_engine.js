// Weighted Voronoi / Lloyd Relaxation Stippling Engine + SVG Exporter
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LloydEngine = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  class StippleStudio {
    constructor(width, height, densityFn, numPoints = 120, seed = 42) {
      this.width = width;
      this.height = height;
      this.densityFn = densityFn; // (x, y) -> [0, 1] darkness weight
      this.n = numPoints;
      this._seed = seed >>> 0;
      this.iter = 0;
      this.points = new Float64Array(numPoints * 2);
      for (let i = 0; i < numPoints; i++) {
        this.points[2 * i] = this._rand() * width;
        this.points[2 * i + 1] = this._rand() * height;
      }
    }
    _rand() {
      this._seed = (1664525 * this._seed + 1013904223) >>> 0;
      return this._seed / 4294967296;
    }
    relaxStep(omega = 1.4, stride = 2) {
      this.iter++;
      const cx = new Float64Array(this.n);
      const cy = new Float64Array(this.n);
      const sw = new Float64Array(this.n);
      let energy = 0;

      for (let y = 0; y < this.height; y += stride) {
        for (let x = 0; x < this.width; x += stride) {
          const w = Math.max(0, this.densityFn(x, y));
          if (w <= 1e-9) continue;
          let best = 0, bestD2 = Infinity;
          for (let i = 0; i < this.n; i++) {
            const dx = x - this.points[2 * i];
            const dy = y - this.points[2 * i + 1];
            const d2 = dx * dx + dy * dy;
            if (d2 < bestD2) { bestD2 = d2; best = i; }
          }
          cx[best] += x * w;
          cy[best] += y * w;
          sw[best] += w;
          energy += w * bestD2;
        }
      }

      const jitter = Math.pow(this.iter + 1, -0.8) * 0.5;
      for (let i = 0; i < this.n; i++) {
        if (sw[i] > 1e-9) {
          const tx = cx[i] / sw[i];
          const ty = cy[i] / sw[i];
          let nx = this.points[2 * i] + (tx - this.points[2 * i]) * omega + (this._rand() - 0.5) * jitter;
          let ny = this.points[2 * i + 1] + (ty - this.points[2 * i + 1]) * omega + (this._rand() - 0.5) * jitter;
          // Inward boundary clamping to prevent edge-pileup
          nx = Math.max(0.5, Math.min(this.width - 0.5, nx));
          ny = Math.max(0.5, Math.min(this.height - 0.5, ny));
          this.points[2 * i] = nx;
          this.points[2 * i + 1] = ny;
        }
      }
      return { iter: this.iter, energy };
    }
    toSVG(radius = 2.2) {
      const circles = [];
      for (let i = 0; i < this.n; i++) {
        const x = this.points[2 * i].toFixed(2);
        const y = this.points[2 * i + 1].toFixed(2);
        circles.push(`  <circle cx="${x}" cy="${y}" r="${radius}" fill="#111827"/>`);
      }
      return `<svg xmlns="http://www.w3.org/2000/svg" width="${this.width}" height="${this.height}" viewBox="0 0 ${this.width} ${this.height}">\n  <rect width="100%" height="100%" fill="#ffffff"/>\n${circles.join('\n')}\n</svg>`;
    }
  }

  return { StippleStudio };
}));
