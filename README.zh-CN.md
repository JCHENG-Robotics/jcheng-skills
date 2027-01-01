# jcheng-skills

**简体中文** | [English](README.md)

硬件无关、可组合、版本化且有证据支撑的机器人技能库。它定义单个可复用机器人技能的语义——输入、输出、单位、坐标系、前置条件、物理后置条件、失败分类、恢复与验证——离线校验这些声明，与本体绑定做能力匹配，并运行确定性的 Mock、传统离线算法或哈希固定的历史回放。它是 L3 能力仓库，角色为 `SKILL`；不在运行时依赖图中，没有任何通向运动的路径。

> 状态：**Experimental**，2026-12-06，v0.2.0 候选版本（未打标签）。现有十个参考技能，支持 Mock、传统离线与回放 Provider，以及三个 Mock 绑定；所有结果均为模拟、离线或回放结果。没有任何技能在实机上验证，不执行任务，仓库也不在运行时图中。
> 本文为英文主文档的中文对照；如有歧义，以英文版为准。

## 主线进展（2026-12-07）

主线已在 [capability.yaml](capability.yaml) 中固定 `jcheng-interfaces` v0.9.0（`sha256:e2688e93…`，2026-12-07，[#9](https://github.com/JCHENG-Robotics/jcheng-skills/pull/9)）。 上游技能消费契约 v1 已获接受，技能库 v0.2.0 仍为未打标签的离线候选版。

## 范围与边界

| 项 | 本仓库 |
|---|---|
| 层 | L3 能力仓库，角色 `SKILL`（见 [`.github` 分类](https://github.com/JCHENG-Robotics/.github/blob/main/docs/repo-taxonomy.md)） |
| 输入 | `registry/*.yaml`、`skills/**/*.yaml`、`profiles/embodiments/`、`profiles/bindings/`、`replay/records/`、十一个仓库内 JSON Schema、一个调用文档 |
| 输出 | 校验通过的技能目录、确定性的兼容性报告、Mock/离线/回放结果 JSON 文档、回放回归报告与进程退出码 |
| 硬件访问 | `none`（`capability.yaml`） |
| 拥有的设备 | 无。没有 CAN、串口、以太网、GPIO、相机或 USB 设备。 |
| 运动权限 | `none`；无租约、无 `ExecuteMotion`、不发布意图、无运行时节点 |
| 禁止 | DDS 或 ROS 2 节点、设备访问、运动执行、任务编排、复制感知或学习算法、第二套设备能力事实、第二套现场状态、伪造参数或结果 |

本仓库**不是**任务编排器。步骤顺序、分支、重试与监督归 `jcheng-applications`。本仓库**不是**运动权威：租约、deadman、限位与停止锁存归 `jcheng-system`。技能声明它需要什么、物理上必须成立什么；它不执行。

## v0.2.0 定义了什么

| 组件 | 用途 |
|---|---|
| 技能注册表 | 稳定的技能 ID、版本、类别、生命周期与验证状态 |
| 技能定义 | 意图、能力、度量、坐标系、观测、输入、输出、前置条件、后置条件、权限、超时、取消、失败分类、恢复与验证策略 |
| Provider 注册表 | 显式 Provider、类型、模拟标记、支持的技能与权限 |
| 本体 Profile | 仓库内 Mock 形态：角色、能力、夹具度量与工作空间 |
| 本体绑定 | 为一个机器人形态选择角色，并映射语义坐标系到本体坐标系 |
| 调用 | 一次调用，带类型、单位、坐标系与观测年龄 |
| 结果 | 执行结果与物理结果分离；独立的 `simulated_success` 与 `replayed` 状态 |
| 传统 Provider | 离线五点拟合、间隙准入、深度/侧视判定与夹爪闭合行程带 |
| 回放 Provider | 哈希固定的历史记录、清单与回归比较 |
| 消费者端口 | 面向 applications 的解析/调用/失败关闭契约；不编排 |
| 证据引用 | 本地哈希校验文件，或固定到提交的外部引用 |

字段模型见 [docs/SKILL_MODEL.md](docs/SKILL_MODEL.md)，Provider 架构见 [docs/PROVIDER_CONTRACT.md](docs/PROVIDER_CONTRACT.md)，Generation-1 范围见 [docs/GENERATION_1.md](docs/GENERATION_1.md)，回放规则见 [docs/REPLAY_PROVIDER.md](docs/REPLAY_PROVIDER.md)，事实源与哈希规则见 [docs/SOURCE_OF_TRUTH.md](docs/SOURCE_OF_TRUTH.md)。

## 仓库结构

```text
jcheng-skills/
├── capability.yaml            # 规范 v1 manifest：离线、无硬件
├── registry/                  # 显式的技能、Provider 与绑定注册表
├── skills/                    # 十个参考技能定义
├── profiles/
│   ├── embodiments/           # 两个 Mock 形态：5 自由度与 6 自由度
│   └── bindings/              # 三个绑定，含一个仅手臂夹具
├── replay/                    # records/ 与哈希固定的 manifest.yaml
├── schemas/                   # 十一个仓库内 Draft 2020-12 Schema
├── src/jcheng_skills/         # 加载、Schema、注册表、匹配、Provider、回放、消费者、CLI
├── tests/                     # 契约、内容、能力、结果、回放、消费者、流程、边界、文档测试
├── docs/                      # 架构、模型、Provider、回放、验证、矩阵、ADR
├── evidence/                  # 仅离线门禁与测试证据
└── scripts/                   # check_repo_gate.sh、build_replay_manifest.py
```

## 要求

- Python 3.10 或更新（CI 目标 3.12，Jazzy/Ubuntu 24.04 默认工具链）。
- PyYAML 6.0.2 与 jsonschema 4.26.0；测试使用 pytest 8.3.4。
- 不需要 ROS 发行版、DDS 中间件、GPU 或机器人。

## 快速开始

```bash
python3 -m pip install -e '.[test]'
jcheng-skills validate --root .
jcheng-skills list --root .
jcheng-skills show precision.insert --root .
jcheng-skills explain precision.insert --root .
jcheng-skills compatibility --root .
jcheng-skills test-mock --root . \
  --skill manipulation.pick --binding binding.mock.armpi5 \
  --invocation tests/fixtures/invocations/pick_armpi5_small_object.yaml
jcheng-skills test-provider --root . \
  --skill verification.verify_grasp --binding binding.mock.piper6 \
  --provider traditional.geometric \
  --invocation tests/fixtures/invocations/verify_grasp_piper6_close58.yaml
jcheng-skills replay --root . verify --provider traditional.geometric
python3 scripts/build_replay_manifest.py --check
python3 -m pytest -q
bash scripts/check_repo_gate.sh
```

`test-mock` 退出码 0 仅表示 Mock 报告了 `simulated_success`。`test-provider` 退出码 0 表示 Provider 报告了 `succeeded`、`simulated_success` 或 `replayed`。两者都绝不表示机器人成功。被拒绝、失败或未知的结果退出码非零，并保留真实失败码。

## 验证状态

| 声明 | 等级 | 状态 | 证据 |
|---|---|---|---|
| 仓库门禁、Schema、注册表、CLI 与相对链接 | L0 | Verified | [evidence/20261206_gen1_offline/gate.txt](evidence/20261206_gen1_offline/gate.txt) |
| 单元、内容、能力与结果分类测试 | L1 | Verified | [evidence/20261206_gen1_offline/pytest.txt](evidence/20261206_gen1_offline/pytest.txt) |
| 十个技能校验通过并绑定到两个不同自由度的 Mock 形态 | L1 | Verified (mock) | [evidence/20261206_gen1_offline/compatibility.txt](evidence/20261206_gen1_offline/compatibility.txt) |
| 每个参考技能都经 Mock Provider 运行 | L1 | Verified (mock) | [evidence/20261206_gen1_offline/test-mock.txt](evidence/20261206_gen1_offline/test-mock.txt) |
| 传统五点、入槽与闭合行程算法复现历史数值 | L2/L4 | Verified (offline/replay) | [evidence/20261206_gen1_offline/replay.txt](evidence/20261206_gen1_offline/replay.txt) |
| 同一技能声明用于 5 自由度与 6 自由度 Mock 形态 | L1 | Verified (mock) | `tests/test_cross_embodiment.py` |
| 真实跨本体迁移 | L5 | Unverified | 没有第二台机器人，没有实机运行 |
| 实机执行、任务成功或基准结果 | L5 | Not applicable | 没有设备、执行器、任务或 suite 路径 |

Schema 通过不是安全认证、设备兼容性结论或任务验收结果。完整报告见 [ACCEPTANCE.md](ACCEPTANCE.md)。

## 相关仓库

| 仓库 | 层 | 关系 |
|---|---|---|
| [`jcheng-interfaces`](https://github.com/JCHENG-Robotics/jcheng-interfaces) | L1 | 契约来源。技能 Schema 是仓库内文档，不是契约。现有 `SkillIntent` 是学习策略的动作提议，本仓库既不复用也不重新定义。 |
| [`jcheng-system`](https://github.com/JCHENG-Robotics/jcheng-system) | L2 | 唯一运动权威。技能不持有租约、不执行；系统施加租约、deadman、限位与停止锁存。 |
| [`jcheng-applications`](https://github.com/JCHENG-Robotics/jcheng-applications) | L4 | 任务编排器，也是这些技能的预期组合者。消费者契约已设计并在本地测试；生产适配器等待 interfaces 提案。 |
| [`jcheng-scenarios`](https://github.com/JCHENG-Robotics/jcheng-scenarios) | SCEN | 任务目标与成功条件。`reagent_transfer` 任务仍归其所有。 |
| [`jcheng-perception`](https://github.com/JCHENG-Robotics/jcheng-perception) | L3 | 实验映射所引用的五点、侧视与托盘/位姿证据来源。不复制代码。 |
| [`jcheng-devices`](https://github.com/JCHENG-Robotics/jcheng-devices) | L3 | 设备身份与 JCR 命名。绑定引用 JCR ID；不复制设备事实。 |
| [`jcheng-learning`](https://github.com/JCHENG-Robotics/jcheng-learning) | L3 | 未来的学习型 Provider。仓库中没有策略、数据集或权重。 |
| [`jcheng-benchmark`](https://github.com/JCHENG-Robotics/jcheng-benchmark) | BENCH | 未来的测量所有者。尚无技能 suite 或生态级结果。 |
| [`jcheng-ops`](https://github.com/JCHENG-Robotics/jcheng-ops) | OPS | 工程清单。本仓库不增加服务或看门狗。 |
| [`.github`](https://github.com/JCHENG-Robotics/.github) | L0 | 治理、文档标准、分类与边界规范。 |

## 许可证

MIT，见 [LICENSE](LICENSE)。第三方依赖保留各自的许可证，清单见
[LICENSE-REVIEW.md](LICENSE-REVIEW.md)。

## 相关文档

- [Generation-1](docs/GENERATION_1.md)
- [Generation-1 独立审计](docs/GENERATION_1_INDEPENDENT_AUDIT.md)
- [SGC 发现登记册](docs/SGC_FINDINGS_REGISTER.md)
- [Owner 决策 2026-12-07](docs/OWNER_DECISIONS_20261207.md)
- [历史证据取证](docs/HISTORICAL_EVIDENCE_FORENSICS.md)
- [观测数据集协议](docs/OBSERVATION_DATASET_PROTOCOL.md)
- [首批物理验证](docs/FIRST_PHYSICAL_VALIDATION.md)
- [实验准备包](docs/EXPERIMENT_READINESS.md)
- [证据复核卡](docs/EVIDENCE_REVIEW_CARDS.md)
- [首批物理证据实验包](campaign/README.md)
- [实验室技能实验操作手册](LAB_SKILL_EXPERIMENT_RUNBOOK.zh-CN.md)
- [能力清单](docs/SKILL_CAPABILITY_INVENTORY.md)
- [架构](docs/ARCHITECTURE.md)
- [架构审计](docs/ARCHITECTURE_AUDIT_20261205.md)
- [准入计划](docs/ADMISSION_PLAN.md)
- [技能模型](docs/SKILL_MODEL.md)
- [Provider 契约](docs/PROVIDER_CONTRACT.md)
- [回放 Provider](docs/REPLAY_PROVIDER.md)
- [回放语料扩充审计](docs/REPLAY_CORPUS_EXPANSION.md)
- [验证协议](docs/SKILL_VALIDATION_PROTOCOL.md)
- [硬件验证协议](docs/HARDWARE_VALIDATION_PROTOCOL.md)
- [物理证据计划](docs/PHYSICAL_EVIDENCE_PLAN.md)
- [PiPER X 绑定候选](docs/PIPER_X_BINDING_CANDIDATE.md)
- [PiPER X 缺失测量](docs/PIPER_X_MISSING_MEASUREMENTS.md)
- [Applications 集成](docs/APPLICATIONS_INTEGRATION.md)
- [跨本体](docs/CROSS_EMBODIMENT.md)
- [跨本体矩阵](docs/CROSS_EMBODIMENT_MATRIX.md)
- [Generation-2 路线图](docs/GENERATION_2_ROADMAP.md)
- [事实源](docs/SOURCE_OF_TRUTH.md)
- [依赖](docs/DEPENDENCIES.md)
- [安全边界](docs/SAFETY_BOUNDARIES.md)
- [实验室参考映射](docs/LAB_REFERENCE.md)
- [基准集成](docs/BENCHMARK_INTEGRATION.md)
- [Schema 归属](SCHEMA_OWNERSHIP.md)
- [路线图](ROADMAP.md)
- [验收](ACCEPTANCE.md)
- [变更记录](CHANGELOG.md)
