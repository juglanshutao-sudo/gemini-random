const EMPTY = 0, SAND = 1, WATER = 2, STONE = 3, FIRE = 4, STEAM = 5, OIL = 6;

class SandWorld {
  constructor(width, height) {
    if (!Number.isInteger(width) || !Number.isInteger(height) || width < 4 || height < 4) {
      throw new RangeError("width and height must be integers >= 4");
    }
    this.w = width;
    this.h = height;
    this.grid = new Uint8Array(width * height);
    this.life = new Uint8Array(width * height);
    this.tickCount = 0;
  }
  idx(x, y) { return y * this.w + x; }
  inBounds(x, y) { return x >= 0 && x < this.w && y >= 0 && y < this.h; }
  get(x, y) { return this.inBounds(x, y) ? this.grid[this.idx(x, y)] : STONE; }
  set(x, y, mat) {
    if (!Number.isInteger(mat) || mat < 0 || mat > 6) throw new RangeError("invalid material id");
    if (this.inBounds(x, y)) {
      const i = this.idx(x, y);
      this.grid[i] = mat;
      this.life[i] = mat === FIRE ? 12 : 0;
    }
  }

  step() {
    this.tickCount++;
    const updated = new Uint8Array(this.w * this.h);
    const swap = (x1, y1, x2, y2) => {
      const i1 = this.idx(x1, y1), i2 = this.idx(x2, y2);
      const t = this.grid[i1]; this.grid[i1] = this.grid[i2]; this.grid[i2] = t;
      const tl = this.life[i1]; this.life[i1] = this.life[i2]; this.life[i2] = tl;
      updated[i1] = 1; updated[i2] = 1;
    };
    const leftFirst = (this.tickCount & 1) === 0;
    const dirs = leftFirst ? [-1, 1] : [1, -1];

    // Thermal reaction & fire burnout pass
    for (let y = 0; y < this.h; y++) {
      for (let x = 0; x < this.w; x++) {
        const i = this.idx(x, y);
        if (this.grid[i] !== FIRE || updated[i]) continue;
        let extinguished = false;
        for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
          const nx = x + dx, ny = y + dy;
          const nb = this.get(nx, ny);
          if (nb === WATER) {
            this.set(nx, ny, STEAM);
            this.set(x, y, EMPTY);
            updated[i] = 1; updated[this.idx(nx, ny)] = 1;
            extinguished = true;
            break;
          } else if (nb === OIL) {
            this.set(nx, ny, FIRE);
            updated[this.idx(nx, ny)] = 1;
          }
        }
        if (!extinguished) {
          if (this.life[i] <= 1) { this.set(x, y, EMPTY); }
          else { this.life[i] -= 1; }
        }
      }
    }

    // Bottom-up gravity & buoyancy
    for (let y = this.h - 2; y >= 0; y--) {
      for (let xi = 0; xi < this.w; xi++) {
        const x = leftFirst ? xi : (this.w - 1 - xi);
        const i = this.idx(x, y);
        if (updated[i]) continue;
        const m = this.grid[i];
        if (m === SAND) {
          const below = this.get(x, y + 1);
          if (below === EMPTY || below === WATER || below === OIL) { swap(x, y, x, y + 1); continue; }
          for (const d of dirs) {
            const diag = this.get(x + d, y + 1);
            if (diag === EMPTY || diag === WATER || diag === OIL) { swap(x, y, x + d, y + 1); break; }
          }
        } else if (m === WATER || m === OIL) {
          const below = this.get(x, y + 1);
          if (below === EMPTY || (m === WATER && below === OIL)) { swap(x, y, x, y + 1); continue; }
          let moved = false;
          for (const d of dirs) {
            const diag = this.get(x + d, y + 1);
            if (diag === EMPTY || (m === WATER && diag === OIL)) { swap(x, y, x + d, y + 1); moved = true; break; }
          }
          if (!moved) {
            for (const d of dirs) {
              if (this.get(x + d, y) === EMPTY) { swap(x, y, x + d, y); break; }
            }
          }
        }
      }
    }

    // Top-down rising & laterally dispersing steam
    for (let y = 0; y < this.h; y++) {
      for (let xi = 0; xi < this.w; xi++) {
        const x = leftFirst ? xi : (this.w - 1 - xi);
        const i = this.idx(x, y);
        if (updated[i] || this.grid[i] !== STEAM) continue;
        if (y > 0 && this.get(x, y - 1) === EMPTY) { swap(x, y, x, y - 1); }
        else {
          for (const d of dirs) {
            if (this.get(x + d, y) === EMPTY) { swap(x, y, x + d, y); break; }
          }
        }
      }
    }
  }
}
if (typeof module !== "undefined") module.exports = { SandWorld, EMPTY, SAND, WATER, STONE, FIRE, STEAM, OIL };
