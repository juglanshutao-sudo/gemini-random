"""Burrows-Wheeler Transform (BWT) + FM-Index (C[] + Occ()) Backward Search Engine."""
from __future__ import annotations


class FMIndex:
    def __init__(self, text: str):
        if "\x00" in text:
            raise ValueError("Sentinel \\x00 must not appear in input text")
        self.text = text + "\x00"
        n = len(self.text)
        # Suffix array via Python sort on suffixes (exact for simulation scale)
        self.sa = sorted(range(n), key=lambda i: self.text[i:])
        self.bwt = "".join(self.text[i - 1] for i in self.sa)
        alphabet = sorted(set(self.bwt))
        counts = {ch: self.bwt.count(ch) for ch in alphabet}
        self.C: dict[str, int] = {}
        total = 0
        for ch in alphabet:
            self.C[ch] = total
            total += counts[ch]
        # Prefix occurrence table
        self.occ: dict[str, list[int]] = {ch: [0] * (n + 1) for ch in alphabet}
        for i, ch in enumerate(self.bwt):
            for c in alphabet:
                self.occ[c][i + 1] = self.occ[c][i] + (1 if c == ch else 0)

    def invert_bwt(self) -> str:
        """Exact LF-mapping inverse BWT."""
        idx = self.bwt.index("\x00")
        out = []
        for _ in range(len(self.bwt) - 1):
            ch = self.bwt[idx]
            idx = self.C[ch] + self.occ[ch][idx]
            out.append(self.bwt[idx])
        return "".join(reversed(out)).rstrip("\x00")

    def search(self, pattern: str) -> list[int]:
        if not pattern:
            return []
        l, r = 0, len(self.bwt)
        for ch in reversed(pattern):
            if ch not in self.C:
                return []
            l = self.C[ch] + self.occ[ch][l]
            r = self.C[ch] + self.occ[ch][r]
            if l >= r:
                return []
        return sorted(self.sa[i] for i in range(l, r))
