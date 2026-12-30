import assert from "node:assert/strict";
import { cauchyIndex, refractRay, reflectRay, traceScene } from "../src/optics.js";

// 1. Cauchy dispersion: blue light bends more (higher n) than red light
assert.ok(cauchyIndex(450) > cauchyIndex(650));

// 2. Total internal reflection beyond critical angle (glass n=1.5 -> air n=1.0, crit ~41.8 deg)
const tir = refractRay(Math.sin(Math.PI / 3), Math.cos(Math.PI / 3), 0, -1, 1.5, 1.0);
assert.equal(tir.tir, true);

// 3. Thin lens focuses parallel rays at x = lens.x + f
const lens = { type: "thin_lens", x1: 200, y1: 0, x2: 200, y2: 400, f: 150, dispersive: false };
const pts = traceScene({ x: 0, y: 260, dx: 1, dy: 0 }, [lens]);
assert.equal(pts.length, 3);
const dx = pts[2].x - pts[1].x;
const dy = pts[2].y - pts[1].y;
const yAtFocus = pts[1].y + (dy / dx) * 150;
assert.ok(Math.abs(yAtFocus - 200) < 1e-6, `Expected focus at y=200, got ${yAtFocus}`);

// 4. Mirror reflection preserves angle
const refl = reflectRay(1, 1, 0, -1);
assert.ok(Math.abs(refl.dx - Math.SQRT1_2) < 1e-9 && Math.abs(refl.dy + Math.SQRT1_2) < 1e-9);
console.log("P10 optics tests passed");
