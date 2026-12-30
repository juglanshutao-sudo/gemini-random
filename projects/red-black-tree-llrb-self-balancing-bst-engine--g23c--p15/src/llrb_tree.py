"""Sedgewick (2008) Left-Leaning Red-Black Tree (LLRB) with invariant verification."""
RED, BLACK = True, False

class _Node:
    __slots__ = ("key", "val", "left", "right", "color")
    def __init__(self, key, val, color=RED):
        self.key = key; self.val = val; self.left = None; self.right = None; self.color = color

def _is_red(h) -> bool:
    return bool(h is not None and h.color == RED)

def _rot_left(h: _Node) -> _Node:
    x = h.right
    h.right = x.left
    x.left = h
    x.color = h.color
    h.color = RED
    return x

def _rot_right(h: _Node) -> _Node:
    x = h.left
    h.left = x.right
    x.right = h
    x.color = h.color
    h.color = RED
    return x

def _flip(h: _Node) -> None:
    h.color = not h.color
    if h.left: h.left.color = not h.left.color
    if h.right: h.right.color = not h.right.color

class LLRBTree:
    def __init__(self):
        self.root = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def get(self, key, default=None):
        x = self.root
        while x is not None:
            if key < x.key: x = x.left
            elif key > x.key: x = x.right
            else: return x.val
        return default

    def put(self, key, val) -> None:
        self.root = self._put(self.root, key, val)
        self.root.color = BLACK

    def _put(self, h, key, val):
        if h is None:
            self._size += 1
            return _Node(key, val, RED)
        if key < h.key: h.left = self._put(h.left, key, val)
        elif key > h.key: h.right = self._put(h.right, key, val)
        else: h.val = val
        if _is_red(h.right) and not _is_red(h.left): h = _rot_left(h)
        if _is_red(h.left) and _is_red(h.left.left): h = _rot_right(h)
        if _is_red(h.left) and _is_red(h.right): _flip(h)
        return h

    def verify_invariants(self) -> tuple[bool, int]:
        if self.root is None:
            return True, 0
        if self.root.color != BLACK:
            return False, -1
        def chk(node, lo, hi):
            if node is None:
                return True, 1
            if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
                return False, -1
            if _is_red(node.right):
                return False, -1
            if _is_red(node) and _is_red(node.left):
                return False, -1
            ok_l, bh_l = chk(node.left, lo, node.key)
            ok_r, bh_r = chk(node.right, node.key, hi)
            if not (ok_l and ok_r and bh_l == bh_r):
                return False, -1
            return True, bh_l + (0 if _is_red(node) else 1)
        return chk(self.root, None, None)
