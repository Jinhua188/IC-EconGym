"""Verify the public replay without the source workbooks or the Python training stack."""
from pathlib import Path
from statistics import mean
import csv
import json
import math
from itertools import product

from scripts_ic.site_pages import validate_bundles

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def read(file):
    return json.loads(file.read_text(encoding="utf8"))


def check(condition, name):
    if not condition:
        raise ValueError(name)


def check_summary():
    summary = read(ROOT / "reference/site_summary.json")
    io = read(ROOT / "reference/io15_summary.json")
    check([y["year"] for y in summary["io"]] == [2018, 2020, 2023], "Input years")
    for year, ref in zip(summary["io"], io["metrics_by_year"]):
        check(year["year"] == ref["year"] and ref["ic_sector_count"] == 15 and
              ref["all_sector_count"] == 57, "Account structure")
        for key in ("gross_output", "value_added", "import", "final_use"):
            check(abs(year[key] - ref["ic_" + key + "_wanyuan"]) < .01, key)
        check(abs(sum(map(sum, year["flows"])) - year["internal"]) < .06, "Intermediate flows")
    fin, net = summary["finance"], summary["network"]
    check(sum(net["sizes"]) == fin["matched_firms"] == 460 and fin["positions"] == 2300, "Sample")
    check([v["year"] for v in fin["years"]] == list(range(2021, 2026)), "Firm coverage years")
    check(sum(v["groups"]["total"]["OperatingRevenue"]["n"] for v in fin["years"])
          == fin["revenue_observed"] == 2260, "Revenue coverage")
    for item in fin["years"]:
        groups = item["groups"]
        sub = [groups["H"+str(i)] for i in range(1, 7)]
        check([v["size"] for v in sub] == net["sizes"], "H sample counts")
        for metric in groups["total"]:
            if metric in ("size", "products"):
                check(sum(x[metric] for x in sub) == groups["total"][metric], metric)
            else:
                check(sum(x[metric]["n"] for x in sub) == groups["total"][metric]["n"], metric)
                for group in groups.values():
                    check(10 <= group[metric]["n"] <= group["size"] and math.isfinite(group[metric]["median"]), metric)
    for mode, pairs in [("disclosure", 617), ("all", 768)]:
        check(net[mode]["union"]["pairs"] == pairs, mode)
        check(set(net[mode]) == {"union", *map(str, range(2010, 2027))}, "Announcement years")
        for year, record in net[mode].items():
            check(len(record["flows"]) == 6 and all(len(row) == 6 for row in record["flows"]), year)
            check(sum(map(sum, record["flows"])) == record["pairs"], year)
            for i, j in product(range(6), repeat=2):
                check(0 <= net["disclosure"][year]["flows"][i][j] <= net["all"][year]["flows"][i][j],
                      "Disclosure subset")
    atlas = summary["atlas"]
    check(atlas["nodes"] == sum(atlas["scope"].values()) == 669 and atlas["groups"] == 1122
          and atlas["observations"] == sum(atlas["sources"].values()) == 1758
          and atlas["visible_nodes"] == 494 and atlas["visible_groups"] == 657, "Atlas totals")


def validate():
    check_summary()
    meta = read(DOCS / "replay/index.json")
    validate_bundles(meta)
    with (ROOT / "benchmark_results/p0_v4/arm_metrics.csv").open(encoding="utf-8-sig") as f:
        p0 = {(r["task"],r["arm"],int(r["seed"])): float(r["final_fill_rate"]) for r in csv.DictReader(f)}
    check(len(p0) == 870, "P0 index")
    runs = matched = 0
    for task, year, case in product(meta["tasks"], meta["years"], meta["cases"]):
        file = DOCS / f"replay/{task}-{year}-{case}.json"
        data = read(file)
        check((data["task"], data["year"], data["case"]) == (task, year, case), file)
        check(list(data["arms"]) == meta["tasks"][task]["arms"], file)
        series = data["series"]
        check(all(len(vals) == 30 and all(math.isfinite(v) for v in vals) for vals in series), file)
        seen = set()
        for arm, results in data["arms"].items():
            check(len(results) == 11 and abs(results[0]["fill"] - mean(r["fill"] for r in results[1:])) < 1.1e-8, file)
            for seed, r in enumerate(results):
                check(0 <= r["fill"] <= 100 and len(r["paths"]) == 112 and
                      all(isinstance(i,int) and 0 <= i < len(series) for i in r["paths"]), file)
                check(min(series[r["paths"][0]]) >= 0 and max(series[r["paths"][0]]) <= 100, file)
                if not seed:
                    continue
                runs += 1
                if year == 2020 and case == "proportional":
                    check(abs(r["fill"]/100 - p0[task, arm, seed]) < 1e-9, (file, arm, seed))
                    matched += 1
            for paths in zip(*(result["paths"] for result in results)):
                if paths in seen:
                    continue
                seen.add(paths)
                for values in zip(*(series[i] for i in paths)):
                    check(abs(sum(values[1:])/10 - values[0]) < 1.1e-6, file)
    check(runs == meta["episodes"] == 7830 and matched == meta["p0_matched"] == 870, "Episode counts")
    print(f"PASS: IO, finance, network, atlas, {runs} episodes, {matched} P0 matches, all series means")


if __name__ == "__main__":
    validate()
