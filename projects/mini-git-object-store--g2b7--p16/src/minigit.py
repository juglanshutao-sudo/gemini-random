#!/usr/bin/env python3
"""
P16: mini-git-object-store — Content-addressable Git-compatible object store + Myers diff + 3-way merge.
Implements:
- Exact Git object wire format: zlib(f"{obj_type} {len(payload)}\\0" + payload) keyed by SHA-1 hex
- blob / tree / commit creation, branch refs, commit log traversal, lowest common ancestor (LCA)
- Myers O(ND) shortest-edit-script diff
- 3-way line merge with standard <<<<<<< / ======= / >>>>>>> conflict markers
- fsck integrity verifier (hash re-computation + tree/commit reference reachability)
"""
from __future__ import annotations

import hashlib
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class MiniGitRepo:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.git_dir = self.root / ".minigit"
        self.objects_dir = self.git_dir / "objects"
        self.refs_dir = self.git_dir / "refs" / "heads"
        self.head_file = self.git_dir / "HEAD"

    def init(self) -> None:
        self.objects_dir.mkdir(parents=True, exist_ok=True)
        self.refs_dir.mkdir(parents=True, exist_ok=True)
        if not self.head_file.exists():
            self.head_file.write_text("ref: refs/heads/main\n", encoding="utf-8")

    def hash_object(self, data: bytes, obj_type: str = "blob", write: bool = True) -> str:
        header = f"{obj_type} {len(data)}\0".encode("ascii")
        store = header + data
        oid = hashlib.sha1(store).hexdigest()
        if write:
            obj_dir = self.objects_dir / oid[:2]
            obj_dir.mkdir(parents=True, exist_ok=True)
            obj_path = obj_dir / oid[2:]
            if not obj_path.exists():
                obj_path.write_bytes(zlib.compress(store))
        return oid

    def read_object(self, oid: str) -> Tuple[str, bytes]:
        obj_path = self.objects_dir / oid[:2] / oid[2:]
        raw = zlib.decompress(obj_path.read_bytes())
        nul = raw.index(b"\0")
        header = raw[:nul].decode("ascii")
        obj_type, size_str = header.split(" ", 1)
        payload = raw[nul + 1:]
        if len(payload) != int(size_str):
            raise ValueError(f"Corrupt object {oid}: size mismatch")
        return obj_type, payload

    def write_tree(self, files: Dict[str, bytes]) -> str:
        """Write deterministic flat/nested tree entries sorted by path."""
        lines = []
        for path in sorted(files.keys()):
            blob_oid = self.hash_object(files[path], "blob", write=True)
            lines.append(f"100644 blob {blob_oid}\t{path}")
        return self.hash_object(("\n".join(lines) + "\n").encode("utf-8"), "tree", write=True)

    def read_tree(self, tree_oid: str) -> Dict[str, str]:
        obj_type, payload = self.read_object(tree_oid)
        assert obj_type == "tree"
        out: Dict[str, str] = {}
        for line in payload.decode("utf-8").splitlines():
            if not line.strip():
                continue
            meta, path = line.split("\t", 1)
            _, _, oid = meta.split(" ")
            out[path] = oid
        return out

    def current_branch(self) -> str:
        head = self.head_file.read_text(encoding="utf-8").strip()
        if head.startswith("ref: "):
            return head[5:]
        return head

    def get_ref(self, ref: str) -> Optional[str]:
        p = self.git_dir / ref
        if p.exists():
            return p.read_text(encoding="utf-8").strip()
        return None

    def set_ref(self, ref: str, oid: str) -> None:
        p = self.git_dir / ref
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(oid + "\n", encoding="utf-8")

    def head_oid(self) -> Optional[str]:
        return self.get_ref(self.current_branch())

    def commit(self, files: Dict[str, bytes], message: str, parents: Optional[List[str]] = None, author: str = "Gemini Lab <lab@example.local>") -> str:
        tree_oid = self.write_tree(files)
        if parents is None:
            cur = self.head_oid()
            parents = [cur] if cur else []
        lines = [f"tree {tree_oid}"]
        for p in parents:
            lines.append(f"parent {p}")
        lines.append(f"author {author}")
        lines.append("")
        lines.append(message)
        oid = self.hash_object(("\n".join(lines) + "\n").encode("utf-8"), "commit", write=True)
        self.set_ref(self.current_branch(), oid)
        return oid

    def parse_commit(self, oid: str) -> Dict:
        obj_type, payload = self.read_object(oid)
        assert obj_type == "commit"
        text = payload.decode("utf-8")
        head_part, _, msg = text.partition("\n\n")
        parents = []
        tree = ""
        author = ""
        for line in head_part.splitlines():
            if line.startswith("tree "):
                tree = line[5:]
            elif line.startswith("parent "):
                parents.append(line[7:])
            elif line.startswith("author "):
                author = line[7:]
        return {"oid": oid, "tree": tree, "parents": parents, "author": author, "message": msg.strip()}

    def create_branch(self, name: str, start_oid: Optional[str] = None) -> None:
        oid = start_oid or self.head_oid()
        if not oid:
            raise ValueError("Cannot branch before initial commit")
        self.set_ref(f"refs/heads/{name}", oid)

    def checkout_branch(self, name: str) -> None:
        ref = f"refs/heads/{name}"
        if self.get_ref(ref) is None:
            raise ValueError(f"Unknown branch: {name}")
        self.head_file.write_text(f"ref: {ref}\n", encoding="utf-8")

    def _all_ancestors(self, start: str) -> set[str]:
        anc = set()
        q = [start]
        while q:
            cur = q.pop(0)
            if cur in anc:
                continue
            anc.add(cur)
            q.extend(self.parse_commit(cur)["parents"])
        return anc

    def find_lca(self, oid_a: str, oid_b: str) -> Optional[str]:
        common = self._all_ancestors(oid_a) & self._all_ancestors(oid_b)
        if not common:
            return None
        # Maximal common ancestor: exclude any common ancestor strictly dominated by another
        strict_anc = set()
        for c in common:
            strict_anc |= (self._all_ancestors(c) - {c})
        lcas = sorted(common - strict_anc)
        return lcas[0] if lcas else next(iter(common))

    def fsck(self) -> Dict:
        checked = 0
        corrupt = []
        for sub in sorted(self.objects_dir.iterdir()):
            if not sub.is_dir() or len(sub.name) != 2:
                continue
            for obj_file in sorted(sub.iterdir()):
                oid = sub.name + obj_file.name
                checked += 1
                try:
                    raw = zlib.decompress(obj_file.read_bytes())
                    actual = hashlib.sha1(raw).hexdigest()
                    if actual != oid:
                        corrupt.append({"oid": oid, "reason": f"sha1 mismatch ({actual})"})
                    else:
                        otype, _ = self.read_object(oid)
                        if otype == "commit":
                            c = self.parse_commit(oid)
                            for ref_oid in [c["tree"]] + c["parents"]:
                                if not (self.objects_dir / ref_oid[:2] / ref_oid[2:]).exists():
                                    corrupt.append({"oid": oid, "reason": f"missing ref {ref_oid}"})
                        elif otype == "tree":
                            for b_oid in self.read_tree(oid).values():
                                if not (self.objects_dir / b_oid[:2] / b_oid[2:]).exists():
                                    corrupt.append({"oid": oid, "reason": f"missing blob {b_oid}"})
                except Exception as exc:
                    corrupt.append({"oid": oid, "reason": str(exc)})
        return {"objects_checked": checked, "corrupt_count": len(corrupt), "corrupt": corrupt, "ok": len(corrupt) == 0}


