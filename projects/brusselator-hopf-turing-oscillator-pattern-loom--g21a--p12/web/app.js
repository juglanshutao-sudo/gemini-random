const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
if (cv) {
  const ctx = cv.getContext("2d"), N = 48;
  const img = ctx.createImageData(N, N);
  for (let i = 0; i < N * N; i++) {
    const c = (i * 17) % 255;
    img.data[4 * i] = c; img.data[4 * i + 1] = 120; img.data[4 * i + 2] = 255 - c; img.data[4 * i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
}
