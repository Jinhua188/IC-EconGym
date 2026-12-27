# IC-EconGym

**集成电路供应链韧性与产业政策实验 · Semiconductor supply-chain resilience and industrial policy**

[项目主页 / Website](https://jinhua188.github.io/IC-EconGym/) · [中文说明](README_zh.md) · [Replay 15 tasks](https://jinhua188.github.io/IC-EconGym/demo.html) · [Sector observer](https://jinhua188.github.io/IC-EconGym/observer.html) · [Research & papers](https://jinhua188.github.io/IC-EconGym/paper.html)

## What is IC-EconGym?

IC-EconGym is a Python testbed for comparing industrial policy under input–output constraints. **15 sector agents and one government agent** place orders, allocate budgets and respond to disruptions. The environment tracks delivery against final demand separately from orders generated inside the model. Results describe conditional simulations. They do not identify real-world policy effects.

**27 December 2026 · Data update** [三期投入产出表](https://jinhua188.github.io/IC-EconGym/#data) · [460 家企业财务](https://jinhua188.github.io/IC-EconGym/#finance) · [集成电路供应网络](https://jinhua188.github.io/IC-EconGym/#network)

| Evidence | Coverage | Use |
|---|---|---|
| [Input–output accounts](reference/io15_summary.json) | 2018, 2020, 2023 · 57 sectors each | 15 IC-related sectors, 42 external domestic sectors. The web replay opens on 2023. The original dynamic benchmark uses 2020. |
| [Financial panel](reference/site_summary.json) | 460 firms · 2021–2025 · 2,260 of 2,300 firm-years with revenue | Annual coverage and medians by industrial function. Missing reports remain missing. |
| [Supply network](reference/network_460_summary.json) | 617 directed pairs from disclosures, 768 across all sources | Unions over announcement years 2010–2026. The last year is incomplete. Both sets use the same 460 firms as the financial panel. |
| [Extended industry map](https://jinhua188.github.io/IC-EconGym/#network) | 669 entities and candidates · 1,122 relationship groups · 1,758 observations | Includes the 460 firms. Groups distinguish direction and relationship type. |

[![IC-EconGym · Sector output, financial coverage and directed supply links](docs/data-overview.svg)](https://jinhua188.github.io/IC-EconGym/#data)

The panel and networks describe firms independently of the sector simulation. The records do not establish a balanced, same-year allocation of transactions by product. See the [data card](DATA_CARD.md), [provenance](DATA_PROVENANCE.json) and [reproducibility protocol](REPRODUCIBILITY.md).

## Quick start

View the complete replay without installing Python dependencies or accessing private workbooks.

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [localhost:8000](http://127.0.0.1:8000/). Choose a task, base year, import allocation and seed. Select two configurations for comparison or inspect one quarter across all sectors. Both views export CSV.

| Tasks | Question | Example |
|---|---|---|
| E1–E5 · AI adoption | When do better capabilities improve delivery? | [E2 · Forecasting](https://jinhua188.github.io/IC-EconGym/demo.html?task=ic_e2) |
| R1–R5 · Supply risk | How do disruptions and demand shocks propagate? | [R1 · Capacity lags](https://jinhua188.github.io/IC-EconGym/demo.html?task=ic_r1) |
| G1–G5 · Policy | Which constraints bind under a fiscal budget? | [G5 · Policy mix](https://jinhua188.github.io/IC-EconGym/demo.html?task=ic_g5) |

## Current evidence

The [replay index](docs/replay/index.json) covers 87 named configurations across 15 tasks, three base years, three import allocations, ten seeds and 30 quarters. The **7,830 episodes** include all 870 original [P0 task diagnostics](benchmark_results/p0_v4/arm_metrics.csv). Their full-horizon final-demand fill rates matched to within 10⁻⁹. Some configurations are aliases and some tasks are deterministic.

The [15-sector research draft](https://github.com/Jinhua188/IC-EconGym/blob/669823e4a877d81fce3231c089869cf6194dbfac/paper/manuscript_zh.md) reports a separate locked test using 2020 accounts. On in-distribution R1 scenarios, sector IPPO delivered 55.86% of final demand versus 98.90% under the rule baseline. The G5 government PPO interval for the paired difference from uniform targeting includes zero. [Algorithm results](benchmark_results/upgrade_summary_v4/algorithm_summary.csv) · [Paired intervals](benchmark_results/upgrade_summary_v4/learned_paired_effects.csv) · [Action diagnostics](benchmark_results/r1_action_diagnostic_v4/summary.csv).

In the independent 460-node recovery experiment, a learned action scorer reached a mean terminal function of 0.9258 after a simulated critical-edge disruption, compared with 0.9435 for greedy repair. Only two shock seeds were held out. The score is a model proxy for support, with no conversion to production losses.

## Accounting boundary

Workbook values are current-price amounts in units of 10,000 CNY. Annual base flows are divided into equal quarters and held at the chosen base year's prices within a run. Purchasers of imports are unobserved. The model allocates imports proportionally, to intermediate use first or to domestic final use first. These choices preserve product totals. Nominal changes between tables do not measure real growth.

## Architecture and repository map

| Path | Purpose |
|---|---|
| [ic_extension/model_v4.py](ic_extension/model_v4.py) · [cfg_ic15/](cfg_ic15/) | 15-sector engine, rules and [task definitions](TASKS.md) |
| [scripts_ic/io15/](scripts_ic/io15/) | Workbook extraction, allocation and validation |
| [scripts_ic/build_site_summary.py](scripts_ic/build_site_summary.py) | Check local data and export aggregate indicators |
| [scripts_ic/build_site_replay.py](scripts_ic/build_site_replay.py) | Recompute indexed trajectories with local IO inputs |
| [docs/](docs/) · [scripts_ic/site/](scripts_ic/site/) | Public site, replay data and templates |
| [reference/](reference/) · [benchmark_results/](benchmark_results/) | Input audits, data summaries and versioned results |
| [paper/](paper/) · [cfg_ic/](cfg_ic/) | Archived 13-sector paper and configurations |
| [learning/](learning/) · [robustness/](robustness/) | Historical learning policies and robustness runs |

## Evaluation principle

The full-horizon fill rate is total final deliveries divided by total final demand across 30 periods. Across seeds, the site averages these episode ratios. Check exogenous demand paths, budgets and private spending before comparing scenarios. [Mechanisms](MECHANISMS.md) · [Task catalog](TASKS.md).

## Learning and verification

The following checks use public files only. Rebuilding the IC15 simulation from the workbooks requires authorized local inputs as described in [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

```bash
python -m pip install -r requirements_ic.txt -r requirements_site.txt -r requirements_governance.txt
python -m scripts_ic.validate_site
python -m scripts_ic.build_project_site
python -m scripts_ic.check_governance
```

The [historical demo](https://jinhua188.github.io/IC-EconGym/archive-demo.html), `python validate_extension.py`, `ic_extension.entrypoint` and the [v0.3 training protocol](EXPERIMENT_UPGRADE.md) retain the original 13-sector engine. The [15-sector training protocol](https://github.com/Jinhua188/IC-EconGym/blob/669823e4a877d81fce3231c089869cf6194dbfac/IC15_DYNAMIC_VERSION.md) and trained checkpoints are on the research branch.

`VERSION=0.3.0` identifies the preparation line. [v0.2.0](https://github.com/Jinhua188/IC-EconGym/releases/tag/v0.2.0) remains the published release. Formal archive gates are tracked in [RELEASE_READINESS.json](RELEASE_READINESS.json).

## Contributing

External contributors use forks and Pull Requests. The main-branch and tag rules are recorded in [GITHUB_SETTINGS_CHECKLIST.md](GITHUB_SETTINGS_CHECKLIST.md); verify their live status in repository Settings. The preferred workflow is:

1. open an Issue describing the bug, research question, task proposal or validation evidence;
2. fork the repository and create a focused branch;
3. add tests, evidence boundaries and reproduction commands;
4. open a Pull Request;
5. maintainers review and decide whether to merge.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [GOVERNANCE.md](GOVERNANCE.md).

We particularly welcome contributions that add:

- new benchmark tasks with a clearly stated economic mechanism;
- rule, optimization, MARL or LLM-agent baselines under the same observation/action/resource constraints;
- tests that reveal non-binding or mis-specified mechanisms;
- externally auditable data mappings or validation cases;
- reproducibility, performance and documentation improvements.

## Citation

GitHub will expose a **Cite this repository** panel from [`CITATION.cff`](CITATION.cff).

Software citation author: **Jinhua Gu**, Guangdong University of Technology, [ORCID 0009-0002-2310-6150](https://orcid.org/0009-0002-2310-6150), as supplied by the owner. See [AUTHOR_METADATA.md](AUTHOR_METADATA.md). After Zenodo archives the release, add its actual DOI to `CITATION.cff` and this README.

**DOI:** pending first Zenodo archive of v0.3.0. Until a release exists, cite the exact commit used rather than describing v0.3.0 as a published release.

## License and data rights

Project-authored source code and explicitly listed operational documentation are released under the **Apache License 2.0** unless a file states otherwise. See [`LICENSE`](LICENSE), [`LICENSE_SCOPE.md`](LICENSE_SCOPE.md) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

The Apache-2.0 grant does **not** automatically relicense third-party materials, restricted source data, public disclosures, or materials for which the project does not own redistribution rights. Processed matrices, proxy tables, trained checkpoints, simulation outputs and the manuscript are separately listed in [RIGHTS_REGISTRY.csv](RIGHTS_REGISTRY.csv). No dataset or manuscript license is inferred from the source-code license. Public-data redistribution review remains a release gate.

## Versioning and releases

- `v0.x`: research-prototype releases; APIs and task definitions may still change.
- patch releases: metadata, documentation and compatible bug fixes;
- minor releases: new tasks, algorithms, evaluation protocols or material behavior changes;
- `v1.0`: reserved for a substantially stabilized benchmark with documented external validation and governance.

See [CHANGELOG.md](CHANGELOG.md), [ROADMAP.md](ROADMAP.md) and the draft [v0.3.0 release notes](RELEASE_v0.3.0.md).

## References and attribution

- [EconGym](https://github.com/Miracle1207/EconGym): task-oriented economic benchmarking.
- [WonderEcon](https://github.com/Planet-300894/WonderEcon): economic trajectory observation and interaction.

Upstream repositories are obtained separately and are not included in this repository. Source-specific attribution is recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Maintainer

Repository owner and final merge authority: **@Jinhua188**.

For scientific disagreements, please open a Research Question / Mechanism Issue rather than treating model assumptions as bugs by default.
