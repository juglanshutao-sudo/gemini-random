import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from string_search import search_naive, search_kmp, search_bmh, search_rabin_karp, search_two_way


def test_all_algos_agree():
    cases = [
        ("abracadabra abracadabra", "abra"),
        ("aaaaaaaaaa", "aaa"),
        ("ACGTACGTACGTTACG", "ACGT"),
        ("mississippi", "issi"),
        ("hello world", "xyz"),
        ("a" * 200 + "b", "a" * 15 + "b"),
    ]
    for text, pat in cases:
        ref, _ = search_naive(text, pat)
        for fn in (search_kmp, search_bmh, search_rabin_karp, search_two_way):
            got, _ = fn(text, pat)
            assert got == ref, f"{fn.__name__} failed on ({text[:20]}, {pat}): {got} != {ref}"


def test_linear_worst_case_guarantees():
    text = "a" * 2000 + "b"
    pat = "a" * 31 + "b"
    _, c_naive = search_naive(text, pat)
    _, c_kmp = search_kmp(text, pat)
    _, c_tw = search_two_way(text, pat)
    assert c_kmp < 3 * len(text)
    assert c_tw < 3 * len(text)
    assert c_naive > 10 * len(text)


if __name__ == "__main__":
    test_all_algos_agree()
    test_linear_worst_case_guarantees()
    print("P03 tests passed!")
