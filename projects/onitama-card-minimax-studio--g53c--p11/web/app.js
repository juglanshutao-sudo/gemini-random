const c = document.getElementById("board"), ctx = c.getContext("2d");
for (let r = 0; r < 5; r++) for (let k = 0; k < 5; k++) { ctx.strokeStyle = "#5c4a32"; ctx.strokeRect(k * 80, r * 80, 80, 80); }
