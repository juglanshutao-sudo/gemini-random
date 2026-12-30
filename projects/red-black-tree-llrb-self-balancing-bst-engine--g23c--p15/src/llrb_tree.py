"""Left-Leaning Red-Black Tree (Sedgewick 2008) V2: full put, delete, delete_min, delete_max, height & size-checked invariants."""
RED, BLACK = True, False

class _Node:
    __slots__ = ("key", "val", "left", "right", "color")
    def __init__(self, key, val, color=RED):
        self.key = key; self.val = val; self.left = None; self.right = None; self.color = color

def _is_red(n) -> bool:
    return n is not None and n.color == RED

def _rot_left(h):
    x = h.right; h.right = x.left; x.left = h; x.color = h.color; h.color = RED; return x

def _rot_right(h):
    x = h.left; h.left = x.right; x.right = h; x.color = h.color; h.color = RED; return x

def _flip(h):
    h.color = not h.color
    if h.left: h.left.color = not h.left.color
    if h.right: h.right.color = not h.right.color

def _fix_up(h):
    if _is_red(h.right) and not _is_red(h.left): h = _rot_left(h)
    if _is_red(h.left) and _is_red(h.left.left): h = _rot_right(h)
    if _is_red(h.left) and _is_red(h.right): _flip(h)
    return h

def _move_red_left(h):
    _flip(h)
    if h.right and _is_red(h.right.left):
        h.right = _rot_right(h.right)
        h = _rot_left(h)
        _flip(h)
    return h

def _move_red_right(h):
    _flip(h)
    if h.left and _is_red(h.left.left):
        h = _rot_right(h)
        _flip(h)
    return h

class LLRBTree:
    def __init__(self):
        self.root = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def __contains__(self, key) -> bool:
        return self.get(key) is not None

    def get(self, key):
        x = self.root
        while x is not None:
            if key < x.key: x = x.left
            elif key > x.key: x = x.right
            else: return x.val
        return None

    def _min_node(self, x):
        while x.left is not None: x = x.left
        return x

    def min(self):
        if self.root is None: raise ValueError("Empty tree")
        return self._min_node(self.root).key

    def max(self):
        if self.root is None: raise ValueError("Empty tree")
        x = self.root
        while x.right is not None: x = x.right
        return x.key

    def items(self):
        def _in(x):
            if x is None: return
            yield from _in(x.left)
            yield (x.key, x.val)
            yield from _in(x.right)
        return list(_in(self.root))

    def height(self) -> int:
        def _h(x): return 0 if x is None else 1 + max(_h(x.left), _h(x.right))
        return _h(self.root)

    def put(self, key, val):
        def _put(h, k, v):
            if h is None:
                self._size += 1
                return _Node(k, v, RED)
            if k < h.key: h.left = _put(h.left, k, v)
            elif k > h.key: h.right = _put(h.right, k, v)
            else: h.val = v
            return _fix_up(h)
        self.root = _put(self.root, key, val)
        self.root.color = BLACK

    def _delete_min(self, h):
        if h.left is None:
            return None
        if not _is_red(h.left) and not _is_red(h.left.left):
            h = _move_red_left(h)
        h.left = self._delete_min(h.left)
        return _fix_up(h)

    def delete_min(self):
        if self.root is None: raise ValueError("Empty tree")
        if not _is_red(self.root.left) and not _is_red(self.root.right):
            self.root.color = RED
        self.root = self._delete_min(self.root)
        self._size -= 1
        if self.root is not None: self.root.color = BLACK

    def delete(self, key) -> bool:
        if key not in self:
            return False
        def _del(h, k):
            if k < h.key:
                if not _is_red(h.left) and not _is_red(h.left.left):
                    h = _move_red_left(h)
                h.left = _del(h.left, k)
            else:
                if _is_red(h.left):
                    h = _rot_right(h)
                if k == h.key and h.right is None:
                    return None
                if not _is_red(h.right) and not _is_red(h.right.left):
                    h = _move_red_right(h)
                if k == h.key:
                    m = self._min_node(h.right)
                    h.key, h.val = m.key, m.val
                    h.right = self._delete_min(h.right)
                else:
                    h.right = _del(h.right, k)
            return _fix_up(h)
        if not _is_red(self.root.left) and not _is_red(self.root.right):
            self.root.color = RED
        self.root = _del(self.root, key)
        self._size -= 1
        if self.root is not None:
            self.root.color = BLACK
        return True

    def verify_invariants(self) -> tuple[bool, int]:
        if self.root is None:
            return (self._size == 0), 0
        if _is_red(self.root):
            return False, -1
        count = [0]
        def _check(n, lo, hi):
            if n is None: return True, 1
            count[0] += 1
            if (lo is not None and n.key <= lo) or (hi is not None and n.key >= hi): return False, -1
            if _is_red(n.right): return False, -1
            if _is_red(n) and _is_red(n.left): return False, -1
            ok_l, bh_l = _check(n.left, lo, n.key)
            ok_r, bh_r = _check(n.right, n.key, hi)
            if not (ok_l and ok_r and bh_l == bh_r): return False, -1
            return True, bh_l + (0 if _is_red(n) else 1)
        ok, bh = _check(self.root, None, None)
        return (ok and count[0] == self._size), bh
