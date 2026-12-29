import assert from "node:assert/strict";
import { PhysicsWorld, RigidBody, makeBoxVertices, satCollide } from "../src/sat_physics.js";

// 1. SAT separates non-overlapping boxes and detects overlapping boxes with MTV
const a = new RigidBody({ x: 0, y: 0, vertices: makeBoxVertices(2, 2) });
const b = new RigidBody({ x: 5, y: 0, vertices: makeBoxVertices(2, 2) });
assert.equal(satCollide(a, b), null);

const c = new RigidBody({ x: 1.5, y: 0, vertices: makeBoxVertices(2, 2) });
const hit = satCollide(a, c);
assert.ok(hit !== null);
assert.ok(Math.abs(hit.depth - 0.5) < 1e-6);

// 2. Elastic collision conserves momentum
const w = new PhysicsWorld({ gravity: 0, solverIterations: 8 });
const b1 = w.addBody(new RigidBody({ x: 0, y: 0, vertices: makeBoxVertices(2, 2), mass: 2, restitution: 1.0, friction: 0 }));
const b2 = w.addBody(new RigidBody({ x: 1.9, y: 0, vertices: makeBoxVertices(2, 2), mass: 2, restitution: 1.0, friction: 0 }));
b1.vel.x = 4; b2.vel.x = -2;
const p0 = b1.mass * b1.vel.x + b2.mass * b2.vel.x;
w.step(1 / 60);
const p1 = b1.mass * b1.vel.x + b2.mass * b2.vel.x;
assert.ok(Math.abs(p1 - p0) < 1e-6);

// 3. Falling box settles on static floor without tunneling
const w2 = new PhysicsWorld({ gravity: 10, solverIterations: 10 });
w2.addBody(new RigidBody({ x: 0, y: 5, vertices: makeBoxVertices(20, 2), isStatic: true }));
const box = w2.addBody(new RigidBody({ x: 0, y: 0, vertices: makeBoxVertices(2, 2), mass: 1, restitution: 0.1 }));
for (let i = 0; i < 180; i++) w2.step(1 / 60);
assert.ok(box.pos.y < 3.2 && box.pos.y > 2.5, `Unexpected settled y=${box.pos.y}`);
console.log("P10 SAT Physics: PASS 3 tests");
