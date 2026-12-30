import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from string_search import search_naive, search_kmp, search_bmh, search_rabin_karp, search_two_way


def test_all_algos_agree_and_edge_cases():
    cases = [
        ("abracadabra abracadabra", "abra"),
        ("aaaaaaaaaa", "aaa"),
        ("ACGTACGTACGTTACG", "ACGT"),
        ("mississippi", "issi"),
        ("hello world", "xyz"),
        ("a" * 200 + "b", "a" * 15 + "b"),
        ("a" * 200, "b" + "a" * 15),
        ("x", "x"),
        ("x", "xy"),
        ("abc", ""),
        ("ābācābā", "ābā"),
    ]
    for text, pat in cases:
        ref, _ = search_naive(text, pat)
        for fn in (search_kmp, search_bmh, search_rabin_karp, search_two_way):
            got, _ = fn(text, pat)
            assert got == ref, f"{fn.__name__} failed on ({text[:20]}, {pat}): {got} != {ref}"


def test_bmh_adversarial_vs_linear_kmp_twoway():
    text = "a" * 2000
    pat = "b" + "a" * 31
    _, c_bmh = search_bmh(text, pat)
    _, c_kmp = search_kmp(text, pat)
    _, c_tw = search_two_way(text, pat)
    assert c_bmh > 20 * len(text), f"BMH should degrade to O(nm), got {c_bmh}"
    assert c_kmp <= 2 * len(text)
    assert c_tw <= 2 * len(text)


def test_deterministic_fuzz():
    rng = random.Random(99)
    for _ in range(200):
        n = rng.randint(5, 40)
        m = rng.randint(1, min(10, n))
        text = "".join(rng.choice("ab") for _ in range(n))
        pat = "".join(rng.choice("ab") for _ in range(m))
        ref, _ = search_naive(text, pat)
        for fn in (search_kmp, search_bmh, search_rabin_karp, search_two_way):
            got, _ = fn(text, pat)
            assert got == ref


if __name__ == "__main__":
    test_all_algos_agree_and_edge_cases()
    test_bmh_adversarial_vs_linear_kmp_twoway()
    test_deterministic_fuzz()
    print("P03 V2 tests passed!")
