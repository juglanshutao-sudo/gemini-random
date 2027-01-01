import math

def rk4(s, k, c, g, dt):
    def f(u):
        x, y, z = u
        return [(k-3.0)*x + y - z, -x, c*(g*max(0.0, x-1.0) - z)]
    k1=f(s)
    k2=f([s[i]+0.5*dt*k1[i] for i in range(3)])
    k3=f([s[i]+0.5*dt*k2[i] for i in range(3)])
    k4=f([s[i]+dt*k3[i] for i in range(3)])
    return [s[i]+(dt/6)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

def verify():
    for k, c, g in [(3.6, 2.0, 8.0), (3.7, 2.0, 8.0), (3.8, 2.0, 12.0)]:
        s = [0.5, 0.1, 0.0]
        for _ in range(3000): s = rk4(s, k, c, g, 0.01)
        eps = 1e-6; sp = [s[0]+eps, s[1], s[2]]; acc = 0.0; maxR = 0.0
        for _ in range(10000):
            s = rk4(s, k, c, g, 0.01); sp = rk4(sp, k, c, g, 0.01)
            maxR = max(maxR, math.sqrt(sum(v*v for v in s)))
            d = math.sqrt(sum((sp[i]-s[i])**2 for i in range(3)))
            acc += math.log(d/eps)
            sc = eps/d
            sp = [s[i]+(sp[i]-s[i])*sc for i in range(3)]
        l1 = acc / (10000 * 0.01)
        assert l1 > 0.06 and maxR < 25.0, (k, c, g, l1, maxR)
    print("P14 Wien-Bridge Oscillator verification PASSED")

if __name__ == "__main__":
    verify()
