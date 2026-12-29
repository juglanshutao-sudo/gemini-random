'use strict';

const PRESETS = {
  fern: { axiom: 'X', rules: { X: 'F+[[X]-X]-F[-FX]+X', F: 'FF' }, angle: 25, iterations: 4 },
  bush: { axiom: 'F', rules: { F: 'FF+[+F-F-F]-[-F+F+F]' }, angle: 22.5, iterations: 3 },
  dragon: { axiom: 'FX', rules: { X: 'X+YF+', Y: '-FX-Y' }, angle: 90, iterations: 8 },
};

function rewriteLSystem(axiom, rules, iterations, maxLen = 100000) {
  if (!Number.isInteger(iterations) || iterations < 0) throw new RangeError('iterations must be integer >= 0');
  if (!Number.isInteger(maxLen) || maxLen < 0) throw new RangeError('maxLen must be integer >= 0');
  let cur = axiom.slice(0, maxLen);
  for (let i = 0; i < iterations; i++) {
    let next = '';
    for (let j = 0; j < cur.length; j++) {
      const ch = cur[j];
      const rep = Object.prototype.hasOwnProperty.call(rules, ch) ? rules[ch] : ch;
      if (next.length + rep.length > maxLen) {
        return next;  // Stop cleanly at symbol boundary without splitting brackets mid-rule
      }
      next += rep;
    }
    cur = next;
  }
  return cur;
}

function turtleSegments(str, angleDeg = 25, stepLen = 8) {
  const rad = (angleDeg * Math.PI) / 180;
  let x = 0, y = 0, heading = -Math.PI / 2, depth = 0;
  const stack = [];
  const segments = [];
  for (const ch of str) {
    if (ch === 'F' || ch === 'G') {
      const nx = x + Math.cos(heading) * stepLen;
      const ny = y + Math.sin(heading) * stepLen;
      segments.push({ x1: x, y1: y, x2: nx, y2: ny, depth });
      x = nx; y = ny;
    } else if (ch === '+') {
      heading += rad;
    } else if (ch === '-') {
      heading -= rad;
    } else if (ch === '[') {
      stack.push({ x, y, heading, depth });
      depth++;
    } else if (ch === ']') {
      if (!stack.length) throw new SyntaxError('Unmatched closing bracket ] in L-system string');
      const s = stack.pop();
      x = s.x; y = s.y; heading = s.heading; depth = s.depth;
    }
  }
  return segments;
}

function toSVG(segments, pad = 16) {
  if (!segments.length) return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"></svg>';
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const s of segments) {
    minX = Math.min(minX, s.x1, s.x2); maxX = Math.max(maxX, s.x1, s.x2);
    minY = Math.min(minY, s.y1, s.y2); maxY = Math.max(maxY, s.y1, s.y2);
  }
  const w = (maxX - minX) + 2 * pad, h = (maxY - minY) + 2 * pad;
  const lines = segments.map(s => `<line x1="${s.x1.toFixed(1)}" y1="${s.y1.toFixed(1)}" x2="${s.x2.toFixed(1)}" y2="${s.y2.toFixed(1)}" stroke="#34d399" stroke-width="${Math.max(0.6, 2.2 - s.depth * 0.25).toFixed(2)}"/>`).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${(minX - pad).toFixed(1)} ${(minY - pad).toFixed(1)} ${w.toFixed(1)} ${h.toFixed(1)}">${lines}</svg>`;
}

if (typeof module !== 'undefined') {
  module.exports = { PRESETS, rewriteLSystem, turtleSegments, toSVG };
}
