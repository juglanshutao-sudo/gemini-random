from collections import deque


class AhoCorasick:
    def __init__(self, patterns):
        if isinstance(patterns, (str, bytes)):
            raise TypeError("patterns must be an iterable of strings, not a single str/bytes")
        self.goto = [{}]
        self.fail = [0]
        self.out = [[]]
        for pat in patterns:
            if not isinstance(pat, str):
                raise TypeError("each pattern must be a str")
            if pat:
                self._add_pattern(pat)
        self._build_fail_links()

    def _add_pattern(self, pat: str):
        state = 0
        for ch in pat:
            if ch not in self.goto[state]:
                self.goto[state][ch] = len(self.goto)
                self.goto.append({})
                self.fail.append(0)
                self.out.append([])
            state = self.goto[state][ch]
        if pat not in self.out[state]:
            self.out[state].append(pat)

    def _build_fail_links(self):
        q = deque()
        for ch, nxt in self.goto[0].items():
            self.fail[nxt] = 0
            q.append(nxt)
        while q:
            r = q.popleft()
            for ch, u in self.goto[r].items():
                q.append(u)
                state = self.fail[r]
                while state != 0 and ch not in self.goto[state]:
                    state = self.fail[state]
                self.fail[u] = self.goto[state].get(ch, 0)
                self.out[u].extend(self.out[self.fail[u]])

    def find_all(self, text: str):
        if not isinstance(text, str):
            raise TypeError("text must be a str")
        state = 0
        matches = []
        for idx, ch in enumerate(text):
            while state != 0 and ch not in self.goto[state]:
                state = self.fail[state]
            state = self.goto[state].get(ch, 0)
            for pat in self.out[state]:
                matches.append((idx - len(pat) + 1, idx + 1, pat))
        return matches

    def find_non_overlapping(self, text: str):
        all_m = sorted(self.find_all(text), key=lambda m: (m[0], -(m[1] - m[0])))
        out, last_end = [], -1
        for s, e, pat in all_m:
            if s >= last_end:
                out.append((s, e, pat))
                last_end = e
        return out
