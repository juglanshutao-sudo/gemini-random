// Isometric Voxel Boolean CSG (union, subtract, intersect) + painter's-order SVG exporter

export class VoxelGrid {
  constructor(voxels = []) {
    this.map = new Map();
    for (const v of voxels) this.set(v.x, v.y, v.z, v.color ?? "#3b82f6");
  }
  static key(x, y, z) { return `${x},${y},${z}`; }
  set(x, y, z, color = "#3b82f6") {
    this.map.set(VoxelGrid.key(x, y, z), { x, y, z, color });
  }
  has(x, y, z) { return this.map.has(VoxelGrid.key(x, y, z)); }
  size() { return this.map.size; }
  static box(x0, y0, z0, w, h, d, color = "#3b82f6") {
    const g = new VoxelGrid();
    for (let x = x0; x < x0 + w; x++)
      for (let y = y0; y < y0 + h; y++)
        for (let z = z0; z < z0 + d; z++)
          g.set(x, y, z, color);
    return g;
  }
  union(other) {
    const out = new VoxelGrid([...this.map.values()]);
    for (const v of other.map.values()) out.set(v.x, v.y, v.z, v.color);
    return out;
  }
  subtract(other) {
    const out = new VoxelGrid();
    for (const [k, v] of this.map.entries()) if (!other.map.has(k)) out.map.set(k, v);
    return out;
  }
  intersect(other) {
    const out = new VoxelGrid();
    for (const [k, v] of this.map.entries()) if (other.map.has(k)) out.map.set(k, v);
    return out;
  }
}

export function isoProject(x, y, z, tile = 20, ox = 200, oy = 180) {
  const sx = ox + (x - z) * tile * 0.8660254;
  const sy = oy + (x + z) * tile * 0.5 - y * tile;
  return [sx, sy];
}

export function exportIsometricSVG(grid, { tile = 20, width = 420, height = 340 } = {}) {
  const ox = width / 2, oy = height * 0.58;
  // Back-to-front painter's order: ascending (x + z + y)
  const voxels = [...grid.map.values()].sort((a, b) => (a.x + a.z + a.y) - (b.x + b.z + b.y) || a.y - b.y);
  const polys = [];
  const pStr = pts => pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

  for (const { x, y, z, color } of voxels) {
    // Hidden-face culling for the 3 visible isometric faces (+y top, +z left, +x right)
    if (!grid.has(x, y + 1, z)) {
      const top = [isoProject(x, y + 1, z, tile, ox, oy), isoProject(x + 1, y + 1, z, tile, ox, oy), isoProject(x + 1, y + 1, z + 1, tile, ox, oy), isoProject(x, y + 1, z + 1, tile, ox, oy)];
      polys.push(`<polygon points="${pStr(top)}" fill="${color}" fill-opacity="1.0" stroke="#0f172a" stroke-width="0.8"/>`);
    }
    if (!grid.has(x, y, z + 1)) {
      const left = [isoProject(x, y, z + 1, tile, ox, oy), isoProject(x + 1, y, z + 1, tile, ox, oy), isoProject(x + 1, y + 1, z + 1, tile, ox, oy), isoProject(x, y + 1, z + 1, tile, ox, oy)];
      polys.push(`<polygon points="${pStr(left)}" fill="${color}" fill-opacity="0.72" stroke="#0f172a" stroke-width="0.8"/>`);
    }
    if (!grid.has(x + 1, y, z)) {
      const right = [isoProject(x + 1, y, z, tile, ox, oy), isoProject(x + 1, y, z + 1, tile, ox, oy), isoProject(x + 1, y + 1, z + 1, tile, ox, oy), isoProject(x + 1, y + 1, z, tile, ox, oy)];
      polys.push(`<polygon points="${pStr(right)}" fill="${color}" fill-opacity="0.52" stroke="#0f172a" stroke-width="0.8"/>`);
    }
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}"><rect width="100%" height="100%" fill="#0f172a"/>${polys.join("")}</svg>`;
}
