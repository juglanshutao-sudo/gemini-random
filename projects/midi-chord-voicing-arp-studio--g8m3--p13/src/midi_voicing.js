// Harmonic Voice-Leading Optimizer, Arpeggiator & SMF Type-0 Exporter (V2)
const PITCH_CLASSES = { C: 0, "C#": 1, Db: 1, D: 2, "D#": 3, Eb: 3, E: 4, F: 5, "F#": 6, Gb: 6, G: 7, "G#": 8, Ab: 8, A: 9, "A#": 10, Bb: 10, B: 11 };
const CHORD_INTERVALS = {
  maj: [0, 4, 7], min: [0, 3, 7], maj7: [0, 4, 7, 11], min7: [0, 3, 7, 10], dom7: [0, 4, 7, 10], dim7: [0, 3, 6, 9],
};

export function parseChordSymbol(sym) {
  const m = /^([A-G][#b]?)(maj7|min7|dom7|dim7|maj|min|m7|7|m)?$/.exec(sym.trim());
  if (!m) throw new Error(`Unsupported chord symbol: ${sym}`);
  const root = PITCH_CLASSES[m[1]];
  let qual = m[2] || "maj";
  if (qual === "m") qual = "min";
  else if (qual === "m7") qual = "min7";
  else if (qual === "7") qual = "dom7";
  return CHORD_INTERVALS[qual].map(iv => (root + iv) % 12);
}

export function generateVoicingCandidates(pitchClasses, lowNote = 48, highNote = 76) {
  const n = pitchClasses.length;
  const minOct = Math.max(0, Math.floor(lowNote / 12) - 1);
  const maxOct = Math.min(9, Math.floor(highNote / 12));
  const candidates = [];
  for (let inv = 0; inv < n; inv++) {
    for (let baseOct = minOct; baseOct <= maxOct; baseOct++) {
      const notes = [];
      let prev = -1;
      for (let i = 0; i < n; i++) {
        const pc = pitchClasses[(inv + i) % n];
        let midi = baseOct * 12 + pc;
        while (midi <= prev) midi += 12;
        notes.push(midi);
        prev = midi;
      }
      if (notes[0] >= lowNote && notes[notes.length - 1] <= highNote) candidates.push(notes);
    }
  }
  return candidates;
}

export function voiceLeadingCost(voicingA, voicingB) {
  // Symmetric nearest-voice cost covering unequal chord cardinalities (triad <-> 7th)
  const len = Math.min(voicingA.length, voicingB.length);
  let cost = 0;
  for (let i = 0; i < len; i++) cost += Math.abs(voicingA[i] - voicingB[i]);
  if (voicingA.length !== voicingB.length) {
    const longer = voicingA.length > voicingB.length ? voicingA : voicingB;
    const shorter = voicingA.length > voicingB.length ? voicingB : voicingA;
    for (let i = len; i < longer.length; i++) {
      let best = Infinity;
      for (const n of shorter) best = Math.min(best, Math.abs(longer[i] - n));
      cost += best;
    }
  }
  return cost;
}

export function optimizeProgression(chords, lowNote = 48, highNote = 76) {
  if (!chords.length) return { voicings: [], totalCost: 0 };
  const layers = chords.map(c => generateVoicingCandidates(parseChordSymbol(c), lowNote, highNote));
  if (layers.some(l => l.length === 0)) throw new Error("No valid voicings within register bounds");

  const dp = layers.map(l => new Array(l.length).fill(Infinity));
  const parent = layers.map(l => new Array(l.length).fill(-1));
  for (let j = 0; j < layers[0].length; j++) dp[0][j] = 0;

  for (let t = 1; t < layers.length; t++) {
    for (let j = 0; j < layers[t].length; j++) {
      for (let i = 0; i < layers[t - 1].length; i++) {
        const c = dp[t - 1][i] + voiceLeadingCost(layers[t - 1][i], layers[t][j]);
        if (c < dp[t][j]) { dp[t][j] = c; parent[t][j] = i; }
      }
    }
  }

  let bestIdx = 0;
  for (let j = 1; j < layers[layers.length - 1].length; j++) {
    if (dp[layers.length - 1][j] < dp[layers.length - 1][bestIdx]) bestIdx = j;
  }
  const totalCost = dp[layers.length - 1][bestIdx];
  const voicings = new Array(layers.length);
  let cur = bestIdx;
  for (let t = layers.length - 1; t >= 0; t--) {
    voicings[t] = layers[t][cur];
    cur = parent[t][cur];
  }
  return { voicings, totalCost };
}

export function encodeVLQ(value) {
  if (!Number.isInteger(value) || value < 0 || value > 0x0fffffff) {
    throw new RangeError(`VLQ value must be an integer in [0, 0x0FFFFFFF], got ${value}`);
  }
  const bytes = [value & 0x7f];
  let v = value >>> 7;
  while (v > 0) {
    bytes.unshift((v & 0x7f) | 0x80);
    v >>>= 7;
  }
  return bytes;
}

export function exportSMFType0(voicings, { bpm = 110, ppq = 480, arpeggiate = true } = {}) {
  if (!Number.isFinite(bpm) || bpm <= 0) throw new RangeError("bpm must be positive");
  const usPerQuarter = Math.round(60000000 / bpm);
  if (usPerQuarter > 0xffffff) throw new RangeError(`bpm=${bpm} overflows 24-bit MIDI tempo`);
  if (!Number.isInteger(ppq) || ppq < 1 || ppq > 0x7fff) throw new RangeError("ppq must be in [1, 32767]");

  const track = [];
  track.push(0x00, 0xff, 0x51, 0x03, (usPerQuarter >> 16) & 0xff, (usPerQuarter >> 8) & 0xff, usPerQuarter & 0xff);
  const stepTicks = arpeggiate ? Math.round(ppq / 2) : ppq * 2;
  for (const chord of voicings) {
    if (!chord.length) continue;
    if (arpeggiate) {
      for (const note of chord) {
        track.push(...encodeVLQ(0), 0x90, note & 0x7f, 96);
        track.push(...encodeVLQ(stepTicks), 0x80, note & 0x7f, 0);
      }
    } else {
      chord.forEach((note) => track.push(...encodeVLQ(0), 0x90, note & 0x7f, 96));
      chord.forEach((note, idx) => track.push(...encodeVLQ(idx === 0 ? stepTicks : 0), 0x80, note & 0x7f, 0));
    }
  }
  track.push(0x00, 0xff, 0x2f, 0x00);

  const header = [0x4d, 0x54, 0x68, 0x64, 0x00, 0x00, 0x00, 0x06, 0x00, 0x00, 0x00, 0x01, (ppq >> 8) & 0xff, ppq & 0xff];
  const trkLen = track.length;
  const trkHeader = [0x4d, 0x54, 0x72, 0x6b, (trkLen >> 24) & 0xff, (trkLen >> 16) & 0xff, (trkLen >> 8) & 0xff, trkLen & 0xff];
  return new Uint8Array([...header, ...trkHeader, ...track]);
}
