// Parametric Hypotrochoid / Epitrochoid & Banknote Guilloche Rosette Engine (V2)
export function gcd(a, b) {
  a = Math.abs(a);
  b = Math.abs(b);
  while (b !== 0) { const t = b; b = a % b; a = t; }
  return a;
}

function toExactIntegers(R, r) {
  // Scale rational decimals up to 4 decimal places so R/r ratio is exact
  const scale = 10000;
  const Ri = Math.round(R * scale);
  const ri = Math.round(r * scale);
  const g = gcd(Ri, ri);
  return { Rn: Ri / g, rn: ri / g };
}

export function closedLoopRevolutions(R, r) {
  if (!Number.isFinite(R) || !Number.isFinite(r) || R <= 0 || r <= 0) throw new RangeError("R and r must be positive finite numbers");
  const { rn } = toExactIntegers(R, r);
  return Math.min(rn, 500);
}

export function symmetryOrder(R, r) {
  if (!Number.isFinite(R) || !Number.isFinite(r) || R <= 0 || r <= 0) throw new RangeError("R and r must be positive finite numbers");
  return toExactIntegers(R, r).Rn;
}

export function sampleTrochoid({ R = 120, r = 45, d = 55, mode = "hypotrochoid", samplesPerRev = 180, phase = 0, harmonicAmp = 0, harmonicFreq = 6 } = {}) {
  if (!Number.isFinite(R) || !Number.isFinite(r) || R <= 0 || r <= 0 || samplesPerRev < 8) {
    throw new RangeError("Invalid trochoid parameters");
  }
  const revs = closedLoopRevolutions(R, r);
  const totalSteps = revs * samplesPerRev;
  const pts = [];
  const sign = mode === "epitrochoid" ? 1 : -1;
  const cosP = Math.cos(phase), sinP = Math.sin(phase);

  for (let i = 0; i <= totalSteps; i++) {
    const t = (2 * Math.PI * revs * i) / totalSteps;
    const k = (R + sign * r) / r;
    const env = 1 + harmonicAmp * Math.cos(harmonicFreq * t);
    const x0 = env * ((R + sign * r) * Math.cos(t) - sign * d * Math.cos(k * t));
    const y0 = env * ((R + sign * r) * Math.sin(t) - d * Math.sin(k * t));
    // Rigid rotation by phase
    pts.push({ x: x0 * cosP - y0 * sinP, y: x0 * sinP + y0 * cosP });
  }
  return { points: pts, revolutions: revs, symmetry: symmetryOrder(R, r) };
}

export function buildGuillocheSVG(layers, { size = 600, background = "#0b1120" } = {}) {
  const cx = size / 2, cy = size / 2;
  const paths = layers.map((layer) => {
    const { points } = sampleTrochoid(layer);
    const closed = Math.hypot(points[0].x - points[points.length - 1].x, points[0].y - points[points.length - 1].y) < 1e-3;
    const dStr = points.map((p, idx) => `${idx === 0 ? "M" : "L"}${(cx + p.x).toFixed(2)},${(cy + p.y).toFixed(2)}`).join(" ") + (closed ? " Z" : "");
    return `<path d="${dStr}" fill="none" stroke="${layer.stroke ?? "#38bdf8"}" stroke-width="${layer.strokeWidth ?? 1.1}" stroke-opacity="${layer.opacity ?? 0.85}" />`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"><rect width="100%" height="100%" fill="${background}" />${paths.join("")}</svg>`;
}
