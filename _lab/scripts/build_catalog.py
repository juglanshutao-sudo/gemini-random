#!/usr/bin/env python3
"""Deterministic catalog, README, and HTML gallery generator from all project.json files."""
import json, pathlib, html, datetime

ROOT = pathlib.Path(__file__).resolve().parents[2]
CATALOG_DIR = ROOT / "_lab" / "catalog"
CATALOG_DIR.mkdir(parents=True, exist_ok=True)

projects = []
for pjson in sorted(ROOT.rglob("project.json")):
    rel_parts = pjson.relative_to(ROOT).parts
    if any(part.startswith(".") or part == "_lab" for part in rel_parts):
        continue
    try:
        data = json.loads(pjson.read_text(encoding="utf-8"))
        rel_dir = pjson.parent.relative_to(ROOT).as_posix()
        data["dir"] = pjson.parent.name
        data["path"] = rel_dir
        data["name"] = data.get("name") or data.get("title") or data.get("slug") or pjson.parent.name
        data["review_summary"] = data.get("review_summary") or data.get("reviewers") or ""
        projects.append(data)
    except Exception as e:
        print(f"WARN: failed to load {pjson}: {e}")

projects.sort(key=lambda x: (x.get("batch_id", ""), x.get("slot", "")))

index_data = {
    "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "total_projects": len(projects),
    "exploration_count": sum(1 for p in projects if p.get("is_exploration")),
    "demand_count": sum(1 for p in projects if p.get("is_real_demand")),
    "projects": projects,
}
(CATALOG_DIR / "index.json").write_text(
    json.dumps(index_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

lines = [
    "# Gemini Random 自主研发实验室",
    "",
    "独立于 `codex-random` 的自主研发实验室仓库。本 README 与 `_lab/catalog/` 由 `_lab/scripts/build_catalog.py` 从各项目 `project.json` 确定性生成。",
    "",
    f"- **收录项目总数**: {index_data['total_projects']}",
    f"- **探索研发项目数**: {index_data['exploration_count']}",
    f"- **真实需求项目数**: {index_data['demand_count']}",
    "- **项目说明书**: [Gemini_自主研发实验室_项目说明书_v1.md](./Gemini_自主研发实验室_项目说明书_v1.md)",
    "- **统一展示页**: [_lab/catalog/index.html](./_lab/catalog/index.html)",
    "",
    "## 作品目录",
    "",
    "| 批次 | 槽位 | 项目名称 | 类别 | 标签 | 阶段 | 状态 | 独立评审 | 目录 |",
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
]
for p in projects:
    tags = []
    if p.get("is_exploration"):
        tags.append("探索研发")
    if p.get("is_real_demand"):
        tags.append("真实需求")
    tag_str = " / ".join(tags) if tags else "原创体验"
    lines.append(
        f"| `{p.get('batch_id','')}` | {p.get('slot','')} | **{p.get('name','')}** | {p.get('category','')} | {tag_str} | {p.get('stage','')} | {p.get('status','')} | {p.get('review_summary','')} | [`{p['dir']}`](./{p['path']}/README.md) |"
    )
lines.append("")
(ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")

cards = []
for p in projects:
    badges = [f'<span class="badge cat">{html.escape(str(p.get("batch_id","")))} · {html.escape(str(p.get("category","")))}</span>']
    if p.get("is_exploration"):
        badges.append('<span class="badge exp">探索研发</span>')
    if p.get("is_real_demand"):
        badges.append('<span class="badge dem">真实需求</span>')
    badges.append(f'<span class="badge st">{html.escape(str(p.get("stage","")))} · {html.escape(str(p.get("status","")))}</span>')
    entry = p.get("entry_point", "README.md")
    cards.append(f"""
    <article class="card" data-cat="{html.escape(str(p.get('category','')))}">
      <div class="meta">{''.join(badges)}</div>
      <h2>{html.escape(str(p.get('slot','')))} · {html.escape(str(p.get('name','')))}</h2>
      <p class="desc">{html.escape(str(p.get('summary','')))}</p>
      <p class="mech"><strong>核心机制：</strong>{html.escape(str(p.get('core_mechanism','')))}</p>
      <p class="rev"><strong>评审与验证：</strong>{html.escape(str(p.get('review_summary','')))}</p>
      <div class="links">
        <a href="../../{html.escape(p['path'])}/README.md">项目说明</a>
        <a href="../../{html.escape(p['path'])}/{html.escape(entry)}">运行入口</a>
      </div>
    </article>""")

gallery_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gemini Random 自主研发实验室 — 作品画廊</title>
<style>
  :root {{ --bg:#0f1419; --card:#171f27; --ink:#e6edf3; --muted:#9fb0c0; --line:#273443; --acc:#4ea8de; --exp:#c084fc; --dem:#34d399; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,"Noto Sans SC",sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }}
  header {{ max-width:1200px; margin:0 auto; padding:32px 20px 16px; border-bottom:1px solid var(--line); }}
  h1 {{ margin:0 0 8px; font-size:28px; }}
  .stats {{ display:flex; gap:16px; flex-wrap:wrap; color:var(--muted); font-size:14px; }}
  main {{ max-width:1200px; margin:0 auto; padding:24px 20px 48px; display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:18px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; display:flex; flex-direction:column; gap:10px; }}
  .meta {{ display:flex; gap:6px; flex-wrap:wrap; }}
  .badge {{ font-size:11px; padding:2px 8px; border-radius:999px; border:1px solid var(--line); color:var(--muted); }}
  .badge.exp {{ border-color:var(--exp); color:var(--exp); }}
  .badge.dem {{ border-color:var(--dem); color:var(--dem); }}
  .badge.cat {{ border-color:var(--acc); color:var(--acc); }}
  h2 {{ margin:0; font-size:18px; }}
  p {{ margin:0; font-size:13.5px; color:var(--muted); }}
  p strong {{ color:var(--ink); }}
  .links {{ margin-top:auto; padding-top:8px; display:flex; gap:12px; }}
  a {{ color:var(--acc); text-decoration:none; font-size:13px; }}
  a:hover {{ text-decoration:underline; }}
</style>
</head>
<body>
<header>
  <h1>Gemini Random 自主研发实验室 · 统一作品入口</h1>
  <div class="stats">
    <span>收录项目：{index_data['total_projects']}</span>
    <span>探索研发：{index_data['exploration_count']}</span>
    <span>真实需求：{index_data['demand_count']}</span>
  </div>
</header>
<main>{''.join(cards)}</main>
</body>
</html>
"""
(CATALOG_DIR / "index.html").write_text(gallery_html, encoding="utf-8")
print(f"Catalog built: {len(projects)} projects (exploration={index_data['exploration_count']}, demand={index_data['demand_count']})")
