import assert from "node:assert/strict";
import { encodeVLQ, exportSMFType0, optimizeProgression, voiceLeadingCost } from "../src/midi_voicing.js";

// 1. Unequal cardinality triad -> 7th chord penalizes distant extra voice
assert.equal(voiceLeadingCost([60, 64, 67], [60, 64, 67, 100]), 33);

// 2. VLQ & SMF tempo/ppq bounds enforced
assert.throws(() => encodeVLQ(0x80000000), RangeError);
assert.throws(() => exportSMFType0([[60]], { bpm: 2 }), RangeError);
assert.throws(() => exportSMFType0([[60]], { ppq: 40000 }), RangeError);

const res = optimizeProgression(["Dm7", "G7", "Cmaj7"]);
const smf = exportSMFType0(res.voicings);
assert.equal(String.fromCharCode(...smf.slice(0, 4)), "MThd");
console.log("P13 V2 MIDI Voicing & SMF Exporter: PASS 4 tests");
