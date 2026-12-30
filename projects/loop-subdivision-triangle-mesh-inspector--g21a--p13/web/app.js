const cv = typeof document !== "undefined" ? document.getElementById("cv") : null;
if (cv) {
  const ctx = cv.getContext("2d");
  ctx.strokeStyle = "#38bdf8"; ctx.strokeRect(140, 100, 240, 200);
}
