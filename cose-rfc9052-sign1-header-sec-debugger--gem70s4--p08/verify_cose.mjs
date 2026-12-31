#!/usr/bin/env node
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const html = fs.readFileSync(new URL("./index.html", import.meta.url), "utf8");
const m = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(m, "Script tag missing");

const sandbox = {
  TextDecoder, Uint8Array, Array, Object, String, Number, Error, JSON,
  atob: (s) => Buffer.from(s, "base64").toString("binary"),
};
vm.createContext(sandbox);
vm.runInContext(m[1] + "\nglobalThis.__SAMPLES = SAMPLES;", sandbox);

const SAMPLES = sandbox.__SAMPLES;

// 1. Valid ES256
const rValid = sandbox.auditCoseSign1(sandbox.parseInputBytes(SAMPLES.valid));
assert.equal(rValid.findings.length, 0, `Expected 0 findings for valid ES256, got ${JSON.stringify(rValid.findings)}`);
assert.equal(rValid.signatureLen, 64);

// 2. Unprotected alg attack
const rUnprot = sandbox.auditCoseSign1(sandbox.parseInputBytes(SAMPLES.unprot_alg));
const rulesUnprot = new Set(rUnprot.findings.map(f => f.rule));
assert.ok(rulesUnprot.has("COSE-003") && rulesUnprot.has("COSE-006"), `Missing rules: ${[...rulesUnprot]}`);

// 3. Weak RS1 + duplicate header + crit in unprotected + detached payload
const rWeak = sandbox.auditCoseSign1(sandbox.parseInputBytes(SAMPLES.weak_dup));
const rulesWeak = new Set(rWeak.findings.map(f => f.rule));
for (const req of ["COSE-004", "COSE-005", "COSE-007", "COSE-009"]) {
  assert.ok(rulesWeak.has(req), `Expected ${req}, got ${[...rulesWeak]}`);
}

// 4. Truncated CBOR throws cleanly
assert.throws(() => sandbox.auditCoseSign1(sandbox.parseInputBytes("d28443a1")), /越界|截断|结束/);

console.log(`COSE VERIFY PASS: valid=0 findings, unprot=${rUnprot.findings.length}, weak_dup=${rWeak.findings.length}, truncated=throws`);
