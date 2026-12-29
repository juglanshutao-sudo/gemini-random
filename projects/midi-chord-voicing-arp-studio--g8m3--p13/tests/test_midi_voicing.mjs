import assert from "node:assert/strict";
import { encodeVLQ, exportSMFType0, optimizeProgression } from "../src/midi_voicing.js";

// 1. Optimal DP voice-leading beats naive root-position jumps on ii-V-I
const res = optimizeProgression(["Dm7", "G7", "Cmaj7"]);
assert.equal(res.voicings.length, 3);
assert.ok(res.totalCost <= 8, `Expected smooth voice leading <= 8 semitones, got ${res.totalCost}`);

// 2. VLQ encoding matches MIDI spec (0x00, 0x81 0x00 for 128, 0x83 0x60 for 480)
assert.deepEqual(encodeVLQ(0), [0x00]);
assert.deepEqual(encodeVLQ(128), [0x81, 0x00]);
assert.deepEqual(encodeVLQ(480), [0x83, 0x60]);

// 3. SMF Type-0 header & MTrk chunk length are exact
const smf = exportSMFType0(res.voicings);
assert.equal(String.fromCharCode(...smf.slice(0, 4)), "MThd");
assert.equal(String.fromCharCode(...smf.slice(14, 18)), "MTrk");
const trkLen = (smf[18] << 24) | (smf[19] << 16) | (smf[20] << 8) | smf[21];
assert.equal(trkLen, smf.length - 22);
console.log("P13 MIDI Voicing & SMF Exporter: PASS 3 tests");
