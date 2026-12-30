import math

def _signed_area(verts):
    a = 0.0
    n = len(verts)
    for i in range(n):
        x1, y1 = verts[i]
        x2, y2 = verts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a

def _ray_intersect(p1, d1, p2, d2):
    det = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(det) < 1e-9:
        return None
    dx = p2[0] - p1[0]; dy = p2[1] - p1[1]
    t = (dx * d2[1] - dy * d2[0]) / det
    u = (dx * d1[1] - dy * d1[0]) / det
    if t >= -1e-9 and u >= -1e-9:
        return (p1[0] + t * d1[0], p1[1] + t * d1[1], t, u)
    return None

def polygon_hankin_segments(vertices, angle_deg=60.0, delta=0.0):
    verts = list(vertices)
    if _signed_area(verts) < 0:
        verts.reverse()  # Ensure CCW so inward normal (-uy, ux) always points inside
    n = len(verts)
    rays = []
    ang = math.radians(angle_deg)
    for i in range(n):
        x1, y1 = verts[i]; x2, y2 = verts[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        elen = math.hypot(ex, ey)
        if elen < 1e-9:
            continue
        ux, uy = ex / elen, ey / elen
        nx, ny = -uy, ux
        mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
        p_a = (mx - delta * ux, my - delta * uy)
        p_b = (mx + delta * ux, my + delta * uy)
        d_a = (math.cos(ang) * (-ux) + math.sin(ang) * nx, math.cos(ang) * (-uy) + math.sin(ang) * ny)
        d_b = (math.cos(ang) * ux + math.sin(ang) * nx, math.cos(ang) * uy + math.sin(ang) * ny)
        rays.append((p_a, d_a)); rays.append((p_b, d_b))
    segs = []
    for i, (p1, d1) in enumerate(rays):
        best_t = float("inf"); best_pt = None
        for j, (p2, d2) in enumerate(rays):
            if i == j: continue
            hit = _ray_intersect(p1, d1, p2, d2)
            if hit and 1e-6 < hit[2] < best_t:
                best_t = hit[2]; best_pt = (hit[0], hit[1])
        if best_pt is not None:
            segs.append((p1, best_pt))
    return segs

def generate_girih_grid(cols=4, rows=4, cell_size=80.0, angle_deg=60.0, tile_kind="square", delta=0.0):
    segments = []
    if tile_kind == "hex":
        r = cell_size * 0.55
        dx = 1.5 * r; dy = math.sqrt(3.0) * r
        for row in range(rows):
            for col in range(cols):
                cx = col * dx + r
                cy = row * dy + (0.5 * dy if col % 2 else 0.0) + r
                verts = [(cx + r * math.cos(math.radians(60 * k)), cy + r * math.sin(math.radians(60 * k))) for k in range(6)]
                segments.extend(polygon_hankin_segments(verts, angle_deg=angle_deg, delta=delta))
    else:
        for row in range(rows):
            for col in range(cols):
                x0, y0 = col * cell_size, row * cell_size
                verts = [(x0, y0), (x0 + cell_size, y0), (x0 + cell_size, y0 + cell_size), (x0, y0 + cell_size)]
                segments.extend(polygon_hankin_segments(verts, angle_deg=angle_deg, delta=delta))
    return segments

def export_svg(segments, width=None, height=None, strap_width=4.0, pad=12.0):
    if segments:
        xs = [p[0] for seg in segments for p in seg]
        ys = [p[1] for seg in segments for p in seg]
        min_x, max_x = min(xs) - pad, max(xs) + pad
        min_y, max_y = min(ys) - pad, max(ys) + pad
    else:
        min_x, min_y, max_x, max_y = 0.0, 0.0, 400.0, 400.0
    vw = max(1.0, max_x - min_x)
    vh = max(1.0, max_y - min_y)
    w = width or int(round(vw))
    h = height or int(round(vh))
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{min_x:.1f} {min_y:.1f} {vw:.1f} {vh:.1f}" width="{w}" height="{h}">',
             f'<rect x="{min_x:.1f}" y="{min_y:.1f}" width="{vw:.1f}" height="{vh:.1f}" fill="#0f172a"/>']
    for (x1, y1), (x2, y2) in segments:
        lines.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#020617" stroke-width="{strap_width + 3.0:.1f}" stroke-linecap="round"/>')
    for (x1, y1), (x2, y2) in segments:
        lines.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#f59e0b" stroke-width="{strap_width:.1f}" stroke-linecap="round"/>')
    lines.append("</svg>")
    return "\n".join(lines)
