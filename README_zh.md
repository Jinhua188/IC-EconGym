# IC-EconGym 集成电路产业政策与供应链韧性测试平台

[项目主页](https://jinhua188.github.io/IC-EconGym/) · [任务回放](https://jinhua188.github.io/IC-EconGym/demo.html) · [部门观察](https://jinhua188.github.io/IC-EconGym/observer.html) · [研究与论文](https://jinhua188.github.io/IC-EconGym/paper.html) · [English](README.md)

15 个产业部门与 1 个政府智能体在共同的投入产出约束下决策。平台涵盖 AI 赋能、供应链风险和政策治理共 15 项任务。研究基准采用 2020 年表，网页默认展示项目最新的 2023 年表，也可切换到 2018 年和 2020 年。

## 直接运行

在仓库根目录启动本地服务，访问 [项目主页](http://127.0.0.1:8000/)。

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

[回放索引](docs/replay/index.json)包含 87 个具名方案、3 个基期、3 种进口用途分配、10 个随机种子，共 7,830 条轨迹，每条 30 期。可对照两个方案、逐期查看 15 个部门的状态，并导出 CSV。部分配置同义，部分任务没有启用随机机制，轨迹条数不能视为独立观测数。

## 论文与补充证据

[15 部门研究稿](https://github.com/Jinhua188/IC-EconGym/blob/669823e4a877d81fce3231c089869cf6194dbfac/paper/manuscript_zh.md)使用 2020 年动态基准。网页重跑的 870 条同口径轨迹与 [P0 诊断](benchmark_results/p0_v4/arm_metrics.csv)逐条核对，全程最终需求履约率的最大绝对差小于 10⁻⁹。

在另行锁定的同分布情景中，R1 部门 IPPO 的履约率为 55.86%，规则策略为 98.90%。G5 政府 PPO 与均匀配置的配对差异区间跨零。[策略统计](benchmark_results/upgrade_summary_v4/algorithm_summary.csv)与 [R1 行动分解](benchmark_results/r1_action_diagnostic_v4/summary.csv)给出比较依据。网页另列企业网络的条件修复试验和中芯国际物理产能案例，均未用于估计全国部门的政策效果。

## 配置和规则

[任务配置](cfg_ic15/)与 [15 部门引擎](ic_extension/model_v4.py)决定冲击、预算、产能和配给。网页读取预计算结果，修改参数需在具备本地投入产出表的环境中重新运行。[复现步骤](REPRODUCIBILITY.md)区分公开回放与本地重算。旧版 `ic_extension.entrypoint` 和 `validate_extension.py` 仍使用 [13 部门引擎](https://jinhua188.github.io/IC-EconGym/archive-demo.html)。

## 数据与结论边界

| 数据 | 已核验范围 | 用法 |
|---|---|---|
| [投入产出表](reference/io15_summary.json) | 三期各含 57 个部门，其中 15 个为集成电路相关部门 | 约束部门生产和使用。进口去向为情景分配，跨年现价未平减 |
| [企业财务](https://jinhua188.github.io/IC-EconGym/#finance) | 460 家企业，2021—2025 年共 2,300 个企业年度位置，其中 2,260 个有营业收入 | 比较样本覆盖与分环节中位数，缺失值不作零处理 |
| [供应关系](reference/network_460_summary.json) | 2010—2026 公告年并集有 617 对披露关系、768 对全来源关系。2026 年尚不完整 | 企业网络的独立结构与修复检验。公告年不一定是交易年度 |
| [产业图谱](https://jinhua188.github.io/IC-EconGym/#network) | 含原样本在内共 669 个主体及候选项，1,122 组关系、1,758 条观察 | 区分方向与关系类型。待核验项单列 |

财务样本和关系网络的证券代码逐一匹配。企业关系缺少同年、逐产品、与部门表守恒的货流权重，不直接进入部门生产函数。原始工作簿、企业明细、逐笔关系和派生矩阵保留在授权工作区。[数据说明](DATA_CARD.md)与[汇总文件](reference/site_summary.json)列出计量口径。

## 版本、治理与许可

`VERSION=0.3.0` 为待发布版本线；尚未创建对应标签、Release 或 DOI。既有 v0.2.0 发布保留。原创代码及列明的运行文档采用 Apache-2.0；数据、权重和论文许可另见 [LICENSE_SCOPE.md](LICENSE_SCOPE.md) 与 [RIGHTS_REGISTRY.csv](RIGHTS_REGISTRY.csv)。贡献经 Fork／PR，最终合并与发布由 @Jinhua188 决定。参见 [GOVERNANCE.md](GOVERNANCE.md)、[CONTRIBUTING.md](CONTRIBUTING.md) 和 [发布检查](RELEASE_READINESS.json)。
