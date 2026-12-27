"""Generate the IC15 web replay locally. Only dimensionless series leave the workspace."""
import argparse
import csv
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

import numpy as np

from ic_extension.entrypoint import load_task
from ic_extension.model_v4 import ICEnvironment, RuleSectorPolicy, RuleGovernmentPolicy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/replay"
INPUT = Path(os.environ.get("IC_ECONGYM_IO15_DIR", ROOT.parent / "outputs/io_15_2018_2020_2023"))
TASKS = [f"ic_{g}{n}" for g in "erg" for n in range(1, 6)]
YEARS = [2018, 2020, 2023]
CASES = ["proportional", "intermediate_first", "final_first"]
SEEDS = list(range(1, 11))
P0 = ROOT / "benchmark_results/p0_v4"
PERIODS = 30


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def episode(cfg):
    env = ICEnvironment(cfg)
    sector, government = RuleSectorPolicy(cfg), RuleGovernmentPolicy(cfg)
    demand, delivered, private = 0., 0., 0.
    series = []
    for period in range(PERIODS):
        state = env.observations()
        sector.begin_period()
        actions = [sector.act(o) for o in state["sectors"]]
        _, _, _, row = env.step(actions, government.act(state["government"]))
        demand += row["final_demand"]
        delivered += row["final_delivered"]
        if (row["period"] != period or env.budget_remaining < -1e-4 or
                env.fiscal_cost > cfg.get("budget_share", 0) * env.q0.sum() + 1e-4 or
                not 0 <= row["final_fill_rate"] <= 1 + 1e-10 or
                abs(row["final_delivered"] + row["final_shortage"] - row["final_demand"]) > 1e-4 or
                np.min(env.output) < 0):
            raise ValueError(f"Invalid accounting for {cfg['task_id']} at {period}")
        private += row["private_investment"] + row["private_rd"] + row["private_ai"]
        series.append([100 * row["final_fill_rate"], 100 * row["output"] / row["base_output"],
                       100 * row["price_index"], 100 * row["service_rate"],
                       100 * env.fiscal_cost / row["base_output"], 100 * private / row["base_output"],
                       100 * row["value_added"] / float(env.a_va @ env.q0),
                       *(100 * env.output / env.q0), *(100 * env.capacity / env.q0),
                       *(100 * env.price), *(100 * env.shortage / env.q0),
                       *(100 * env.backlog / env.q0), *env.ai_effective, *env.tech])
    return delivered / demand, np.array(series).T


def make_bundle(key):
    task, year, case = key
    base = load_task(task, ROOT / "cfg_ic15")
    variants = base.pop("variants", {})
    base.update(io_year=year, io15_dir=str(INPUT), import_case=case)
    if base["periods"] != PERIODS:
        raise ValueError("Unexpected replay length")
    reference = {}
    if year == 2020 and case == "proportional":
        with (P0 / "arm_metrics.csv").open(encoding="utf-8-sig", newline="") as stream:
            reference = {(r["arm"], int(r["seed"])): float(r["final_fill_rate"])
                         for r in csv.DictReader(stream) if r["task"] == task}
    # Reuse identical quantized series across seeds, arms and departments.
    paths, store, arms, diffs = {}, [], {}, []
    def encode(values):
        result = []
        for row in np.round(values, 6).tolist():
            path = tuple(row)
            if path not in paths:
                paths[path] = len(store)
                store.append(row)
            result.append(paths[path])
        return result
    for arm, overrides in [("base", {}), *variants.items()]:
        cfg = deepcopy(base)
        # P0 replaces each overridden subkey in full, including policy.channels.
        for name, value in overrides.items():
            if isinstance(value, dict) and isinstance(cfg.get(name), dict):
                cfg[name].update(value)
            else:
                cfg[name] = value
        fills, runs = [], []
        for seed in SEEDS:
            fill, series = episode({**cfg, "seed": seed})
            if reference:
                diffs.append(abs(fill - reference[arm, seed]))
            fills.append(100 * fill)
            runs.append(series)
        arms[arm] = [{"fill": round(float(f), 8), "paths": encode(t)}
                     for f, t in zip([np.mean(fills), *fills], [np.mean(runs, axis=0), *runs])]
    if diffs and max(diffs) > 1e-9:
        raise ValueError(f"Published P0 results differ: {task} {max(diffs)}")
    name = f"{task}-{year}-{case}.json"
    payload = dict(task=task, year=year, case=case, arms=arms, series=store)
    (OUT / name).write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n", "utf8")
    return len(arms) * len(SEEDS), len(diffs), max(diffs, default=0.), name, digest(OUT / name)


def build(workers):
    OUT.mkdir(parents=True, exist_ok=True)
    io = json.loads((INPUT / "dynamic_input_audit.json").read_text("utf8"))["results"]
    files = {f"io_use_15_{r['year']}_{r['case']}.npz": r["sha256"] for r in io}
    if len(files) != 9 or any(digest(INPUT / file) != value for file, value in files.items()):
        raise ValueError("Rebuild and validate the nine IC15 inputs first")
    tasks = {}
    for task in TASKS:
        config = load_task(task, ROOT / "cfg_ic15")
        tasks[task] = dict(title=config["name"], question=config["research_question"],
                           arms=["base", *config["variants"]])
    jobs = [(t, y, c) for t in TASKS for y in YEARS for c in CASES]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        summaries = []
        for i, summary in enumerate(pool.map(make_bundle, jobs), 1):
            summaries.append(summary)
            if i % 9 == 0:
                print(i, "/", len(jobs), summary[3], flush=True)
    runs, matched, errors, names, sha = zip(*summaries)
    if sum(matched) != 870 or sum(runs) != 7830:
        raise ValueError("Incorrect number of episodes or P0 comparisons")
    with (ROOT / "ic_extension/data15/sector_labels.csv").open(encoding="utf-8-sig") as f:
        sectors = [r["io_label"] for r in csv.DictReader(f)]
    meta = dict(engine="v0.4-ic15-experimental", periods=PERIODS, seeds=SEEDS, years=YEARS, cases=CASES,
                tasks=tasks, sectors=sectors, episodes=sum(runs), p0_matched=sum(matched),
                p0_max_abs_error=max(errors), inputs=files, bundles=dict(zip(names, sha)),
                engine_sha256=digest(ROOT / "ic_extension/model_v4.py"),
                configs={t: digest(ROOT / f"cfg_ic15/{t}.yaml") for t in TASKS})
    (OUT / "index.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", "utf8")
    print(sum(runs), "episodes,", sum(matched), "matched P0; max abs error", max(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    build(parser.parse_args().workers)