def myers_diff(a: List[str], b: List[str]) -> List[Tuple[str, str]]:
    """Myers O(ND) shortest-edit-script diff returning list of (' ', line) | ('-', line) | ('+', line)."""
    n, m = len(a), len(b)
    max_d = n + m
    v: Dict[int, int] = {1: 0}
    trace: List[Dict[int, int]] = []

    for d in range(max_d + 1):
        trace.append(dict(v))
        for k in range(-d, d + 1, 2):
            if k == -d or (k != d and v.get(k - 1, -1) < v.get(k + 1, -1)):
                x = v.get(k + 1, 0)
            else:
                x = v.get(k - 1, 0) + 1
            y = x - k
            while x < n and y < m and a[x] == b[y]:
                x += 1
                y += 1
            v[k] = x
            if x >= n and y >= m:
                # Backtrack
                ops: List[Tuple[str, str]] = []
                cx, cy = n, m
                for step in range(d, 0, -1):
                    vp = trace[step]
                    ck = cx - cy
                    if ck == -step or (ck != step and vp.get(ck - 1, -1) < vp.get(ck + 1, -1)):
                        prev_k = ck + 1
                    else:
                        prev_k = ck - 1
                    prev_x = vp.get(prev_k, 0)
                    prev_y = prev_x - prev_k
                    while cx > prev_x and cy > prev_y:
                        ops.append((" ", a[cx - 1]))
                        cx -= 1
                        cy -= 1
                    if cx == prev_x:
                        ops.append(("+", b[cy - 1]))
                        cy -= 1
                    else:
                        ops.append(("-", a[cx - 1]))
                        cx -= 1
                while cx > 0 and cy > 0:
                    ops.append((" ", a[cx - 1]))
                    cx -= 1
                    cy -= 1
                ops.reverse()
                return ops
    return []


