'use strict';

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
    if (w > 0) {
      sumW += w;
      sumWLog += w * Math.log(w);
    }
  }
  if (sumW <= 0) return -1;
  return Math.log(sumW) - sumWLog / sumW;
}

function solveWFC(width, height, seed = 1, maxRestarts = 20, tiles = TILES) {
  if (!Number.isInteger(width) || width <= 0 || !Number.isInteger(height) || height <= 0) {
    return { success: false, attempts: 0, width, height, grid: [] };
  }
  const activeIds = tiles.filter(t => t.weight > 0).map(t => t.id);
  if (!activeIds.length) {
    return { success: false, attempts: 0, width, height, grid: [] };
  }
  const rng = mulberry32(seed);
  for (let attempt = 0; attempt < maxRestarts; attempt++) {
    const cells = Array.from({ length: width * height }, () => activeIds.slice());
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
          const allowedSockets = new Set(dom.map(id => tiles[id].sockets[dir]));
          const prev = cells[nIdx];
          const next = prev.filter(id => allowedSockets.has(tiles[id].sockets[OPP[dir]]));
          if (next.length === 0) return false;
          if (next.length < prev.length) { cells[nIdx] = next; queue.push(nIdx); }
        }
      }
      return true;
    }

    while (true) {
      let bestIdx = -1, bestEnt = Infinity;
      for (let i = 0; i < cells.length; i++) {
        if (cells[i].length === 0) { contradiction = true; break; }
        if (cells[i].length > 1) {
          const ent = shannonEntropy(cells[i], tiles) + rng() * 1e-6;
          if (ent < bestEnt) { bestEnt = ent; bestIdx = i; }
        }
      }
      if (contradiction || bestIdx === -1) break;
      const dom = cells[bestIdx];
      const totalW = dom.reduce((s, id) => s + tiles[id].weight, 0);
      let r = rng() * totalW, pick = dom[dom.length - 1];
      for (const id of dom) { r -= tiles[id].weight; if (r <= 0) { pick = id; break; } }
      cells[bestIdx] = [pick];
      if (!propagate(bestIdx)) { contradiction = true; break; }
    }
    if (!contradiction && cells.every(c => c.length === 1)) {
      return { success: true, attempts: attempt + 1, width, height, grid: cells.map(c => c[0]) };
    }
  }
  return { success: false, attempts: maxRestarts, width, height, grid: [] };
}

function verifyConsistency(res, tiles = TILES) {
  if (!res || !res.success) return false;
  const { width, height, grid } = res;
  if (!Number.isInteger(width) || width <= 0 || !Number.isInteger(height) || height <= 0) return false;
  if (!Array.isArray(grid) || grid.length !== width * height) return false;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const t = tiles[grid[y * width + x]];
      if (!t) return false;
      if (x + 1 < width) {
        const tr = tiles[grid[y * width + x + 1]];
        if (!tr || t.sockets[1] !== tr.sockets[3]) return false;
      }
      if (y + 1 < height) {
        const tb = tiles[grid[(y + 1) * width + x]];
        if (!tb || t.sockets[2] !== tb.sockets[0]) return false;
      }
    }
  }
  return true;
}

if (typeof module !== 'undefined') {
  module.exports = { TILES, solveWFC, verifyConsistency };
}
