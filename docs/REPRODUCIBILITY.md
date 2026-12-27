# 复现协议

## 当前网站与 15 部门回放

从仓库根目录运行。浏览静态页面只需要 HTTP 服务，校验和构建使用 Python 3.12。

```bash
python -m pip install -r requirements_ic.txt -r requirements_site.txt
python -m scripts_ic.validate_site
python -m scripts_ic.build_project_site
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

打开 [本地主页](http://127.0.0.1:8000/)。Pages 构建只使用已入库的文件。网站展示 3 个基期、3 种进口配置、15 项任务中的 87 个具名方案和种子 1—10，合计 7,830 条轨迹、234,900 个模拟季度。页面第 1—30 期对应引擎的第 0—29 期。部分方案同义，部分机制确定，重复轨迹不增加独立统计信息。

[回放索引](docs/replay/index.json)记录引擎、配置、输入与 135 个数据文件的 SHA-256。每份文件的 `arms` 按方案保存 11 个结果，索引 0 为十种子均值，1—10 对应单个种子。`fill` 为全程最终需求履约率（百分数），按总交付除以总需求计算，每个种子先计算全程比例再平均。`paths` 中的整数指向 `series` 内的 30 期数组，相同序列共用存储。展示及导出精度以文件为限。

- 前 7 个索引依次对应最终需求履约率、产出指数、价格指数、总需求服务率、累计财政支出比、累计私人投入比和增加值指数。两项支出均除以基期单季总产出，私人投入包括私人投资、研发和 AI 支出。
- 其后按指标排列，每项 15 个部门，依次为产出、产能、价格、需求缺口、积压、有效 AI 和技术状态。前三项初始基准为 100，缺口和积压以部门单季基期产出为分母，有效 AI 与技术保留模型值。

所有比率按百分数记录。2020 年按用途比例分配的 870 条轨迹逐条核对 [P0 指标](benchmark_results/p0_v4/arm_metrics.csv)。该基准与另行锁定的策略测试采用不同情景，不能用演示默认方案的履约率替代学习策略对照值。

## 从授权附件重算

将[核验记录](reference/io15_summary.json)列出的三个工作簿放在仓库上一级目录，或通过环境变量 `IC_ECONGYM_SOURCE_DIR` 指定来源目录。`IC_ECONGYM_IO15_DIR` 指定派生目录，建议为本次重算单独指定空目录。使用同一组环境变量完成以下命令。

```bash
python -m pip install -r requirements_ic.txt openpyxl
python -m scripts_ic.io15.build_io15
python -m scripts_ic.io15.build_dynamic_inputs
python -m scripts_ic.io15.validate_io15
python -m scripts_ic.build_site_replay --workers 4
python -m scripts_ic.validate_site
python -m scripts_ic.build_project_site
```

脚本沿用研究提交 `669823e` 中的 `model_v4.py` 和 `cfg_ic15/`。模型文件开头及任务元数据中的 2020 年指原始研究基准。回放脚本将 `io_year` 逐次设为 2018、2020、2023，各次运行固定在所选基期。逐期引擎内部保留的历史版本字符串不作为数据年份依据。

当财务表、供应关系、图谱、修复试验和容量留出结果均位于授权工作区时，运行 `python -m scripts_ic.build_site_summary` 可核对来源并重新生成 `reference/site_summary.json`，再执行验证与网站构建。[脚本文件头](scripts_ic/build_site_summary.py)列出所需目录。原始报表、交易记录、企业名单和 15 部门投入产出矩阵不在公开仓库内，公共校验仅验证已提供的汇总与轨迹。训练、锁定测试与稳健性实验见[研究分支的复现步骤](https://github.com/Jinhua188/IC-EconGym/blob/669823e4a877d81fce3231c089869cf6194dbfac/IC15_DYNAMIC_VERSION.md)。

## 历史 13 部门版本

以下命令及实验规模保留作历史核验。旧版演示和观察已移至 `archive-demo.html` 和 `archive-observer.html`。

## 环境

Python 3.12.6 已在 Windows 实测。依赖：NumPy、PyYAML 和 psutil。执行 `python validate_extension.py` 检查三种进口假设、基期再现、15 题与预算；新增最终需求的需求—交付—短缺关系检查。

## 已发布实验

R1 与 G5 各为 13 情景×3 策略×10 种子×30 季度。种子 42–51，冲击乘子为 `max(0, 1 + 0.04*N(0,1))`，随机发生器种子为 `seed+15011`。该扰动是研究者设定的情景离散。G5 每期共同支出剩余预算的 0.25；总预算、渠道和起始时间一致。每次比较保持外生最终需求一致。

元数据保存配置与 SHA-256；`run_metrics.csv` 为轨迹级指标，`paired_summary.csv` 为同情景同种子的策略差异。报告均值与范围，未进行现实分布上的统计推断。OFAT 是单因素扰动，不覆盖联合参数不确定性。

最终需求履约率为全部季度最终交付之和除以最终需求之和；与逐期比例均值不同。旧积压单独分配，没有最终客户订单批次识别。内部订单及总短缺为内生指标，与最终需求短缺分别解释。

15 题演示包含 50 个对照臂×种子 1、2、3×30 季度，共 150 次。种子相同不保证所有任务启用了随机机制。性能数据为 15 题×3 种子，共 45 次；包含策略调用和逐步 RSS 采样，排除构造；RSS 为整个 Python 进程。计时取决于硬件负载。

## 2026-10-03 论文补充诊断

结算引擎及原 15 题配置保持不变。运行 `python -m scripts_ic.run_manuscript_diagnostics` 新增 426 条轨迹：R1/G5 的承接边关闭、私人资本投资关闭各覆盖三种进口分配、三策略和十种子，共 360 条；E1 两种吸收、三种进口下的基期需求诊断 6 条，以及十种子需求冲击诊断 60 条。需求冲击诊断对部门 8 在第 10–19 期增加需求，吸收条件取 0.2/0.9，AI 支出相同。

安装 `requirements_site.txt` 后运行 `python -m scripts_ic.summarize_manuscript_evidence` 汇总配对差异、15 题逐臂诊断和图表。它核对共同最终需求、匹配冲击与 E1 支出；输出保存在 `benchmark_results/manuscript_diagnostics/`。这些额外实验不构成外部验证，也未加入学习策略。`paper/SUBMISSION_EVIDENCE.md` 列出尚待完成的投稿证据。

## 版本与校验

v0.2.0 在原平台上新增最终需求与内部交付日志，状态转移保持原实现。发布文件哈希见 `MANIFEST.sha256`。网页为回放；未提供在线 Python 后端或在线训练。


## v0.3新增实验

见 [P0—P4复现协议](EXPERIMENT_UPGRADE.md)。使用独立环境与 requirements_learning.lock.txt；原版命令继续运行原引擎。新增原始轨迹级指标、逐期P0日志、独立训练记录、检查点和锁定划分均保留。benchmark_splits/training_scenario_indices.csv 可从种子重建配置；未公开原始附件，默认从已处理表开始。

## v0.3.0 发布准备检查

`VERSION=0.3.0` 不表示正式发布已完成。工程检查运行 `python -m scripts_ic.check_governance`；正式发布前再运行 `python -m scripts_ic.check_governance --publication`。后者要求作者、公共产物权利、Zenodo 和发布授权均已确认。完整流程见 PUBLISHING.md；原版复现入口与新增学习入口分别保留。
