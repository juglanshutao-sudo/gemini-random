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
        path = []
        while a is not None and b is not None:
            if b.key < a.key:
                a, b = b, a
            path.append(a)
            a = a.right
        cur = a if a is not None else b
        while path:
            parent = path.pop()
            parent.right = cur
            if _npl(parent.left) < _npl(parent.right):
                parent.left, parent.right = parent.right, parent.left
            parent.npl = _npl(parent.right) + 1
            cur = parent
        return cur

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
        if not isinstance(other, LeftistHeap):
            raise TypeError(f"Expected LeftistHeap, got {type(other).__name__}")
        if other is self:
            raise ValueError("Cannot meld heap with itself")
        self.root = self._merge(self.root, other.root)
        self._size += other._size
        other.root = None; other._size = 0

    def verify_invariants(self) -> bool:
        if self.root is None:
            if self._size != 0: raise AssertionError("Size mismatch")
            return True
        stack = [(self.root, False)]
        npl_map = {}
        count = 0
        while stack:
            node, visited = stack.pop()
            if visited:
                ln = npl_map.get(id(node.left), -1) if node.left else -1
                rn = npl_map.get(id(node.right), -1) if node.right else -1
                if ln < rn: raise AssertionError("Leftist NPL invariant violated")
                if node.npl != rn + 1: raise AssertionError("Stored NPL mismatch")
                npl_map[id(node)] = node.npl
            else:
                count += 1
                if node.left is not None and node.left.key < node.key:
                    raise AssertionError("Heap order violated on left child")
                if node.right is not None and node.right.key < node.key:
                    raise AssertionError("Heap order violated on right child")
                stack.append((node, True))
                if node.right is not None: stack.append((node.right, False))
                if node.left is not None: stack.append((node.left, False))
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
        path = []
        while a is not None and b is not None:
            if b.key < a.key:
                a, b = b, a
            path.append(a)
            a = a.right
        cur = a if a is not None else b
        while path:
            parent = path.pop()
            parent.right = cur
            parent.left, parent.right = parent.right, parent.left
            cur = parent
        return cur

    def push(self, key: Any, val: Any = None):
        self.root = self._merge(self.root, SkewNode(key, val))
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

    def meld(self, other: "SkewHeap"):
        if not isinstance(other, SkewHeap):
            raise TypeError(f"Expected SkewHeap, got {type(other).__name__}")
        if other is self:
            raise ValueError("Cannot meld heap with itself")
        self.root = self._merge(self.root, other.root)
        self._size += other._size
        other.root = None; other._size = 0

    def verify_invariants(self) -> bool:
        if self.root is None:
            if self._size != 0: raise AssertionError("Size mismatch")
            return True
        stack = [self.root]
        count = 0
        while stack:
            node = stack.pop()
            count += 1
            if node.left is not None:
                if node.left.key < node.key: raise AssertionError("Skew heap order violated")
                stack.append(node.left)
            if node.right is not None:
                if node.right.key < node.key: raise AssertionError("Skew heap order violated")
                stack.append(node.right)
        if count != self._size:
            raise AssertionError("Size mismatch")
        return True
