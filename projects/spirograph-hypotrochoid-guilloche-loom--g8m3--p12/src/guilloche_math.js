// Parametric Hypotrochoid / Epitrochoid & Banknote Guilloche Rosette Engine
export function gcd(a, b) {
  a = Math.abs(Math.round(a));
  b = Math.abs(Math.round(b));
  while (b !== 0) { const t = b; b = a % b; a = t; }
  return a;
}

export function closedLoopRevolutions(R, r) {
  if (R <= 0 || r <= 0) throw new RangeError("R and r must be positive");
  const g = gcd(R, r);
  return Math.round(r / g);
}

export function symmetryOrder(R, r) {
  const g = gcd(R, r);
  return Math.round(R / g);
}

export function sampleTrochoid({ R = 120, r = 45, d = 55, mode = "hypotrochoid", samplesPerRev = 180, phase = 0, harmonicAmp = 0, harmonicFreq = 6 } = {}) {
  if (R <= 0 || r <= 0 || samplesPerRev < 8) throw new RangeError("Invalid trochoid parameters");
  const revs = closedLoopRevolutions(R, r);
  const totalSteps = revs * samplesPerRev;
  const pts = [];
  const sign = mode === "epitrochoid" ? 1 : -1;

  for (let i = 0; i <= totalSteps; i++) {
    const t = (2 * Math.PI * revs * i) / totalSteps;
    const k = (R + sign * r) / r;
    const env = 1 + harmonicAmp * Math.cos(harmonicFreq * t);
    const x = env * ((R + sign * r) * Math.cos(t + phase) - sign * d * Math.cos(k * t + phase));
    const y = env * ((R + sign * r) * Math.sin(t + phase) - d * Math.sin(k * t + phase));
    pts.push({ x, y });
  }
  return { points: pts, revolutions: revs, symmetry: symmetryOrder(R, r) };
}

export function buildGuillocheSVG(layers, { size = 600, background = "#0b1120" } = {}) {
  const cx = size / 2, cy = size / 2;
  const paths = layers.map((layer) => {
    const { points } = sampleTrochoid(layer);
    const dStr = points.map((p, idx) => `${idx === 0 ? "M" : "L"}${(cx + p.x).toFixed(2)},${(cy + p.y).toFixed(2)}`).join(" ") + " Z";
    return `<path d="${dStr}" fill="none" stroke="${layer.stroke || "#38bdf8"}" stroke-width="${layer.strokeWidth || 1.1}" stroke-opacity="${layer.opacity || 0.85}" />`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"><rect width="100%" height="100%" fill="${background}" />${paths.join("")}</svg>`;
}
