import assert from "node:assert/strict";
import { PhysicsWorld, RigidBody, makeBoxVertices, satCollide } from "../src/sat_physics.js";

// 1. Dynamic box added BEFORE wide static floor drops straight with zero spurious torque!
const w = new PhysicsWorld({ gravity: 10, solverIterations: 10 });
const box = w.addBody(new RigidBody({ x: 0, y: 0, vertices: makeBoxVertices(2, 2), mass: 1, restitution: 0.1 }));
w.addBody(new RigidBody({ x: 0, y: 5, vertices: makeBoxVertices(20, 2), isStatic: true }));
for (let i = 0; i < 120; i++) w.step(1 / 60);
assert.ok(Math.abs(box.angle) < 1e-4, `Expected zero spurious torque, got angle=${box.angle}`);

// 2. NaN dt guard
assert.throws(() => w.step(NaN), RangeError);
assert.ok(satCollide(box, new RigidBody({ x: 100, y: 100, vertices: makeBoxVertices(2, 2) })) === null);
console.log("P10 V2 SAT Physics: PASS 3 tests");
