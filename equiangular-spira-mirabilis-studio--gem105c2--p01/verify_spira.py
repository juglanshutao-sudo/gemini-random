import math

def verify():
    a, b = 4.0, 0.1759
    for th in [0.5, 3.14, 12.57]:
        r = a * math.exp(b * th)
        x, y = r * math.cos(th), r * math.sin(th)
        # Evolute point E = (-b*y, b*x)
        ex, ey = -b * y, b * x
        # Distance |P - E| must equal radius of curvature rho = r * sqrt(1 + b^2)
        dist = math.hypot(x - ex, y - ey)
        rho = r * math.sqrt(1.0 + b * b)
        assert abs(dist - rho) < 1e-9, (dist, rho)
        # Tangent vector T = (b*cos - sin, b*sin + cos) * r
        tx, ty = r * (b * math.cos(th) - math.sin(th)), r * (b * math.sin(th) + math.cos(th))
        # Angle between radial vector (x,y) and tangent (tx,ty) must be constant arccot(b)
        cos_psi = (x * tx + y * ty) / (r * math.hypot(tx, ty))
        expected = b / math.sqrt(1.0 + b * b)
        assert abs(cos_psi - expected) < 1e-12
    # Golden spiral check: quarter turn scales by phi
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    b_gold = math.log(phi) / (math.pi / 2.0)
    assert abs(math.exp(b_gold * math.pi / 2.0) - phi) < 1e-12
    print("P01 Spira Mirabilis verification PASSED")

if __name__ == "__main__":
    verify()
