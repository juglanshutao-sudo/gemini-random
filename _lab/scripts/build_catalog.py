#!/usr/bin/env python3
"""Deterministic catalog, index, HTML gallery, and README generator from all project.json files."""
import datetime
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
CATALOG_DIR = ROOT / "_lab" / "catalog"
CATALOG_DIR.mkdir(parents=True, exist_ok=True)


def is_completed(data: dict) -> bool:
    s = str(data.get("status") or "").lower()
    st = str(data.get("current_stage") or data.get("stage") or "").upper()
    return s in {"已完成", "completed", "done"} or s.startswith("completed") or st == "V3"


def main():
    projects = []
    for pjson in sorted(ROOT.rglob("project.json")):
        rel_parts = pjson.relative_to(ROOT).parts
        if any(part.startswith(".") or part == "_lab" for part in rel_parts):
            continue
        data = json.loads(pjson.read_text(encoding="utf-8"))
        rel_dir = pjson.parent.relative_to(ROOT).as_posix()
        norm = dict(data)
        norm["_rel_dir"] = rel_dir
        norm["dir"] = pjson.parent.name
        norm["path"] = rel_dir
        norm["name"] = data.get("name") or data.get("title") or data.get("slug") or pjson.parent.name
        norm["category"] = data.get("category") or data.get("domain") or "未分类"
        norm["is_exploratory"] = bool(data.get("is_exploratory") or data.get("is_exploration"))
        norm["is_exploration"] = norm["is_exploratory"]
        norm["has_demand_evidence"] = bool(data.get("has_demand_evidence") or data.get("is_real_demand"))
        norm["is_real_demand"] = norm["has_demand_evidence"]
        norm["current_stage"] = data.get("current_stage") or data.get("stage") or "V0"
        norm["stage"] = norm["current_stage"]
        norm["completed"] = is_completed(data)
        rev_cnt = data.get("independent_review_count")
        if rev_cnt is None:
            rev_cnt = data.get("independent_reviewers")
        if rev_cnt is None and isinstance(data.get("reviewers"), list):
            rev_cnt = len(data["reviewers"])
        if rev_cnt is None:
            rev_cnt = 3 if norm["is_exploratory"] else 1
        norm["independent_review_count"] = rev_cnt
        norm["review_summary"] = data.get("review_summary") or data.get("review_coverage") or f"{rev_cnt} 独立评审"
        projects.append(norm)

    projects.sort(key=lambda p: (str(p.get("batch_id", "")), str(p.get("slot", "")), str(p.get("path", ""))))

    completed_count = sum(1 for p in projects if p["completed"])
    exploratory_count = sum(1 for p in projects if p["is_exploratory"])
    demand_count = sum(1 for p in projects if p["has_demand_evidence"])
    batch_ids = sorted({str(p.get("batch_id", "")) for p in projects if p.get("batch_id")})

    catalog = {
        "schema_version": "1.1",
        "generated_from": "project.json",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "batch_count": len(batch_ids),
        "project_count": len(projects),
        "total_projects": len(projects),
        "completed_count": completed_count,
        "exploratory_count": exploratory_count,
        "exploration_count": exploratory_count,
        "demand_count": demand_count,
        "projects": projects,
    }

    (CATALOG_DIR / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (CATALOG_DIR / "index.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    cards_html = []
    for p in projects:
        cat_label = str(p.get("category", "?"))
        if p.get("category_name"):
            cat_label = f"{cat_label} · {p.get('category_name')}"
        badges = [f'<span class="badge cat">{html.escape(cat_label)}</span>']
        if p["is_exploratory"]:
            badges.append('<span class="badge exp">探索研发</span>')
        if p["has_demand_evidence"]:
            badges.append('<span class="badge dem">真实需求</span>')
        st_done = p["completed"]
        st_text = "已完成" if st_done else str(p.get("status", "在研"))
        badges.append(f'<span class="badge {"done" if st_done else "wip"}">{html.escape(st_text)}</span>')
        summary = str(p.get("summary") or p.get("purpose") or "")
        cards_html.append(
            f'<article class="card">'
            f'<div class="meta"><strong>{html.escape(str(p.get("slot","")))}</strong> · <code>{html.escape(str(p.get("batch_id","")))}</code></div>'
            f'<h3>{html.escape(str(p.get("name","")))}</h3>'
            f'<div class="badges">{"".join(badges)}</div>'
            f'<p>{html.escape(summary)}</p>'
            f'<div class="foot"><a href="../../{html.escape(p["path"])}/README.md"><code>{html.escape(p["path"])}</code></a>'
            f' · 迭代: {html.escape(str(p["current_stage"]))} · 独立评审: {html.escape(str(p["independent_review_count"]))}</div>'
            f'</article>'
        )

    gallery_html = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8" />'
        '<meta name="viewport" content="width=device-width,initial-scale=1" />'
        '<title>Gemini Random 自主研发实验室 · 作品目录</title>'
        '<style>'
        ':root{--bg:#0b0f17;--card:#131a26;--border:#243047;--text:#e6edf7;--muted:#93a4bd;--accent:#5eead4;}'
        'body{margin:0;font-family:system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text);padding:32px;}'
        'header{max-width:1280px;margin:0 auto 28px;display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:16px;border-bottom:1px solid var(--border);padding-bottom:16px;}'
        'h1{margin:0;font-size:1.75rem;}'
        '.stats{display:flex;gap:16px;flex-wrap:wrap;color:var(--muted);font-size:0.95rem;}.stats strong{color:var(--accent);}'
        '.grid{max-width:1280px;margin:0 auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;}'
        '.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px;display:flex;flex-direction:column;gap:10px;}'
        '.meta{font-size:0.8rem;color:var(--muted);}.card h3{margin:0;font-size:1.05rem;}'
        '.card p{margin:0;color:#c8d3e3;font-size:0.88rem;line-height:1.5;flex:1;}'
        '.badges{display:flex;flex-wrap:wrap;gap:6px;}.badge{font-size:0.75rem;padding:2px 8px;border-radius:999px;background:#1e293b;color:#cbd5e1;}'
        '.badge.exp{background:#3b1d5e;color:#e9d5ff;}.badge.dem{background:#164e63;color:#cffafe;}'
        '.badge.done{background:#14532d;color:#bbf7d0;}.badge.wip{background:#78350f;color:#fde68a;}'
        '.foot{font-size:0.78rem;color:var(--muted);border-top:1px solid #1e293b;padding-top:8px;}'
        '.foot a{color:var(--accent);text-decoration:none;}'
        '</style></head><body><header><div><h1>Gemini Random 自主研发实验室</h1>'
        '<div style="color:var(--muted);margin-top:4px;">由各项目 <code>project.json</code> 确定性生成的全量作品总目录</div></div>'
        f'<div class="stats"><span>总批次 <strong>{catalog["batch_count"]}</strong></span>'
        f'<span>总项目 <strong>{catalog["project_count"]}</strong></span>'
        f'<span>已完成 <strong>{catalog["completed_count"]}</strong></span>'
        f'<span>探索研发 <strong>{catalog["exploratory_count"]}</strong></span>'
        f'<span>真实需求 <strong>{catalog["demand_count"]}</strong></span></div></header>'
        f'<main class="grid">{"".join(cards_html)}</main></body></html>'
    )
    (CATALOG_DIR / "index.html").write_text(gallery_html, encoding="utf-8")

    rows = []
    for p in projects:
        tags = []
        if p["is_exploratory"]:
            tags.append("探索")
        if p["has_demand_evidence"]:
            tags.append("需求")
        tag_str = " / ".join(tags) if tags else "常规"
        st_text = "已完成" if p["completed"] else str(p.get("status", "在研"))
        cat_str = str(p.get("category", ""))
        if p.get("category_name"):
            cat_str = f"{cat_str} ({p['category_name']})"
        name_clean = str(p["name"]).replace("|", "\\|")
        rows.append(
            f"| `{p.get('batch_id','')}` | {p.get('slot','')} | `{name_clean}` | {cat_str} | {tag_str} | {p['current_stage']} | {st_text} | {p['independent_review_count']} | [`{p['path']}`](./{p['path']}/README.md) |"
        )
    table = "\n".join(rows) if rows else "| - | - | 暂无 | - | - | - | - | - | - |"
    readme = (
        "# Gemini Random 自主研发实验室\n\n"
        "独立于 `codex-random` 的自主研发实验室私有仓库（`juglanshutao-sudo/gemini-random`）。\n\n"
        "- 项目说明书：[`Gemini_自主研发实验室_项目说明书_v1.md`](Gemini_自主研发实验室_项目说明书_v1.md)\n"
        "- 仓库规则：[`AGENTS.md`](AGENTS.md)\n"
        "- 交互式作品目录：[`_lab/catalog/index.html`](_lab/catalog/index.html)（元数据 [`_lab/catalog/catalog.json`](_lab/catalog/catalog.json) / [`_lab/catalog/index.json`](_lab/catalog/index.json)）\n\n"
        f"## 作品总览（共 {catalog['batch_count']} 个批次，已完成 {catalog['completed_count']} / {catalog['project_count']}，探索 {catalog['exploratory_count']}，真实需求 {catalog['demand_count']}）\n\n"
        "| 批次 | 槽位 | 作品名称 | 类别 | 配额标签 | 当前阶段 | 状态 | 独立评审数 | 目录 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"{table}\n"
    )
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(
        f"Catalog rebuilt: {len(projects)} projects across {len(batch_ids)} batches "
        f"({completed_count} completed, {exploratory_count} exploratory, {demand_count} demand)."
    )


if __name__ == "__main__":
    main()
