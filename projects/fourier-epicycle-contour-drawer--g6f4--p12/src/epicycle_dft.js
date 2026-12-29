// Complex DFT Epicycle Decomposition & Closed/Open Arc-Length Resampler (V2)
function resampleContour(points, nSamples, closed = true) {
  if (!Array.isArray(points) || points.length < 2 || !Number.isInteger(nSamples) || nSamples < 2) {
    throw new RangeError("Need >=2 points and integer nSamples >=2");
  }
  const pts = closed ? [...points, points[0]] : points;
  const dists = [0];
  for (let i = 1; i < pts.length; i++) {
    dists.push(dists[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y));
  }
  const total = dists[dists.length - 1];
  if (total === 0) return Array.from({ length: nSamples }, () => ({ x: points[0].x, y: points[0].y }));
  const out = [];
  for (let k = 0; k < nSamples; k++) {
    const target = (k / (closed ? nSamples : nSamples - 1)) * total;
    let idx = 0;
    while (idx < dists.length - 2 && dists[idx + 1] < target) idx++;
    const seg = (dists[idx + 1] - dists[idx]) || 1;
    const t = (target - dists[idx]) / seg;
    out.push({
      x: pts[idx].x + t * (pts[idx + 1].x - pts[idx].x),
      y: pts[idx].y + t * (pts[idx + 1].y - pts[idx].y),
    });
  }
  return out;
}

function complexDFT(points) {
  if (!Array.isArray(points) || points.length === 0) throw new RangeError("points must be non-empty");
  const N = points.length;
  const coeffs = [];
  for (let k = 0; k < N; k++) {
    let re = 0, im = 0;
    const freq = k <= N / 2 ? k : k - N;
    for (let n = 0; n < N; n++) {
      const phi = (2 * Math.PI * freq * n) / N;
      const cosP = Math.cos(phi), sinP = Math.sin(phi);
      re += points[n].x * cosP + points[n].y * sinP;
      im += points[n].y * cosP - points[n].x * sinP;
    }
    re /= N; im /= N;
    coeffs.push({ freq, re, im, amp: Math.hypot(re, im), phase: Math.atan2(im, re) });
  }
  coeffs.sort((a, b) => b.amp - a.amp);
  return coeffs;
}

function reconstructPoint(coeffs, tNorm, maxHarmonics = coeffs.length) {
  if (!Array.isArray(coeffs) || coeffs.length === 0) throw new RangeError("coeffs must be non-empty");
  if (!Number.isFinite(tNorm) || maxHarmonics <= 0) throw new RangeError("invalid tNorm or maxHarmonics");
  let x = 0, y = 0;
  const limit = Math.min(maxHarmonics, coeffs.length);
  for (let i = 0; i < limit; i++) {
    const c = coeffs[i];
    const angle = 2 * Math.PI * c.freq * tNorm + c.phase;
    x += c.amp * Math.cos(angle);
    y += c.amp * Math.sin(angle);
  }
  return { x, y };
}

if (typeof module !== "undefined") module.exports = { resampleContour, complexDFT, reconstructPoint };
