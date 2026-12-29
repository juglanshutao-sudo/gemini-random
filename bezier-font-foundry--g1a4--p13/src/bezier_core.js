// Cubic Bézier Geometry, Analytical Curvature Comb, Undo/Redo Command Stack & Clean SVG Exporter
function evalCubic(p0, p1, p2, p3, t) {
  const mt = 1 - t;
  return [
    mt*mt*mt*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t*t*t*p3[0],
    mt*mt*mt*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t*t*t*p3[1],
  ];
}

function evalCurvature(p0, p1, p2, p3, t) {
  const mt = 1 - t;
  const dx = 3*mt*mt*(p1[0]-p0[0]) + 6*mt*t*(p2[0]-p1[0]) + 3*t*t*(p3[0]-p2[0]);
  const dy = 3*mt*mt*(p1[1]-p0[1]) + 6*mt*t*(p2[1]-p1[1]) + 3*t*t*(p3[1]-p2[1]);
  const ddx = 6*mt*(p2[0]-2*p1[0]+p0[0]) + 6*t*(p3[0]-2*p2[0]+p1[0]);
  const ddy = 6*mt*(p2[1]-2*p1[1]+p0[1]) + 6*t*(p3[1]-2*p2[1]+p1[1]);
  const speed = Math.hypot(dx, dy) || 1e-6;
  const kappa = (dx * ddy - dy * ddx) / (speed * speed * speed);
  const nx = -dy / speed, ny = dx / speed;
  return { kappa, normal: [nx, ny] };
}

class HistoryStack {
  constructor(initial) { this.stack = [JSON.stringify(initial)]; this.idx = 0; }
  push(state) { this.stack = this.stack.slice(0, this.idx + 1); this.stack.push(JSON.stringify(state)); this.idx++; }
  undo() { if (this.idx > 0) this.idx--; return JSON.parse(this.stack[this.idx]); }
  redo() { if (this.idx < this.stack.length - 1) this.idx++; return JSON.parse(this.stack[this.idx]); }
}

function glyphToSvg(nodes, closed = true, width = 500, height = 500) {
  if (!nodes.length) return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}"></svg>`;
  let d = `M ${nodes[0].x.toFixed(1)} ${nodes[0].y.toFixed(1)}`;
  const count = closed ? nodes.length : nodes.length - 1;
  for (let i = 0; i < count; i++) {
    const a = nodes[i], b = nodes[(i + 1) % nodes.length];
    d += ` C ${a.outX.toFixed(1)} ${a.outY.toFixed(1)}, ${b.inX.toFixed(1)} ${b.inY.toFixed(1)}, ${b.x.toFixed(1)} ${b.y.toFixed(1)}`;
  }
  if (closed) d += " Z";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}"><path d="${d}" fill="#111827" stroke="none"/></svg>`;
}

if (typeof module !== 'undefined') module.exports = { evalCubic, evalCurvature, HistoryStack, glyphToSvg };
