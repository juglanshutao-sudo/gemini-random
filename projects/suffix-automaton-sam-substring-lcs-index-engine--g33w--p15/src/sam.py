"""Online O(n) Suffix Automaton (SAM) for substring search, distinct count, occurrences, and LCS."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class _State:
    length: int = 0
    link: int = -1
    transitions: Dict[str, int] = field(default_factory=dict)
    occ: int = 0


class SuffixAutomaton:
    def __init__(self, text: str = ""):
        self.states: List[_State] = [_State(0, -1)]
        self.last = 0
        self._occ_ready = False
        for ch in text:
            self.extend(ch)

    def extend(self, ch: str) -> None:
        self._occ_ready = False
        cur = len(self.states)
        self.states.append(_State(length=self.states[self.last].length + 1, link=-1, occ=1))
        p = self.last
        while p != -1 and ch not in self.states[p].transitions:
            self.states[p].transitions[ch] = cur
            p = self.states[p].link
        if p == -1:
            self.states[cur].link = 0
        else:
            q = self.states[p].transitions[ch]
            if self.states[p].length + 1 == self.states[q].length:
                self.states[cur].link = q
            else:
                clone = len(self.states)
                self.states.append(_State(
                    length=self.states[p].length + 1,
                    link=self.states[q].link,
                    transitions=dict(self.states[q].transitions),
                    occ=0,
                ))
                while p != -1 and self.states[p].transitions.get(ch) == q:
                    self.states[p].transitions[ch] = clone
                    p = self.states[p].link
                self.states[q].link = self.states[cur].link = clone
        self.last = cur

    def _prepare_occurrences(self) -> None:
        if self._occ_ready:
            return
        order = sorted(range(1, len(self.states)), key=lambda s: self.states[s].length, reverse=True)
        for s in order:
            lnk = self.states[s].link
            if lnk >= 0:
                self.states[lnk].occ += self.states[s].occ
        self._occ_ready = True

    def contains(self, pattern: str) -> bool:
        v = 0
        for ch in pattern:
            v = self.states[v].transitions.get(ch, -1)
            if v == -1:
                return False
        return True

    def count_occurrences(self, pattern: str) -> int:
        if not pattern:
            return 0
        self._prepare_occurrences()
        v = 0
        for ch in pattern:
            v = self.states[v].transitions.get(ch, -1)
            if v == -1:
                return 0
        return self.states[v].occ

    def count_distinct_substrings(self) -> int:
        return sum(self.states[s].length - self.states[self.states[s].link].length for s in range(1, len(self.states)))

    def longest_common_substring(self, other: str) -> str:
        v = 0
        l = 0
        best_len = 0
        best_pos = 0
        for i, ch in enumerate(other):
            while v > 0 and ch not in self.states[v].transitions:
                v = self.states[v].link
                l = self.states[v].length
            if ch in self.states[v].transitions:
                v = self.states[v].transitions[ch]
                l += 1
            if l > best_len:
                best_len = l
                best_pos = i
        return other[best_pos - best_len + 1 : best_pos + 1] if best_len > 0 else ""
