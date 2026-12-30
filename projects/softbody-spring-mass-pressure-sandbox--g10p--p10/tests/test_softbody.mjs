import test from "node:test";
import assert from "node:assert/strict";
import { createSoftRing, stepSoftBody } from "../src/softbody.js";

test("softbody stays stable even under large dt=0.1 and high stiffness=500", () => {
  const body = createSoftRing({ cx: 300, cy: 180, radius: 60, n: 20 });
  let info;
  for (let i = 0; i < 20; i++) {
    info = stepSoftBody(body, { dt: 0.1, pressureK: 14000, stiffness: 500, damping: 5.0 });
  }
  assert.ok(Number.isFinite(info.area) && info.area > 100);
  assert.ok(info.areaRatio > 0.2 && info.areaRatio < 2.5, `Unexpected areaRatio ${info.areaRatio}`);
  for (const p of body.pts) {
    assert.ok(Math.hypot(p.vx, p.vy) <= 1200.01);
  }
});

test("invalid dt and bounds throw", () => {
  const body = createSoftRing();
  assert.throws(() => stepSoftBody(body, { dt: -0.01 }));
  assert.throws(() => stepSoftBody(body, { bounds: { minX: 100, maxX: 50, minY: 0, maxY: 100 } }));
});
