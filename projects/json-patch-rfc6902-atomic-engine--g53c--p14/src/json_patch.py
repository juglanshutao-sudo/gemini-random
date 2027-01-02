import re
"""Zero-dependency RFC 6901 JSON Pointer & RFC 6902 JSON Patch Atomic Engine."""
import copy
from typing import Any, List, Tuple


class PatchError(ValueError):
    pass


def _decode_token(tok: str) -> str:
    if re.search(r"~(?![01])", tok):
        raise PatchError(f"invalid RFC 6901 tilde escape in token: {tok}")
    return tok.replace("~1", "/").replace("~0", "~")


def _encode_token(tok: str) -> str:
    return tok.replace("~", "~0").replace("/", "~1")


def parse_pointer(ptr: str) -> List[str]:
    if not isinstance(ptr, str):
        raise PatchError("pointer must be str")
    if ptr == "":
        return []
    if not ptr.startswith("/"):
        raise PatchError(f"JSON Pointer must start with '/': {ptr}")
    return [_decode_token(p) for p in ptr.split("/")[1:]]


def _parse_index(tok: str, length: int, allow_dash: bool = False) -> int:
    if allow_dash and tok == "-":
        return length
    if not re.fullmatch(r"0|[1-9][0-9]*", tok):
        raise PatchError(f"invalid array index: {tok}")
    idx = int(tok)
    if idx < 0 or idx > (length if allow_dash else length - 1):
        raise PatchError(f"array index out of bounds: {idx}")
    return idx


def resolve_pointer(doc: Any, ptr: str) -> Any:
    cur = doc
    for tok in parse_pointer(ptr):
        if isinstance(cur, dict):
            if tok not in cur:
                raise PatchError(f"missing key: {tok}")
            cur = cur[tok]
        elif isinstance(cur, list):
            idx = _parse_index(tok, len(cur), allow_dash=False)
            cur = cur[idx]
        else:
            raise PatchError(f"cannot traverse non-container at {tok}")
    return cur


def _resolve_parent(doc: Any, ptr: str) -> Tuple[Any, str]:
    tokens = parse_pointer(ptr)
    if not tokens:
        raise PatchError("empty pointer has no parent")
    cur = doc
    for tok in tokens[:-1]:
        if isinstance(cur, dict):
            if tok not in cur:
                raise PatchError(f"missing parent key: {tok}")
            cur = cur[tok]
        elif isinstance(cur, list):
            cur = cur[_parse_index(tok, len(cur), allow_dash=False)]
        else:
            raise PatchError("cannot traverse non-container")
    return cur, tokens[-1]


def _json_equal(a: Any, b: Any) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    return a == b


def apply_patch(doc: Any, ops: List[dict]) -> Any:
    """Atomically apply RFC 6902 patch list; rolls back completely on any failure."""
    if not isinstance(ops, list):
        raise PatchError("patch must be a list of operations")
    work = copy.deepcopy(doc)
    for op_obj in ops:
        if not isinstance(op_obj, dict) or "op" not in op_obj or "path" not in op_obj:
            raise PatchError("operation requires 'op' and 'path'")
        op = op_obj["op"]
        path = op_obj["path"]
        if not isinstance(path, str):
            raise PatchError("path must be str")
        if op == "add":
            if "value" not in op_obj:
                raise PatchError("add requires 'value'")
            val = copy.deepcopy(op_obj["value"])
            if path == "":
                work = val
            else:
                parent, tok = _resolve_parent(work, path)
                if isinstance(parent, dict):
                    parent[tok] = val
                elif isinstance(parent, list):
                    idx = _parse_index(tok, len(parent), allow_dash=True)
                    parent.insert(idx, val)
                else:
                    raise PatchError("add target parent must be object or array")
        elif op == "remove":
            parent, tok = _resolve_parent(work, path)
            if isinstance(parent, dict):
                if tok not in parent:
                    raise PatchError(f"cannot remove missing key: {tok}")
                del parent[tok]
            elif isinstance(parent, list):
                del parent[_parse_index(tok, len(parent), allow_dash=False)]
            else:
                raise PatchError("remove target parent must be object or array")
        elif op == "replace":
            if "value" not in op_obj:
                raise PatchError("replace requires 'value'")
            val = copy.deepcopy(op_obj["value"])
            if path == "":
                work = val
            else:
                parent, tok = _resolve_parent(work, path)
                if isinstance(parent, dict):
                    if tok not in parent:
                        raise PatchError(f"cannot replace missing key: {tok}")
                    parent[tok] = val
                elif isinstance(parent, list):
                    parent[_parse_index(tok, len(parent), allow_dash=False)] = val
                else:
                    raise PatchError("replace target parent must be object or array")
        elif op == "move":
            if "from" not in op_obj:
                raise PatchError("move requires 'from'")
            frm = op_obj["from"]
            if not isinstance(frm, str):
                raise PatchError("from must be str")
            if path == frm:
                resolve_pointer(work, frm)
                continue
            if path.startswith(frm + "/"):
                raise PatchError("cannot move a location into a proper child of itself")
            val = resolve_pointer(work, frm)
            work = apply_patch(work, [{"op": "remove", "path": frm}, {"op": "add", "path": path, "value": val}])
        elif op == "copy":
            if "from" not in op_obj:
                raise PatchError("copy requires 'from'")
            val = resolve_pointer(work, op_obj["from"])
            work = apply_patch(work, [{"op": "add", "path": path, "value": val}])
        elif op == "test":
            if "value" not in op_obj:
                raise PatchError("test requires 'value'")
            actual = resolve_pointer(work, path)
            if not _json_equal(actual, op_obj["value"]):
                raise PatchError(f"test failed at {path}")
        else:
            raise PatchError(f"unsupported op: {op}")
    return work


def diff_docs(src: Any, dst: Any, prefix: str = "") -> List[dict]:
    if _json_equal(src, dst):
        return []
    if isinstance(src, dict) and isinstance(dst, dict):
        ops = []
        for k in sorted(src.keys()):
            p = f"{prefix}/{_encode_token(k)}"
            if k not in dst:
                ops.append({"op": "remove", "path": p})
            else:
                ops.extend(diff_docs(src[k], dst[k], p))
        for k in sorted(dst.keys()):
            if k not in src:
                ops.append({"op": "add", "path": f"{prefix}/{_encode_token(k)}", "value": copy.deepcopy(dst[k])})
        return ops
    return [{"op": "replace", "path": prefix, "value": copy.deepcopy(dst)}]
