import assert from "node:assert/strict";
import { VoxelGrid, exportIsometricSVG } from "../src/voxel_iso.js";

const a = VoxelGrid.box(0, 0, 0, 3, 3, 3);
const b = VoxelGrid.box(1, 1, 1, 3, 3, 3);
assert.equal(a.intersect(b).size(), 8);
assert.equal(a.subtract(b).size(), 19);
assert.equal(a.union(b).size(), 46);
assert.equal((exportIsometricSVG(a).match(/<polygon/g) || []).length, 27);
// Negative coords & empty grid handled cleanly without clipping/NaN
const neg = VoxelGrid.box(-5, -2, -4, 2, 2, 2);
assert.ok(exportIsometricSVG(neg).includes("viewBox=\"-"));
assert.ok(exportIsometricSVG(new VoxelGrid()).startsWith("<svg"));
assert.throws(() => new VoxelGrid().set(0.5, 0, 0));
console.log("P13 V2 Voxel CSG tests passed");
