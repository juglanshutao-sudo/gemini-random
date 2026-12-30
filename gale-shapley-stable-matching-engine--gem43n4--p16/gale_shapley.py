import argparse, json, random, time
from collections import deque

def gale_shapley(proposer_prefs: list[list[int]], receiver_prefs: list[list[int]]) -> list[int]:
    """O(n^2) Deferred Acceptance algorithm returning proposer->receiver matching."""
    n = len(proposer_prefs)
    if n == 0:
        return []
    assert len(receiver_prefs) == n
    rank_r = [[0] * n for _ in range(n)]
    for r in range(n):
        for pos, p in enumerate(receiver_prefs[r]):
            rank_r[r][p] = pos
    next_idx = [0] * n
    partner_of_p = [-1] * n
    partner_of_r = [-1] * n
    free_p = deque(range(n))
    while free_p:
        p = free_p.popleft()
        r = proposer_prefs[p][next_idx[p]]
        next_idx[p] += 1
        cur = partner_of_r[r]
        if cur == -1:
            partner_of_r[r] = p
            partner_of_p[p] = r
        elif rank_r[r][p] < rank_r[r][cur]:
            partner_of_r[r] = p
            partner_of_p[p] = r
            partner_of_p[cur] = -1
            free_p.append(cur)
        else:
            free_p.append(p)
    return partner_of_p

def find_blocking_pairs(proposer_prefs: list[list[int]], receiver_prefs: list[list[int]], matching: list[int]) -> list[tuple[int, int]]:
    n = len(proposer_prefs)
    if n == 0:
        return []
    if len(matching) != n or len(set(matching)) != n or any(r < 0 or r >= n for r in matching):
        return [(-1, -1)]
    rank_p = [[0] * n for _ in range(n)]
    rank_r = [[0] * n for _ in range(n)]
    partner_r = [0] * n
    for p, r in enumerate(matching):
        partner_r[r] = p
    for p in range(n):
        for pos, r in enumerate(proposer_prefs[p]):
            rank_p[p][r] = pos
    for r in range(n):
        for pos, p in enumerate(receiver_prefs[r]):
            rank_r[r][p] = pos
    blocking = []
    for p in range(n):
        cur_r = matching[p]
        for r in range(n):
            if r == cur_r:
                continue
            if rank_p[p][r] < rank_p[p][cur_r] and rank_r[r][p] < rank_r[r][partner_r[r]]:
                blocking.append((p, r))
    return blocking

def run_self_test():
    # Edge cases n=0, n=1
    assert gale_shapley([], []) == []
    assert find_blocking_pairs([], [], []) == []
    assert gale_shapley([[0]], [[0]]) == [0]
    assert find_blocking_pairs([[0]], [[0]], [0]) == []

    # 100 random instances: stability + proposer-optimality dominance over receiver-optimal
    rng = random.Random(4316)
    for trial in range(100):
        n = rng.randint(2, 16)
        p_prefs = [rng.sample(range(n), n) for _ in range(n)]
        r_prefs = [rng.sample(range(n), n) for _ in range(n)]
        m_prop = gale_shapley(p_prefs, r_prefs)
        assert find_blocking_pairs(p_prefs, r_prefs, m_prop) == []
        # Receiver-optimal matching (swap roles)
        m_recv_inv = gale_shapley(r_prefs, p_prefs)
        m_recv = [0] * n
        for r, p in enumerate(m_recv_inv):
            m_recv[p] = r
        assert find_blocking_pairs(p_prefs, r_prefs, m_recv) == []
        # Proposer-optimality theorem: every proposer weakly prefers m_prop to m_recv
        for p in range(n):
            assert p_prefs[p].index(m_prop[p]) <= p_prefs[p].index(m_recv[p])

    # Stress test n=300
    n = 300
    p_prefs = [rng.sample(range(n), n) for _ in range(n)]
    r_prefs = [rng.sample(range(n), n) for _ in range(n)]
    t0 = time.perf_counter()
    m = gale_shapley(p_prefs, r_prefs)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert find_blocking_pairs(p_prefs, r_prefs, m) == []
    print(f"[PASS] Gale-Shapley Engine self-test: n=0/1 + 100/100 random stability & proposer-optimality + n=300 ({dt_ms:.1f}ms)")

def main():
    ap = argparse.ArgumentParser(description="Gale-Shapley O(n^2) Stable Matching Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        ap.print_help()

if __name__ == "__main__":
    main()
