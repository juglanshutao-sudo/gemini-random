// Exact Quadratic Bezier Outline Flattener & Signed Distance Field (SDF) Generator
export function evalQuadBezier(p0, p1, p2, t) {
  const mt = 1 - t;
  return {
    x: mt * mt * p0.x + 2 * mt * t * p1.x + t * t * p2.x,
    y: mt * mt * p0.y + 2 * mt * t * p1.y + t * t * p2.y,
  };
}

export function flattenContour(segments, stepsPerCurve = 12) {
  const pts = [];
  for (const seg of segments) {
    if (seg.type === "line") {
      pts.push({ x: seg.p0.x, y: seg.p0.y });
    } else if (seg.type === "quad") {
      for (let i = 0; i < stepsPerCurve; i++) {
        pts.push(evalQuadBezier(seg.p0, seg.p1, seg.p2, i / stepsPerCurve));
      }
    } else {
      throw new RangeError(`Unsupported segment type: ${seg.type}`);
    }
  }
  return pts;
}

export function pointToSegmentDist(px, py, ax, ay, bx, by) {
  const dx = bx - ax;
  const dy = by - ay;
  const l2 = dx * dx + dy * dy;
  if (l2 === 0) return Math.hypot(px - ax, py - ay);
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2));
  return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
}

export function pointInPolygon(px, py, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i].x, yi = poly[i].y;
    const xj = poly[j].x, yj = poly[j].y;
    const intersect = (yi > py) !== (yj > py) && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

export function computeGlyphSDF(contours, width, height) {
  if (!(width > 0 && height > 0)) throw new RangeError("width and height must be positive");
  const polys = contours.map((c) => flattenContour(c));
  const field = new Float32Array(width * height);
  for (let y = 0; y < height; y++) {
    const py = (y + 0.5) / height;
    for (let x = 0; x < width; x++) {
      const px = (x + 0.5) / width;
      let minDist = Infinity;
      let insideParity = false;
      for (const poly of polys) {
        if (pointInPolygon(px, py, poly)) insideParity = !insideParity;
        for (let i = 0; i < poly.length; i++) {
          const a = poly[i];
          const b = poly[(i + 1) % poly.length];
          const d = pointToSegmentDist(px, py, a.x, a.y, b.x, b.y);
          if (d < minDist) minDist = d;
        }
      }
      field[y * width + x] = insideParity ? -minDist : minDist;
    }
  }
  return field;
}
