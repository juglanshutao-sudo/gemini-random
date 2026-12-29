'use strict';

class MinHeap {
  constructor() { this.a = []; }
  push(item) {
    this.a.push(item);
    let i = this.a.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (this.a[p].f <= this.a[i].f) break;
      [this.a[p], this.a[i]] = [this.a[i], this.a[p]];
      i = p;
    }
  }
  pop() {
    if (!this.a.length) return null;
    const top = this.a[0];
    const last = this.a.pop();
    if (this.a.length) {
      this.a[0] = last;
      let i = 0;
      while (true) {
        let s = i, l = 2 * i + 1, r = 2 * i + 2;
        if (l < this.a.length && this.a[l].f < this.a[s].f) s = l;
        if (r < this.a.length && this.a[r].f < this.a[s].f) s = r;
        if (s === i) break;
        [this.a[s], this.a[i]] = [this.a[i], this.a[s]];
        i = s;
      }
    }
    return top;
  }
  get size() { return this.a.length; }
}

function octile(ax, ay, bx, by) {
  const dx = Math.abs(ax - bx), dy = Math.abs(ay - by);
  return Math.max(dx, dy) + (Math.SQRT2 - 1) * Math.min(dx, dy);
}

function isWalkable(grid, x, y) {
  return y >= 0 && y < grid.length && x >= 0 && x < grid[0].length && grid[y][x] === 0;
}

function searchGrid(grid, start, goal, algo = 'astar', weight = 1.0) {
  const H = grid.length, W = grid[0].length;
  const key = (x, y) => y * W + x;
  const gScore = new Float64Array(W * H).fill(Infinity);
  const parent = new Int32Array(W * H).fill(-1);
  const closed = new Uint8Array(W * H);
  const open = new MinHeap();
  const sKey = key(start[0], start[1]);
  const gKey = key(goal[0], goal[1]);
  gScore[sKey] = 0;
  const hScale = algo === 'dijkstra' ? 0 : (algo === 'weighted' ? weight : 1.0);
  open.push({ x: start[0], y: start[1], f: hScale * octile(start[0], start[1], goal[0], goal[1]) });

  let expanded = 0;
  const visitedOrder = [];

  function jump(x, y, dx, dy) {
    let nx = x + dx, ny = y + dy;
    while (isWalkable(grid, nx, ny)) {
      if (nx === goal[0] && ny === goal[1]) return [nx, ny];
      if (dx !== 0 && dy !== 0) {
        if ((!isWalkable(grid, nx - dx, ny) && isWalkable(grid, nx - dx, ny + dy)) ||
            (!isWalkable(grid, nx, ny - dy) && isWalkable(grid, nx + dx, ny - dy))) {
          return [nx, ny];
        }
        if (jump(nx, ny, dx, 0) || jump(nx, ny, 0, dy)) return [nx, ny];
      } else if (dx !== 0) {
        if ((!isWalkable(grid, nx, ny - 1) && isWalkable(grid, nx + dx, ny - 1)) ||
            (!isWalkable(grid, nx, ny + 1) && isWalkable(grid, nx + dx, ny + 1))) {
          return [nx, ny];
        }
      } else {
        if ((!isWalkable(grid, nx - 1, ny) && isWalkable(grid, nx - 1, ny + dy)) ||
            (!isWalkable(grid, nx + 1, ny) && isWalkable(grid, nx + 1, ny + dy))) {
          return [nx, ny];
        }
      }
      nx += dx;
      ny += dy;
    }
    return null;
  }

  const dirs = [[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[-1,1],[1,-1],[1,1]];

  while (open.size > 0) {
    const cur = open.pop();
    const ck = key(cur.x, cur.y);
    if (closed[ck]) continue;
    closed[ck] = 1;
    expanded++;
    visitedOrder.push([cur.x, cur.y]);
    if (ck === gKey) {
      const path = [];
      let p = ck;
      while (p !== -1) {
        path.push([p % W, Math.floor(p / W)]);
        p = parent[p];
      }
      path.reverse();
      return { found: true, path, cost: gScore[gKey], expanded, visitedOrder };
    }
    if (algo === 'jps') {
      for (const [dx, dy] of dirs) {
        const jp = jump(cur.x, cur.y, dx, dy);
        if (!jp) continue;
        const [jx, jy] = jp;
        const jk = key(jx, jy);
        if (closed[jk]) continue;
        const ng = gScore[ck] + octile(cur.x, cur.y, jx, jy);
        if (ng < gScore[jk]) {
          gScore[jk] = ng;
          parent[jk] = ck;
          open.push({ x: jx, y: jy, f: ng + octile(jx, jy, goal[0], goal[1]) });
        }
      }
    } else {
      for (const [dx, dy] of dirs) {
        const nx = cur.x + dx, ny = cur.y + dy;
        if (!isWalkable(grid, nx, ny)) continue;
        const nk = key(nx, ny);
        if (closed[nk]) continue;
        const stepCost = (dx !== 0 && dy !== 0) ? Math.SQRT2 : 1.0;
        const ng = gScore[ck] + stepCost;
        if (ng < gScore[nk]) {
          gScore[nk] = ng;
          parent[nk] = ck;
          open.push({ x: nx, y: ny, f: ng + hScale * octile(nx, ny, goal[0], goal[1]) });
        }
      }
    }
  }
  return { found: false, path: [], cost: Infinity, expanded, visitedOrder };
}

if (typeof module !== 'undefined') {
  module.exports = { searchGrid, octile };
}
