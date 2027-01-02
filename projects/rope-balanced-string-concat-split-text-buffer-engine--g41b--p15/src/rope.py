LEAF_MAX = 64


class RopeNode:
    __slots__ = ("left", "right", "text", "weight", "length", "height")

    def __init__(self, text: str | None = None, left=None, right=None):
        if text is not None:
            self.text = text
            self.left = None
            self.right = None
            self.weight = len(text)
            self.length = len(text)
            self.height = 1
        else:
            self.text = None
            self.left = left
            self.right = right
            self.weight = left.length if left else 0
            self.length = self.weight + (right.length if right else 0)
            lh = left.height if left else 0
            rh = right.height if right else 0
            self.height = 1 + (lh if lh > rh else rh)

    def is_leaf(self) -> bool:
        return self.text is not None


def _height(node: RopeNode | None) -> int:
    return node.height if node is not None else 0


def _balance_factor(node: RopeNode) -> int:
    return _height(node.left) - _height(node.right)


def _rotate_right(y: RopeNode) -> RopeNode:
    x = y.left
    new_y = RopeNode(left=x.right, right=y.right)
    return RopeNode(left=x.left, right=new_y)


def _rotate_left(x: RopeNode) -> RopeNode:
    y = x.right
    new_x = RopeNode(left=x.left, right=y.left)
    return RopeNode(left=new_x, right=y.right)


def _rebalance(node: RopeNode) -> RopeNode:
    if node.is_leaf():
        return node
    bf = _balance_factor(node)
    if bf > 1:
        if _balance_factor(node.left) < 0:
            node = RopeNode(left=_rotate_left(node.left), right=node.right)
        return _rotate_right(node)
    if bf < -1:
        if _balance_factor(node.right) > 0:
            node = RopeNode(left=node.left, right=_rotate_right(node.right))
        return _rotate_left(node)
    return node


def _join(left: RopeNode | None, right: RopeNode | None) -> RopeNode | None:
    if left is None:
        return right
    if right is None:
        return left
    if left.is_leaf() and right.is_leaf() and left.length + right.length <= LEAF_MAX:
        return RopeNode(text=left.text + right.text)
    lh, rh = left.height, right.height
    if abs(lh - rh) <= 1:
        return RopeNode(left=left, right=right)
    if lh > rh + 1:
        return _rebalance(RopeNode(left=left.left, right=_join(left.right, right)))
    return _rebalance(RopeNode(left=_join(left, right.left), right=right.right))


class Rope:
    """AVL-balanced immutable Rope text buffer with O(log N) concat, split, insert, delete, and char_at."""

    def __init__(self, text: str = "", _root: RopeNode | None = None):
        if _root is not None:
            self.root = _root
        else:
            if not isinstance(text, str):
                raise TypeError("text must be str")
            self.root = self._build(text) if text else None

    @classmethod
    def _build(cls, text: str) -> RopeNode:
        if len(text) <= LEAF_MAX:
            return RopeNode(text=text)
        mid = len(text) // 2
        return RopeNode(left=cls._build(text[:mid]), right=cls._build(text[mid:]))

    def __len__(self) -> int:
        return self.root.length if self.root else 0

    @property
    def height(self) -> int:
        return _height(self.root)

    def __str__(self) -> str:
        if not self.root:
            return ""
        parts: list[str] = []
        stack: list[RopeNode] = [self.root]
        while stack:
            node = stack.pop()
            if node.is_leaf():
                parts.append(node.text)
            else:
                if node.right is not None:
                    stack.append(node.right)
                if node.left is not None:
                    stack.append(node.left)
        return "".join(parts)

    def char_at(self, idx: int) -> str:
        if isinstance(idx, bool) or not isinstance(idx, int):
            raise TypeError("idx must be int")
        n = len(self)
        if idx < 0:
            idx += n
        if idx < 0 or idx >= n:
            raise IndexError("Rope index out of range")
        node = self.root
        while not node.is_leaf():
            if idx < node.weight:
                node = node.left
            else:
                idx -= node.weight
                node = node.right
        return node.text[idx]

    def concat(self, other: "Rope") -> "Rope":
        if not isinstance(other, Rope):
            raise TypeError("other must be Rope")
        return Rope(_root=_join(self.root, other.root))

    def split(self, idx: int) -> tuple["Rope", "Rope"]:
        if isinstance(idx, bool) or not isinstance(idx, int):
            raise TypeError("idx must be int")
        n = len(self)
        if idx < 0 or idx > n:
            raise IndexError("Split index out of range")
        if idx == 0:
            return Rope(""), self
        if idx == n:
            return self, Rope("")

        def _split(node: RopeNode, i: int) -> tuple[RopeNode | None, RopeNode | None]:
            if node.is_leaf():
                l_txt, r_txt = node.text[:i], node.text[i:]
                return (RopeNode(text=l_txt) if l_txt else None, RopeNode(text=r_txt) if r_txt else None)
            if i == node.weight:
                return node.left, node.right
            if i < node.weight:
                ll, lr = _split(node.left, i)
                return ll, _join(lr, node.right)
            rl, rr = _split(node.right, i - node.weight)
            return _join(node.left, rl), rr

        l_root, r_root = _split(self.root, idx)
        return Rope(_root=l_root), Rope(_root=r_root)

    def insert(self, idx: int, text: str) -> "Rope":
        left, right = self.split(idx)
        return left.concat(Rope(text)).concat(right)

    def delete(self, start: int, end: int) -> "Rope":
        if isinstance(start, bool) or isinstance(end, bool) or not isinstance(start, int) or not isinstance(end, int):
            raise TypeError("start and end must be int")
        if start < 0 or end < start or end > len(self):
            raise IndexError("Delete range out of bounds")
        left, rest = self.split(start)
        _, right = rest.split(end - start)
        return left.concat(right)
