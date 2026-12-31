LEAF_MAX = 64


class RopeNode:
    __slots__ = ("left", "right", "text", "weight", "length")

    def __init__(self, text=None, left=None, right=None):
        self.text = text
        self.left = left
        self.right = right
        if text is not None:
            self.weight = len(text)
            self.length = len(text)
        else:
            self.weight = left.length if left else 0
            self.length = self.weight + (right.length if right else 0)

    def is_leaf(self):
        return self.text is not None


class Rope:
    def __init__(self, text=""):
        if not isinstance(text, str):
            raise TypeError("Rope text must be str")
        self.root = self._build(text) if text else None

    @classmethod
    def _from_node(cls, node):
        r = cls("")
        r.root = node
        return r

    def _build(self, s):
        if len(s) <= LEAF_MAX:
            return RopeNode(text=s)
        mid = len(s) // 2
        return RopeNode(left=self._build(s[:mid]), right=self._build(s[mid:]))

    def __len__(self):
        return self.root.length if self.root else 0

    def __str__(self):
        out = []
        def dfs(node):
            if node is None:
                return
            if node.is_leaf():
                out.append(node.text)
            else:
                dfs(node.left)
                dfs(node.right)
        dfs(self.root)
        return "".join(out)

    def char_at(self, idx):
        if isinstance(idx, bool) or not isinstance(idx, int):
            raise TypeError("idx must be int")
        n = len(self)
        if idx < 0:
            idx += n
        if idx < 0 or idx >= n:
            raise IndexError("index out of range")
        node = self.root
        while not node.is_leaf():
            if idx < node.weight:
                node = node.left
            else:
                idx -= node.weight
                node = node.right
        return node.text[idx]

    def concat(self, other):
        if not isinstance(other, Rope):
            raise TypeError("other must be Rope")
        if self.root is None:
            return Rope._from_node(other.root)
        if other.root is None:
            return Rope._from_node(self.root)
        return Rope._from_node(RopeNode(left=self.root, right=other.root))

    def split(self, idx):
        if isinstance(idx, bool) or not isinstance(idx, int):
            raise TypeError("idx must be int")
        n = len(self)
        if idx < 0 or idx > n:
            raise IndexError("split index out of range")
        if idx == 0:
            return Rope(""), Rope._from_node(self.root)
        if idx == n:
            return Rope._from_node(self.root), Rope("")

        def _split(node, k):
            if node is None:
                return None, None
            if node.is_leaf():
                l = RopeNode(text=node.text[:k]) if k > 0 else None
                r = RopeNode(text=node.text[k:]) if k < len(node.text) else None
                return l, r
            if k < node.weight:
                ll, lr = _split(node.left, k)
                r = RopeNode(left=lr, right=node.right) if lr else node.right
                return ll, r
            if k == node.weight:
                return node.left, node.right
            rl, rr = _split(node.right, k - node.weight)
            l = RopeNode(left=node.left, right=rl) if rl else node.left
            return l, rr

        l, r = _split(self.root, idx)
        return Rope._from_node(l), Rope._from_node(r)

    def insert(self, idx, text):
        if not isinstance(text, str):
            raise TypeError("text must be str")
        l, r = self.split(idx)
        return l.concat(Rope(text)).concat(r)

    def delete(self, start, end):
        if start < 0 or end < start or end > len(self):
            raise IndexError("delete range out of bounds")
        l, rest = self.split(start)
        _, r = rest.split(end - start)
        return l.concat(r)
