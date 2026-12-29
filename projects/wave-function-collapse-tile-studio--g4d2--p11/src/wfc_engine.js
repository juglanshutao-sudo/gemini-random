'use strict';

// 4-socket tiles: [N, E, S, W] (0=grass, 1=road)
const TILES = [
  { id: 0, name: 'grass',  sockets: [0, 0, 0, 0], weight: 4 },
  { id: 1, name: 'road_h', sockets: [0, 1, 0, 1], weight: 2 },
  { id: 2, name: 'road_v', sockets: [1, 0, 1, 0], weight: 2 },
  { id: 3, name: 'turn_ne',sockets: [1, 1, 0, 0], weight: 1 },
  { id: 4, name: 'turn_se',sockets: [0, 1, 1, 0], weight: 1 },
  { id: 5, name: 'turn_sw',sockets: [0, 0, 1, 1], weight: 1 },
  { id: 6, name: 'turn_nw',sockets: [1, 0, 0, 1], weight: 1 },
  { id: 7, name: 'cross',  sockets: [1, 1, 1, 1], weight: 1 },
];

const OPP = [2, 3, 0, 1];
const DIRS = [[0, -1, 0], [1, 0, 1], [0, 1, 2], [-1, 0, 3]];

function mulberry32(seed) {
  let a = seed >>> 0;
  return function() {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function shannonEntropy(domain, tiles) {
  let sumW = 0, sumWLog = 0;
  for (const id of domain) {
    const w = tiles[id].weight;
    sumW += w;
    sumWLog += w * Math.log(w);
  }
  if (sumW <= 0) return -1;
  return Math.log(sumW) - sumWLog / sumW;
}

function solveWFC(width, height, seed = 1, maxRestarts = 20) {
  const rng = mulberry32(seed);
  for (let attempt = 0; attempt < maxRestarts; attempt++) {
    const cells = Array.from({ length: width * height }, () => TILES.map(t => t.id));
    let contradiction = false;

    function propagate(startIdx) {
      const queue = [startIdx];
      while (queue.length) {
        const idx = queue.pop();
        const x = idx % width, y = Math.floor(idx / width);
        const dom = cells[idx];
        for (const [dx, dy, dir] of DIRS) {
          const nx = x + dx, ny = y + dy;
          if (nx < 0 || nx >= width || ny < 0 || ny >= height) continue;
          const nIdx = ny * width + nx;
          const allowedSockets = new Set(dom.map(id => TILES[id].sockets[dir]));
          const prev = cells[nIdx];
          const next = prev.filter(id => allowedSockets.has(TILES[id].sockets[OPP[dir]]));
          if (next.length === 0) return false;
          if (next.length < prev.length) {
            cells[nIdx] = next;
            queue.push(nIdx);
          }
        }
      }
      return true;
    }

    while (true) {
      let bestIdx = -1, bestEnt = Infinity;
      for (let i = 0; i < cells.length; i++) {
        if (cells[i].length === 0) { contradiction = true; break; }
        if (cells[i].length > 1) {
          const ent = shannonEntropy(cells[i], TILES) + rng() * 1e-6;
          if (ent < bestEnt) { bestEnt = ent; bestIdx = i; }
        }
      }
      if (contradiction || bestIdx === -1) break;
      const dom = cells[bestIdx];
      const totalW = dom.reduce((s, id) => s + TILES[id].weight, 0);
      let r = rng() * totalW, pick = dom[dom.length - 1];
      for (const id of dom) { r -= TILES[id].weight; if (r <= 0) { pick = id; break; } }
      cells[bestIdx] = [pick];
      if (!propagate(bestIdx)) { contradiction = true; break; }
    }
    if (!contradiction) {
      return { success: true, attempts: attempt + 1, width, height, grid: cells.map(c => c[0]) };
    }
  }
  return { success: false, attempts: maxRestarts, width, height, grid: [] };
}

function verifyConsistency(res) {
  if (!res.success) return false;
  const { width, height, grid } = res;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const t = TILES[grid[y * width + x]];
      if (x + 1 < width && t.sockets[1] !== TILES[grid[y * width + x + 1]].sockets[3]) return false;
      if (y + 1 < height && t.sockets[2] !== TILES[grid[(y + 1) * width + x]].sockets[0]) return false;
    }
  }
  return true;
}

if (typeof module !== 'undefined') {
  module.exports = { TILES, solveWFC, verifyConsistency };
}
