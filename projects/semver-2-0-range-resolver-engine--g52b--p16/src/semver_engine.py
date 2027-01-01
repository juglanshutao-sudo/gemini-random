"""Full SemVer 2.0.0 Parser, Precedence Comparator & Caret/Tilde/Comparator Range Resolver."""
import re
from dataclasses import dataclass

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)


@dataclass(frozen=True)
class SemVer:
    major: int
    minor: int
    patch: int
    prerelease: tuple[str, ...] = ()
    build: str = ""

    def _cmp_key(self):
        if not self.prerelease:
            return (self.major, self.minor, self.patch, 1, ())
        parts = tuple((0, int(p)) if p.isdigit() else (1, p) for p in self.prerelease)
        return (self.major, self.minor, self.patch, 0, parts)

    def __lt__(self, other: "SemVer") -> bool:
        return self._cmp_key() < other._cmp_key()

    def __le__(self, other: "SemVer") -> bool:
        return self._cmp_key() <= other._cmp_key()

    def __eq__(self, other: object) -> bool:
        return isinstance(other, SemVer) and self._cmp_key() == other._cmp_key()

    def __str__(self) -> str:
        s = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            s += "-" + ".".join(self.prerelease)
        if self.build:
            s += "+" + self.build
        return s


def parse_semver(s: str) -> SemVer:
    if not isinstance(s, str):
        raise ValueError("Version must be string")
    m = SEMVER_RE.match(s.strip())
    if not m:
        raise ValueError(f"Invalid SemVer 2.0.0: {s!r}")
    pre = tuple(m.group(4).split(".")) if m.group(4) else ()
    return SemVer(int(m.group(1)), int(m.group(2)), int(m.group(3)), pre, m.group(5) or "")


def _match_single(v: SemVer, token: str) -> bool:
    if token.startswith("^"):
        base = parse_semver(token[1:])
        if base.major > 0:
            upper = SemVer(base.major + 1, 0, 0)
        elif base.minor > 0:
            upper = SemVer(0, base.minor + 1, 0)
        else:
            upper = SemVer(0, 0, base.patch + 1)
        return base <= v < upper and (not v.prerelease or (v.major, v.minor, v.patch) == (base.major, base.minor, base.patch))
    if token.startswith("~"):
        base = parse_semver(token[1:])
        upper = SemVer(base.major, base.minor + 1, 0)
        return base <= v < upper and (not v.prerelease or (v.major, v.minor, v.patch) == (base.major, base.minor, base.patch))
    for op in (">=", "<=", ">", "<", "="):
        if token.startswith(op):
            rhs = parse_semver(token[len(op):])
            if op == ">=": return v >= rhs
            if op == "<=": return v <= rhs
            if op == ">": return v > rhs
            if op == "<": return v < rhs
            return v == rhs
    return v == parse_semver(token)


def satisfies(version: str | SemVer, range_expr: str) -> bool:
    v = version if isinstance(version, SemVer) else parse_semver(version)
    for clause in range_expr.split("||"):
        tokens = clause.strip().split()
        if tokens and all(_match_single(v, t) for t in tokens):
            return True
    return False


def max_satisfying(versions: list[str], range_expr: str) -> str | None:
    matched = [parse_semver(vs) for vs in versions if satisfies(vs, range_expr)]
    return str(max(matched)) if matched else None
