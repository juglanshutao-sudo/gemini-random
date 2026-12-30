import assert from "node:assert/strict";
import { VoxelGrid, exportIsometricSVG } from "../src/voxel_iso.js";

const a = VoxelGrid.box(0, 0, 0, 3, 3, 3); // 27
const b = VoxelGrid.box(1, 1, 1, 3, 3, 3); // 27, overlap 2x2x2=8
assert.equal(a.intersect(b).size(), 8);
assert.equal(a.subtract(b).size(), 19);
assert.equal(a.union(b).size(), 46);
const svg = exportIsometricSVG(a.subtract(b));
assert.ok(svg.startsWith("<svg") && svg.includes("<polygon"));
// Hidden-face culling: 3x3x3 solid cube has only 3*9 = 27 visible faces, not 3*27 = 81
const cubeSvg = exportIsometricSVG(a);
const faceCount = (cubeSvg.match(/<polygon/g) || []).length;
assert.equal(faceCount, 27);
console.log("P13 Voxel CSG tests passed, cube visible faces:", faceCount);
