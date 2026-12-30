// 2D Geometric Optics Ray Engine (V2): Arbitrary-Orientation Thin Lens, Snell's Law, TIR & Cauchy Dispersion
export function cauchyIndex(wavelengthNm, A = 1.5046, B = 4200) {
  if (!(wavelengthNm > 0)) throw new RangeError("wavelengthNm must be positive");
  return A + B / (wavelengthNm * wavelengthNm);
}

export function normalize(dx, dy) {
  const len = Math.hypot(dx, dy);
  if (len === 0) throw new RangeError("Zero-length direction vector");
  return { dx: dx / len, dy: dy / len };
}

export function reflectRay(dx, dy, nx, ny) {
  const d = normalize(dx, dy);
  const n = normalize(nx, ny);
  const dot = d.dx * n.dx + d.dy * n.dy;
  return normalize(d.dx - 2 * dot * n.dx, d.dy - 2 * dot * n.dy);
}

export function refractRay(dx, dy, nx, ny, n1, n2) {
  if (!(n1 > 0 && n2 > 0)) throw new RangeError("Refractive indices must be positive");
  const d = normalize(dx, dy);
  let n = normalize(nx, ny);
  let cosI = -(d.dx * n.dx + d.dy * n.dy);
  if (cosI < 0) {
    n = { dx: -n.dx, dy: -n.dy };
    cosI = -cosI;
  }
  const eta = n1 / n2;
  const sin2T = eta * eta * Math.max(0, 1 - cosI * cosI);
  if (sin2T > 1.0) {
    const refl = reflectRay(d.dx, d.dy, n.dx, n.dy);
    return { ...refl, tir: true };
  }
  const cosT = Math.sqrt(1 - sin2T);
  const rx = eta * d.dx + (eta * cosI - cosT) * n.dx;
  const ry = eta * d.dy + (eta * cosI - cosT) * n.dy;
  return { ...normalize(rx, ry), tir: false };
}

export function intersectSegment(ox, oy, dx, dy, x1, y1, x2, y2) {
  const sx = x2 - x1;
  const sy = y2 - y1;
  const denom = dx * sy - dy * sx;
  if (Math.abs(denom) < 1e-10) return null;
  const qpx = x1 - ox;
  const qpy = y1 - oy;
  const t = (qpx * sy - qpy * sx) / denom;
  const u = (qpx * dy - qpy * dx) / denom;
  if (t > 1e-5 && u >= 0 && u <= 1) {
    return { t, u, x: ox + t * dx, y: oy + t * dy };
  }
  return null;
}

export function thinLensDeflect(ray, lens) {
  if (!Number.isFinite(lens.f) || lens.f === 0) {
    throw new RangeError("Focal length f must be finite and non-zero");
  }
  // Unit tangent along lens plane (default vertical: tx=0, ty=1)
  const tVec = (lens.tx !== undefined && lens.ty !== undefined)
    ? normalize(lens.tx, lens.ty)
    : { dx: 0, dy: 1 };
  const tx = tVec.dx;
  const ty = tVec.dy;
  // Unit normal perpendicular to lens plane, oriented along incoming ray propagation
  let nx = ty;
  let ny = -tx;
  const d = normalize(ray.dx, ray.dy);
  let vN = d.dx * nx + d.dy * ny;
  if (vN < 0) {
    nx = -nx;
    ny = -ny;
    vN = -vN;
  }
  const vT = d.dx * tx + d.dy * ty;
  const h = (ray.x - lens.x) * tx + (ray.y - lens.y) * ty;
  const slopeIn = vT / Math.max(vN, 1e-9);
  const slopeOut = slopeIn - h / lens.f;
  return normalize(nx + slopeOut * tx, ny + slopeOut * ty);
}

export function traceScene(rayIn, elements, maxBounces = 8) {
  const points = [{ x: rayIn.x, y: rayIn.y }];
  let cur = { x: rayIn.x, y: rayIn.y, ...normalize(rayIn.dx, rayIn.dy) };
  const wavelength = rayIn.wavelengthNm || 550;

  for (let b = 0; b < maxBounces; b++) {
    let best = null;
    for (const el of elements) {
      const hit = intersectSegment(cur.x, cur.y, cur.dx, cur.dy, el.x1, el.y1, el.x2, el.y2);
      if (hit && (!best || hit.t < best.hit.t)) {
        best = { hit, el };
      }
    }
    if (!best) {
      points.push({ x: cur.x + cur.dx * 800, y: cur.y + cur.dy * 800 });
      break;
    }
    const { hit, el } = best;
    points.push({ x: hit.x, y: hit.y });
    if (el.type === "mirror") {
      const nx = -(el.y2 - el.y1);
      const ny = el.x2 - el.x1;
      const r = reflectRay(cur.dx, cur.dy, nx, ny);
      cur = { x: hit.x, y: hit.y, ...r };
    } else if (el.type === "thin_lens") {
      if (!Number.isFinite(el.f) || el.f === 0) {
        throw new RangeError("Focal length f must be finite and non-zero");
      }
      const cx = 0.5 * (el.x1 + el.x2);
      const cy = 0.5 * (el.y1 + el.y2);
      const nLam = el.dispersive ? cauchyIndex(wavelength) : 1.52;
      if (Math.abs(nLam - 1) < 1e-12) {
        throw new RangeError("Refractive index cannot equal 1.0 for dispersive thin lens");
      }
      const nRef = 1.52;
      const fEff = el.f * ((nRef - 1) / (nLam - 1));
      const r = thinLensDeflect(
        { x: hit.x, y: hit.y, dx: cur.dx, dy: cur.dy },
        { x: cx, y: cy, f: fEff, tx: el.x2 - el.x1, ty: el.y2 - el.y1 }
      );
      cur = { x: hit.x, y: hit.y, ...r };
    } else if (el.type === "glass_interface") {
      const nx = -(el.y2 - el.y1);
      const ny = el.x2 - el.x1;
      const nGlass = el.n || cauchyIndex(wavelength);
      const entering = cur.dx * nx + cur.dy * ny < 0;
      const r = refractRay(cur.dx, cur.dy, nx, ny, entering ? 1.0 : nGlass, entering ? nGlass : 1.0);
      cur = { x: hit.x, y: hit.y, dx: r.dx, dy: r.dy };
    } else {
      break;
    }
  }
  return points;
}
