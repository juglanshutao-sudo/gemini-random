"""Text editor buffer implementations: Gap Buffer, Piece Table, and Balanced Rope."""
from __future__ import annotations


class GapBuffer:
    def __init__(self, text: str = "", init_gap: int = 32):
        self._buf = list(text) + [""] * init_gap
        self._gap_start = len(text)
        self._gap_end = len(text) + init_gap

    def __len__(self) -> int:
        return len(self._buf) - (self._gap_end - self._gap_start)

    def _move_gap(self, pos: int):
        if pos < 0 or pos > len(self):
            raise IndexError("position out of range")
        while self._gap_start > pos:
            self._gap_start -= 1
            self._gap_end -= 1
            self._buf[self._gap_end] = self._buf[self._gap_start]
        while self._gap_start < pos:
            self._buf[self._gap_start] = self._buf[self._gap_end]
            self._gap_start += 1
            self._gap_end += 1

    def _grow(self, needed: int):
        extra = max(needed, len(self._buf), 32)
        self._buf[self._gap_start:self._gap_start] = [""] * extra
        self._gap_end += extra

    def insert(self, pos: int, s: str):
        self._move_gap(pos)
        if self._gap_end - self._gap_start < len(s):
            self._grow(len(s))
        for ch in s:
            self._buf[self._gap_start] = ch
            self._gap_start += 1

    def delete(self, pos: int, length: int):
        if pos < 0 or length < 0 or pos + length > len(self):
            raise IndexError("delete range out of bounds")
        self._move_gap(pos)
        self._gap_end += length

    def get_text(self) -> str:
        return "".join(self._buf[:self._gap_start]) + "".join(self._buf[self._gap_end:])


class PieceTable:
    def __init__(self, text: str = ""):
        self._orig = text
        self._add: list[str] = []
        self._add_len = 0
        self._pieces: list[tuple[int, int, int]] = [(0, 0, len(text))] if text else []

    def __len__(self) -> int:
        return sum(p[2] for p in self._pieces)

    def insert(self, pos: int, s: str):
        if pos < 0 or pos > len(self):
            raise IndexError("position out of range")
        if not s:
            return
        start = self._add_len
        self._add.append(s)
        self._add_len += len(s)
        new_piece = (1, start, len(s))
        if not self._pieces:
            self._pieces.append(new_piece)
            return
        cur = 0
        for idx, (buf_id, off, ln) in enumerate(self._pieces):
            if pos == cur:
                self._pieces.insert(idx, new_piece)
                return
            if cur < pos < cur + ln:
                left = (buf_id, off, pos - cur)
                right = (buf_id, off + (pos - cur), ln - (pos - cur))
                self._pieces[idx:idx + 1] = [left, new_piece, right]
                return
            cur += ln
        self._pieces.append(new_piece)

    def delete(self, pos: int, length: int):
        if pos < 0 or length < 0 or pos + length > len(self):
            raise IndexError("delete range out of bounds")
        if length == 0:
            return
        end = pos + length
        out: list[tuple[int, int, int]] = []
        cur = 0
        for buf_id, off, ln in self._pieces:
            p_end = cur + ln
            if p_end <= pos or cur >= end:
                out.append((buf_id, off, ln))
            else:
                if cur < pos:
                    out.append((buf_id, off, pos - cur))
                if p_end > end:
                    cut = end - cur
                    out.append((buf_id, off + cut, p_end - end))
            cur = p_end
        self._pieces = out

    def get_text(self) -> str:
        add_str = "".join(self._add)
        chunks = []
        for buf_id, off, ln in self._pieces:
            src = self._orig if buf_id == 0 else add_str
            chunks.append(src[off:off + ln])
        return "".join(chunks)


class _RopeNode:
    __slots__ = ("left", "right", "text", "weight", "length")
    def __init__(self, text: str | None = None, left: _RopeNode | None = None, right: _RopeNode | None = None):
        self.text = text
        self.left = left
        self.right = right
        if text is not None:
            self.weight = len(text)
            self.length = len(text)
        else:
            self.weight = left.length if left else 0
            self.length = self.weight + (right.length if right else 0)


class RopeBuffer:
    def __init__(self, text: str = ""):
        self._root = _RopeNode(text=text) if text else None

    def __len__(self) -> int:
        return self._root.length if self._root else 0

    @staticmethod
    def _concat(a: _RopeNode | None, b: _RopeNode | None) -> _RopeNode | None:
        if a is None:
            return b
        if b is None:
            return a
        return _RopeNode(left=a, right=b)

    @classmethod
    def _split(cls, node: _RopeNode | None, pos: int) -> tuple[_RopeNode | None, _RopeNode | None]:
        if node is None:
            return None, None
        if node.text is not None:
            left = _RopeNode(text=node.text[:pos]) if pos > 0 else None
            right = _RopeNode(text=node.text[pos:]) if pos < len(node.text) else None
            return left, right
        if pos < node.weight:
            ll, lr = cls._split(node.left, pos)
            return ll, cls._concat(lr, node.right)
        rl, rr = cls._split(node.right, pos - node.weight)
        return cls._concat(node.left, rl), rr

    def insert(self, pos: int, s: str):
        if pos < 0 or pos > len(self):
            raise IndexError("position out of range")
        if not s:
            return
        left, right = self._split(self._root, pos)
        self._root = self._concat(self._concat(left, _RopeNode(text=s)), right)

    def delete(self, pos: int, length: int):
        if pos < 0 or length < 0 or pos + length > len(self):
            raise IndexError("delete range out of bounds")
        if length == 0:
            return
        left, rest = self._split(self._root, pos)
        _, right = self._split(rest, length)
        self._root = self._concat(left, right)

    def get_text(self) -> str:
        out: list[str] = []
        stack = [self._root] if self._root else []
        while stack:
            n = stack.pop()
            if n.text is not None:
                out.append(n.text)
            else:
                if n.right:
                    stack.append(n.right)
                if n.left:
                    stack.append(n.left)
        return "".join(out)
