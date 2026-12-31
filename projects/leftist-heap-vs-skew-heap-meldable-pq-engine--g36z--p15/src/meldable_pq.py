from typing import Any, Optional, Tuple

class LeftistNode:
    __slots__ = ("key", "val", "left", "right", "npl")
    def __init__(self, key: Any, val: Any = None):
        self.key = key; self.val = val
        self.left: Optional["LeftistNode"] = None
        self.right: Optional["LeftistNode"] = None
        self.npl = 0

def _npl(node: Optional[LeftistNode]) -> int:
    return -1 if node is None else node.npl

class LeftistHeap:
    def __init__(self):
        self.root: Optional[LeftistNode] = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _merge(a: Optional[LeftistNode], b: Optional[LeftistNode]) -> Optional[LeftistNode]:
        if a is None: return b
        if b is None: return a
        if b.key < a.key:
            a, b = b, a
        a.right = LeftistHeap._merge(a.right, b)
        if _npl(a.left) < _npl(a.right):
            a.left, a.right = a.right, a.left
        a.npl = _npl(a.right) + 1
        return a

    def push(self, key: Any, val: Any = None):
        self.root = self._merge(self.root, LeftistNode(key, val))
        self._size += 1

    def peek(self) -> Tuple[Any, Any]:
        if self.root is None:
            raise IndexError("peek from empty heap")
        return (self.root.key, self.root.val)

    def pop(self) -> Tuple[Any, Any]:
        if self.root is None:
            raise IndexError("pop from empty heap")
        top = (self.root.key, self.root.val)
        self.root = self._merge(self.root.left, self.root.right)
        self._size -= 1
        return top

    def meld(self, other: "LeftistHeap"):
        if other is self:
            raise ValueError("Cannot meld heap with itself")
        self.root = self._merge(self.root, other.root)
        self._size += other._size
        other.root = None; other._size = 0

    def verify_invariants(self) -> bool:
        count = 0
        def check(node: Optional[LeftistNode]) -> int:
            nonlocal count
            if node is None:
                return -1
            count += 1
            if node.left is not None and node.left.key < node.key:
                raise AssertionError("Heap order violated on left child")
            if node.right is not None and node.right.key < node.key:
                raise AssertionError("Heap order violated on right child")
            ln = check(node.left); rn = check(node.right)
            if ln < rn:
                raise AssertionError("Leftist NPL invariant violated")
            if node.npl != rn + 1:
                raise AssertionError("Stored NPL mismatch")
            return node.npl
        check(self.root)
        if count != self._size:
            raise AssertionError("Size mismatch")
        return True

class SkewNode:
    __slots__ = ("key", "val", "left", "right")
    def __init__(self, key: Any, val: Any = None):
        self.key = key; self.val = val
        self.left: Optional["SkewNode"] = None
        self.right: Optional["SkewNode"] = None

class SkewHeap:
    def __init__(self):
        self.root: Optional[SkewNode] = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @staticmethod
    def _merge(a: Optional[SkewNode], b: Optional[SkewNode]) -> Optional[SkewNode]:
        if a is None: return b
        if b is None: return a
        if b.key < a.key:
            a, b = b, a
        a.right = SkewHeap._merge(a.right, b)
        a.left, a.right = a.right, a.left
        return a

    def push(self, key: Any, val: Any = None):
        self.root = self._merge(self.root, SkewNode(key, val))
        self._size += 1

    def pop(self) -> Tuple[Any, Any]:
        if self.root is None:
            raise IndexError("pop from empty heap")
        top = (self.root.key, self.root.val)
        self.root = self._merge(self.root.left, self.root.right)
        self._size -= 1
        return top

    def meld(self, other: "SkewHeap"):
        if other is self:
            raise ValueError("Cannot meld heap with itself")
        self.root = self._merge(self.root, other.root)
        self._size += other._size
        other.root = None; other._size = 0

    def verify_invariants(self) -> bool:
        count = 0
        def check(node: Optional[SkewNode]):
            nonlocal count
            if node is None:
                return
            count += 1
            if node.left is not None and node.left.key < node.key:
                raise AssertionError("Skew heap order violated")
            if node.right is not None and node.right.key < node.key:
                raise AssertionError("Skew heap order violated")
            check(node.left); check(node.right)
        check(self.root)
        if count != self._size:
            raise AssertionError("Size mismatch")
        return True
