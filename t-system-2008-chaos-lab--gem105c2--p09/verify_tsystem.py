import math

def rk4(s, a, b, c, dt):
    def f(u):
        x, y, z = u
        return [a*(y-x), (c-a)*x - a*x*z, x*y - b*z]
    k1=f(s)
    k2=f([s[i]+0.5*dt*k1[i] for i in range(3)])
    k3=f([s[i]+0.5*dt*k2[i] for i in range(3)])
    k4=f([s[i]+dt*k3[i] for i in range(3)])
    return [s[i]+(dt/6)*(k1[i]+2*k2[i]+2*k3[i]+k4[i]) for i in range(3)]

def verify():
    for c in [28.0, 30.0, 32.0]:
        s = [0.1, -0.3, 0.2]
        for _ in range(2000): s = rk4(s, 2.1, 0.6, c, 0.005)
        eps = 1e-6; sp = [s[0]+eps, s[1], s[2]]; acc = 0.0; maxR = 0.0
        for _ in range(8000):
            s = rk4(s, 2.1, 0.6, c, 0.005); sp = rk4(sp, 2.1, 0.6, c, 0.005)
            maxR = max(maxR, math.sqrt(sum(v*v for v in s)))
            d = math.sqrt(sum((sp[i]-s[i])**2 for i in range(3)))
            acc += math.log(d/eps)
            sc = eps/d
            sp = [s[i]+(sp[i]-s[i])*sc for i in range(3)]
        l1 = acc / (8000 * 0.005)
        assert l1 > 0.20 and maxR < 40.0, (c, l1, maxR)
    print("P09 T-System (2008) verification PASSED")

if __name__ == "__main__":
    verify()
