import assert from "node:assert/strict";
import { cauchyIndex, reflectRay, refractRay, thinLensDeflect, traceScene } from "../src/optics.js";

// 1. Rightward parallel ray focuses at (x + f, cy)
const lens = { type: "thin_lens", x1: 200, y1: 100, x2: 200, y2: 300, f: 100 };
const ptsR = traceScene({ x: 50, y: 150, dx: 1, dy: 0 }, [lens]);
assert.equal(ptsR.length, 3);
const slopeR = (ptsR[2].y - ptsR[1].y) / (ptsR[2].x - ptsR[1].x);
assert.ok(Math.abs((ptsR[1].y + slopeR * 100) - 200) < 1e-6, "Rightward ray must hit focal point");

// 2. Leftward parallel ray also focuses at (x - f, cy) (V2 BLOCKER fix)
const ptsL = traceScene({ x: 350, y: 150, dx: -1, dy: 0 }, [lens]);
assert.equal(ptsL.length, 3);
assert.ok(ptsL[2].x < ptsL[1].x, "Leftward ray must continue left");
const yAtLeftFocus = ptsL[1].y + ((ptsL[2].y - ptsL[1].y) / (ptsL[2].x - ptsL[1].x)) * (-100);
assert.ok(Math.abs(yAtLeftFocus - 200) < 1e-6, "Leftward parallel ray must converge at left focus");

// 3. Tilted 45-degree thin lens focuses parallel ray perpendicular to lens at distance f
const s = 50 * Math.SQRT1_2;
const tilted = { type: "thin_lens", x1: 200 - s, y1: 200 - s, x2: 200 + s, y2: 200 + s, f: 100 };
// Ray perpendicular to lens (normal = (1/sqrt2, -1/sqrt2)), offset along tangent by +20
const tx = Math.SQRT1_2, ty = Math.SQRT1_2;
const nx = Math.SQRT1_2, ny = -Math.SQRT1_2;
const hitX = 200 + 20 * tx, hitY = 200 + 20 * ty;
const rTilted = thinLensDeflect({ x: hitX, y: hitY, dx: nx, dy: ny }, { x: 200, y: 200, f: 100, tx, ty });
const focusX = 200 + 100 * nx, focusY = 200 + 100 * ny;
// Vector from hit to focus should align with rTilted
const vx = focusX - hitX, vy = focusY - hitY;
const vlen = Math.hypot(vx, vy);
assert.ok(Math.abs(rTilted.dx - vx / vlen) < 1e-6 && Math.abs(rTilted.dy - vy / vlen) < 1e-6, "Tilted lens must converge at rotated focus");

// 4. Chromatic dispersion focuses blue shorter than red
const dispLens = { ...lens, dispersive: true };
const bluePts = traceScene({ x: 50, y: 150, dx: 1, dy: 0, wavelengthNm: 450 }, [dispLens]);
const redPts = traceScene({ x: 50, y: 150, dx: 1, dy: 0, wavelengthNm: 650 }, [dispLens]);
const fBlue = (200 - bluePts[1].y) / ((bluePts[2].y - bluePts[1].y) / (bluePts[2].x - bluePts[1].x));
const fRed = (200 - redPts[1].y) / ((redPts[2].y - redPts[1].y) / (redPts[2].x - redPts[1].x));
assert.ok(fBlue < fRed, "Blue light must have shorter focal length than red light");

// 5. f === 0 guard & TIR check
assert.throws(() => thinLensDeflect({ x: 200, y: 150, dx: 1, dy: 0 }, { x: 200, y: 200, f: 0 }), RangeError);
const tir = refractRay(Math.sin(1.1), Math.cos(1.1), 0, -1, 1.5, 1.0);
assert.equal(tir.tir, true);
assert.ok(cauchyIndex(450) > cauchyIndex(650));

console.log("P10 optics V2 tests passed.");
