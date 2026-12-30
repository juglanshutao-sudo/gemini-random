#!/usr/bin/env python3
"""Burrows-Wheeler Transform (BWT), LF-Mapping Inverse, and FM-Index Backward Search Engine."""
import argparse, random, sys
from typing import Dict, List, Tuple

class FMIndex:
    def __init__(self, text: str, sentinel: str = "\x00"):
        if sentinel in text:
            raise ValueError("Sentinel character must not appear in input text")
        self.sentinel = sentinel
        self.text = text + sentinel
        self.n = len(self.text)
        self.sa = self._build_sa_doubling(self.text)
        self.bwt = "".join(self.text[(idx - 1) % self.n] for idx in self.sa)

        # Build C table (first occurrence of each char in sorted F column)
        counts: Dict[str, int] = {}
        for ch in self.bwt:
            counts[ch] = counts.get(ch, 0) + 1
        self.alphabet = sorted(counts.keys())
        self.C: Dict[str, int] = {}
        total = 0
        for ch in self.alphabet:
            self.C[ch] = total
            total += counts[ch]

        # Build checkpointed Occ table (checkpoint every 32 positions for O(1) rank)
        self.cp_step = 32
        self.occ_cp: Dict[str, List[int]] = {ch: [0] for ch in self.alphabet}
        running = {ch: 0 for ch in self.alphabet}
        for i, ch in enumerate(self.bwt, 1):
            running[ch] += 1
            if i % self.cp_step == 0:
                for a in self.alphabet:
                    self.occ_cp[a].append(running[a])

    @staticmethod
    def _build_sa_doubling(s: str) -> List[int]:
        """O(n log^2 n) prefix-doubling suffix array construction using comparison sort."""
        n = len(s)
        sa = list(range(n))
        rank = [ord(c) for c in s]
        tmp = [0] * n
        k = 1
        while k < n:
            sa.sort(key=lambda i: (rank[i], rank[i + k] if i + k < n else -1))
            tmp[sa[0]] = 0
            for i in range(1, n):
                prev, cur = sa[i - 1], sa[i]
                same = (rank[prev] == rank[cur]) and ((rank[prev + k] if prev + k < n else -1) == (rank[cur + k] if cur + k < n else -1))
                tmp[cur] = tmp[prev] + (0 if same else 1)
            rank, tmp = tmp, rank
            if rank[sa[-1]] == n - 1:
                break
            k <<= 1
        return sa

    def occ(self, ch: str, pos: int) -> int:
        """Number of occurrences of ch in bwt[:pos]."""
        if ch not in self.occ_cp or pos <= 0:
            return 0
        cp_idx = pos // self.cp_step
        res = self.occ_cp[ch][cp_idx]
        start = cp_idx * self.cp_step
        bwt = self.bwt
        for i in range(start, pos):
            if bwt[i] == ch:
                res += 1
        return res

    def _range(self, pattern: str) -> Tuple[int, int]:
        lo, hi = 0, self.n
        for ch in reversed(pattern):
            if ch not in self.C:
                return 0, 0
            lo = self.C[ch] + self.occ(ch, lo)
            hi = self.C[ch] + self.occ(ch, hi)
            if lo >= hi:
                return 0, 0
        return lo, hi

    def count(self, pattern: str) -> int:
        if not pattern:
            return self.n - 1
        lo, hi = self._range(pattern)
        return hi - lo

    def locate(self, pattern: str) -> List[int]:
        if not pattern:
            return list(range(self.n - 1))
        lo, hi = self._range(pattern)
        return sorted(self.sa[i] for i in range(lo, hi))

    def inverse_bwt(self) -> str:
        """Reconstruct exact original text via canonical backward LF-mapping from row 0."""
        row = 0
        chars = []
        for _ in range(self.n - 1):
            ch = self.bwt[row]
            chars.append(ch)
            row = self.C[ch] + self.occ(ch, row)
        return "".join(reversed(chars))

def run_self_test() -> int:
    rng = random.Random(3316)
    checks = 0
    for _ in range(150):
        n = rng.randint(5, 60)
        txt = "".join(rng.choice("abca") for _ in range(n))
        fm = FMIndex(txt)
        assert fm.inverse_bwt() == txt, f"Inverse BWT mismatch on {txt}"
        for _q in range(10):
            plen = rng.randint(1, 5)
            pat = "".join(rng.choice("abcd") for _ in range(plen))
            expected = [i for i in range(n - plen + 1) if txt[i : i + plen] == pat]
            assert fm.count(pat) == len(expected), f"Count mismatch for {pat}"
            assert fm.locate(pat) == expected, f"Locate mismatch for {pat}"
            checks += 1
    # Stress test n=25,000
    big = "".join(rng.choice("ACGT") for _ in range(25000))
    fm_big = FMIndex(big)
    assert fm_big.inverse_bwt() == big
    pat = "ACGTACGT"
    exp_cnt = sum(1 for i in range(len(big) - len(pat) + 1) if big[i : i + len(pat)] == pat)
    assert fm_big.count(pat) == exp_cnt
    print(f"SELF-TEST PASSED: {checks} differential oracle checks + inverse BWT + n=25,000 stress OK.")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--text", type=str)
    ap.add_argument("--pattern", type=str)
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    if args.text is not None:
        fm = FMIndex(args.text)
        print("BWT:", repr(fm.bwt))
        if args.pattern:
            print("Count:", fm.count(args.pattern), "Locate:", fm.locate(args.pattern))

if __name__ == "__main__":
    main()
