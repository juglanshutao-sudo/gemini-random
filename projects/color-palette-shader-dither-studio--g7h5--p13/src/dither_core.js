const BAYER4 = [
  [ 0,  8,  2, 10],
  [12,  4, 14,  6],
  [ 3, 11,  1,  9],
  [15,  7, 13,  5]
];

function bayerDither(gray, w, h) {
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
  const buf = Float64Array.from(gray);
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      const oldV = buf[i];
      const newV = oldV >= 128 ? 255 : 0;
      out[i] = newV;
      const err = oldV - newV;
      if (x + 1 < w) buf[i + 1] += err * 7 / 16;
      if (y + 1 < h) {
        if (x > 0) buf[i + w - 1] += err * 3 / 16;
        buf[i + w] += err * 5 / 16;
        if (x + 1 < w) buf[i + w + 1] += err * 1 / 16;
      }
    }
  }
  return out;
}

function atkinsonDither(gray, w, h) {
  const buf = Float64Array.from(gray);
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      const oldV = buf[i];
      const newV = oldV >= 128 ? 255 : 0;
      out[i] = newV;
      const err = (oldV - newV) / 8;
      const offsets = [[1,0],[2,0],[-1,1],[0,1],[1,1],[0,2]];
      for (const [dx, dy] of offsets) {
        const nx = x + dx, ny = y + dy;
        if (nx >= 0 && nx < w && ny >= 0 && ny < h) buf[ny * w + nx] += err;
      }
    }
  }
  return out;
}

if (typeof module !== "undefined") module.exports = { bayerDither, floydSteinbergDither, atkinsonDither };
