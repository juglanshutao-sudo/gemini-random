import math

def _ray_intersect(p1, d1, p2, d2):
    det = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(det) < 1e-9:
        return None
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    t = (dx * d2[1] - dy * d2[0]) / det
    u = (dx * d1[1] - dy * d1[0]) / det
    if t >= -1e-9 and u >= -1e-9:
        return (p1[0] + t * d1[0], p1[1] + t * d1[1], t, u)
    return None

def polygon_hankin_segments(vertices, angle_deg=60.0, delta=0.0):
    # Hankin polygons-in-contact method: from each edge midpoint, cast two rays inward at +/- angle_deg
    n = len(vertices)
    rays = []
    ang = math.radians(angle_deg)
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        elen = math.hypot(ex, ey)
        if elen < 1e-9:
            continue
        ux, uy = ex / elen, ey / elen
        # Inward normal for CCW polygon is (-uy, ux)
        nx, ny = -uy, ux
        mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
        p_a = (mx - delta * ux, my - delta * uy)
        p_b = (mx + delta * ux, my + delta * uy)
        d_a = (math.cos(ang) * (-ux) + math.sin(ang) * nx, math.cos(ang) * (-uy) + math.sin(ang) * ny)
        d_b = (math.cos(ang) * ux + math.sin(ang) * nx, math.cos(ang) * uy + math.sin(ang) * ny)
        rays.append((p_a, d_a))
        rays.append((p_b, d_b))

    segs = []
    for i, (p1, d1) in enumerate(rays):
        best_t = float("inf")
        best_pt = None
        for j, (p2, d2) in enumerate(rays):
            if i == j:
                continue
            hit = _ray_intersect(p1, d1, p2, d2)
            if hit and 1e-6 < hit[2] < best_t:
                best_t = hit[2]
                best_pt = (hit[0], hit[1])
        if best_pt is not None:
            segs.append((p1, best_pt))
    return segs

def generate_girih_grid(cols=4, rows=4, cell_size=80.0, angle_deg=60.0, tile_kind="square"):
    segments = []
    if tile_kind == "hex":
        r = cell_size * 0.55
        dx = 1.5 * r
        dy = math.sqrt(3.0) * r
        for row in range(rows):
            for col in range(cols):
                cx = col * dx + r
                cy = row * dy + (0.5 * dy if col % 2 else 0.0) + r
                verts = [(cx + r * math.cos(math.radians(60 * k)), cy + r * math.sin(math.radians(60 * k))) for k in range(6)]
                segments.extend(polygon_hankin_segments(verts, angle_deg=angle_deg))
    else:
        for row in range(rows):
            for col in range(cols):
                x0, y0 = col * cell_size, row * cell_size
                verts = [(x0, y0), (x0 + cell_size, y0), (x0 + cell_size, y0 + cell_size), (x0, y0 + cell_size)]
                segments.extend(polygon_hankin_segments(verts, angle_deg=angle_deg))
    return segments

def export_svg(segments, width=400, height=400, strap_width=4.0):
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
             f'<rect width="100%" height="100%" fill="#0f172a"/>']
    # Two-pass strapwork casing: outer dark outline + inner gold strap
    for (x1, y1), (x2, y2) in segments:
        lines.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#020617" stroke-width="{strap_width + 3.0:.1f}" stroke-linecap="round"/>')
    for (x1, y1), (x2, y2) in segments:
        lines.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#f59e0b" stroke-width="{strap_width:.1f}" stroke-linecap="round"/>')
    lines.append("</svg>")
    return "\n".join(lines)
