import math

def _validate_bits(bits, name):
    if not bits:
        raise ValueError(f"{name} must be non-empty")
    out = []
    for b in bits:
        if isinstance(b, bool):
            out.append(int(b))
        elif isinstance(b, int) and b in (0, 1):
            out.append(b)
        elif isinstance(b, str) and b in ("0", "1"):
            out.append(int(b))
        else:
            raise ValueError(f"{name} entries must be 0 or 1")
    return out

def generate_hitomezashi(row_bits, col_bits, cell=20.0):
    rb = _validate_bits(row_bits, "row_bits")
    cb = _validate_bits(col_bits, "col_bits")
    if not math.isfinite(cell) or cell <= 0:
        raise ValueError("cell must be finite and > 0")
    rows, cols = len(rb), len(cb)
    segments = []
    for r, parity in enumerate(rb):
        y = r * cell
        for c in range(cols):
            if (c & 1) == parity:
                segments.append((c * cell, y, (c + 1) * cell, y))
    for c, parity in enumerate(cb):
        x = c * cell
        for r in range(rows):
            if (r & 1) == parity:
                segments.append((x, r * cell, x, (r + 1) * cell))
    return segments

def two_color_regions(row_bits, col_bits):
    rb = _validate_bits(row_bits, "row_bits")
    cb = _validate_bits(col_bits, "col_bits")
    rows, cols = len(rb) - 1, len(cb) - 1
    if rows <= 0 or cols <= 0:
        return []
    color = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if c > 0:
                cross = ((r & 1) == cb[c])
                color[r][c] = color[r][c - 1] ^ (1 if cross else 0)
            elif r > 0:
                cross = (0 == rb[r])
                color[r][0] = color[r - 1][0] ^ (1 if cross else 0)
    return color

def export_svg(row_bits, col_bits, cell=20.0):
    segs = generate_hitomezashi(row_bits, col_bits, cell)
    colors = two_color_regions(row_bits, col_bits)
    w = len(col_bits) * cell
    h = len(row_bits) * cell
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-cell*0.5:.1f} {-cell*0.5:.1f} {w+cell:.1f} {h+cell:.1f}">']
    for r, row in enumerate(colors):
        for c, col in enumerate(row):
            fill = "#1e3a8a" if col == 0 else "#0f172a"
            lines.append(f'<rect x="{c*cell:.1f}" y="{r*cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{fill}"/>')
    for x1, y1, x2, y2 in segs:
        lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#f8fafc" stroke-width="2" stroke-linecap="round"/>')
    lines.append("</svg>")
    return "\n".join(lines)
