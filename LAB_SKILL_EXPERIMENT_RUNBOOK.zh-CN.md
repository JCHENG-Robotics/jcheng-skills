# 实验室技能实验操作手册（中文）

> 版本：2026-12-06（Generation-3B）
> 适用：`precision.align`、`verification.verify_insertion`、
> `verification.verify_grasp`、`verification.verify_retention` 的首批物理证据。
> 本手册不构成实机授权。A 类可立即执行；B/C/D 类必须先完成对应准入。

## 0. 总则与安全

1. 任何真实运动（夹爪闭合、机械臂移动）都需要**单独的、当场的、明确的操作员授权**；CI、脚本、无人值守运行不得触发。
2. 本手册默认不启动机器人、不连接相机、不发送运动、不解除 Stop Latch、不修改设备参数。
3. 软件停止不是急停；平台没有急停、抱闸、编码器或自碰撞模型。
4. 每次实验先写 session 清单，再采集；失败、遮挡、Unknown 的 trial 必须保留。
5. 连续帧不是独立实验；样本单位是 trial。
6. 静态、手持、夹具持物、真实机器人持物必须分开标注，不能合并。
7. 任何数值先预注册阈值，再采集；看到数据后改阈值 = 新协议版本。

工作区根目录：`~/01_Projects/jcheng-robotics`
Skills 仓库需包含 `measure` 命令（PR #6 合并后的 `main`，或当前
`feat/sgc-multiversion-20261206` checkout）。

---

## A 类：完全离线（可立即执行）

### A.1 目的

验证测量数学、单位、坐标系、缺数据处理、时间戳、证据哈希和失败分类；
不产生任何物理结论。

### A.2 设备与工具

- 工作站、Python 3.12、PyYAML
- `jcheng_skills measure` 十个工具
- 测试 JSON（可复制 `campaign/templates/` 的格式）

### A.3 操作流程

```bash
cd ~/01_Projects/jcheng-robotics/jcheng-skills
python3 -m pytest -q tests/test_measurement.py
bash scripts/check_repo_gate.sh

# 例：相机标定检查
PYTHONPATH=src python3 -m jcheng_skills measure camera \
  --input /tmp/camera.json --output /tmp/camera.report.json

# 例：证据哈希
PYTHONPATH=src python3 -m jcheng_skills measure manifest \
  --input /tmp/files.json --output /tmp/manifest.report.json
```

十个工具：`tcp`、`camera`、`cell`、`workspace`、`gripper`、
`stop-latency`、`pose-arrival`、`seating`、`retention`、`manifest`。

### A.4 数据保存

- 输入 JSON：`campaign/<skill>/evidence/offline/`
- 报告 JSON：同目录
- 失败输入保留，不覆盖

### A.5 成功/失败标准

- 工具返回预期 `result`/`verdict`/`status`；
- 缺字段、负 RMS、重复/共线点、角度跨界、时间戳缺失必须被拒绝；
- 离线通过不等于物理通过。

### A.6 停止条件

任何工具崩溃、输出不确定或与预期单位不符；停止并记录。

---

## B 类：真实相机 + 静态物体（无机械臂运动）

### B.1 通用设备

- Gemini 335L 顶视相机；可选侧视/腕部相机
- 固定支架；打印板/托盘；ArUco 标签
- 标定文件；遮光/照明条件记录
- 操作员、卷尺/卡尺、标签纸

### B.2 通用前置检查

1. 相机序列号、权限、分辨率、曝光固定；
2. 相机支架锁死；采集期间不得移动；
3. 先拍空参考帧；
4. 记录 cell 标定 id、相机标定 id、照明；
5. 建立 session 清单（`campaign/templates/session.json`）。

### B.3 Alignment（precision.align）

**目的**：验证五点平面拟合与人工标注，不验证自动检测。

**步骤**：

1. 托盘/打印板放在至少 5 个位置、3 个 yaw、2 种照明；
2. 每个 trial 拍 5 帧；
3. 操作员用卡尺/触点独立测量 5 个点，重复 5 次/session；
4. 记录 point source = `operator_annotation`；
5. 哈希帧、写 `trials.jsonl` / `labels.jsonl`。

**评价命令**（perception 的 `origin/main` checkout）：

```bash
cd ~/01_Projects/jcheng-robotics/jcheng-perception
python3 scripts/five_point_align.py \
  --tray-labelme tray.json --slot-labelme slot.json \
  --tray-size-mm 128 86 --slot-size-mm 130 88 --json
```

Skills 侧：

```bash
cd ~/01_Projects/jcheng-robotics/jcheng-skills
PYTHONPATH=src python3 -m jcheng_skills measure manifest --input files.json
PYTHONPATH=src python3 -m jcheng_skills test-provider --root . \
  --skill precision.align --binding binding.mock.piper6 \
  --provider traditional.geometric --invocation align.json --json
```

**成功标准**：每个 accepted trial 的 residual max ≤ 2.0 mm、yaw ≤ 0.57°
（预注册值）；检测器误差单列，不作为真值。

**停止**：相机移动、标定变化、照明变化、点缺失/全遮挡。

**数据**：`campaign/align/evidence/<session>/`，帧 + labels + 报告 + manifest。

### B.4 Insertion verification（verify_insertion）

**目的**：侧视轮廓分类（seated / partial / rim / empty / lateral /
occluded / unknown），不验证插入动作。

**步骤**：

1. 固定侧视相机；拍空参考；
2. 每类 ≥10 trials；额外 10 个遮挡/横向偏移；
3. 操作员逐帧标注，遮挡标 `occluded`，不标 `empty`；
4. 记录 drop px、`px_per_mm`、band id。

