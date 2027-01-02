// Isometric Voxel Boolean CSG + auto-fitted painter's-order SVG exporter (V2)

function sanitizeColor(c) {
  return String(c ?? "#3b82f6").replace(/[^#a-zA-Z0-9(),.% -]/g, "") || "#3b82f6";
}

export class VoxelGrid {
  constructor(voxels = []) {
    this.map = new Map();
    for (const v of voxels) this.set(v.x, v.y, v.z, v.color ?? "#3b82f6");
  }
  static key(x, y, z) { return `${x},${y},${z}`; }
  set(x, y, z, color = "#3b82f6") {
    if (!Number.isInteger(x) || !Number.isInteger(y) || !Number.isInteger(z)) {
      throw new Error("Voxel coordinates must be integers");
    }
    this.map.set(VoxelGrid.key(x, y, z), { x, y, z, color: sanitizeColor(color) });
  }
  has(x, y, z) { return this.map.has(VoxelGrid.key(x, y, z)); }
  size() { return this.map.size; }
  static box(x0, y0, z0, w, h, d, color = "#3b82f6") {
    if (![x0, y0, z0, w, h, d].every(Number.isInteger) || w < 0 || h < 0 || d < 0) {
      throw new Error("Box origin/dimensions must be integers with non-negative w, h, d");
    }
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

export function isoProject(x, y, z, tile = 20) {
  return [(x - z) * tile * 0.8660254, (x + z) * tile * 0.5 - y * tile];
}

export function exportIsometricSVG(grid, { tile = 20, padding = 16 } = {}) {
  const voxels = [...grid.map.values()].sort((a, b) => (a.x + a.z + a.y) - (b.x + b.z + b.y) || a.y - b.y);
  const faces = [];
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  const track = pts => {
    for (const [px, py] of pts) {
      if (px < minX) minX = px; if (px > maxX) maxX = px;
      if (py < minY) minY = py; if (py > maxY) maxY = py;
    }
    return pts;
  };
  for (const { x, y, z, color } of voxels) {
    if (!grid.has(x, y + 1, z))
      faces.push([track([isoProject(x, y+1, z, tile), isoProject(x+1, y+1, z, tile), isoProject(x+1, y+1, z+1, tile), isoProject(x, y+1, z+1, tile)]), color, "1.0"]);
    if (!grid.has(x, y, z + 1))
      faces.push([track([isoProject(x, y, z+1, tile), isoProject(x+1, y, z+1, tile), isoProject(x+1, y+1, z+1, tile), isoProject(x, y+1, z+1, tile)]), color, "0.72"]);
    if (!grid.has(x + 1, y, z))
      faces.push([track([isoProject(x+1, y, z, tile), isoProject(x+1, y, z+1, tile), isoProject(x+1, y+1, z+1, tile), isoProject(x+1, y+1, z, tile)]), color, "0.52"]);
  }
  if (!faces.length) return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"></svg>`;
  const vx = (minX - padding).toFixed(1), vy = (minY - padding).toFixed(1);
  const vw = (maxX - minX + 2 * padding).toFixed(1), vh = (maxY - minY + 2 * padding).toFixed(1);
  const polys = faces.map(([pts, color, op]) =>
    `<polygon points="${pts.map(([px, py]) => `${px.toFixed(1)},${py.toFixed(1)}`).join(" ")}" fill="${color}" fill-opacity="${op}" stroke="#0f172a" stroke-width="0.8"/>`
  ).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vx} ${vy} ${vw} ${vh}" width="${vw}" height="${vh}"><rect x="${vx}" y="${vy}" width="${vw}" height="${vh}" fill="#0f172a"/>${polys}</svg>`;
}
