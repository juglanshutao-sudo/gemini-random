// Complex DFT Epicycle Decomposition & Uniform Arc-Length Resampler
function resampleContour(points, nSamples) {
  if (points.length < 2 || nSamples < 2) throw new RangeError("Need >=2 points and nSamples >=2");
  const dists = [0];
  for (let i = 1; i < points.length; i++) {
    const dx = points[i].x - points[i - 1].x;
    const dy = points[i].y - points[i - 1].y;
    dists.push(dists[i - 1] + Math.hypot(dx, dy));
  }
  const total = dists[dists.length - 1] || 1;
  const out = [];
  for (let k = 0; k < nSamples; k++) {
    const target = (k / nSamples) * total;
    let idx = 0;
    while (idx < dists.length - 2 && dists[idx + 1] < target) idx++;
    const seg = (dists[idx + 1] - dists[idx]) || 1;
    const t = (target - dists[idx]) / seg;
    out.push({
      x: points[idx].x + t * (points[idx + 1].x - points[idx].x),
      y: points[idx].y + t * (points[idx + 1].y - points[idx].y),
    });
  }
  return out;
}

function complexDFT(points) {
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
