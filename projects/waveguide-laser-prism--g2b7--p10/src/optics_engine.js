// P10: Waveguide Laser Prism — 2D Snell's Law, TIR & Chromatic Dispersion Optical Engine
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.OpticsEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  const EPS = 1e-3;
  const MAX_DEPTH = 14;
  const SPECTRAL_IOR = {
    R: { color: '#ff4d6d', iorOffset: -0.04 },
    G: { color: '#2ec4b6', iorOffset: 0.0 },
    B: { color: '#4cc9f0', iorOffset: 0.06 },
  };

  function norm(dx, dy) {
    const l = Math.hypot(dx, dy) || 1;
    return [dx / l, dy / l];
  }

  function intersectSegment(ox, oy, dx, dy, x1, y1, x2, y2) {
    const sx = x2 - x1, sy = y2 - y1;
    const denom = dx * sy - dy * sx;
    if (Math.abs(denom) < 1e-9) return null;
    const qpx = x1 - ox, qpy = y1 - oy;
    const t = (qpx * sy - qpy * sx) / denom;
    const u = (qpx * dy - qpy * dx) / denom;
    if (t > EPS && u >= 0 && u <= 1) {
      let [nx, ny] = norm(-sy, sx);
      if (nx * dx + ny * dy > 0) { nx = -nx; ny = -ny; }
      return { t, x: ox + t * dx, y: oy + t * dy, nx, ny };
    }
    return null;
  }

  function intersectCircle(ox, oy, dx, dy, cx, cy, r) {
    const ocx = ox - cx, ocy = oy - cy;
    const b = ocx * dx + ocy * dy;
    const c = ocx * ocx + ocy * ocy - r * r;
    const disc = b * b - c;
    if (disc < 0) return null;
    const t = -b - Math.sqrt(disc);
    if (t > EPS) return { t, x: ox + t * dx, y: oy + t * dy };
    return null;
  }

  function polygonEdges(poly) {
    const edges = [];
    const pts = poly.points;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      edges.push([a[0], a[1], b[0], b[1]]);
    }
    return edges;
  }

  function pointInPolygon(px, py, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const xi = pts[i][0], yi = pts[i][1], xj = pts[j][0], yj = pts[j][1];
      const intersect = ((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-12) + xi);
      if (intersect) inside = !inside;
    }
    return inside;
  }

  function refractRay(dx, dy, nx, ny, n1, n2) {
    const eta = n1 / n2;
    const cosI = -(dx * nx + dy * ny);
    const sin2T = eta * eta * Math.max(0, 1 - cosI * cosI);
    if (sin2T > 1.0) {
      // Total Internal Reflection (TIR)
      const rx = dx + 2 * cosI * nx;
      const ry = dy + 2 * cosI * ny;
      const [nrx, nry] = norm(rx, ry);
      return { dx: nrx, dy: nry, tir: true };
    }
    const cosT = Math.sqrt(Math.max(0, 1 - sin2T));
    const tx = eta * dx + (eta * cosI - cosT) * nx;
    const ty = eta * dy + (eta * cosI - cosT) * ny;
    const [ntx, nty] = norm(tx, ty);
    return { dx: ntx, dy: nty, tir: false };
  }

  function traceSpectralBeam(scene, channel) {
    const spec = SPECTRAL_IOR[channel] || SPECTRAL_IOR.G;
    const segments = [];
    const hits = new Set();
    let ox = scene.emitter.x, oy = scene.emitter.y;
    let [dx, dy] = norm(Math.cos(scene.emitter.angle), Math.sin(scene.emitter.angle));

    for (let depth = 0; depth < MAX_DEPTH; depth++) {
      let best = { t: 1600, type: 'bound', x: ox + 1600 * dx, y: oy + 1600 * dy };

      for (const m of scene.mirrors || []) {
        const h = intersectSegment(ox, oy, dx, dy, m.x1, m.y1, m.x2, m.y2);
        if (h && h.t < best.t) best = { ...h, type: 'mirror' };
      }
      for (const w of scene.walls || []) {
        const h = intersectSegment(ox, oy, dx, dy, w.x1, w.y1, w.x2, w.y2);
        if (h && h.t < best.t) best = { ...h, type: 'wall' };
      }
      for (const p of scene.prisms || []) {
        for (const [x1, y1, x2, y2] of polygonEdges(p)) {
          const h = intersectSegment(ox, oy, dx, dy, x1, y1, x2, y2);
          if (h && h.t < best.t) best = { ...h, type: 'prism', prism: p };
        }
      }
      for (const tgt of scene.targets || []) {
        const h = intersectCircle(ox, oy, dx, dy, tgt.x, tgt.y, tgt.r || 16);
        if (h && h.t < best.t) best = { ...h, type: 'target', target: tgt };
      }

      segments.push({ x1: ox, y1: oy, x2: best.x, y2: best.y, color: spec.color, channel });

      if (best.type === 'target') {
        if (!best.target.channel || best.target.channel === channel) hits.add(best.target.id);
        break;
      }
      if (best.type === 'bound' || best.type === 'wall') break;

      if (best.type === 'mirror') {
        const dot = dx * best.nx + dy * best.ny;
        [dx, dy] = norm(dx - 2 * dot * best.nx, dy - 2 * dot * best.ny);
        ox = best.x + best.nx * EPS * 4;
        oy = best.y + best.ny * EPS * 4;
      } else if (best.type === 'prism') {
        const probeInside = pointInPolygon(ox + dx * EPS * 2, oy + dy * EPS * 2, best.prism.points);
        const iorGlass = (best.prism.ior || 1.52) + spec.iorOffset;
        const n1 = probeInside ? iorGlass : 1.0;
        const n2 = probeInside ? 1.0 : iorGlass;
        const res = refractRay(dx, dy, best.nx, best.ny, n1, n2);
        dx = res.dx; dy = res.dy;
        const side = res.tir ? 1 : -1;
        ox = best.x + side * best.nx * EPS * 4;
        oy = best.y + side * best.ny * EPS * 4;
      }
    }
    return { segments, hits };
  }

  function traceScene(scene) {
    const channels = scene.emitter.dispersive ? ['R', 'G', 'B'] : ['G'];
    const allSegments = [];
    const litTargets = new Set();
    for (const ch of channels) {
      const r = traceSpectralBeam(scene, ch);
      allSegments.push(...r.segments);
      for (const id of r.hits) litTargets.add(id);
    }
    const solved = (scene.targets || []).length > 0 && (scene.targets || []).every(t => litTargets.has(t.id));
    return { segments: allSegments, litTargets: Array.from(litTargets), solved };
  }

  function makePrism(cx, cy, size, angleRad, ior = 1.52) {
    const pts = [];
    for (let i = 0; i < 3; i++) {
      const a = angleRad + (i * 2 * Math.PI) / 3;
      pts.push([cx + Math.cos(a) * size, cy + Math.sin(a) * size]);
    }
    return { cx, cy, size, angle: angleRad, ior, points: pts };
  }

  function makeMirror(cx, cy, halfLen, angleRad) {
    const dx = Math.cos(angleRad) * halfLen, dy = Math.sin(angleRad) * halfLen;
    return { cx, cy, halfLen, angle: angleRad, x1: cx - dx, y1: cy - dy, x2: cx + dx, y2: cy + dy };
  }

  const LEVELS = [
    {
      name: '1. Reflection Basics',
      emitter: { x: 80, y: 240, angle: 0, dispersive: false },
      mirrors: [makeMirror(420, 240, 55, -Math.PI / 4)],
      prisms: [],
      walls: [{ x1: 300, y1: 80, x2: 300, y2: 190 }],
      targets: [{ id: 'T1', x: 420, y: 90, r: 18 }],
    },
    {
      name: '2. Chromatic Prism Split',
      emitter: { x: 70, y: 240, angle: 0, dispersive: true },
      mirrors: [],
      prisms: [makePrism(300, 240, 72, -Math.PI / 2, 1.56)],
      walls: [],
      targets: [
        { id: 'TR', x: 580, y: 318, r: 22, channel: 'R' },
        { id: 'TB', x: 550, y: 378, r: 22, channel: 'B' },
      ],
    },
    {
      name: '3. Total Internal Reflection Trap',
      emitter: { x: 80, y: 260, angle: 0, dispersive: false },
      mirrors: [makeMirror(540, 120, 55, -Math.PI / 4)],
      prisms: [makePrism(300, 240, 75, Math.PI / 6, 1.62)],
      walls: [{ x1: 420, y1: 200, x2: 420, y2: 420 }],
      targets: [{ id: 'T1', x: 640, y: 260, r: 20 }],
    },
  ];

  return { traceScene, traceSpectralBeam, refractRay, makePrism, makeMirror, LEVELS };
});
