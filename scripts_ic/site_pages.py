"""Render the public IC15 pages using only checked-in aggregates and recorded paths."""
from pathlib import Path
import csv
import hashlib
import json
import re
import shutil
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SOURCE = ROOT / "scripts_ic/site"
REPO = "https://github.com/Jinhua188/IC-EconGym"
REVISION = REPO + "/tree/669823e4a877d81fce3231c089869cf6194dbfac"
H = ["设备", "材料", "设计", "制造", "封测", "应用"]
IO = ["设计与关键投入", "制造与封测", "系统与应用"]
NAMES = {"index": "项目主页", "demo": "任务回放", "observer": "部门观察", "paper": "研究与论文"}


def render(template, **variables):
    body = (SOURCE / f"{template}.html").read_text(encoding="utf8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: variables[m[1]], body)


def io_table(matrix):
    head = "".join(f"<th>{i}</th>" for i in IO)
    rows = ""
    for label, row in zip(IO, matrix):
        values = "".join(f"<td>{n/1e8:.3f}</td>" for n in row)
        rows += f'<tr><th scope="row">{label}</th>{values}</tr>'
    return f'<table><thead><tr><th>供给 ↓ 使用 →</th>{head}</tr></thead><tbody>{rows}</tbody></table>'


def heatmap(data):
    cells = '<span class="axis">供 ↓ 购 →</span>' + "".join(f"<span>{x}</span>" for x in H)
    for i, row in enumerate(data["flows"]):
        cells += f'<span>{H[i]}</span>'
        for j, value in enumerate(row):
            tone = sum(value >= n for n in [1, 4, 10, 20, 40, 65])
            label = f"{H[i]} → {H[j]}　{value} 对"
            cells += (f'<button data-i="{i}" data-j="{j}" class="tone{tone}" aria-label="{label}" '
                      f'aria-pressed="{str((i,j)==(4,2)).lower()}">{value}</button>')
    return cells


def overview(data):
    """A lightweight README figure with the same aggregates as the interactive views."""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 376" width="1080" height="376" '
           'font-family="Segoe UI,Arial,sans-serif" fill="#123c36" role="img">',
           '<title>IC-EconGym · base years, revenue coverage and disclosed supply links</title>',
           '<rect fill="#f4f8f6" width="1080" height="376" rx="16"/>',
           '<path d="M536 32V344" stroke="#c8dcd3"/>']
    def text(x, y, value, size=16, weight=500, fill="#123c36", anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{escape(str(value))}</text>')
    text(36, 42, "Gross output of 15 related sectors", 21, 700)
    text(36, 67, "Trillion CNY at current prices", 15)
    for i, row in enumerate(data["io"]):
        value = row["gross_output"] / 1e8
        y = 102 + 34*i
        text(36, y, row["year"])
        svg.append(f'<rect x="102" y="{y-14}" width="{value*8:.1f}" height="16" fill="#15806c" rx="3"/>')
        text(494, y, f"{value:.2f}", 17, 600, anchor="end")
    text(36, 224, "Firms reporting revenue", 21, 700)
    for i, item in enumerate(data["finance"]["years"]):
        n = item["groups"]["total"]["OperatingRevenue"]["n"]
        x = 77 + 94*i
        text(x, 266, item["year"], 16, anchor="middle")
        text(x, 300, n, 25, 700, "#086753", "middle")
    text(36, 345, "460 firms in the panel  /  Missing values excluded", 15)
    text(572, 42, "Disclosed supplier → buyer pairs", 21, 700)
    text(572, 67, "Union across announcement years 2010–2026", 15)
    palette = ["#e6eeea", "#cfebe1", "#addcca", "#8ccbb5", "#5bb397", "#207a68", "#085447"]
    groups = ["Tools", "Mat.", "Design", "Fab", "OSAT", "Apps"]
    m = data["network"]["disclosure"]["union"]
    for i, row in enumerate(m["flows"]):
        text(577, 127+34*i, groups[i], 14)
        text(681+64*i, 94, groups[i], 14, anchor="middle")
        for j,v in enumerate(row):
            tone = sum(v >= n for n in [1,4,10,20,40,65])
            svg.append(f'<rect x="{651+64*j}" y="{106+34*i}" width="60" height="30" '
                       f'rx="4" fill="{palette[tone]}"/>')
            text(681+64*j, 127+34*i, v, 16, 600, "#fff" if tone>=5 else "#123c36", "middle")
    text(572, 345, f'{m["pairs"]} pairs  /  2026 coverage is partial', 15)
    (DOCS / "data-overview.svg").write_text("\n".join([*svg, "</svg>"]) + "\n", encoding="utf8")


def bars(records, suffix, digits):
    peak = max(v for _, v in records)
    return "".join(f'<div class="bar-row"><span>{title}</span><div><i style="width:{v/peak*100:.4f}%"></i></div>'
                   f'<strong>{v:.{digits}f}{suffix}</strong></div>' for title, v in records)


def home(data, meta):
    net = data["network"]["disclosure"]
    years = '<option value="union">2010–2026 并集</option>' + "".join(
        f'<option value="{y}">{y} 年{"（不完整）" if y=="2026" else ""}</option>' for y in reversed(net) if y != "union")
    groups = '<option value="total">全部企业</option>' + "".join(
        f'<option value="H{i}">H{i} · {label}（{size} 家）</option>'
        for i, (label, size) in enumerate(zip(["设备", "材料", "设计 / EDA / IP", "制造", "封测", "系统应用"], data["network"]["sizes"]), 1))
    tasks = ""
    for group, name in zip("erg", ["AI 赋能", "供应链风险", "政策治理"]):
        tasks += f'<div><h3>{group.upper()}1–{group.upper()}5 <span>{name}</span></h3>'
        for n in range(1, 6):
            task = f"ic_{group}{n}"
            title = escape(meta["tasks"][task]["title"])
            tasks += f'<a href="demo.html?task={task}"><b>{task[-2:].upper()}</b>{title}<span>→</span></a>'
        tasks += "</div>"
    choices = {"gross_output": "总产出", "value_added": "增加值", "import": "进口",
               "final_use": "最终使用", "internal": "内部中间使用"}
    buttons = "".join(f'<button data-key="{k}" aria-pressed="{str(k=="gross_output").lower()}">{v}</button>'
                      for k, v in choices.items())
    sources = "、".join(f"{escape(k)} {v} 条" for k, v in data["atlas"]["sources"].items())
    return render("home", repo=REPO, matrix_years=years, matrix=heatmap(net["union"]), groups=groups, tasks=tasks,
                  io_pick=buttons, io_bars=bars([(r["year"], r["gross_output"]/1e8) for r in data["io"]], "", 2),
                  io_flows=io_table(data["io"][-1]["flows"]), sources=f"<p>{sources}。</p>")


def lab(meta, observer):
    options = "".join(f'<option value="{k}">{k[-2:].upper()} · {escape(v["title"])}</option>'
                      for k, v in meta["tasks"].items())
    compare = '<label class="field">对照方案<select id="compare"></select></label>'
    chart = ('<div class="chart-title" id="chart-title"></div><div id="trend"></div>'
             '<p id="tooltip" class="fine"></p>')
    nodes = '<div id="node-bars"></div>'
    table = ('<div class="panel results"><div class="between"><h3>各方案的全程表现</h3>'
             '<span class="fine">点击方案可切换主曲线</span></div><div id="results" class="table-scroll"></div></div>')
    return render("lab", repo=REPO, heading="部门观察" if observer else "任务回放",
                  label="SECTORS" if observer else "REPLAY", other="demo.html" if observer else "observer.html",
                  other_text="比较模拟方案" if observer else "观察部门状态", task_options=options,
                  seeds="".join(f"<option value='{s}'>种子 {s}</option>" for s in meta["seeds"]),
                  compare="" if observer else compare, chart=nodes if observer else chart,
                  results="" if observer else table)


def research(data):
    with (ROOT / "benchmark_results/r1_action_diagnostic_v4/summary.csv").open(encoding="utf-8-sig") as stream:
        fills = {r["arm"]: float(r["final_fill_rate"])*100 for r in csv.DictReader(stream)}
    values = data["experiments"]["critical_edges_10pct"]["mean_final_function"]
    labels = {"rule": "规则策略", "learned": "学习策略", "learned_plan": "仅替换生产计划",
              "learned_inventory": "仅替换库存目标", "learned_capex": "仅替换资本支出"}
    pilot = {"greedy_function": "逐步贪心", "learned_surrogate": "学习评分器",
             "degree_static": "静态度优先", "random": "随机修复"}
    return render("research", repo=REPO, revision=REVISION,
                  study_bars=bars([(v, fills[k]) for k, v in labels.items()], "%", 2),
                  pilot_bars=bars([(v, values[k]) for k, v in pilot.items()], "", 4)).replace(
                      REVISION + "/paper/", REVISION.replace("/tree/", "/blob/") + "/paper/")


def validate_bundles(meta):
    def verify(file, expected):
        if hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Replay input mismatch: {file.name}")
    verify(ROOT / "ic_extension/model_v4.py", meta["engine_sha256"])
    for task, expected in meta["configs"].items():
        verify(ROOT / f"cfg_ic15/{task}.yaml", expected)
    names = {f"{t}-{y}-{c}.json" for t in meta["tasks"] for y in meta["years"] for c in meta["cases"]}
    if len(names) != 135 or names != set(meta["bundles"]):
        raise ValueError("Missing replay combinations")
    for name, expected in meta["bundles"].items():
        verify(DOCS / "replay" / name, expected)


def build_pages():
    data = json.loads((ROOT / "reference/site_summary.json").read_text("utf8"))
    meta = json.loads((DOCS / "replay/index.json").read_text("utf8"))
    validate_bundles(meta)
    overview(data)
    (DOCS / "reference").mkdir(exist_ok=True)
    for name in ["site_summary", "io15_summary", "network_460_summary"]:
        shutil.copy2(ROOT / f"reference/{name}.json", DOCS / f"reference/{name}.json")
    for page, name in NAMES.items():
        nav = ""
        for target, title in NAMES.items():
            current = ' aria-current="page"' if target == page else ""
            nav += f'<a href="{target}.html"{current}>{title}</a>'
        scripts = ""
        if page == "paper":
            body = research(data)
        else:
            if page == "index":
                body, model, script = home(data, meta), data, "home.js"
            else:
                body, script = lab(meta, page == "observer"), "lab.js"
                model = {k: meta[k] for k in ["tasks", "seeds", "sectors", "periods", "cases", "years"]}
            safe = json.dumps(model, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
            scripts = f'<script type="application/json" id="dataset">{safe}</script><script src="{script}"></script>'
        title = "集成电路供应链韧性与政策实验" if page == "index" else name
        result = render("frame", title=title, repo=REPO, nav=nav, body=body, page=page, scripts=scripts)
        (DOCS / f"{page}.html").write_text(result, encoding="utf-8")


if __name__ == "__main__":
    build_pages()
