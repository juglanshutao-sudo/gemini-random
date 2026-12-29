#!/usr/bin/env python3
"""DepGraph Cycle CLI — Python Import Graph & Tarjan SCC Cycle Detector (Batch 3 P06 - Category C)
Scans Python (.py) codebases with dotted relative module paths, resolves relative imports,
detects circular dependency SCCs via Tarjan's algorithm, computes fan-in/fan-out, and exports Mermaid/JSON.
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Dict, List, Set


def tarjan_scc(graph: Dict[str, Set[str]]) -> List[List[str]]:
    index_counter = [0]
    stack: List[str] = []
    on_stack: Set[str] = set()
    indices: Dict[str, int] = {}
    lowlink: Dict[str, int] = {}
    sccs: List[List[str]] = []

    def strongconnect(v: str) -> None:
        indices[v] = index_counter[0]
        lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(graph.get(v, set())):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            comp: List[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            sccs.append(sorted(comp))

    for node in sorted(graph.keys()):
        if node not in indices:
            strongconnect(node)
    return sccs


def find_cycles(graph: Dict[str, Set[str]]) -> List[List[str]]:
    cycles = []
    for comp in tarjan_scc(graph):
        if len(comp) > 1 or (len(comp) == 1 and comp[0] in graph.get(comp[0], set())):
            cycles.append(comp)
    return cycles


def _module_name_for_path(root: Path, p: Path) -> str:
    rel = p.relative_to(root).with_suffix("")
    parts = list(rel.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) if parts else p.stem


def _resolve_target(candidate: str, known: Set[str]) -> str | None:
    if candidate in known:
        return candidate
    parts = candidate.split(".")
    for k in range(len(parts) - 1, 0, -1):
        prefix = ".".join(parts[:k])
        if prefix in known:
            return prefix
    return None


def scan_directory(root: Path) -> Dict[str, Set[str]]:
    py_files = sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)
    file_to_mod: Dict[Path, str] = {p: _module_name_for_path(root, p) for p in py_files}
    known: Set[str] = set(file_to_mod.values())
    graph: Dict[str, Set[str]] = {m: set() for m in known}

    for p, mod in file_to_mod.items():
        is_pkg = p.name == "__init__.py"
        pkg_parts = mod.split(".") if is_pkg else mod.split(".")[:-1]
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    tgt = _resolve_target(alias.name, known)
                    if tgt and tgt != mod:
                        graph[mod].add(tgt)
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    up = node.level - 1
                    base = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
                    if node.module:
                        cand = ".".join(base + node.module.split("."))
                        tgt = _resolve_target(cand, known)
                        if tgt and tgt != mod:
                            graph[mod].add(tgt)
                    else:
                        for alias in node.names:
                            cand = ".".join(base + [alias.name])
                            tgt = _resolve_target(cand, known)
                            if tgt and tgt != mod:
                                graph[mod].add(tgt)
                elif node.module:
                    tgt = _resolve_target(node.module, known)
                    if tgt and tgt != mod:
                        graph[mod].add(tgt)
    return graph


def to_mermaid(graph: Dict[str, Set[str]]) -> str:
    lines = ["graph TD"]
    for src in sorted(graph):
        if not graph[src]:
            lines.append(f"  {src.replace('.', '_')}[\"{src}\"]")
        for dst in sorted(graph[src]):
            lines.append(f"  {src.replace('.', '_')}[\"{src}\"] --> {dst.replace('.', '_')}[\"{dst}\"]")
    return "\n".join(lines)


def analyze(root: Path) -> Dict:
    graph = scan_directory(root)
    cycles = find_cycles(graph)
    fan_in = {m: 0 for m in graph}
    for src, dsts in graph.items():
        for d in dsts:
            fan_in[d] = fan_in.get(d, 0) + 1
    metrics = {m: {"fan_out": len(graph[m]), "fan_in": fan_in[m]} for m in sorted(graph)}
    return {
        "modules": len(graph),
        "edges": sum(len(v) for v in graph.values()),
        "cycle_count": len(cycles),
        "cycles": cycles,
        "status": "FAIL" if cycles else "PASS",
        "metrics": metrics,
        "mermaid": to_mermaid(graph),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DepGraph Cycle CLI")
    parser.add_argument("directory", help="Directory to scan")
    args = parser.parse_args(argv)
    rep = analyze(Path(args.directory))
    print(json.dumps(rep, indent=2))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
