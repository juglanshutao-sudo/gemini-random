import json
import random
import time
from .veb_tree import VEBTree


def main():
    rng = random.Random(42)
    veb = VEBTree(16)
    keys = rng.sample(range(65536), 2000)
    t0 = time.perf_counter()
    for k in keys:
        veb.insert(k)
    t_ins = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    hits = sum(1 for q in range(0, 65536, 32) if veb.successor(q) is not None)
    t_succ = (time.perf_counter() - t1) * 1000.0
    print(json.dumps({"universe": 65536, "inserted": len(keys), "insert_ms": round(t_ins, 3), "succ_2048_ms": round(t_succ, 3), "hits": hits}, indent=2))


if __name__ == "__main__":
    main()
