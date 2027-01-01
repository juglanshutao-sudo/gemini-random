import math

def evalF(x, y, R, r, c):
    s = x*x + y*y + R*R - r*r + c*c
    return s*s - 4*R*R*(x*x + c*c)

def classify(R, r, c):
    eps = 1e-3
    inner = abs(R - r)
    if c > R + r + eps:
        return "empty"
    if abs(c - (R + r)) <= eps:
        return "tangent_point"
    if abs(c - inner) <= eps:
        return "hippopede"
    if c < inner - eps:
        return "disjoint_ovals" if R >= r else "nested_spindle"
    return "single_oval"

def x_intercepts(R, r, c):
    out = []
    for rad in (R - r, R + r):
        v = rad * rad - c * c
        if v >= 0:
            x = math.sqrt(v)
            out.extend([x, -x])
    return sorted(out)

def verify():
    # Hippopede (R=2, r=1, c=1): origin (0,0) must be a double point on the curve
    assert abs(evalF(0.0, 0.0, 2.0, 1.0, 1.0)) < 1e-12
    assert classify(2.0, 1.0, 1.0) == "hippopede"
    # Outer x-intercept: x = sqrt((R+r)^2 - c^2) = sqrt(8)
    assert abs(evalF(math.sqrt(8.0), 0.0, 2.0, 1.0, 1.0)) < 1e-12
    # Disjoint ovals (R=2, r=1, c=0.55)
    x_in = math.sqrt(1.0 - 0.55**2)
    assert abs(evalF(x_in, 0.0, 2.0, 1.0, 0.55)) < 1e-12
    assert classify(2.0, 1.0, 0.55) == "disjoint_ovals"
    assert len(x_intercepts(2.0, 1.0, 0.55)) == 4
    # Spindle torus (R < r): R=1.2, r=1.5, c=0.1 -> nested spindle loops (4 intercepts)
    assert classify(1.2, 1.5, 0.1) == "nested_spindle"
    assert len(x_intercepts(1.2, 1.5, 0.1)) == 4
    # True Cassini oval when c == r (R=1.8, r=1.0, c=1.0)
    assert classify(1.8, 1.0, 1.0) == "single_oval"
    # Empty plane (c > R+r)
    assert evalF(0.0, 0.0, 2.0, 1.0, 3.5) > 0
    assert classify(2.0, 1.0, 3.5) == "empty"
    print("P02 Toric Section verification PASSED")

if __name__ == "__main__":
    verify()
