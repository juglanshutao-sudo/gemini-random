#!/usr/bin/env python3
"""Self-Adjusting Splay Tree Engine (Sleator & Tarjan, 1985).
Supports insert, search, delete, split, join, range_query, BST invariant verification,
and working-set Zipf locality depth measurement.
"""
import argparse, json, random

class _Node:
    __slots__ = ("key", "val", "left", "right", "parent")
    def __init__(self, key, val=None, parent=None):
        self.key = key
        self.val = val
        self.left = None
        self.right = None
        self.parent = parent

class SplayTree:
    def __init__(self):
        self.root = None
        self.size = 0
        self.rotations = 0

    def _rotate_left(self, x: _Node):
        y = x.right
        x.right = y.left
        if y.left:
            y.left.parent = x
        y.parent = x.parent
        if x.parent is None:
            self.root = y
        elif x is x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y
        self.rotations += 1

    def _rotate_right(self, x: _Node):
        y = x.left
        x.left = y.right
        if y.right:
            y.right.parent = x
        y.parent = x.parent
        if x.parent is None:
            self.root = y
        elif x is x.parent.right:
            x.parent.right = y
        else:
            x.parent.left = y
        y.right = x
        x.parent = y
        self.rotations += 1

    def _splay(self, x: _Node):
        while x.parent is not None:
            p = x.parent
            g = p.parent
            if g is None:  # Zig
                if x is p.left:
                    self._rotate_right(p)
                else:
                    self._rotate_left(p)
            elif x is p.left and p is g.left:  # Zig-Zig
                self._rotate_right(g)
                self._rotate_right(p)
            elif x is p.right and p is g.right:  # Zig-Zig
                self._rotate_left(g)
                self._rotate_left(p)
            elif x is p.right and p is g.left:  # Zig-Zag
                self._rotate_left(p)
                self._rotate_right(g)
            else:  # Zig-Zag
                self._rotate_right(p)
                self._rotate_left(g)

    def insert(self, key, val=None):
        if self.root is None:
            self.root = _Node(key, val)
            self.size = 1
            return
        cur = self.root
        while True:
            if key == cur.key:
                cur.val = val
                self._splay(cur)
                return
            elif key < cur.key:
                if cur.left is None:
                    cur.left = _Node(key, val, cur)
                    self.size += 1
                    self._splay(cur.left)
                    return
                cur = cur.left
            else:
                if cur.right is None:
                    cur.right = _Node(key, val, cur)
                    self.size += 1
                    self._splay(cur.right)
                    return
                cur = cur.right

    def search(self, key) -> tuple[bool, int]:
        cur = self.root
        last = None
        depth = 0
        while cur is not None:
            last = cur
            depth += 1
            if key == cur.key:
                self._splay(cur)
                return True, depth
            cur = cur.left if key < cur.key else cur.right
        if last is not None:
            self._splay(last)
        return False, depth

    def delete(self, key) -> bool:
        found, _ = self.search(key)
        if not found:
            return False
        left_sub = self.root.left
        right_sub = self.root.right
        if left_sub:
            left_sub.parent = None
        if right_sub:
            right_sub.parent = None
        if left_sub is None:
            self.root = right_sub
        else:
            # Splay max of left_sub to its root, then attach right_sub
            self.root = left_sub
            m = left_sub
            while m.right is not None:
                m = m.right
            self._splay(m)
            m.right = right_sub
            if right_sub:
                right_sub.parent = m
        self.size -= 1
        return True

    def inorder(self) -> list:
        res = []
        st = []
        cur = self.root
        while cur or st:
            while cur:
                st.append(cur); cur = cur.left
            cur = st.pop()
            res.append(cur.key)
            cur = cur.right
        return res

    def split(self, key) -> tuple["SplayTree", "SplayTree"]:
        left_t, right_t = SplayTree(), SplayTree()
        if self.root is None:
            return left_t, right_t
        self.search(key)
        if self.root.key <= key:
            right_sub = self.root.right
            self.root.right = None
            if right_sub:
                right_sub.parent = None
            left_t.root = self.root
            right_t.root = right_sub
        else:
            left_sub = self.root.left
            self.root.left = None
            if left_sub:
                left_sub.parent = None
            left_t.root = left_sub
            right_t.root = self.root
        self.root = None; self.size = 0
        left_t.size = len(left_t.inorder())
        right_t.size = len(right_t.inorder())
        return left_t, right_t

    @staticmethod
    def join(left_t: "SplayTree", right_t: "SplayTree") -> "SplayTree":
        out = SplayTree()
        if left_t.root is None:
            out.root, out.size = right_t.root, right_t.size
            return out
        out.root = left_t.root
        m = out.root
        while m.right is not None:
            m = m.right
        out._splay(m)
        m.right = right_t.root
        if right_t.root:
            right_t.root.parent = m
        out.size = left_t.size + right_t.size
        return out

    def verify_invariants(self) -> bool:
        if self.root is None:
            return self.size == 0
        assert self.root.parent is None
        cnt = 0
        prev = None
        def dfs(node):
            nonlocal cnt, prev
            if node is None: return
            if node.left:
                assert node.left.parent is node
                dfs(node.left)
            if prev is not None:
                assert prev < node.key
            prev = node.key
            cnt += 1
            if node.right:
                assert node.right.parent is node
                dfs(node.right)
        dfs(self.root)
        assert cnt == self.size
        return True

    def range_query(self, lo, hi) -> list:
        res = []
        def dfs(node):
            if node is None: return
            if node.key > lo: dfs(node.left)
            if lo <= node.key <= hi: res.append(node.key)
            if node.key < hi: dfs(node.right)
        dfs(self.root)
        return res

def self_test():
    rng = random.Random(42)
    st = SplayTree()
    ref = set()
    for x in rng.sample(range(2000), 600):
        st.insert(x, x * 2); ref.add(x)
    assert st.size == len(ref) and st.inorder() == sorted(ref)
    for x in rng.sample(sorted(ref), 200):
        assert st.delete(x) is True
        ref.remove(x)
    assert st.size == len(ref) and st.inorder() == sorted(ref)
    assert st.delete(-999) is False
    # Working-set locality test: hot set of 8 keys queried 400 times
    hot = sorted(ref)[:8]
    depths = [st.search(rng.choice(hot))[1] for _ in range(400)]
    mean_hot_depth = sum(depths[50:]) / len(depths[50:])
    assert mean_hot_depth < 4.5, f"Expected working-set locality depth < 4.5, got {mean_hot_depth}"
    assert st.verify_invariants()
    rq = st.range_query(200, 600)
    assert rq == sorted(x for x in ref if 200 <= x <= 600)
    lt, rt = st.split(1000)
    assert lt.verify_invariants() and rt.verify_invariants()
    merged = SplayTree.join(lt, rt)
    assert merged.verify_invariants() and merged.inorder() == sorted(ref)
    print(json.dumps({"status": "PASS", "remaining_size": merged.size, "rotations": st.rotations, "mean_hot_depth": round(mean_hot_depth, 3), "split_join_verified": True}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    self_test()

if __name__ == "__main__":
    main()
