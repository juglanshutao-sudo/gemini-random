def generate_hitomezashi(row_bits, col_bits, cell=20.0):
    if not row_bits or not col_bits or cell <= 0:
        raise ValueError("row_bits, col_bits must be non-empty and cell > 0")
    rows, cols = len(row_bits), len(col_bits)
    segments = []
    # Horizontal stitches along row grid lines
    for r, b in enumerate(row_bits):
        parity = int(b) & 1
        y = r * cell
        for c in range(cols):
            if (c & 1) == parity:
                segments.append((c * cell, y, (c + 1) * cell, y))
    # Vertical stitches along column grid lines
    for c, b in enumerate(col_bits):
        parity = int(b) & 1
        x = c * cell
        for r in range(rows):
            if (r & 1) == parity:
                segments.append((x, r * cell, x, (r + 1) * cell))
    return segments

def two_color_regions(row_bits, col_bits):
    # Every Hitomezashi dual graph is bipartite (2-colorable) because every vertex has even degree (2)!
    rows, cols = len(row_bits) - 1, len(col_bits) - 1
    if rows <= 0 or cols <= 0:
        return []
    color = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if c > 0:
                # Vertical edge between (r, c-1) and (r, c) is at column line c
                cross = ((r & 1) == (int(col_bits[c]) & 1))
                color[r][c] = color[r][c - 1] ^ (1 if cross else 0)
            elif r > 0:
                # Horizontal edge between (r-1, 0) and (r, 0) is at row line r
                cross = ((0 & 1) == (int(row_bits[r]) & 1))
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