**评价命令**：

```bash
cd ~/01_Projects/jcheng-robotics/jcheng-perception
python3 scripts/side_slot_check.py \
  --image side.png --empty empty.png --reference side_ref.json --json

cd ~/01_Projects/jcheng-robotics/jcheng-skills
PYTHONPATH=src python3 -m jcheng_skills measure seating --input seating.json
```

**成功标准**：≥50 trials 的混淆矩阵；seated/rim/empty 每类 recall ≥ 0.8；
未标定中间带必须返回 `unknown`。

**停止**：带未标定、相机移动、轮廓不可标注。

### B.5 Retention（verify_retention）

**目的**：观察器状态（HELD/NOT_HELD/SLIPPING/OCCLUDED/UNKNOWN/INVALID），
只针对静态/手持/夹具持物，**不是**机器人持物。

**步骤**：

1. 固定顶/侧/腕三视角；贴 ArUco；
2. 每个 trial 采集 held → slip → occluded → release 至少 10 s；
3. 操作员独立标注每个 phase/transition；
4. 记录 `capture_kind = static|hand|fixture`；
5. 哈希帧，校验 manifest。

**评价命令**：

```bash
cd ~/01_Projects/jcheng-robotics/jcheng-perception
python3 scripts/inhand_retention.py --dir frames/ --tag-id 7 \
  --px-per-mm 2.6484 --json

cd ~/01_Projects/jcheng-robotics/jcheng-skills
PYTHONPATH=src python3 -m jcheng_skills measure retention --input manifest.json
```

**成功标准**：≥16 trials 的 per-state precision/recall；单帧缺失不是掉物；
遮挡是 `unknown`，不是 `NOT_HELD`。

**停止**：无效帧、相机移动、时间戳缺失、标签无法一致。

---

## C 类：夹爪操作（需单独授权）

> 本轮不执行，只准备。夹爪闭合是运动，必须有当场操作员授权、清场、
> 急停/停止路径检查。软件停止不是急停。

### C.1 目的

夹爪 command↔mm 标定、已知物体 close travel。

### C.2 前置

- 实机 PiPER X follower、`0x2A8` 反馈、网关；
- 物体固定、工作区无人、网关 `DISARMED`；
- 书面授权记录；
- 先读总线状态，确认 `ctrl_mode` 和 teach 状态。

### C.3 操作（授权后）

1. 机械臂停在安全位，夹爪张开；
2. 5 个 command × 3 个物体 × 2 次重复；
3. 每次读 `0x2A8` 和总线时间戳；
4. 物体实际宽度用卡尺独立测量；
5. 写入 `campaign/grasp/`。

### C.4 评价

```bash
PYTHONPATH=src python3 -m jcheng_skills measure gripper --input pairs.json
```

**成功标准**：拟合残差 ≤ 1.0 mm（预注册）；每个物体有自己的 band。

**停止**：任何人进入包络、反馈缺失、Stop Latch、未授权命令。

---

## D 类：机械臂运动（完整安全准入）

> 本轮不执行。需要 admitted real binding、workspace/stop latency 测量、
> 12 项缺失测量清零、单独实机授权、清场和停止路径。

### D.1 目的

Pose arrival、pick/place/insert、contact-tolerant probe。

### D.2 前置

- 按 `docs/HARDWARE_VALIDATION_PROTOCOL.md` 和
  `docs/PIPER_X_MISSING_MEASUREMENTS.md`；
- `docs/EXPERIMENT_READINESS.md` 的 D 类清单；
- 操作员现场授权。

### D.3 操作

仅按协议逐项执行；本手册不提供可直接运行的运动命令。任何 `--dry-run`
或 `--stage plan` 也必须先确认不会运动。

### D.4 评价

按技能后置条件使用独立 Ground Truth；`COMPLETED` 不是物理成功。

---

## 数据目录与格式

```text
campaign/<skill>/
├── PLAN.md
├── session.json
├── trials.jsonl
├── labels.jsonl
├── evaluation.yaml
└── evidence/<session>/
    ├── frames/
    ├── reports/
    └── manifest.json
```

- `session.json`：session id、skill/version、日期、操作员、设备、标定、相机、motion、capture_kind、授权。
- `trials.jsonl`：一行一个 trial，含帧路径/SHA-256/时间戳/generation。
- `labels.jsonl`：一行一个独立人工标签，含 trial id、label、source、method、时间戳。
- `evaluation.yaml`：预注册指标、阈值、排除规则、最小 trial 数。

## 人工标签

- 标签必须独立于技能输出；不得复制检测结果。
- 每个标签记录操作员、方法、时间戳、备注。
- 不一致的标签保留并记录，不强行统一。
- 遮挡/无效帧单独标签，不并入空/未持物。

## 评价命令清单

```bash
# 工具
PYTHONPATH=src python3 -m jcheng_skills measure {tcp,camera,cell,workspace,gripper,stop-latency,pose-arrival,seating,retention,manifest} --input X.json

# 证据
PYTHONPATH=src python3 -m jcheng_skills measure manifest --input files.json

# 测试与 gate
python3 -m pytest -q
bash scripts/check_repo_gate.sh
```

## 证据保存

- 原始帧、标签、报告、manifest 全部放 `campaign/<skill>/evidence/<session>/`；
- 不提交原始数据到 git；
- 记录 SHA-256；
- 失败/遮挡/Unknown 全部保留。

## 已知限制

- 没有真实数据集；本手册只准备流程。
- 静态/手持/夹具持物不是机器人持物。
- 夹爪/机械臂未授权，未执行。
- 没有急停；软件停止不是安全认证。
