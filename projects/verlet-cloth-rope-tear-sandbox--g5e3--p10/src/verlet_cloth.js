class VerletCloth {
  constructor(cols, rows, spacing = 18, tearThreshold = 2.6) {
    if (cols < 2 || rows < 2 || spacing <= 0) throw new RangeError("invalid cloth dimensions");
    this.cols = cols;
    this.rows = rows;
    this.spacing = spacing;
    this.tearThreshold = tearThreshold;
    this.points = [];
    this.constraints = [];
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const x = 60 + c * spacing;
        const y = 40 + r * spacing;
        this.points.push({ x, y, oldX: x, oldY: y, pinned: r === 0 && (c % 3 === 0 || c === cols - 1) });
      }
    }
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const idx = r * cols + c;
        if (c < cols - 1) this.constraints.push({ a: idx, b: idx + 1, rest: spacing, active: true });
        if (r < rows - 1) this.constraints.push({ a: idx, b: idx + cols, rest: spacing, active: true });
      }
    }
  }

  step(dt = 0.016, gravity = 600, windX = 0, iterations = 6, damping = 0.995) {
    const dt2 = dt * dt;
    for (const p of this.points) {
      if (p.pinned) continue;
      const vx = (p.x - p.oldX) * damping;
      const vy = (p.y - p.oldY) * damping;
      p.oldX = p.x;
      p.oldY = p.y;
      p.x += vx + windX * dt2;
      p.y += vy + gravity * dt2;
    }
    let tornCount = 0;
    for (let it = 0; it < iterations; it++) {
      for (const c of this.constraints) {
        if (!c.active) continue;
        const pa = this.points[c.a];
        const pb = this.points[c.b];
        const dx = pb.x - pa.x;
        const dy = pb.y - pa.y;
        const dist = Math.hypot(dx, dy) || 1e-9;
        if (dist > c.rest * this.tearThreshold) {
          c.active = false;
          tornCount++;
          continue;
        }
        const diff = (dist - c.rest) / dist;
        if (!pa.pinned && !pb.pinned) {
          pa.x += dx * 0.5 * diff; pa.y += dy * 0.5 * diff;
          pb.x -= dx * 0.5 * diff; pb.y -= dy * 0.5 * diff;
        } else if (!pa.pinned) {
          pa.x += dx * diff; pa.y += dy * diff;
        } else if (!pb.pinned) {
          pb.x -= dx * diff; pb.y -= dy * diff;
        }
      }
    }
    return { activeConstraints: this.constraints.filter(c => c.active).length, tornThisStep: tornCount };
  }
}
if (typeof module !== "undefined") module.exports = { VerletCloth };
