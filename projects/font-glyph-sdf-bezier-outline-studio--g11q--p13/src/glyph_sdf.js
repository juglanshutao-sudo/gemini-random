// Bezier Outline Flattener (Line, Quadratic & Cubic) & Signed Distance Field (SDF) Generator (V2)
// Note: Contours are flattened to dense polylines (default stepsPerCurve=24) for fast deterministic SDF evaluation.
export function evalQuadBezier(p0, p1, p2, t) {
  const mt = 1 - t;
  return {
    x: mt * mt * p0.x + 2 * mt * t * p1.x + t * t * p2.x,
    y: mt * mt * p0.y + 2 * mt * t * p1.y + t * t * p2.y,
  };
}

export function evalCubicBezier(p0, p1, p2, p3, t) {
  const mt = 1 - t;
  const mt2 = mt * mt;
  const t2 = t * t;
  return {
    x: mt2 * mt * p0.x + 3 * mt2 * t * p1.x + 3 * mt * t2 * p2.x + t2 * t * p3.x,
    y: mt2 * mt * p0.y + 3 * mt2 * t * p1.y + 3 * mt * t2 * p2.y + t2 * t * p3.y,
  };
}

export function flattenContour(segments, stepsPerCurve = 24) {
  if (!Array.isArray(segments) || segments.length < 2) {
    throw new RangeError("Each contour must contain at least 2 segments");
  }
  const pts = [];
  for (const seg of segments) {
    if (seg.type === "line") {
      pts.push({ x: seg.p0.x, y: seg.p0.y });
    } else if (seg.type === "quad") {
      for (let i = 0; i < stepsPerCurve; i++) {
        pts.push(evalQuadBezier(seg.p0, seg.p1, seg.p2, i / stepsPerCurve));
      }
    } else if (seg.type === "cubic") {
      for (let i = 0; i < stepsPerCurve; i++) {
        pts.push(evalCubicBezier(seg.p0, seg.p1, seg.p2, seg.p3, i / stepsPerCurve));
      }
    } else {
      throw new RangeError(`Unsupported segment type: ${seg.type}`);
    }
  }
  if (pts.length < 3) {
    throw new RangeError("Flattened contour must have at least 3 vertices");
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

export function computeGlyphSDF(contours, width, height, stepsPerCurve = 24) {
  if (!(width > 0 && height > 0)) throw new RangeError("width and height must be positive");
  if (!Array.isArray(contours) || contours.length === 0) {
    throw new RangeError("contours must be a non-empty array");
  }
  const polys = contours.map((c) => flattenContour(c, stepsPerCurve));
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
