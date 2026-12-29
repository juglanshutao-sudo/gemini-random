// P13: OKLCH Perceptually Uniform Palette Ramp + WCAG 2.1 & Signed APCA (0.0.98G-4g) Contrast Engine
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.OklchStudio = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  function linearToSrgb(c) {
    return c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(Math.max(0, c), 1 / 2.4) - 0.055;
  }

  function srgbToLinear(c) {
    return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  }

  function oklchToLinearSrgb(L, C, Hdeg) {
    const hRad = (Hdeg * Math.PI) / 180;
    const a = C * Math.cos(hRad);
    const b = C * Math.sin(hRad);

    const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
    const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
    const s_ = L - 0.0894841775 * a - 1.2914855480 * b;

    const l = l_ * l_ * l_;
    const m = m_ * m_ * m_;
    const s = s_ * s_ * s_;

    const r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s;
    const g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s;
    const bl = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s;
    return [r, g, bl];
  }

  function inSrgbGamut(rgbLin) {
    return rgbLin[0] >= -1e-6 && rgbLin[0] <= 1 + 1e-6 &&
           rgbLin[1] >= -1e-6 && rgbLin[1] <= 1 + 1e-6 &&
           rgbLin[2] >= -1e-6 && rgbLin[2] <= 1 + 1e-6;
  }

  function oklchToSrgbMapped(L, C, Hdeg) {
    const rawLin = oklchToLinearSrgb(L, C, Hdeg);
    const outOfGamut = !inSrgbGamut(rawLin);
    let mappedC = C;
    let lin = rawLin;
    if (outOfGamut) {
      // Binary-search chroma reduction preserving L and H (CSS Color 4 gamut mapping)
      let lo = 0, hi = C;
      for (let i = 0; i < 18; i++) {
        const mid = 0.5 * (lo + hi);
        const cand = oklchToLinearSrgb(L, mid, Hdeg);
        if (inSrgbGamut(cand)) lo = mid;
        else hi = mid;
      }
      mappedC = lo;
      lin = oklchToLinearSrgb(L, mappedC, Hdeg);
    }
    const srgb = lin.map(v => Math.round(Math.min(1, Math.max(0, linearToSrgb(v))) * 255));
    const hex = '#' + srgb.map(v => v.toString(16).padStart(2, '0')).join('');
    return { L, C, H: Hdeg, mappedC, outOfGamut, srgb, hex };
  }

  function relativeLuminanceWCAG(srgb) {
    const [r, g, b] = srgb.map(v => srgbToLinear(v / 255));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }

  function wcagContrast(fgSrgb, bgSrgb) {
    const l1 = relativeLuminanceWCAG(fgSrgb);
    const l2 = relativeLuminanceWCAG(bgSrgb);
    const hi = Math.max(l1, l2), lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  }

  /**
   * APCA 0.0.98G-4g signed lightness contrast Lc (dark-on-light positive, light-on-dark negative).
   */
  function apcaContrast(fgSrgb, bgSrgb) {
    const norm = v => Math.pow(v / 255, 2.4);
    let Ytxt = 0.2126729 * norm(fgSrgb[0]) + 0.7151522 * norm(fgSrgb[1]) + 0.0721750 * norm(fgSrgb[2]);
    let Ybg = 0.2126729 * norm(bgSrgb[0]) + 0.7151522 * norm(bgSrgb[1]) + 0.0721750 * norm(bgSrgb[2]);

    const blkThrs = 0.022, blkClmp = 1.414;
    if (Ytxt < blkThrs) Ytxt += Math.pow(blkThrs - Ytxt, blkClmp);
    if (Ybg < blkThrs) Ybg += Math.pow(blkThrs - Ybg, blkClmp);

    if (Math.abs(Ybg - Ytxt) < 0.0005) return 0.0;

    let Sapc;
    if (Ybg > Ytxt) {
      // Dark text on light background (positive polarity)
      Sapc = (Math.pow(Ybg, 0.56) - Math.pow(Ytxt, 0.57)) * 1.14;
      return Sapc < 0.1 ? 0.0 : (Sapc - 0.027) * 100.0;
    } else {
      // Light text on dark background (negative polarity)
      Sapc = (Math.pow(Ybg, 0.65) - Math.pow(Ytxt, 0.62)) * 1.14;
      return Sapc > -0.1 ? 0.0 : (Sapc + 0.027) * 100.0;
    }
  }

  function generateRamp(hueDeg, peakChroma = 0.16, steps = [97, 92, 84, 74, 63, 52, 42, 32, 22, 14]) {
    return steps.map((lPct, idx) => {
      const L = lPct / 100;
      // Taper chroma naturally at extremes
      const env = Math.sin(Math.PI * Math.min(1, Math.max(0, L)));
      const C = peakChroma * (0.25 + 0.75 * env);
      const swatch = oklchToSrgbMapped(L, C, hueDeg);
      return { token: `${(idx + 1) * 100}`, ...swatch };
    });
  }

  function exportCssTokens(name, ramp) {
    const lines = [`:root {`];
    for (const s of ramp) {
      lines.push(`  --${name}-${s.token}: ${s.hex}; /* oklch(${(s.L * 100).toFixed(1)}% ${s.mappedC.toFixed(3)} ${s.H.toFixed(0)})${s.outOfGamut ? ' [chroma-mapped]' : ''} */`);
    }
    lines.push('}');
    return lines.join('\n');
  }

  return { oklchToSrgbMapped, wcagContrast, apcaContrast, generateRamp, exportCssTokens };
});
