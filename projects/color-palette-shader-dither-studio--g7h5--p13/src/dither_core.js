const BAYER4 = [
  [ 0,  8,  2, 10],
  [12,  4, 14,  6],
  [ 3, 11,  1,  9],
  [15,  7, 13,  5]
];

function _validate(gray, w, h) {
  if (!Number.isInteger(w) || !Number.isInteger(h) || w <= 0 || h <= 0) throw new RangeError("Invalid dimensions");
  if (!gray || gray.length < w * h) throw new RangeError("Input buffer shorter than w*h");
}

function bayerDither(gray, w, h) {
  _validate(gray, w, h);
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const thr = ((BAYER4[y & 3][x & 3] + 0.5) / 16.0) * 255.0;
      out[y * w + x] = gray[y * w + x] >= thr ? 255 : 0;
    }
  }
  return out;
}

function floydSteinbergDither(gray, w, h) {
  _validate(gray, w, h);
  const buf = Float64Array.from(gray.subarray ? gray.subarray(0, w * h) : gray.slice(0, w * h));
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const rev = (y & 1) === 1; // serpentine scan eliminates diagonal worms
    const dir = rev ? -1 : 1;
    for (let xi = 0; xi < w; xi++) {
      const x = rev ? (w - 1 - xi) : xi;
      const i = y * w + x;
      const oldV = Math.max(0, Math.min(255, buf[i]));
      const newV = oldV >= 127.5 ? 255 : 0;
      out[i] = newV;
      const err = oldV - newV;
      const nx = x + dir;
      if (nx >= 0 && nx < w) buf[i + dir] += err * 7 / 16;
      if (y + 1 < h) {
        if (x - dir >= 0 && x - dir < w) buf[(y + 1) * w + (x - dir)] += err * 3 / 16;
        buf[(y + 1) * w + x] += err * 5 / 16;
        if (nx >= 0 && nx < w) buf[(y + 1) * w + nx] += err * 1 / 16;
      }
    }
  }
  return out;
}

function atkinsonDither(gray, w, h) {
  _validate(gray, w, h);
  const buf = Float64Array.from(gray.subarray ? gray.subarray(0, w * h) : gray.slice(0, w * h));
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    const rev = (y & 1) === 1;
    const dir = rev ? -1 : 1;
    for (let xi = 0; xi < w; xi++) {
      const x = rev ? (w - 1 - xi) : xi;
      const i = y * w + x;
      const oldV = Math.max(0, Math.min(255, buf[i]));
      const newV = oldV >= 127.5 ? 255 : 0;
      out[i] = newV;
      const err = (oldV - newV) / 8;
      const offsets = [[dir,0],[2*dir,0],[-dir,1],[0,1],[dir,1],[0,2]];
      for (const [dx, dy] of offsets) {
        const nx = x + dx, ny = y + dy;
        if (nx >= 0 && nx < w && ny >= 0 && ny < h) buf[ny * w + nx] += err;
      }
    }
  }
  return out;
}

if (typeof module !== "undefined") module.exports = { bayerDither, floydSteinbergDither, atkinsonDither };
