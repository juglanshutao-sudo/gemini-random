import argparse, random, time

def trim_poly(p: list[int]) -> list[int]:
    i = len(p) - 1
    while i > 0 and p[i] == 0:
        i -= 1
    return p[:i + 1] if p else [0]

def poly_add(a: list[int], b: list[int]) -> list[int]:
    n = max(len(a), len(b))
    res = [0] * n
    for i in range(len(a)):
        res[i] += a[i]
    for i in range(len(b)):
        res[i] += b[i]
    return res

def poly_sub(a: list[int], b: list[int]) -> list[int]:
    n = max(len(a), len(b))
    res = [0] * n
    for i in range(len(a)):
        res[i] += a[i]
    for i in range(len(b)):
        res[i] -= b[i]
    return res

def naive_mul(a: list[int], b: list[int]) -> list[int]:
    if not a or not b:
        return [0]
    res = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai == 0:
            continue
        for j, bj in enumerate(b):
            res[i + j] += ai * bj
    return trim_poly(res)

def karatsuba_mul(a: list[int], b: list[int], threshold: int = 32) -> list[int]:
    if not a or not b:
        return [0]
    n = max(len(a), len(b))
    threshold = max(1, int(threshold))
    if min(len(a), len(b)) <= threshold:
        return naive_mul(a, b)
    m = n // 2
    a0, a1 = a[:m], a[m:]
    b0, b1 = b[:m], b[m:]
    z0 = karatsuba_mul(a0, b0, threshold)
    z2 = karatsuba_mul(a1, b1, threshold)
    z1_full = karatsuba_mul(poly_add(a0, a1), poly_add(b0, b1), threshold)
    z1 = poly_sub(poly_sub(z1_full, z0), z2)

    res = [0] * (len(a) + len(b) - 1)
    for i, v in enumerate(z0):
        if i < len(res):
            res[i] += v
    for i, v in enumerate(z1):
        if i + m < len(res):
            res[i + m] += v
    for i, v in enumerate(z2):
        if i + 2 * m < len(res):
            res[i + 2 * m] += v
    return trim_poly(res)

def run_self_test():
    # Edge cases: empty, zero, degree-0, uneven lengths, negative coefficients
    assert karatsuba_mul([], [1, 2]) == [0]
    assert karatsuba_mul([0], [5, -3, 7]) == [0]
    assert karatsuba_mul([3], [-4]) == [-12]
    assert karatsuba_mul([1, 2, 3], [4, 5, 6], threshold=0) == naive_mul([1, 2, 3], [4, 5, 6])
    rng = random.Random(44)
    for trial in range(50):
        na = rng.randint(1, 140)
        nb = rng.randint(1, 140)
        a = [rng.randint(-50, 50) for _ in range(na)]
        b = [rng.randint(-50, 50) for _ in range(nb)]
        got = karatsuba_mul(a, b, threshold=16)
        exp = naive_mul(a, b)
        assert got == exp, f"Mismatch on trial {trial} (na={na}, nb={nb})"
    # Performance check on n=1024
    A = [rng.randint(-20, 20) for _ in range(1024)]
    B = [rng.randint(-20, 20) for _ in range(1024)]
    t0 = time.perf_counter()
    k_res = karatsuba_mul(A, B, threshold=32)
    t_k = (time.perf_counter() - t0) * 1000
    t1 = time.perf_counter()
    n_res = naive_mul(A, B)
    t_n = (time.perf_counter() - t1) * 1000
    assert k_res == n_res
    print(f"[PASS] Karatsuba self-test: edge cases + 50/50 random exact match | n=1024: Karatsuba={t_k:.1f}ms vs Naive={t_n:.1f}ms (speedup={t_n/max(t_k,1e-6):.2f}x)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Karatsuba Polynomial Multiplication Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
