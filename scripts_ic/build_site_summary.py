"""Audit the local research inputs. Write only allow-listed aggregate indicators."""
from collections import Counter
import csv
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import mean, median

import numpy as np

REPO = Path(__file__).resolve().parents[1]
SOURCE = Path(os.environ.get("IC_ECONGYM_SOURCE_DIR", REPO.parent))
IO = Path(os.environ.get("IC_ECONGYM_IO15_DIR", SOURCE / "outputs/io_15_2018_2020_2023"))
FIN = SOURCE / "warrenq_460企业全量财务_20261010"
CHAIN = SOURCE / "集成电路供应链数据"
NET = CHAIN / "network_460_analysis/results"
ATLAS = CHAIN / "ic_industry_atlas"
PILOT = SOURCE / "outputs/network_460_recovery_training_pilot"
CAP = SOURCE / "IC-EconGym/external_validation/sobol_rbf_20261208"
GROUPS = [f"H{i}" for i in range(1, 7)]


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def rows(file):
    with file.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def accounts():
    public = read(REPO / "reference/io15_summary.json")
    audit = read(IO / "audit.json")
    cases = read(IO / "dynamic_input_audit.json")["results"]
    check(len(cases) == 9, "Incomplete allocation audit")
    groups = rows(IO / "group_flows.csv")
    result = []
    for r in public["metrics_by_year"]:
        y = str(r["year"])
        source = public["source_workbooks"][y]
        check(digest(SOURCE / source["file"]) == source["sha256"] == audit[y]["sha256"], y)
        with np.load(IO / f"io57_{y}.npz") as data:
            z = data["z_competitive"]
            x = data["gross_output"]
            va = data["value_added"]
            imports = data["imports"]
            final = data["final_use"].sum(axis=1)
            check(z.shape == (57, 57) and np.max(abs(z.sum(1) + final - imports - x)) < 2e-5
                  and np.max(abs(z.sum(0) + va - x)) < 2e-5, "IO balances")
            fields = {"gross_output": x, "value_added": va, "import": imports, "final_use": final}
            values = {k: float(v[:15].sum()) for k, v in fields.items()}
            for field, v in values.items():
                check(math.isclose(v, r[f"ic_{field}_wanyuan"], rel_tol=1e-12), field)
            blocks = [slice(0, 7), slice(7, 9), slice(9, 15)]
            flows = [[float(z[i, j].sum()) for j in blocks] for i in blocks]
            group_rows = [float(a["intermediate_wanyuan"]) for a in groups if a["year"] == y]
            check(np.allclose(np.ravel(flows), group_rows, rtol=1e-12), "IO group sums")
            result.append({"year": int(y), **{k: round(v, 2) for k, v in values.items()},
                           "flows": np.round(flows, 2).tolist(),
                           "internal": round(float(z[:15, :15].sum()), 2)})
    return result


