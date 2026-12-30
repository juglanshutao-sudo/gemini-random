/**
 * Multi-Scale Winged / Quarter-Circle Truchet Tile Generator & Sanitized SVG Export (V2: exact arc sweep flags)
 */
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function generateMultiscaleTiles({ size = 480, maxDepth = 2, splitProb = 0.45, seed = 42 } = {}) {
  if (!Number.isFinite(size) || !(size > 0) || !Number.isInteger(maxDepth) || maxDepth < 0 || maxDepth > 5) {
    throw new Error("Invalid size or maxDepth");
  }
  if (!Number.isFinite(splitProb) || splitProb < 0 || splitProb > 1) {
    throw new Error("splitProb must be in [0, 1]");
  }
  const rng = mulberry32(seed);
  const tiles = [];
  function subdivide(x, y, s, depth) {
    if (depth < maxDepth && (depth === 0 || rng() < splitProb)) {
      const h = s / 2;
      subdivide(x, y, h, depth + 1);
      subdivide(x + h, y, h, depth + 1);
      subdivide(x, y + h, h, depth + 1);
      subdivide(x + h, y + h, h, depth + 1);
    } else {
      tiles.push({ x, y, s, depth, orientation: rng() < 0.5 ? 0 : 1 });
    }
  }
  subdivide(0, 0, size, 0);
  return tiles;
}

function sanitizeColor(c, fallback) {
  return /^#[0-9a-fA-F]{3,8}$/.test(String(c || "")) ? c : fallback;
}

export function tilesToSvg(tiles, { size = 480, bg = "#0f172a", stroke = "#38bdf8", accent = "#f472b6" } = {}) {
  if (!Number.isFinite(size) || !(size > 0)) throw new Error("size must be positive");
  const safeBg = sanitizeColor(bg, "#0f172a");
  const safeStroke = sanitizeColor(stroke, "#38bdf8");
  const safeAccent = sanitizeColor(accent, "#f472b6");
  const paths = [];
  for (const t of tiles) {
    const r = t.s / 2;
    const sw = Math.max(1.5, t.s * 0.14);
    const col = t.depth % 2 === 0 ? safeStroke : safeAccent;
    if (t.orientation === 0) {
      // Top-left around (x, y): CCW (sweep=0); Bottom-right around (x+s, y+s): CW (sweep=1)
      paths.push(`<path d="M ${t.x} ${t.y + r} A ${r} ${r} 0 0 0 ${t.x + r} ${t.y}" fill="none" stroke="${col}" stroke-width="${sw.toFixed(2)}" stroke-linecap="round"/>`);
      paths.push(`<path d="M ${t.x + r} ${t.y + t.s} A ${r} ${r} 0 0 1 ${t.x + t.s} ${t.y + r}" fill="none" stroke="${col}" stroke-width="${sw.toFixed(2)}" stroke-linecap="round"/>`);
    } else {
      // Top-right around (x+s, y): CCW (sweep=0); Bottom-left around (x, y+s): CW (sweep=1)
      paths.push(`<path d="M ${t.x + r} ${t.y} A ${r} ${r} 0 0 0 ${t.x + t.s} ${t.y + r}" fill="none" stroke="${col}" stroke-width="${sw.toFixed(2)}" stroke-linecap="round"/>`);
      paths.push(`<path d="M ${t.x} ${t.y + r} A ${r} ${r} 0 0 1 ${t.x + r} ${t.y + t.s}" fill="none" stroke="${col}" stroke-width="${sw.toFixed(2)}" stroke-linecap="round"/>`);
    }
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}"><rect width="100%" height="100%" fill="${safeBg}"/>${paths.join("")}</svg>`;
}
