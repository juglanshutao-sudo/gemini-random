"""Text editor buffer implementations: Gap Buffer, Piece Table (coalescing), and AVL-Balanced Rope (V2)."""
from __future__ import annotations


class GapBuffer:
    def __init__(self, text: str = "", init_gap: int = 32):
        if init_gap < 0:
            raise ValueError("init_gap must be >= 0")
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
                # Coalesce if inserting right after an adjacent add-buffer piece
                if idx > 0:
                    pb, po, pl = self._pieces[idx - 1]
                    if pb == 1 and po + pl == start:
                        self._pieces[idx - 1] = (1, po, pl + len(s))
                        return
                self._pieces.insert(idx, new_piece)
                return
            if cur < pos < cur + ln:
                left = (buf_id, off, pos - cur)
                right = (buf_id, off + (pos - cur), ln - (pos - cur))
                self._pieces[idx:idx + 1] = [left, new_piece, right]
                return
            cur += ln
        # Tail append coalescing
        lb, lo, ll = self._pieces[-1]
        if lb == 1 and lo + ll == start:
            self._pieces[-1] = (1, lo, ll + len(s))
        else:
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


LEAF_COALESCE_MAX = 64


class _RopeNode:
    __slots__ = ("left", "right", "text", "weight", "length", "height")

    def __init__(self, text: str | None = None, left: _RopeNode | None = None, right: _RopeNode | None = None):
        self.text = text
        self.left = left
        self.right = right
        if text is not None:
            self.weight = len(text)
            self.length = len(text)
            self.height = 1
        else:
            lh = left.height if left else 0
            rh = right.height if right else 0
            self.weight = left.length if left else 0
            self.length = self.weight + (right.length if right else 0)
            self.height = 1 + (lh if lh > rh else rh)


def _h(node: _RopeNode | None) -> int:
    return node.height if node is not None else 0


def _make_internal(left: _RopeNode | None, right: _RopeNode | None) -> _RopeNode | None:
    if left is None:
        return right
    if right is None:
        return left
    if left.text is not None and right.text is not None and len(left.text) + len(right.text) <= LEAF_COALESCE_MAX:
        return _RopeNode(text=left.text + right.text)
    return _RopeNode(left=left, right=right)


def _rot_right(y: _RopeNode) -> _RopeNode:
    x = y.left
    assert x is not None and x.text is None
    return _make_internal(x.left, _make_internal(x.right, y.right))


def _rot_left(x: _RopeNode) -> _RopeNode:
    y = x.right
    assert y is not None and y.text is None
    return _make_internal(_make_internal(x.left, y.left), y.right)


def _balance(node: _RopeNode | None) -> _RopeNode | None:
    if node is None or node.text is not None:
        return node
    bf = _h(node.left) - _h(node.right)
    if bf > 1:
        assert node.left is not None
        if node.left.text is None and _h(node.left.left) < _h(node.left.right):
            node = _make_internal(_rot_left(node.left), node.right)
        return _rot_right(node)
    if bf < -1:
        assert node.right is not None
        if node.right.text is None and _h(node.right.right) < _h(node.right.left):
            node = _make_internal(node.left, _rot_right(node.right))
        return _rot_left(node)
    return node


def _concat_avl(a: _RopeNode | None, b: _RopeNode | None) -> _RopeNode | None:
    if a is None:
        return b
    if b is None:
        return a
    if a.text is not None and b.text is not None and len(a.text) + len(b.text) <= LEAF_COALESCE_MAX:
        return _RopeNode(text=a.text + b.text)
    ha, hb = a.height, b.height
    if abs(ha - hb) <= 1:
        return _make_internal(a, b)
    if ha > hb + 1:
        # Join b on the right spine of a
        assert a.text is None
        return _balance(_make_internal(a.left, _concat_avl(a.right, b)))
    # hb > ha + 1: join a on the left spine of b
    assert b.text is None
    return _balance(_make_internal(_concat_avl(a, b.left), b.right))


class RopeBuffer:
    def __init__(self, text: str = ""):
        self._root = _RopeNode(text=text) if text else None

    def __len__(self) -> int:
        return self._root.length if self._root else 0

    def height(self) -> int:
        return _h(self._root)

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
            return ll, _concat_avl(lr, node.right)
        rl, rr = cls._split(node.right, pos - node.weight)
        return _concat_avl(node.left, rl), rr

    def insert(self, pos: int, s: str):
        if pos < 0 or pos > len(self):
            raise IndexError("position out of range")
        if not s:
            return
        left, right = self._split(self._root, pos)
        self._root = _concat_avl(_concat_avl(left, _RopeNode(text=s)), right)

    def delete(self, pos: int, length: int):
        if pos < 0 or length < 0 or pos + length > len(self):
            raise IndexError("delete range out of bounds")
        if length == 0:
            return
        left, rest = self._split(self._root, pos)
        _, right = self._split(rest, length)
        self._root = _concat_avl(left, right)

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