def finance(codes):
    accounts_file = FIN / "460家_2021至2025年度财务汇总.csv"
    product_file = FIN / "460家_2021至2025产品构成长表.csv"
    data = rows(accounts_file)
    prior = read(FIN / "summary.json")
    expected = {(code, str(y)) for code in codes for y in range(2021, 2026)}
    check(len(data) == len(expected) == 2300 and
          {(r["firm_id"], r["year"]) for r in data} == expected, "Firm-year index")
    check(all(codes[r["firm_id"]] == r["H"] for r in data), "H group mismatch")
    counts, conflicts = Counter(), Counter()
    for row in rows(product_file):
        key = row["firm_id"], row["report_period"][:4]
        check(key in expected, "Product row not in annual index")
        counts[key] += 1
        conflicts[key] += int(row["conflicting_values"] == "True")
    coverage = rows(FIN / "460家_企业年份覆盖核验.csv")
    for row in coverage:
        key = row["firm_id"], row["year"]
        check(counts[key] == int(row["product_metric_rows"]) and
              conflicts[key] == int(row["product_conflict_rows"]), "Product coverage")
    check(counts.total() == prior["product_metric_rows"] and
          conflicts.total() == prior["product_conflict_rows"], "Product audit")
    for row in data:
        for col, numerator, denominator in [
            ("rd_intensity", "RAndD", "OperatingRevenue"),
            ("gross_margin", "OperatingCost", "OperatingRevenue"),
            ("leverage", "TotalLiability", "TotalAssets"),
            ("inventory_days_proxy", "Inventories", "OperatingCost")
        ]:
            if row[col]:
                value = float(row[numerator]) / float(row[denominator])
                if col == "gross_margin":
                    value = 1 - value
                elif col == "inventory_days_proxy":
                    value *= 365
                check(math.isclose(float(row[col]), value, abs_tol=1e-8), f"Ratio mismatch {col}")
    years = []
    for y in range(2021, 2026):
        annual = [r for r in data if r["year"] == str(y)]
        samples = {}
        for h in ["total", *GROUPS]:
            subset = [r for r in annual if h == "total" or r["H"] == h]
            stats = {"size": len(subset), "products": sum((r["firm_id"], str(y)) in counts for r in subset)}
            for field in ["OperatingRevenue", "rd_intensity", "leverage", "gross_margin", "inventory_days_proxy"]:
                values = [float(r[field]) for r in subset if r[field] != ""]
                check(len(values) >= 10, "Insufficient aggregation")
                scale = 1e-8 if field == "OperatingRevenue" else (1 if field == "inventory_days_proxy" else 100)
                stats[field] = {"n": len(values), "median": round(median(values) * scale, 4)}
            samples[h] = stats
        total = samples["total"]
        check(prior["coverage_by_year"][y - 2021] == dict(year=y, revenue_firms=total["OperatingRevenue"]["n"],
                                                        product_firms=total["products"]), "Coverage check")
        years.append({"year": y, "groups": samples})
    return dict(years=years, positions=len(data), product_records=counts.total(),
                conflict_records=conflicts.total(), matched_firms=len(codes),
                revenue_observed=sum(bool(r["OperatingRevenue"]) for r in data),
                hashes={"annual": digest(accounts_file), "products": digest(product_file)})


def network():
    matrix = NET / "460_matrix_verified_alias.npz"
    prior = read(REPO / "reference/network_460_summary.json")
    check(prior["validation"] == read(NET / "validation.json"), "Network verification")
    with np.load(matrix) as d:
        codes = dict(zip(d["codes"].tolist(), d["H"].tolist()))
        check(len(codes) == 460 and set(codes.values()) == set(GROUPS), "Network index")
        labels = np.array([[int(x == h) for h in GROUPS] for x in d["H"]])
        def block(m):
            return dict(pairs=int(m.sum()), isolates=int(np.sum((m.sum(0) + m.sum(1)) == 0)),
                        flows=(labels.T @ m @ labels).tolist())
        result = {"hash": digest(matrix), "sizes": labels.sum(0).tolist()}
        for mode in ("disclosure", "all"):
            total, annual = d[f"binary_{mode}"], d[f"annual_binary_{mode}"]
            check(not total.diagonal().any() and np.array_equal(annual.max(0), total)
                  and (total <= 1).all(), "Annual union")
            result[mode] = {"union": block(total),
                            **{str(y): block(m) for y, m in zip(d["years"], annual)}}
        check(np.all(d["binary_disclosure"] <= d["binary_all"]), "Disclosure subset")
        check(result["disclosure"]["union"]["pairs"] == 617 and result["all"]["union"]["pairs"] == 768,
              "Alias-corrected relationship counts")
        check(int(d["annual_binary_disclosure"][(d["years"] >= 2022) & (d["years"] <= 2024)].max(0).sum())
              == prior["reported_results"]["disclosure_pairs_2022_2024_union"], "Recent window union")
        for row in rows(NET / "network_statistics.csv"):
            if row["network"].startswith("公告年"):
                item = result["disclosure"][row["network"][-4:]]
                check(item["pairs"] == int(row["edges"]) and item["isolates"] == int(row["isolates"]),
                      "Historical disclosure statistics")
    return result, codes