def three_way_merge(base: str, ours: str, theirs: str, label_ours: str = "HEAD", label_theirs: str = "MERGE") -> Tuple[str, bool]:
    """Line-level 3-way merge using base-aligned Myers edits; returns (merged_text, has_conflict)."""
    b_lines = base.splitlines()
    o_lines = ours.splitlines()
    t_lines = theirs.splitlines()

    if ours == theirs:
        return ours, False
    if ours == base:
        return theirs, False
    if theirs == base:
        return ours, False

    def map_edits(src: List[str], dst: List[str]) -> Dict[int, List[str]]:
        """Map each base line index i (and trailing slot len(src)) to replacement chunks."""
        ops = myers_diff(src, dst)
        chunks: Dict[int, List[str]] = {i: [] for i in range(len(src) + 1)}
        bi = 0
        insert_slot: Optional[int] = None
        for tag, line in ops:
            if tag == " ":
                chunks[bi].append(line)
                bi += 1
                insert_slot = None
            elif tag == "-":
                if insert_slot is None:
                    insert_slot = bi
                bi += 1
            elif tag == "+":
                slot = insert_slot if insert_slot is not None else bi
                chunks[slot].append(line)
        return chunks

    o_map = map_edits(b_lines, o_lines)
    t_map = map_edits(b_lines, t_lines)

    merged: List[str] = []
    has_conflict = False
    for i in range(len(b_lines) + 1):
        base_seg = [b_lines[i]] if i < len(b_lines) else []
        o_seg = o_map[i]
        t_seg = t_map[i]
        if o_seg == t_seg:
            merged.extend(o_seg)
        elif o_seg == base_seg:
            merged.extend(t_seg)
        elif t_seg == base_seg:
            merged.extend(o_seg)
        else:
            has_conflict = True
            merged.append(f"<<<<<<< {label_ours}")
            merged.extend(o_seg)
            merged.append("=======")
            merged.extend(t_seg)
            merged.append(f">>>>>>> {label_theirs}")

    had_nl = base.endswith("\n") or ours.endswith("\n") or theirs.endswith("\n")
    return "\n".join(merged) + ("\n" if (merged and had_nl) else ""), has_conflict
