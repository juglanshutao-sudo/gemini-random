"""Emacs-Style Gap Buffer Text Editor Engine with O(1) Local Edit & Undo/Redo."""


class GapBuffer:
    def __init__(self, initial: str = "", gap_size: int = 32):
        if not isinstance(initial, str):
            raise TypeError("initial must be str")
        if isinstance(gap_size, bool) or not isinstance(gap_size, int) or gap_size < 1:
            raise ValueError("gap_size must be an int >= 1")
        self._buf = list(initial) + [""] * gap_size
        self._gap_start = len(initial)
        self._gap_end = len(self._buf)
        self._undo: list[tuple[str, int, str]] = []
        self._redo: list[tuple[str, int, str]] = []

    def __len__(self) -> int:
        return len(self._buf) - (self._gap_end - self._gap_start)

    @property
    def cursor(self) -> int:
        return self._gap_start

    def _grow(self, needed: int) -> None:
        gap = self._gap_end - self._gap_start
        if gap >= needed:
            return
        add = max(needed - gap, len(self._buf), 32)
        self._buf[self._gap_start:self._gap_start] = [""] * add
        self._gap_end += add

    def move(self, pos: int) -> None:
        if isinstance(pos, bool) or not isinstance(pos, int) or not (0 <= pos <= len(self)):
            raise IndexError("Cursor out of bounds")
        while pos < self._gap_start:
            self._gap_start -= 1
            self._gap_end -= 1
            self._buf[self._gap_end] = self._buf[self._gap_start]
        while pos > self._gap_start:
            self._buf[self._gap_start] = self._buf[self._gap_end]
            self._gap_start += 1
            self._gap_end += 1

    def insert(self, text: str, record: bool = True) -> None:
        if not isinstance(text, str):
            raise TypeError("insert text must be str")
        if not text:
            return
        pos = self._gap_start
        self._grow(len(text))
        for ch in text:
            self._buf[self._gap_start] = ch
            self._gap_start += 1
        if record:
            self._undo.append(("ins", pos, text))
            self._redo.clear()

    def delete(self, count: int = 1, record: bool = True) -> str:
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError("delete count must be int")
        if count < 0 or count > self._gap_start:
            raise IndexError("Delete count out of bounds")
        deleted = "".join(self._buf[self._gap_start - count:self._gap_start])
        self._gap_start -= count
        if record and deleted:
            self._undo.append(("del", self._gap_start, deleted))
            self._redo.clear()
        return deleted

    def undo(self) -> bool:
        if not self._undo:
            return False
        op, pos, txt = self._undo.pop()
        if op == "ins":
            self.move(pos + len(txt))
            self.delete(len(txt), record=False)
        else:
            self.move(pos)
            self.insert(txt, record=False)
        self._redo.append((op, pos, txt))
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        op, pos, txt = self._redo.pop()
        if op == "ins":
            self.move(pos)
            self.insert(txt, record=False)
        else:
            self.move(pos + len(txt))
            self.delete(len(txt), record=False)
        self._undo.append((op, pos, txt))
        return True

    def text(self) -> str:
        return "".join(self._buf[:self._gap_start]) + "".join(self._buf[self._gap_end:])