def atlas(codes):
    nodes = rows(ATLAS / "企业节点_H1-H6.csv")
    edges = rows(ATLAS / "关系索引.csv")
    obs = rows(ATLAS / "关系观察_按年份及来源.csv")
    meta = read(ATLAS / "metadata.json")
    check(read(ATLAS / "validation.json")["passed"], "Atlas validation")
    check({r["code"] for r in nodes if r["origin"] == "原460企业池"} == set(codes), "Atlas inclusion")
    scope = Counter(r["scope"] for r in nodes)
    source = Counter(r["source"] for r in obs)
    check(scope == meta["scope"] and source == meta["sources"], "Atlas counts")
    by_id = {r["id"]: r for r in nodes}
    by_obs = {int(r["id"]): r for r in obs}
    check(len(by_id) == meta["nodes"] == len(nodes) and len(edges) == meta["edges"] and
          len(by_obs) == len(obs) == meta["observations"], "Atlas dimensions")
    def active(r):
        return r["scope"] not in ("关联扩展待核验", "待核验候选")
    visible = sum(map(active, nodes))
    visible_edges = 0
    observed = []
    for edge in edges:
        u, v = edge["u"], edge["v"]
        items = json.loads(edge["observations"])
        # Match the atlas default filters. Procurement notices and legal clues are opt-in.
        if active(by_id[u]) and active(by_id[v]):
            visible_edges += int(any(by_obs[i]["source"] not in ("招投标公告", "司法数据") for i in items))
        for i in items:
            r = by_obs[i]
            check(r["u"] == u and r["v"] == v and r["relation"] == edge["relation"] and u != v, "Atlas edge")
            observed.append(i)
    check(sorted(observed) == sorted(by_obs) and visible == meta["default_key_stats"]["nodes"], "Atlas coverage")
    return dict(nodes=len(nodes), groups=len(edges), ordered_pairs=len({(r["u"], r["v"]) for r in edges}),
                observations=len(obs), visible_nodes=visible, visible_groups=visible_edges,
                sources=dict(source), scope=dict(scope), observations_sha256=digest(ATLAS / "关系观察_按年份及来源.csv"))


def diagnostics():
    test = "critical_edges_10pct"
    protocol = read(PILOT / "protocol.json")
    scores = rows(PILOT / "heldout_rollouts.csv")
    original = rows(NET / "recovery_summary_by_seed.csv")
    samples = [r for r in scores if r["scenario"] == test]
    greedy = [r for r in original if r["scenario"] == test and r["strategy"] == "greedy_function"]
    check(len(greedy) == 10 and len(samples) == 8, "Recovery sample")
    means = {}
    for r in rows(PILOT / "heldout_summary.csv"):
        if r["scenario"] != test:
            continue
        strategy = r["strategy"]
        values = {int(a["seed"]): float(a["final"]) for a in samples if a["strategy"] == strategy}
        check(set(values) == set(protocol["test_seeds"]) and
              math.isclose(mean(values.values()), float(r["final"])), "Recovery summary")
        if strategy == "greedy_function":
            for a in greedy:
                if int(a["seed"]) in values:
                    check(math.isclose(values[int(a["seed"])], float(a["final"])), "Greedy benchmark")
        means[strategy] = round(mean(values.values()), 6)
    calibration = read(CAP / "metadata.json")
    check(digest(REPO / "external_validation/smic_quarterly.csv") == calibration["source_sha256"] and
          digest(REPO / "ic_extension/capacity_transition.py") == calibration["transition_sha256"], "Capacity sources")
    mae = {r["model"]: round(float(r["mae"]), 2) for r in rows(CAP / "metrics.csv")
           if r["split"] == "test" and int(r["n"]) == 8}
    actual = {r["quarter"]: float(r["monthly_capacity"]) for r in rows(REPO / "external_validation/smic_quarterly.csv")}
    trajectories = rows(CAP / "trajectories.csv")
    for name, value in mae.items():
        held = [r for r in trajectories if r["model"] == name and r["split"] == "test"]
        check({r["quarter"] for r in held} == {f"{y}Q{q}" for y in (2024, 2025) for q in range(1, 5)},
              "Capacity evaluation quarters")
        check(len(held) == 8 and round(mean(abs(float(r["modeled_monthly_capacity"]) - actual[r["quarter"]])
                                              for r in held), 2) == value, "Recomputed capacity MAE")
    return {"critical_edges_10pct": {"training_rows": protocol["train_candidate_rows"],
                                     "heldout_seeds": protocol["test_seeds"], "mean_final_function": means,
                                     "greedy_10_seeds": round(mean(float(a["final"]) for a in greedy), 6)},
            "capacity": {"test": calibration["test"], "mae": mae, "metrics_sha256": digest(CAP / "metrics.csv")}}


def build():
    net, codes = network()
    report = dict(as_of="2026-12-27", io=accounts(), finance=finance(codes), network=net,
                  atlas=atlas(codes), experiments=diagnostics())
    (REPO / "reference/site_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8")
    print("Checked three IO workbooks, 460 aligned firms, 17 announcement years and the extended atlas.")


if __name__ == "__main__":
    build()
