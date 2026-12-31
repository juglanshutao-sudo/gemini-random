from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class State:
    length: int = 0
    link: int = -1
    next: Dict[str, int] = field(default_factory=dict)
    base_occ: int = 0


class SuffixAutomaton:
    def __init__(self, text: str = ""):
        self.states: List[State] = [State()]
        self.last: int = 0
        self.text_len: int = 0
        self._occ_ready: bool = False
        self._occ: List[int] = [0]
        for ch in text:
            self.extend(ch)

    def extend(self, ch: str) -> None:
        if not isinstance(ch, str) or len(ch) != 1:
            raise ValueError("extend() requires a single character (len == 1).")
        self._occ_ready = False
        self.text_len += 1
        cur = len(self.states)
        self.states.append(State(length=self.states[self.last].length + 1, base_occ=1))
        p = self.last
        while p != -1 and ch not in self.states[p].next:
            self.states[p].next[ch] = cur
            p = self.states[p].link
        if p == -1:
            self.states[cur].link = 0
        else:
            q = self.states[p].next[ch]
            if self.states[p].length + 1 == self.states[q].length:
                self.states[cur].link = q
            else:
                clone = len(self.states)
                self.states.append(State(
                    length=self.states[p].length + 1,
                    link=self.states[q].link,
                    next=dict(self.states[q].next),
                    base_occ=0,
                ))
                while p != -1 and self.states[p].next.get(ch) == q:
                    self.states[p].next[ch] = clone
                    p = self.states[p].link
                self.states[q].link = self.states[cur].link = clone
        self.last = cur

    def _prepare_occurrences(self) -> None:
        if self._occ_ready:
            return
        occ = [st.base_occ for st in self.states]
        order = sorted(range(len(self.states)), key=lambda i: self.states[i].length, reverse=True)
        for s in order:
            lnk = self.states[s].link
            if lnk != -1:
                occ[lnk] += occ[s]
        self._occ = occ
        self._occ_ready = True

    def contains(self, pattern: str) -> bool:
        s = 0
        for ch in pattern:
            if ch not in self.states[s].next:
                return False
            s = self.states[s].next[ch]
        return True

    def count_occurrences(self, pattern: str) -> int:
        if not pattern:
            return self.text_len + 1
        self._prepare_occurrences()
        s = 0
        for ch in pattern:
            if ch not in self.states[s].next:
                return 0
            s = self.states[s].next[ch]
        return self._occ[s]

    def distinct_substrings(self) -> int:
        total = 0
        for i in range(1, len(self.states)):
            total += self.states[i].length - self.states[self.states[i].link].length
        return total

    def longest_common_substring(self, other: str) -> str:
        s, cur_len, best_len, best_pos = 0, 0, 0, 0
        for i, ch in enumerate(other):
            while s != 0 and ch not in self.states[s].next:
                s = self.states[s].link
                cur_len = self.states[s].length
            if ch in self.states[s].next:
                s = self.states[s].next[ch]
                cur_len += 1
            if cur_len > best_len:
                best_len = cur_len
                best_pos = i
        return other[best_pos - best_len + 1 : best_pos + 1] if best_len > 0 else ""
