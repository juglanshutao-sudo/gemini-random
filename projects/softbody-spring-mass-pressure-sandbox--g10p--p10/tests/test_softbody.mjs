import test from "node:test";
import assert from "node:assert/strict";
import { createSoftRing, stepSoftBody } from "../src/softbody.js";

test("softbody preserves finite coordinates and bounded area under gravity", () => {
  const body = createSoftRing({ cx: 300, cy: 180, radius: 60, n: 20 });
  let info;
  for (let i = 0; i < 120; i++) {
    info = stepSoftBody(body, { dt: 0.01, pressureK: 14000, stiffness: 220, damping: 5.0 });
  }
  assert.ok(Number.isFinite(info.area) && info.area > 100);
  assert.ok(info.areaRatio > 0.3 && info.areaRatio < 2.5, `Unexpected areaRatio ${info.areaRatio}`);
  for (const p of body.pts) {
    assert.ok(Number.isFinite(p.x) && Number.isFinite(p.y));
  }
});
