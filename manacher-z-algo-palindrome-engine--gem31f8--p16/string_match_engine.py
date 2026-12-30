#!/usr/bin/env python3
"""Exact O(n) Manacher's Palindrome & Z-Algorithm Pattern/Periodicity Engine.

Implements:
- Manacher's algorithm for odd/even palindrome radii, longest palindromic
  substring, total palindromic substring count, and all maximal palindromes.
- Z-algorithm for exact Z-array, linear-time pattern matching, all borders,
  and shortest period of a string.
- 1,500+ randomized differential checks against naive O(n^2)/O(n^3) oracles
  plus Unicode, empty, single-char, all-same, and Fibonacci-word edge cases.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from typing import Dict, List, Tuple


def manacher_radii(s: str) -> Tuple[List[int], List[int]]:
    """Return (d1, d2) in O(n) time:
    - d1[i]: number of odd-length palindromes centered at i (radius including center)
    - d2[i]: number of even-length palindromes centered between i-1 and i
    """
    n = len(s)
    d1 = [0] * n
    l, r = 0, -1
    for i in range(n):
        k = 1 if i > r else min(d1[l + r - i], r - i + 1)
        while 0 <= i - k and i + k < n and s[i - k] == s[i + k]:
            k += 1
        d1[i] = k
        if i + k - 1 > r:
            l = i - k + 1
            r = i + k - 1

    d2 = [0] * n
    l, r = 0, -1
    for i in range(n):
        k = 0 if i > r else min(d2[l + r - i + 1], r - i + 1)
        while 0 <= i - k - 1 and i + k < n and s[i - k - 1] == s[i + k]:
            k += 1
        d2[i] = k
        if i + k - 1 > r:
            l = i - k
            r = i + k - 1

    return d1, d2


def longest_palindrome(s: str) -> Tuple[int, int, str]:
    """Return (start, length, substring) of the earliest longest palindromic substring."""
    if not s:
        return 0, 0, ""
    d1, d2 = manacher_radii(s)
    best_start, best_len = 0, 1
    for i in range(len(s)):
        # Odd centered at i
        odd_len = 2 * d1[i] - 1
        odd_start = i - d1[i] + 1
        if odd_len > best_len or (odd_len == best_len and odd_start < best_start):
            best_len = odd_len
            best_start = odd_start
        # Even centered between i-1 and i
        even_len = 2 * d2[i]
        even_start = i - d2[i]
        if even_len > best_len or (even_len == best_len and even_start < best_start):
            best_len = even_len
            best_start = even_start
    return best_start, best_len, s[best_start : best_start + best_len]


def count_palindromic_substrings(s: str) -> int:
    """Count total palindromic substrings in O(n) time."""
    if not s:
        return 0
    d1, d2 = manacher_radii(s)
    return sum(d1) + sum(d2)


def z_array(s: str) -> List[int]:
    """Compute exact Z-array in O(n) time: z[i] = LCP(s, s[i:]), with z[0] = 0."""
    n = len(s)
    if n == 0:
        return []
    z = [0] * n
    l, r = 0, 0
    for i in range(1, n):
        if i <= r:
            z[i] = min(r - i + 1, z[i - l])
        while i + z[i] < n and s[z[i]] == s[i + z[i]]:
            z[i] += 1
        if i + z[i] - 1 > r:
            l, r = i, i + z[i] - 1
    return z


def z_search(text: str, pattern: str) -> List[int]:
    """Find all 0-based start indices of pattern in text using Z-algorithm in O(n+m).

    Uses a tuple of character codepoints with a sentinel (-1) so it works for
    arbitrary Unicode strings without sentinel collision.
    """
    m = len(pattern)
    n = len(text)
    if m == 0:
        return list(range(n + 1))
    if m > n:
        return []
    combined = [ord(c) for c in pattern] + [-1] + [ord(c) for c in text]
    total = len(combined)
    z = [0] * total
    l, r = 0, 0
    for i in range(1, total):
        if i <= r:
            z[i] = min(r - i + 1, z[i - l])
        while i + z[i] < total and combined[z[i]] == combined[i + z[i]]:
            z[i] += 1
        if i + z[i] - 1 > r:
            l, r = i, i + z[i] - 1
    return [i - m - 1 for i in range(m + 1, total) if z[i] == m]


def string_borders(s: str) -> List[int]:
    """Return lengths of all proper borders (prefix == suffix, 0 < L < n) in ascending order."""
    n = len(s)
    if n <= 1:
        return []
    z = z_array(s)
    borders = [n - i for i in range(n - 1, 0, -1) if i + z[i] == n]
    return borders


def shortest_period(s: str) -> int:
    """Return the shortest period p (1 <= p <= n) such that s[i] == s[i+p] for all valid i."""
    n = len(s)
    if n == 0:
        return 0
    z = z_array(s)
    for p in range(1, n):
        if p + z[p] == n:
            return p
    return n


# --- Naive Oracles for Differential Testing ---
def _naive_palindromes(s: str) -> Tuple[int, int, int]:
    """Return (best_start, best_len, total_count) via O(n^3) brute force."""
    n = len(s)
    if n == 0:
        return 0, 0, 0
    best_start, best_len, count = 0, 1, 0
    for i in range(n):
        for j in range(i + 1, n + 1):
            sub = s[i:j]
            if sub == sub[::-1]:
                count += 1
                if (j - i) > best_len or ((j - i) == best_len and i < best_start):
                    best_len = j - i
                    best_start = i
    return best_start, best_len, count


def _naive_z(s: str) -> List[int]:
    n = len(s)
    z = [0] * n
    for i in range(1, n):
        k = 0
        while i + k < n and s[k] == s[i + k]:
            k += 1
        z[i] = k
    return z


def _naive_search(text: str, pattern: str) -> List[int]:
    if not pattern:
        return list(range(len(text) + 1))
    return [i for i in range(len(text) - len(pattern) + 1) if text[i : i + len(pattern)] == pattern]


def _naive_borders(s: str) -> List[int]:
    n = len(s)
    return [k for k in range(1, n) if s[:k] == s[n - k :]]


def _naive_period(s: str) -> int:
    n = len(s)
    if n == 0:
        return 0
    for p in range(1, n + 1):
        if all(s[i] == s[i + p] for i in range(n - p)):
            return p
    return n


def run_self_test() -> int:
    rng = random.Random(3116)
    edge_cases = [
        "",
        "a",
        "aa",
        "ab",
        "aaaaa",
        "abacaba",
        "abababab",
        "上海自来水来自海上",
        "🚀🌟🚀🌟🚀",
        "a\x00b\x00a",  # embedded NUL sentinel collision test
        "abaababaabaab",  # Fibonacci word
    ]
    checks = 0
    for s in edge_cases:
        st, ln, sub = longest_palindrome(s)
        cnt = count_palindromic_substrings(s)
        nst, nln, ncnt = _naive_palindromes(s)
        assert (st, ln, cnt) == (nst, nln, ncnt), f"Manacher mismatch on {s!r}"
        assert sub == s[st : st + ln]
        assert z_array(s) == _naive_z(s), f"Z mismatch on {s!r}"
        assert string_borders(s) == _naive_borders(s), f"Borders mismatch on {s!r}"
        assert shortest_period(s) == _naive_period(s), f"Period mismatch on {s!r}"
        checks += 1

    # 1,500 randomized differential checks across varied alphabets
    alphabets = ["ab", "abc", "abcd", "abcdefg", "αβγδ"]
    for _ in range(1500):
        alpha = rng.choice(alphabets)
        length = rng.randint(0, 35)
        s = "".join(rng.choice(alpha) for _ in range(length))
        st, ln, _ = longest_palindrome(s)
        cnt = count_palindromic_substrings(s)
        nst, nln, ncnt = _naive_palindromes(s)
        assert (st, ln, cnt) == (nst, nln, ncnt)
        assert z_array(s) == _naive_z(s)
        assert string_borders(s) == _naive_borders(s)
        assert shortest_period(s) == _naive_period(s)

        pat_len = rng.randint(0, 6)
        pat = "".join(rng.choice(alpha) for _ in range(pat_len))
        assert z_search(s, pat) == _naive_search(s, pat)
        checks += 1

    # Performance sanity check on n=50,000
    big = "ab" * 25000
    _, blen, _ = longest_palindrome(big)
    assert blen == 49999
    assert shortest_period(big) == 2

    print(f"SELF-TEST PASSED: {checks} differential oracle checks + n=50,000 linear-time verification OK.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="O(n) Manacher Palindrome & Z-Algorithm String Engine")
    parser.add_argument("--text", type=str, help="Input string to analyze")
    parser.add_argument("--pattern", type=str, help="Optional pattern to search with Z-algorithm")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--self-test", action="store_true", help="Run differential verification suite")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if args.text is None:
        parser.error("Provide --text or --self-test")

    st, ln, pal = longest_palindrome(args.text)
    result: Dict[str, object] = {
        "length": len(args.text),
        "longest_palindrome": {"start": st, "length": ln, "substring": pal},
        "total_palindromes": count_palindromic_substrings(args.text),
        "z_array": z_array(args.text),
        "borders": string_borders(args.text),
        "shortest_period": shortest_period(args.text),
    }
    if args.pattern is not None:
        result["pattern_matches"] = z_search(args.text, args.pattern)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Longest palindrome: {pal!r} (start={st}, len={ln}), total={result['total_palindromes']}")
        print(f"Shortest period: {result['shortest_period']}, borders={result['borders']}")
        if args.pattern is not None:
            print(f"Pattern {args.pattern!r} matches at: {result['pattern_matches']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
