"""RFC 6570 (Levels 1-4) URI Template Expansion Engine."""
import re
from urllib.parse import quote
from typing import Any, Dict

OPS = {
    "":  {"first": "",  "sep": ",", "named": False, "ifemp": "",  "allow": "U"},
    "+": {"first": "",  "sep": ",", "named": False, "ifemp": "",  "allow": "U+R"},
    "#": {"first": "#", "sep": ",", "named": False, "ifemp": "",  "allow": "U+R"},
    ".": {"first": ".", "sep": ".", "named": False, "ifemp": "",  "allow": "U"},
    "/": {"first": "/", "sep": "/", "named": False, "ifemp": "",  "allow": "U"},
    ";": {"first": ";", "sep": ";", "named": True,  "ifemp": "",  "allow": "U"},
    "?": {"first": "?", "sep": "&", "named": True,  "ifemp": "=", "allow": "U"},
    "&": {"first": "&", "sep": "&", "named": True,  "ifemp": "=", "allow": "U"},
}
SAFE_U = "-._~"
SAFE_UR = "-._~:/?#[]@!$&'()*+,;="
VAR_RE = re.compile(r"^((?:[A-Za-z0-9_]|%[0-9A-Fa-f]{2})+(?:\.(?:[A-Za-z0-9_]|%[0-9A-Fa-f]{2})+)*)(?::([1-9][0-9]{0,3})|(\*))?$")


def _encode(val: str, allow: str) -> str:
    safe = SAFE_UR if allow == "U+R" else SAFE_U
    if allow == "U+R":
        # Preserve existing pct-encoded triples
        return re.sub(r"%([0-9A-Fa-f]{2})|.", lambda m: m.group(0) if m.group(1) else quote(m.group(0), safe=safe), val)
    return quote(val, safe=safe)


def expand(template: str, variables: Dict[str, Any]) -> str:
    if not isinstance(template, str):
        raise ValueError("template must be str")
    if not isinstance(variables, dict):
        raise ValueError("variables must be dict")
    out = []
    i = 0
    n = len(template)
    while i < n:
        ch = template[i]
        if ch == "{":
            j = template.find("}", i + 1)
            if j == -1:
                raise ValueError("unclosed '{' in template")
            expr = template[i + 1 : j]
            if not expr:
                raise ValueError("empty expression {}")
            op = expr[0] if expr[0] in OPS and expr[0] != "" else ""
            spec = OPS[op]
            varlist = (expr[1:] if op else expr).split(",")
            parts = []
            for vspec in varlist:
                m = VAR_RE.match(vspec)
                if not m:
                    raise ValueError(f"invalid var spec: {vspec}")
                name, max_len, explode = m.group(1), m.group(2), bool(m.group(3))
                if name not in variables or variables[name] is None:
                    continue
                val = variables[name]
                if isinstance(val, bool):
                    val = "true" if val else "false"
                if max_len is not None and isinstance(val, (list, tuple, dict)):
                    raise ValueError(f"prefix modifier not allowed on composite variable: {name}")
                if isinstance(val, (list, tuple)):
                    items = [str(x) for x in val if x is not None]
                    if not items:
                        continue
                    if explode:
                        for it in items:
                            enc = _encode(it, spec["allow"])
                            if spec["named"]:
                                parts.append(f"{name}={enc}" if it else f"{name}{spec['ifemp']}")
                            else:
                                parts.append(enc)
                    else:
                        joined = ",".join(_encode(it, spec["allow"]) for it in items)
                        parts.append(f"{name}={joined}" if spec["named"] else joined)
                elif isinstance(val, dict):
                    items = [(str(k), str(v)) for k, v in val.items() if v is not None]
                    if not items:
                        continue
                    if explode:
                        for k, v in items:
                            ek, ev = _encode(k, spec["allow"]), _encode(v, spec["allow"])
                            parts.append(f"{ek}={ev}" if (v or not spec["named"]) else f"{ek}{spec['ifemp']}")
                    else:
                        joined = ",".join(f"{_encode(k, spec['allow'])},{_encode(v, spec['allow'])}" for k, v in items)
                        parts.append(f"{name}={joined}" if spec["named"] else joined)
                else:
                    s = str(val)
                    if max_len is not None:
                        s = s[: int(max_len)]
                    enc = _encode(s, spec["allow"])
                    if spec["named"]:
                        parts.append(f"{name}={enc}" if s else f"{name}{spec['ifemp']}")
                    else:
                        parts.append(enc)
            if parts:
                out.append(spec["first"] + spec["sep"].join(parts))
            i = j + 1
        elif ch == "}":
            raise ValueError("stray '}' in template")
        else:
            out.append(ch)
            i += 1
    return "".join(out)
