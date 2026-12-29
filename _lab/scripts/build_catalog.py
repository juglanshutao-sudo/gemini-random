#!/usr/bin/env python3
"""Deterministic catalog and showcase generator from */project.json."""
import glob
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CATALOG_DIR = os.path.join(REPO, "_lab", "catalog")
os.makedirs(CATALOG_DIR, exist_ok=True)


def main():
    projects = []
    for path in sorted(glob.glob(os.path.join(REPO, "*", "project.json"))):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["_rel_dir"] = os.path.basename(os.path.dirname(path))
        projects.append(data)

    projects.sort(key=lambda p: (p.get("batch_id", ""), p.get("slot", "")))

    catalog = {
        "schema_version": "1.0",
        "generated_from": "project.json",
        "project_count": len(projects),
        "completed_count": sum(1 for p in projects if p.get("status") == "已完成"),
        "exploratory_count": sum(1 for p in projects if p.get("is_exploratory")),
        "demand_count": sum(1 for p in projects if p.get("has_demand_evidence")),
        "projects": projects,
    }

    with open(os.path.join(CATALOG_DIR, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    cards_html = []
    for p in projects:
        badges = [f'<span class="badge cat">{p.get("category","?")} · {p.get("category_name","")}</span>']
        if p.get("is_exploratory"):
            badges.append('<span class="badge exp">探索研发</span>')
        if p.get("has_demand_evidence"):
            badges.append('<span class="badge dem">真实需求</span>')
        st = p.get("status", "在研")
        st_cls = "done" if st == "已完成" else "wip"
        badges.append(f'<span class="badge {st_cls}">{st}</span>')
        cards_html.append(
            f'<article class="card">'
            f'<div class="meta"><strong>{p.get("slot")}</strong> · <code>{p.get("batch_id")}</code></div>'
            f'<h3>{p.get("name")}</h3>'
            f'<div class="badges">{"".join(badges)}</div>'
            f'<p>{p.get("summary", p.get("purpose", ""))}</p>'
            f'<div class="foot"><code>{p.get("_rel_dir")}</code> · 迭代: {p.get("current_stage","V0")} · 独立评审: {p.get("independent_review_count", 0)}</div>'
            f'</article>'
        )

    html = (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8" />'
        '<meta name="viewport" content="width=device-width,initial-scale=1" />'
        '<title>Gemini Random 自主研发实验室 · 作品目录</title>'
        '<style>'
        ':root{--bg:#0b0f17;--card:#131a26;--border:#243047;--text:#e6edf7;--muted:#93a4bd;--accent:#5eead4;}'
        'body{margin:0;font-family:system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text);padding:32px;}'
        'header{max-width:1200px;margin:0 auto 28px;display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:16px;border-bottom:1px solid var(--border);padding-bottom:16px;}'
        'h1{margin:0;font-size:1.75rem;}'
        '.stats{display:flex;gap:16px;color:var(--muted);font-size:0.95rem;}.stats strong{color:var(--accent);}'
        '.grid{max-width:1200px;margin:0 auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;}'
        '.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px;display:flex;flex-direction:column;gap:10px;}'
        '.meta{font-size:0.8rem;color:var(--muted);}.card h3{margin:0;font-size:1.1rem;}'
        '.card p{margin:0;color:#c8d3e3;font-size:0.9rem;line-height:1.5;flex:1;}'
        '.badges{display:flex;flex-wrap:wrap;gap:6px;}.badge{font-size:0.75rem;padding:2px 8px;border-radius:999px;background:#1e293b;color:#cbd5e1;}'
        '.badge.exp{background:#3b1d5e;color:#e9d5ff;}.badge.dem{background:#164e63;color:#cffafe;}'
        '.badge.done{background:#14532d;color:#bbf7d0;}.badge.wip{background:#78350f;color:#fde68a;}'
        '.foot{font-size:0.78rem;color:var(--muted);border-top:1px solid #1e293b;padding-top:8px;}'
        '</style></head><body><header><div><h1>Gemini Random 自主研发实验室</h1>'
        '<div style="color:var(--muted);margin-top:4px;">由各项目 <code>project.json</code> 确定性生成的作品总目录</div></div>'
        f'<div class="stats"><span>总项目 <strong>{catalog["project_count"]}</strong></span>'
        f'<span>已完成 <strong>{catalog["completed_count"]}</strong></span>'
        f'<span>探索研发 <strong>{catalog["exploratory_count"]}</strong></span>'
        f'<span>真实需求 <strong>{catalog["demand_count"]}</strong></span></div></header>'
        f'<main class="grid">{"".join(cards_html) if cards_html else "<p>暂无已登记项目。</p>"}</main></body></html>'
    )
    with open(os.path.join(CATALOG_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    rows = []
    for p in projects:
        tags = []
        if p.get("is_exploratory"):
            tags.append("探索")
        if p.get("has_demand_evidence"):
            tags.append("需求")
        tag_str = " / ".join(tags) if tags else "常规"
        rows.append(
            f"| {p.get('slot')} | `{p.get('name')}` | {p.get('category')} ({p.get('category_name','')}) | {tag_str} | {p.get('current_stage','V0')} | {p.get('status','在研')} | {p.get('independent_review_count',0)} | `{p.get('_rel_dir')}/` |"
        )
    table = "\n".join(rows) if rows else "| - | 暂无 | - | - | - | - | - | - |"
    readme = (
        "# Gemini Random 自主研发实验室\n\n"
        "独立于 `codex-random` 的自主研发实验室私有仓库（`juglanshutao-sudo/gemini-random`）。\n\n"
        "- 项目说明书：[`Gemini_自主研发实验室_项目说明书_v1.md`](Gemini_自主研发实验室_项目说明书_v1.md)\n"
        "- 仓库规则：[`AGENTS.md`](AGENTS.md)\n"
        "- 交互式作品目录：[`_lab/catalog/index.html`](_lab/catalog/index.html)（元数据 [`_lab/catalog/catalog.json`](_lab/catalog/catalog.json)）\n"
        "- 当前批次账本：[`_lab/batches/20261230-gem-7f4a/report.md`](_lab/batches/20261230-gem-7f4a/report.md)\n\n"
        f"## 作品总览（已完成 {catalog['completed_count']} / {catalog['project_count']}，探索 {catalog['exploratory_count']}，真实需求 {catalog['demand_count']}）\n\n"
        "| 槽位 | 作品名称 | 类别 | 配额标签 | 当前阶段 | 状态 | 独立评审数 | 目录 |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"{table}\n"
    )
    with open(os.path.join(REPO, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme)
    print(f"Catalog rebuilt: {len(projects)} projects ({catalog['completed_count']} completed).")


if __name__ == "__main__":
    main()
