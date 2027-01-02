import json
from .sam import SuffixAutomaton


def main():
    sam = SuffixAutomaton("abracadabra")
    print(json.dumps({
        "states": len(sam.states),
        "distinct_substrings": sam.count_distinct_substrings(),
        "occ_abra": sam.count_occurrences("abra"),
        "lcs_with_cadabrax": sam.longest_common_substring("zzcadabrax"),
    }, indent=2))


if __name__ == "__main__":
    main()
