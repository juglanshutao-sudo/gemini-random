"""O(1) LFU Cache V2 (Shah, Mitra & Matani 2010) with pointer hygiene, stats, and sentinel misses."""

_MISS = object()

class _Node:
    __slots__ = ("key", "val", "freq", "prev", "next")
    def __init__(self, key, val):
        self.key = key
        self.val = val
        self.freq = 1
        self.prev = None
        self.next = None

class _DList:
    def __init__(self):
        self.head = _Node(None, None)
        self.tail = _Node(None, None)
        self.head.next = self.tail
        self.tail.prev = self.head
        self.size = 0

    def push_front(self, node: _Node) -> None:
        nxt = self.head.next
        node.prev = self.head
        node.next = nxt
        self.head.next = node
        nxt.prev = node
        self.size += 1

    def remove(self, node: _Node) -> None:
        if node.prev is None or node.next is None:
            return
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = None
        node.next = None
        self.size -= 1

    def pop_back(self):
        if self.size == 0:
            return None
        node = self.tail.prev
        self.remove(node)
        return node

class LFUCache:
    def __init__(self, capacity: int):
        self.capacity = max(0, capacity)
        self.nodes: dict = {}
        self.buckets: dict[int, _DList] = {}
        self.min_freq = 0
        self.hits = 0
        self.misses = 0

    def __len__(self) -> int:
        return len(self.nodes)

    def __contains__(self, key) -> bool:
        return key in self.nodes

    def _touch(self, node: _Node) -> None:
        f = node.freq
        bl = self.buckets[f]
        bl.remove(node)
        if bl.size == 0:
            del self.buckets[f]
            if self.min_freq == f:
                self.min_freq += 1
        node.freq += 1
        if node.freq not in self.buckets:
            self.buckets[node.freq] = _DList()
        self.buckets[node.freq].push_front(node)

    def get(self, key, default=None):
        if key not in self.nodes:
            self.misses += 1
            return default
        self.hits += 1
        node = self.nodes[key]
        self._touch(node)
        return node.val

    def put(self, key, val) -> None:
        if self.capacity == 0:
            return
        if key in self.nodes:
            node = self.nodes[key]
            node.val = val
            self._touch(node)
            return
        if len(self.nodes) >= self.capacity:
            bl = self.buckets[self.min_freq]
            evict = bl.pop_back()
            if evict is not None:
                del self.nodes[evict.key]
            if bl.size == 0:
                del self.buckets[self.min_freq]
        node = _Node(key, val)
        self.nodes[key] = node
        self.min_freq = 1
        if 1 not in self.buckets:
            self.buckets[1] = _DList()
        self.buckets[1].push_front(node)
