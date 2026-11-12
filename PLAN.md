---
project: "P10 — LLM agent with audio tools for ASR entity/term error correction"
doc: "PLAN.md — plan + progress, single source of truth"
plan_version: "v3"
role_A: "待填：GitHub 用户名（音频与数据）"
role_B: "待填：GitHub 用户名（LLM 与评估）"
---

# P10 计划与进度：Listen, then Verify

**一句话**：用 OWSM-CTC v4 识别；由 Qwen2.5-7B agent 调用音频工具纠正命名实体和领域术语错误，工具包括查词表、重听、重解码、CTC 验证。按 §13.4 的等算力协议，与以下系统比较：
- one-shot GER
- Voice Memory
- 固定级联
- 更大的 ASR（OWLS）

---

## 0. 使用说明（人和 agent 都先读这一节）

本文件是本组唯一的计划与进度文件。
- 第一部分（§0–§8）：规则与进度，随时更新。agent 每次开工默认只读这一部分。
- 第二部分（§9–§15）：计划正文，定下来后尽量不改。做任务前读相关小节。
- 附录：A 是已核实的事实与来源；B 是实现提示，部分是读代码推断的（已注明）；C 是估计值（est.）；D 是相关工作定位；E 是许可与再分发。

### 0.1 agent 开工流程

0. **确认身份**：先确定你服务的是 A 还是 B。对照 front matter 的 `role_A` / `role_B` 和你的用户的 GitHub 用户名（`gh api user -q .login`；`git config user.name` 是提交署名，不能用来判断）。对不上，或者仍是"待填"，就先问你的用户；不要猜，也不要改任何任务行。用户回答后按回答执行，但不要替人改 front matter（由人在 W0-J1 填）。
1. 读 §1 状态快照和 §2（里程碑、gate 结果）。
2. 在 §3 找可做的任务，要同时满足：
   - `Owner` 是你服务的人；或者这是 J 任务，且它的 driver 是你服务的人；
   - `Status` 是 `todo` 或 `doing`；
   - `Depends` 里的任务都已 `done`。依赖为 `dropped` 时视同已满足，但先读它在 Notes 里引用的决策，看是否影响本任务。
   - 也查看你方 Status 为 `blocked` 的行：Notes 里写的原因已经解除（上游已 `done`、相关决策已 `active`、对方已改排期），就改回 `todo`（已做了一部分的改 `doing`），在 Notes 末尾记日期和原因，再按上面的条件判断。
   - **2a. 需要你方确认的对方事项**，排在第 4 步的最前面：
     - 对方 driver 的 J 任务的产出（目前是 W0-J1、W0-J2）：driver 在 Notes 写明"待 A 确认"或"待 B 确认"（附产出路径）后，读相关产出，请你的用户过目，然后在自己的 §8 小节记一行"确认 <任务ID>"，或写明意见。
     - §5 理由列末尾写着"待 A 同意"或"待 B 同意"的决策（例如 W1-J2 要改 D-008、D-018 的 Status，W3-B1 开始前要定 D-017 的 x，要改 gate 阈值）：请你的用户过目，同意就在该理由列末尾追加"A 同意 YYYY-MM-DD"（或 B），不同意就写明意见。
3. **部分开工**：不依赖上游产出的部分（写代码、写单测、用样例调通）可以提前做，Status 设为 `doing`。上游 Owner 在 Notes 写明"某部分已可用（路径）"后，下游可以先用这部分。所有 Depends 都 `done` 之前，本任务不能标 `done`。
   - 例外：测试集上的运行必须等 W3-J1 `done`。以下除外（§0.2 第 7 条）：W1-A2 在 Test-A / Test-B 上只用参考文本做的 forced alignment 边界质检；W3-A1、W3-A3 的冻结前解码（含并入 W3-A1 的 B0+P），输出只放 `data/` 或 `cache/`。
4. **排序**：第 2a 步的确认最先。其余可做任务按 Due 升序；Due 相同，先做直接依赖它的任务数最多的；再相同，按任务 ID 的顺序。Notes 标了"无人值守"的 GPU 任务先启动，再做别的。所有可做任务都在做或已完成后，才按同样的顺序部分开工（第 3 步）；连可以部分开工的任务也没有时，才按第 7 步记"等待"。
5. 动手前读 §5 决策、§6 问题，以及任务涉及的 §9–§15 小节；需要数字或来源时读附录。正文已按某条 `pending` 决策写好时，照正文执行，并在 Notes 注明"按 pending 的 D-xxx"。
6. 标了 `[人]` 的任务或步骤只能由人完成（§0.2 第 8 条），agent 只做准备工作。
7. 完成后按 §0.2 更新。没有可做的任务时，在 §8 自己的小节记一行"等待 <任务ID>"，并告诉你的用户。

### 0.2 更新规则

1. **谁改哪里**
   - 任务行只由 Owner 改 `Status` 和 `Notes`。
   - J 任务（Owner 写成 `A+B (driver: X)`）只由 driver 的 agent 执行和更新。另一方的 agent 只读，意见写在自己的 §8 小节。表中的 driver 是建议，W0 时由两人确认。
   - §8：A 只追加到 §8.2，B 只追加到 §8.3，§8.1 只由 J 任务的 driver 追加。
   - §1 只由 J 任务的 driver 在任务完成时更新。
   - §2.1 里程碑的 Status 由下列任务在完成时更新：M0 由 W0-J3 的 driver（W0-J1、W0-J2 也已 `done` 后），M1 由 W1-J1、M2 由 W2-J1、M3 由 W3-J1 的 driver，M4 由 W4-B2 的 Owner，M5 由 W5-J1 的 driver。到了日期仍未完成的，同一人改为 `slipped`。M5 的日期由 W1-J2 的 driver 按截止日决策填写。
   - §2.2 的每一行由该 gate 负责任务的 Owner 更新。
   - §6 的 Status 和回复列，由当时联系 TA 的 J 任务（W0-J3、W1-J2、W2-J1）的 driver 更新；§7 的 Status 由 J 评审任务（W1-J1、W2-J1、W3-J1）的 driver 更新。
   - 阻塞不写在 §1：把任务行设为 `blocked`，原因写进 Notes。
2. **Status 取值**：全部 ASCII，不加括注；条件和原因写进 Notes、理由列或回复列。
   - §3 任务：`todo` `doing` `blocked` `done` `dropped`。`blocked` 在 Notes 写原因；`dropped` 在 Notes 引用 D-xxx。
   - §2.1 里程碑：`todo` `done` `slipped`。
   - §2.2 gate：`pending` `pass` `fail`。
   - §5 决策：`active` `pending` `conditional` `superseded` `rejected`。
   - §6 问题：`open`（未发出）、`asked`（已发出、未答复）、`answered`。
   - §7 风险：`open` `mitigated` `realized` `closed`。
   - §4 的实验没有单独的 Status，进度看它的负责任务。实验被砍时，在 §5 写决策，并在 §4 该行的实验列末尾加"（dropped，D-xxx）"；不要写进负责任务列（`check_plan.py` 会把它当成任务 ID）。负责多个实验的任务（W4-A1、W4-A3）在 Notes 里逐个写明哪些实验 dropped。
   - 日期一律写 `YYYY-MM-DD`，未定的写 `TBD`。
3. **完成任务时**
   - Status 改为 `done`；
   - Notes 写产出位置和关键数字。位置可以是 repo 路径、共享存储下的相对路径（§15.5）、run_id、tag，或已 push 到 main 的 commit hash；
   - 在 §8 自己的小节末尾追加一行；
   - 如果任务负责某个 gate，同步改 §2.2 那一行的 Status 和 Evidence。
4. **改设计（§9–§15）**：先在 §5 末尾追加一条决策，Status 设为 `pending`，按第 5 条的规则确认；改为 `active` 后再改正文，并在改动处注明 `(D-xxx)`。
5. **改排期**：新增或拆分任务行，改 Due / Depends / Owner，或者按 §3 末尾的顺序砍实验。
   - 先在 §5 追加一条决策（`pending`），列出要改的行。
   - 只动自己的行：自己的用户确认后改为 `active`。
   - 涉及对方的行、J 行、测试集、`freeze-v1` 之后的配置或 §9–§15：只在 J 评审任务（W1-J1、W2-J1、W3-J1）里做，或者两人都在该决策的理由列写明同意后，才能改为 `active`。写决策的一方在理由列末尾加"待 A 同意"或"待 B 同意"，对方按 §0.1 第 2a 步处理。
   - 确认后再改表，并在改动行的 Notes 写 `(D-xxx)`。新行用自己的 ID 前缀，加在自己那张表的末尾，ID 不复用。
   - agent 不得改别人的行。需要别人改排期时，把自己的行设为 `blocked`，在 Notes 写明原因。
6. **数字要有出处**：写路径、commit、URL 或 run_id 之一。没有实测的数字标 `(est.)`。不要编造或"补全"数字。
7. **测试集纪律（D-013）**
   - 测试划分：Earnings Test-A / Test-B、LS test-clean / test-other、AMI eval，以及与 LS 测试集同源的 HyPoradise `ls_clean` / `ls_other` 文本。
   - 打 `freeze-v1` tag 之前，任何人和 agent 都不在测试划分上计算或打印系统指标，也不为调试把测试参考文本和系统输出放在一起对比。
   - 例外只有两类：数据准备阶段的清单与标注数量核对，以及不看系统输出的数据质检（W1-A2、W1-B6、W1-B7、W2-A4）；W3-A1、W3-A3 的冻结前解码（只生成输出，不计算指标）。
   - 测试集的解码输出只放 `data/` 或 `cache/`。指标代码遇到测试划分、且 `git tag --list freeze-v1` 为空时，直接报错退出。
   - 冻结后，测试集运行只由 `freeze-v1.yaml` 中该 `config_id` 在该测试划分上的 `owner_task` 的 Owner 执行（J 任务为 driver）。开跑前在整个 `results/` 下查找去掉日期后 run_id 相同（即 `<system>_<dataset>_<split>_<config_id>` 相同）的运行；有就复用，不再跑。每次运行在 §8 记一行 run_id。要重跑，先写决策。
8. **只能由人做的事**（任务里标 `[人]`）
   - 包括：给 TA 发消息或邮件；接受任何模型或数据的许可或 gate 条款（Llama、voice-memory、SLUE 等）；写 expert memory；人工标注和错误分类；打 `freeze-v1` tag 并推送；提交作业。
   - agent 可以起草邮件、准备标注表和脚本，但不能执行这些动作，不能代填人工标签，也不能把这些任务标成 `done`。
   - agent 起草的 memory 或标签必须如实标为 agent-drafted，并作为单独的条件报告。
9. **提交什么**
   - **不提交**：
     - 音频（wav、flac、mp3、ogg、sph 等）；
     - 模型权重、LoRA、KenLM 模型；CTC 后验；
     - HF token、`.env` 或任何密钥；
     - ConEC 的任何文件，以及含其文本的派生物：修正参考、词时间戳、contexts 词表、含 `ref` / `entities` 的清单或 utterance JSON；
     - Voice Memory gated 仓库里的文件或逐字摘录；HyPoradise JSON；SLUE TSV；
     - 逐句日志和系统输出。
   - **可以提交**：代码；只含虚构文本的 schema 样例；自己写的 `memory/*.md`；`configs/`；不含逐句参考文本、单个文件 ≤1 MB 的指标汇总、图和报告源文件。
   - 只用 `git add <具体路径>`，不用 `git add -A` 或 `git add .`。
   - 提交的文件里只用 repo 相对路径，不能出现 `/home/`、`/tmp/`、`file://`；共享存储写成 `$P10_SHARED/...`（§15.5）。`envs/*.txt` 用 `pip list --format=freeze --exclude-editable` 生成，提交前检查里面有没有本机路径。
   - repo 保持 private（附录 E）。
10. **git 规则**
    - PLAN.md 的改动单独 commit，message 以 `plan:` 开头。顺序：`git add PLAN.md` → commit → `git pull --rebase --autostash` → push。工作区有未提交的代码时，不加 `--autostash` 会报 "cannot pull with rebase"；不要用 `git checkout .`、`git reset --hard` 或 `git stash drop` 来清理。
    - rebase 冲突时：双方新增的行都保留；同一行取该行 Owner（或 driver）的版本。§1、§2.1、§5 的 Status、§6、§7 的同一行两边都改了时，逐个单元格合并；同一单元格两边都改了，就 `git rebase --abort`，然后问人。新 ID 撞号时，由后 push 的一方改号，并同时改本次提交里所有引用该 ID 的地方。不用 `git checkout --ours/--theirs PLAN.md` 整体覆盖，不删别人的行。解决后先运行 `python3 scripts/check_plan.py PLAN.md`，通过再 `git rebase --continue`。解决不了就 `git rebase --abort`，然后问人。
    - 禁止 `git push --force` 和 `--force-with-lease`，禁止改写 main 的历史，禁止移动或删除已推送的 tag，尤其是 `freeze-v1`。冻结后要改配置，新开决策并打 `freeze-v2`。
    - Notes 和 §8 只引用已 push 到 main 的 commit hash；rebase 会改变本地未 push 的 commit 的 hash。
    - 最后更新时间看 `git log -1 --format=%cs -- PLAN.md`，文件里不另写。`plan_version` 只在人评审时修改。
11. **改表格**
    - 每一行写在一行之内；单元格内要换行用 `<br>`；单元格内的 `|`（包括反引号里的）写成 `\|`；不增删列。
    - 提交前运行 `python3 scripts/check_plan.py PLAN.md`（W0-J1 提交），有 ERROR 就不提交；WARN 读一遍，属实就改。
    - 它检查：front matter；代码块配对；表格列数；任务 ID、Owner、Due、Depends 的格式、未知依赖和环；各表 Status 的取值；`blocked` 行有原因、`dropped` 行引用 D-xxx、`fail` 的 gate 填了决策列；D/Q/R/E/G/M 的 ID 不重复；文中引用的任务、D/Q/R/E/G/M ID 和 § 小节都存在；全文（含代码块）没有绝对路径；`AGENTS.md` 与 §0.5 一致。
    - 它不检查内容是否合理，也不检查同一天到期的依赖（按 §0.1 第 3 步部分开工）。
12. **其他格式**：人员只写 A / B。"待填"表示需要人来填的文字字段；日期未定写 `TBD`。排期按自然日，周末也排任务（W1 的第一个周末 11-14、11-15 就有截止日）。两人在 W0-J1 确认本计划时一并确认；不接受的，在 W0-J1 完成前写决策，把周末的截止日顺延到下一个周一，并重查依赖。

### 0.3 ID 速查

| ID | 含义 | 位置 |
|---|---|---|
| M0–M5 | 里程碑 | §2.1 |
| G1–G6 | go/no-go 检查（都在 dev 上判定） | §2.2 |
| `W1-A2` 等 | 任务：周-负责人-序号。`A`、`B` 是个人任务，`J` 是共同任务（Owner 写明 driver），`P` 是规划期 | §3 |
| E0–E16 | 实验（E0 是诊断） | §4（优先级与负责任务）、§14（设计） |
| D-001… | 决策 | §5 |
| Q1–Q10 | 待 TA 确认的问题 | §6 |
| R1–R10 | 风险 | §7 |
| RQ1–RQ5 | 研究问题 | §9.3 |
| B0–B6、Ours | 系统与基线（B6 分为 B6-vote 和 B6-ctc） | §12 |
| P1、P2 | 预注册的主终点 | §13.3 |
| EA-1–EA-5、FM1–FM6 | B0 的实体错误类别；agent 的失败模式 | §14.2 |
| `n_audio` | 每句音频工具调用预算 ∈ {0,1,2,4} | §11.5 |
| τ₁、τ₂（`tau1`、`tau2`）；θ（`theta`） | 验证门限；低置信门限。配置文件里用括号中的 ASCII 键名 | §11.4；§11.2 |

**Depends 写法**：只写完整 ID，用逗号分隔；没有依赖写 `-`。

### 0.4 术语

- **h0**：OWSM-CTC 的 1-best（greedy）。把 N-best 交给 LLM 或门限时，列表一律以 h0 开头（§11.2）。
- **Δ**：log P_ctc(cand) − log P_ctc(h0)，即 CTC full-sum 对数似然之差（§11.3⑤）。ΔWER 另指 WER 之差。
- **EM**：exact match，指严格实体 EM（§13.1）。
- **HER**：harmful edit rate。单独写 HER 时，一律指 VM 口径的句级 HER；区段级写 HER_reg（§13.1）。
- **VM**：Voice Memory（arXiv 2607.26410）。**GER**：generative error correction，即 LLM 读 N-best 后改写。
- **Eval-10**：Earnings-21 官方的 eval 子集。名字如此，实际是 11 个电话会、10.32 h。本计划的 Test-A。
- **核心实体**：定义见 §10.1。
- **B-WER / U-WER**：参考中稀有词 / 其余词上的 WER（Le et al. 2021，附录 A）。LS 的稀有词取 Le et al. TSV 的第 3 列，与 N、有无词表无关（口径同 fbai `score.py`）；Earnings、AMI 的稀有词为 Zipf < 3 的词（§13.1）。
- **ρ**（recoverable information ratio）：(WER_B0 − WER_sys) / (WER_B0 − WER_oracle)。oracle 的两种取法见 §13.2。
- **AURC**：risk–coverage 曲线下的面积。
- **Zipf**：wordfreq 的 `zipf_frequency(w, "en")`。
- **[人]**：只能由人完成的任务或步骤（§0.2 第 8 条）。

### 0.5 给 agent 的入口文件

W0-J1 在 repo 根目录提交两个文件：
- `CLAUDE.md`：只有一行 `@AGENTS.md`。Claude Code 读这个文件。
- `AGENTS.md`：Codex、Cursor、Copilot 等读这个文件。内容如下：

```text
# Agent 入口
1. 每次开工先读 PLAN.md 的 §0–§8；§9 以后只在任务需要时查对应小节。
2. 先确认你服务的是 A 还是 B：对照 PLAN.md front matter 的 role_A / role_B 和用户的 GitHub 用户名。不确定就问用户，不要猜。
3. 只改属于你服务的人的任务行（Owner，或 J 任务的 driver）；不改别人的行，不改 §5 已有决策的正文。
4. freeze-v1 tag 之前，不在任何测试划分上计算或查看指标（PLAN.md §0.2 第 7 条）。
5. 不提交 data/、cache/、models/、音频、权重、ConEC 文件、Voice Memory gated 文件、HyPoradise JSON、含参考文本的清单或 utterance JSON、逐句日志和系统输出、.env 和 token（完整清单见 PLAN.md §0.2 第 9 条）；只用 git add <具体路径>。
6. 不 force-push，不改写 main 的历史，不移动或删除 tag。
7. 联系 TA、接受许可、人工标注、写 expert memory、打 freeze tag、提交作业：只由人做，agent 只起草。
8. PLAN.md 合并冲突时保留双方新增的行；同一行取该行 Owner（或 driver）的版本；解决不了就 git rebase --abort，然后问人。
9. 提交 PLAN.md 前运行 python3 scripts/check_plan.py PLAN.md；pull 用 git pull --rebase --autostash。
```

---

# 第一部分：进度

## 1. 状态快照

只由 J 任务的 driver 更新（§0.2 第 1 条）。

| 项 | 值 |
|---|---|
| 当前阶段 | W0 启动（2026-11-12 起）；规划与核实已完成（P-1 至 P-5） |
| 下一个 milestone | M0（2026-11-13）：repo 骨架、接口定稿、TA 问题发出；之后是 M1（2026-11-19） |
| 最终截止 | TBD（W0-J3 询问，W1-J2 确认） |
| 算力 | 见 W0-A1 的 Notes |
| 共享存储 | 见 W0-A1 的 Notes 和 §15.5（路径只写在各自本地的 `.env`） |
| 阻塞 | 见 §3 中 Status 为 `blocked` 的行 |
| 待 TA 确认 | Q1–Q10，全部 `open`（§6） |

排期暂按"12 月中旬交报告"（M5 = 2026-12-16）假设，W1-J2 确认实际截止日后更新。

---

## 2. 里程碑与 gates

### 2.1 里程碑

| ID | 日期 | 内容 | Status |
|---|---|---|---|
| M0 | 2026-11-13 | 启动：repo 骨架、接口定稿、TA 问题发出 | todo |
| M1 | 2026-11-19 | Earnings 与 LS 数据就绪；Earnings dev、LS dev 前端跑完；G1–G4、G6 有判定 | todo |
| M2 | 2026-11-25 | 工具服务、B3/B4、agent v0 在 dev 上跑通；成本计量就位；G5 有判定；AMI 就绪；与 TA 对一次 | todo |
| M3 | 2026-12-02 | dev 调参完成；冻结配置并打 tag `freeze-v1` | todo |
| M4 | 2026-12-09 | 测试集 E1–E3 主结果和统计检验完成 | todo |
| M5 | TBD | 报告和海报提交（暂按 2026-12-16） | todo |

### 2.2 Gates（都在 dev 上判定）

每行只由"负责任务"的 Owner 更新。Evidence 写数值，加结果路径或 commit。判定为 `fail` 时，决策列先写"待 W1-J1"（G5 直接写 D-015）；W1-J1 的决策写好后，由同一 Owner 改成对应的 D-xxx。判据里的阈值以两人在 W0-J1 确认的版本为准（"确认 W0-J1"即视为确认 G1–G6 现在写的阈值）。之后要改阈值，须在负责任务开跑前写决策，按 §0.1 第 2a 步由两人同意；看到结果后不改。

| ID | 判据 | 负责任务 | 通过 / 不通过时 | Status | Evidence | 决策 |
|---|---|---|---|---|---|---|
| G1 余量 | Earnings dev 上 B0 的核心实体错误率（1 − 严格 EM，过滤后）≥ 15%。参考：已发表系统的 PERSON E-WER 从 28.9（Whisper large，ConEC 论文）到 51.7（Speechmatics，Rev README），见附录 A | W1-B3 | 不通过：聚焦更难的类别（PERSON、PRODUCT），或把主线改为"降低有害修改" | pending | | |
| G2 可恢复性 | Earnings dev 上至少 30% 的 B0 核心实体错误，其正确写法出现在 N-best（前 5 条）、Whisper 整句或 ConEC 词表之一中。LS dev 只另报不计词表的覆盖率，作参考（LS 词表含答案，§10.1；W1-A8 完成后补进 Evidence，不影响 W1-B3 标 `done`） | W1-B3 | 不通过：加 OWSM v4 medium（AED）的 N-best 作为候选来源；结论侧重 abstention | pending | | |
| G3 验证器 | Earnings dev 的低置信 span 上（θ 暂定 0.5，span 的定义见 §11.2；另报 θ = 0.3、0.7 时的 AUC；W3-B1 调出的 θ 不回头改 G3 的判定），收集 N-best（前 5 条）、Whisper 整句、词表检索 top-5（`agent/stubs.py` 的最小实现）给出的全部替换候选。标签 = 应用该候选后这个 span 是否变对（h0 原本就对的 span 上的候选也算，标签为 0）；分数 = 单处 Δ（§11.4 实现细则）。AUC ≥ 0.75（附 95% CI）。另报按 token 数归一化的 AUC，以及 h0 原本正确的 span 上 Δ > 0 的比例 | W1-B4 | 不通过：加 Whisper teacher-forced 打分作为第二验证器，或把 verify 降为软特征 | pending | | |
| G4 工具调用 | 在 100 条 Earnings dev 段上跑最小 agent 循环，Qwen2.5-7B 的合法工具调用比例 ≥ 95%（分母为所有工具调用和 finish 输出） | W1-B5 | 不通过：改用结构化单步策略，即每轮用 `structured_outputs` 从动作列表里选一个 | pending | | |
| G5 LM 重解码 | 按领域判定，判定集用完整的 dev，不用计时子集（功效见 §13.3）：Earnings dev 全部段、LS dev-other 全集、AMI dev 中含目标实体的段（约 414 段，在 W2-A4 里判）。存在某个 `ngram_weight` ∈ {0.3, 0.6, 1.0} 满足以下任一条，该领域就 pass：(1) redecode 1-best 相对 B0 的严格实体 EM 提升（LS 用稀有词 B-WER 下降），且实体（或稀有词）层面 exact McNemar p < 0.05；(2) 正确写法出现在候选中的实体错误比例（G2 口径）比不用 redecode 时高 ≥ 3 个百分点。阈值在 W2-A2 开工前由两人确认。Status 在 Earnings、LS 都判定后填写（AMI 由 W2-A4 补判后再改）：都通过写 `pass`，任一领域不通过写 `fail`。Evidence 按领域写，格式如"Earnings pass（w=<值>，ΔEM <值>，p=<值>）；LS fail（<值>）；AMI 待 W2-A4" | W2-A2 | 不通过：该领域去掉 LM 选项（D-015） | pending | | |
| G6 提示偏置 | 每个电话会按 ConEC 计数取前 100 个词，放进 OWSM-CTC 的 `text_prev`，在 Earnings dev 上与 B0 比较。严格实体 EM 提升、实体层面 exact McNemar p < 0.05，并且整体 WER 变差不超过 0.2 个百分点（绝对值），记为 pass；否则 fail。阈值在 W1-A7 开跑前由两人确认。只在 Earnings dev 上判定一次，结论同样用于 LS；AMI 没有词表，按不通过处理（D-015） | W1-A7 | 通过：新增基线 B0+P（W2-A5），并作为 `redecode` 的一个选项。不通过：记为负结果（D-015） | pending | | |

---

## 3. 任务看板

**列的含义**
- `Owner`：`A`、`B`，或 `A+B (driver: X)`（J 任务由 driver 执行，§0.2 第 1 条）。
- `Due`：截止日期。`Depends`：标 `done` 之前必须先 `done` 的任务（部分开工见 §0.1 第 3 步）。
- `Done when`：验收标准。`Notes`：由 Owner（或 driver）填写产出和关键数字。
- Status 取值见 §0.2 第 2 条。每周的任务按 A / B / J 分成三张表，减少两人同时改相邻行造成的合并冲突。

**每周固定**：W2–W4 每周三，两人一起看 20 条 dev 上的错误样例，各自在 §8 记一行要点。

**工作量**（est.）：A 在 W1、W2 和 12-03→12-12 偏满，B 在 W3、W4 有余量。因此 W1-B2 只做 W1 的 gate 要用的指标，其余指标分到用到它们的任务里；记忆探针归 B（W5-B2）。W1 结束时仍有任务没完成，按 §3 末尾的规则砍。

### 3.0 规划期（已完成）

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| P-1 | 核实文献与工具：Voice Memory、AgenticASR、相关工作、OWSM/OWLS/Whisper/Qwen、工具库 | A+B | 2026-11-11 | - | 有来源的事实清单 | done | 附录 A、附录 D；调研笔记 01–07 由 W0-J1 提交到 `docs/research/` |
| P-2 | AMI 实体统计与污染核查 | A+B | 2026-11-11 | - | 各划分的实体数和泄漏证据 | done | D-002、D-003；附录 A |
| P-3 | 核查候选数据：Earnings-21/ConEC、LibriSpeech、SLUE、HyPoradise | A+B | 2026-11-11 | - | 规模、标签、许可、污染情况 | done | §10、附录 A、附录 E |
| P-4 | 指标定义与统计功效分析 | A+B | 2026-11-11 | - | 指标定义和参考实现 | done | §13；起点脚本 `edit_eval.py`、`e21_split_counts.py` |
| P-5 | 方案定稿：v1，按 5 个角度的审阅修订为 v2，再按 4 个角度复审修订为 v3 | A+B | 2026-11-12 | P-1, P-2, P-3, P-4 | 本文件 v3 | done | v2 的审阅角度：冷启动可执行性、事实核查、任务依赖图、repo 协作规范、对老师要求的覆盖；v3 的复审角度：冷启动模拟、回归、一致性、事实核查 |

### 3.1 W0 启动（W1 的前两天，2026-11-12 → 11-13）→ M0

#### W0 · A

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W0-A1 | 算力与共享存储：<br>- 确认两人现在就能用的算力（W1 的 GPU 任务要用）：GPU 型号、显存、可用机时、有没有 80 GB 的卡，以及主机内存是否 ≥ 64 GB（OWLS 9B 要先在 CPU 上加载，附录 B 第 9 条）。课程或 TA 提供的 GPU 等 Q5 的答复，由 W1-J2 的 driver 补进本行 Notes；<br>- 建好两人都能读写的共享存储（§15.5）：需要申请账号或权限的部分是 [人]；建好后两人各自在本地 `.env` 设 `P10_SHARED`，并在自己的 clone 里建 `data/`、`cache/`、`models/` 三个软链接。 | A | 2026-11-13 | - | 以上各项写进 Notes；没有 80 GB 卡时，写明 OWLS 9B 的替代方案；Notes 写明共享存储已就绪（只写机器名，不写路径）；没有可用的 GPU 时设为 `blocked` 并告诉用户 | todo | |

#### W0 · B

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W0-B1 | [人] 申请 gated 资源（由人登录 HF 并接受条款；token 只放环境变量或本地 `.env`，不提交）：<br>- `huckiyang/voice-memory`（CC-BY-NC-SA-4.0，只在本地阅读，§11.6）；<br>- `meta-llama/Llama-3.1-8B-Instruct`（E11 可选；需人工审批，有许可和 AUP）；<br>- `asapp/slue`（E16 可选）。 | B | 2026-11-13 | - | 三项申请已由人提交，状态写进 Notes | todo | |

#### W0 · J

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W0-J1 | 建 repo 骨架（§15.1），并提交：<br>- `.gitignore`（§15.1 的清单）；<br>- `AGENTS.md` 和 `CLAUDE.md`（§0.5）；<br>- 规划期脚本：`edit_eval.py` 放 `eval/`；`e21_stats.py`、`conec_stats.py`、`e21_split_counts.py` 放 `data_prep/earnings21/`；`ami_ne_stats.py`、`ami_deep.py`、`ami_series.py` 放 `data_prep/ami/`；`check_plan.py` 放 `scripts/`；<br>- 调研笔记 01–07 和 `README.md` 放 `docs/research/`（规划期已清理过本地路径）；<br>- [人] 在 GitHub 上给 main 开 branch protection（禁止 force push 和删除），repo 设为 private。GitHub Free 的 private repo 不能设 branch protection，需要 Pro 或 Team（学生可以通过 GitHub Student Developer Pack 免费拿到 Pro）；拿不到就跳过这一步，在 Notes 写明，只靠 §0.2 第 10 条约束；<br>- [人] 在 front matter 填好 `role_A`、`role_B` 的 GitHub 用户名，并把本行的 driver 从"待填"改成 A 或 B。<br>这些文件在规划者本地的 `P10_research_notes/`（`scripts/*.py`、01–07、`README.md`），由 driver 在首次提交 PLAN.md 时一并提交；其他人不做本任务。 | A+B (driver: 待填) | 2026-11-13 | - | 骨架已上 main；front matter 的 `role_A`、`role_B` 已由人填好；`python3 eval/edit_eval.py --tables`（只用标准库）的 (c) 表中，n=500、d=0.10 为 3.2，n=1000、d=0.10 为 2.2；`python3 scripts/check_plan.py PLAN.md` 没有 ERROR；两人在 §8 各记一行"确认 W0-J1"，表示接受本计划，含周末排期（§0.2 第 12 条）、D-020 和 §3 末尾的砍实验顺序；D-020 的 Status 已改为 `active` 或 `rejected` | doing | driver = 持有规划期文件、提交 PLAN.md 的人，填 A 或 B。2026-11-12：PLAN.md、AGENTS.md、CLAUDE.md、规划期脚本和调研笔记已提交到 main，`.gitignore` 已并入 §15.1 的清单，`docs/project_summary.md` 是英文简介。还差：[人] 填 role_A、role_B 和本行 driver；branch protection；然后在此写"待 A 确认"或"待 B 确认"（§0.1 第 2a 步） |
| W0-J2 | 定接口：在 `schemas/` 写 `utterance.schema.json`、`tool_io.schema.json`、`log.schema.json`，样例放 `schemas/examples/`（只用虚构文本）；字段按 §15.2 和 §15.4。 | A+B (driver: B) | 2026-11-13 | - | 两人在 §8 各记一行"确认 W0-J2"；样例通过 schema 校验 | todo | driver 提交 schema 后在此写"待 A 确认：schemas/"（§0.1 第 2a 步） |
| W0-J3 | [人] 在 2026-11-13 与 TA 的会上问 Q1–Q10（§6；英文版和项目简介见 `docs/project_summary.md`），并约好 M2 的见面时间（11-23 至 11-25 之间）；会上没问到的，会后发邮件。 | A+B (driver: A) | 2026-11-13 | - | §6 每题 Status 为 `asked` 或 `answered`，回复列写日期和要点；M2 的时间已约好 | todo | agent 可以起草邮件；英文问题清单已在 `docs/project_summary.md` |

### 3.2 W1（2026-11-12 → 11-18）→ M1

#### W1 · A

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W1-A1 | 搭 env-audio（§15.3）；选定 Whisper 后端（默认 HF transformers）；编译 KenLM 的 `lmplz` 和 `build_binary`。冒烟测试：OWSM-CTC `best_path`、`__call__`（beam 10、nbest 10）和 Whisper large-v3 各转写同一条 LS dev-clean 音频。 | A | 2026-11-14 | W0-J1, W0-A1 | `envs/audio.txt` 已提交；三个输出都非空，且与参考的 WER ≤ 10%；`__call__` 的 RTF 和所选的 Whisper 后端写进 Notes | todo | |
| W1-A2 | Earnings-21 音频与切段（实体与词表由 W1-B7 做）：<br>- 第一步把音频（HF `Revai/earnings21`）下载到 `data/earnings21/raw/`；ConEC 和 Rev 的文本侧文件由 W1-B7 下载（切段要用 ConEC 的词时间戳，等 W1-B7 在 Notes 写明"raw 已可用"，§0.1 第 3 步）；<br>- 按 §10.2 切段，写出 dev / Test-A / Test-B 清单 `data/earnings21/<split>.segments.jsonl`，每段含 call、t0、t1 和参考词的下标范围（整通电话的下标，左闭右开，§15.2）；先出 dev 清单（11-15 前）；<br>- 边界检查（§10.2）：dev 用 OWSM 输出；测试划分只用参考文本的 forced alignment 置信度。 | A | 2026-11-16 | W0-J2, W1-A1, W1-B7 | 用规划期规则（§10.2）复现段数，容差 5%：dev 688、Test-A 1,820、Test-B 4,314（合计 6,822）；最终规则下的段数、被切开的长句数、边界检查标出的段数写进 Notes；`data_prep/earnings21/flagged.tsv` 已提交 | todo | Earnings 管线总工作量约 5–7 人日（docs/research/04，est.），已按 A/B 拆成本任务和 W1-B7 |
| W1-A5 | Earnings dev 前端（只做 W1-A2 的 Earnings dev 清单；规划期规则下为 688 段）：<br>- OWSM-CTC：1-best、N-best（beam 10、nbest 10，10 条全存）、ForcedAligner 词时间戳与逐词置信度；<br>- Whisper large-v3 整句；<br>- 合并 W1-B7 的实体（整通电话的下标减去该段的起始下标），写成 utterance JSON（§15.2）。<br>低置信 span 不写死，运行时按 θ 计算。 | A | 2026-11-16 | W1-A1, W1-A2, W1-B7 | Earnings dev 每段都有通过 `schemas/utterance.schema.json` 校验的记录；每音频小时的 GPU 秒写进 Notes | todo | 产出在共享存储下的相对路径和 sha256 写进 Notes（§15.5） |
| W1-A6 | 实现 `ctc_score`：在一句的完整 log-probs 上计算整句 full-sum CTC NLL，以及被改词的对齐概率（大小写见附录 B 第 2 条）。 | A | 2026-11-17 | W1-A1 | 单测通过：h0 对自身的 Δ = 0；全大写候选得分极低；能算出人工构造修改的 Δ | todo | |
| W1-A7 | G6：每个电话会按 ConEC 计数取前 100 个词，放进 OWSM-CTC 的 `text_prev`，在 Earnings dev 上与 B0 比较（判据见 §2.2）。开跑前确认两人都已在 §8 记了"确认 W0-J1"（G6 的阈值改过时，还要该决策已由两人同意）。 | A | 2026-11-17 | W1-A5, W1-B2 | §2.2 G6 行的 Status 和 Evidence 已填 | todo | |
| W1-A8 | LS dev-clean / dev-other 前端：与 W1-A5 相同，含 Whisper 整句。 | A | 2026-11-18 | W1-A1, W1-A5, W1-B6 | 记录数等于清单段数，全部通过 schema 校验；每音频小时的 GPU 秒写进 Notes | todo | 无人值守的 GPU 任务 |

#### W1 · B

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W1-B1 | 搭 env-llm：`vllm==0.33.0` 服务 Qwen2.5-7B-Instruct（`--enable-auto-tool-choice --tool-call-parser hermes`），用 `"strict": true` 的工具 schema 做冒烟测试；用 `vllm serve --help` 确认 0.33.0 是否支持 strict 或 `--tool-strict-level`（附录 B 第 8 条）。 | B | 2026-11-14 | W0-J1, W0-A1 | `envs/llm.txt` 已提交；100 次调用的合法率和 strict 的结论写进 Notes | todo | |
| W1-B2 | 指标库第一部分（`eval/`，以 `edit_eval.py` 为起点；只做 W1 的 gate 要用的）：<br>- `eval/normalize.py`：归一化与实体 span 映射（§10.2），A、B 共用；<br>- 严格实体 EM（另报 raw 口径）、E-WER、B/U-WER、WER；<br>- G2 的证据覆盖率；<br>- exact McNemar；<br>- 测试集保护（§0.2 第 7 条）。<br>其余指标在用到它们的任务里做：VM 口径 HER、W−、HER_reg、实体 break rate 在 W2-B1；失败模式指标在 W3-B1；cluster bootstrap、Holm、sign test、leave-one-cluster-out 在 W4-B2。 | B | 2026-11-16 | W0-J1, W0-J2, W1-A1 | 单测通过；能对 `schemas/examples/` 的样例和 W1-A1 的冒烟输出生成以上指标；遇到测试划分且没有 `freeze-v1` tag 时报错（有单测） | todo | 真实的 B0 dev 指标表由 W1-B3 产出 |
| W1-B3 | E0 诊断：G1、G2（Earnings dev，判据见 §2.2）。 | B | 2026-11-17 | W1-A5, W1-B2 | §2.2 G1、G2 两行的 Status 和 Evidence 已填；`results/E0/<run_id>/metrics.json` 已提交 | todo | 错误分类在 W2-J2 |
| W1-B4 | G3（Earnings dev；判据和候选的取法见 §2.2）。 | B | 2026-11-18 | W1-A5, W1-A6, W1-B5 | 候选数、AUC（95% CI）、归一化版本的 AUC、h0 正确 span 上 Δ > 0 的比例写进 §2.2 G3 行 | todo | |
| W1-B5 | G4：在 100 条 Earnings dev 段上跑最小 agent 循环。<br>- `lookup_terms` 先用最小实现（精确匹配 + bm25s），放 `agent/stubs.py`，W2-A1 完成后替换；<br>- `finish` 用 `structured_outputs` 强制输出 JSON（§11.3⑥）；<br>- 统计合法工具调用率，分母为所有工具调用和 finish 输出。 | B | 2026-11-17 | W1-B1, W0-J2, W1-A5 | 合法率、分母和判定写进 §2.2 G4 行；桩函数和循环代码已提交 | todo | |
| W1-B6 | LibriSpeech：<br>- 生成 test-clean/other、dev-clean/other 清单，放 `data/librispeech/`；<br>- 测试集用 Le et al. 的 N=100 和 N=1000 词表；<br>- dev 词表按同样的方法自建：每句的词表 = 该句参考中的全部稀有词（不在 `common_words_5k.txt` 中的词）+ 从 `all_rare_words.txt` 随机抽取的 100 个干扰词（不与该句的稀有词重复；种子 0）。dev 只需要 N=100；N=1000 只用于测试集的 E4d。 | B | 2026-11-15 | W0-J1, W0-J2, W0-A1 | 测试集稀有词 token 数复现为 5,761 / 5,350；dev 词表的生成脚本已提交（词表本身放 `data/`）；dev 稀有词数写进 Notes | todo | 只核对数量，不看任何系统输出 |
| W1-B7 | Earnings-21 文本侧数据、实体与词表（与 W1-A2 分工）：<br>- 第一步：把 ConEC 仓库和 Rev 的文本侧文件（GitHub 上的 `earnings21-file-metadata.csv`、`eval10-file-metadata.csv`，以及 nlp references）下载到 `data/earnings21/raw/`，按 §10.2 起点脚本一条说的布局整理；在 Notes 写明"raw 已可用"（W1-A2 切段要用）；ConEC 不得提交；<br>- 从 ConEC 更新后的 wer_tags 取核心实体（§10.1 定义），按 §10.2 过滤；移出的金融缩写另存为 TERM 类；<br>- 实体 span 用整通电话的参考词下标表示（左闭右开，§15.2），写到 `data/earnings21/<split>.entities.jsonl`，供 W1-A5 合并；<br>- 每个电话会一份 ConEC 词表，按 ConEC 计数排序（W1-A7 用前 100 个），放 `data/earnings21/contexts/`；<br>- 起点：`data_prep/earnings21/e21_split_counts.py`。 | B | 2026-11-15 | W0-J2, W0-A1 | 核心实体数与规划期一致（容差 5%）：过滤前 dev 1,129、Test-A 2,577、Test-B 6,087；过滤后 1,089、2,466、5,734；按类型的计数写进 Notes | todo | 只核对数量，不看任何系统输出 |

#### W1 · J

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W1-J1 | M1 gate 评审：判定 G1–G4 和 G6；对不通过的 gate 按 fallback 改计划（§0.2 第 5 条）；W1 的其他任务仍有没 `done` 的，按 §3 末尾的规则砍。 | A+B (driver: B) | 2026-11-19 | W1-A7, W1-B3, W1-B4, W1-B5 | §2.2 中 G1–G4、G6 的 Status 都是 `pass` 或 `fail`；每个 fail 都有决策 D-xxx，写明新增或修改了哪些任务行（ID、Owner、Due），以及按 §3 末尾的顺序砍掉了什么来腾出时间；driver 已更新 §1 和 §2.1 的 M1 | todo | |
| W1-J2 | [人] 跟进外部输入：Q1（数据）、Q2（等算力口径）、Q5（GPU）、Q9（截止日与交付形式）必须有答复；到期仍无答复的，按当前默认执行并写决策。 | A+B (driver: A) | 2026-11-18 | W0-J3 | §6 中 Q1、Q2、Q5、Q9 为 `answered`，或注明按默认执行的 D-xxx；截止日写成一条 `active` 的决策，driver 据此更新 §1 的"最终截止"和 §2.1 中 M5 的日期（W5-J1 的 Due 由它的 driver 按该决策改）；D-008、D-018 的 Status 不再是 `pending` | todo | 若截止日早于 2026-12-16，在这里的决策中按 §3 末尾的顺序预先砍实验 |

### 3.3 W2（2026-11-19 → 11-25）→ M2

#### W2 · A

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W2-A1 | 工具服务（`tools/`，HTTP）：实现 `lookup_terms`、`listen_full`、`listen_span`、`verify`（§11.3），以及按句的结果缓存；返回字段按 `schemas/tool_io.schema.json`；加入 Whisper 的拒绝门限（§11.3③，刻度见附录 B 第 7 条）。 | A | 2026-11-22 | W1-J1, W1-A5, W1-A6 | 每个工具都有单测；返回结果通过 schema 校验 | todo | |
| W2-A2 | `redecode` + KenLM + G5（Earnings、LS）：<br>- 语料：Earnings 用 Earnings-22 转写（revdotcom/speech-datasets 的 earnings22）+ ConEC 上下文文档；LS 用 LibriSpeech LM 语料（openslr 11）的子集；<br>- 用 OWSM 的 sentencepiece 把语料切成 BPE，每个领域训练一个 4-gram，放 `models/kenlm/<domain>.bin`（不提交）；<br>- 用 `Speech2Text(ngram_file=..., ngram_weight=...)`，`ngram_weight` ∈ {0.3, 0.6, 1.0}；不要用 `lm_weight`（§11.3④）；<br>- G5 在完整的 dev 上判定（Earnings dev 全部段、LS dev-other 全集，三个 `ngram_weight` 都跑全量；§2.2）；计时子集只用来测 `redecode` 的 `gpu_s`（W2-A3）。 | A | 2026-11-24 | W1-J1, W2-A1, W1-A8 | §2.2 G5 行已写入 Earnings、LS 的判定；各领域语料的来源和行数写进 Notes；有领域不通过时，D-015 的 Status 改为 `active` | todo | AMI 的 LM 和 G5 在 W2-A4 里做 |
| W2-A3 | 成本计量（全系统，§13.4）：<br>- `eval/cost.py`：前端、每个工具、每次 LLM 调用（B3–B6 和 agent）都记录 `gpu_s` 和 token 数（prompt / cached / generated）；<br>- 计时子集：Earnings、LS 的每个 dev 和测试划分各固定 200 句，清单（只含 utt_id）放 `configs/timing_subset/<dataset>_<split>.txt`（AMI 的两份由 W2-A4 建）；<br>- 在计时子集上以 batch 1、同步计时、独占一张 GPU 测量；准确率运行可以用 vLLM 并发；<br>- 前端缓存的 Whisper 整句也在 Earnings、LS dev 的计时子集上以 batch 1 补测，写进 utterance JSON 的 `whisper_full.gpu_s`（§15.2；AMI dev 由 W2-A4、测试划分由 W3-A1 和 W3-A3 按同一方法补测）；<br>- LLM 的 prompt、cached prompt、generated 三种 token 分别测单价；<br>- FLOPs 事后由 token 数和模型配置计算。 | A | 2026-11-24 | W2-A1, W2-B1 | `eval/cost.py` 和计时子集清单已提交；Earnings dev 计时子集上，B3 和每个工具都有逐句的 `gpu_s` 和 token 记录；各类调用的 p50 `gpu_s` 和三种 token 的单价写进 Notes | todo | |
| W2-A4 | AMI full-corpus-ASR（IHM）：<br>- 用 lhotse `prepare_ami(..., mic="ihm", partition="full-corpus-asr")` 准备数据（参数名按所装版本核实），文本归一化参数写进 Notes；<br>- 新写映射：按（会议, 说话人）和时间重叠，把 NXT 实体对到 lhotse supervision 上（起点脚本只在 NXT 段上做统计，§10.2）；去掉角色名词（含 ROLE 表漏掉的大写写法，§10.2）；<br>- AMI dev 前端（与 W1-A5 相同）；<br>- AMI dev、eval 的计时子集清单（各 200 句，方法同 W2-A3），并在 AMI dev 的计时子集上补测 `whisper_full.gpu_s`；<br>- AMI 的 KenLM（AMI train 转写）和 G5 判定（方法同 W2-A2；判定集为 AMI dev 中含目标实体的段，约 414 段）。 | A | 2026-11-25 | W0-J1, W1-A1, W1-A5, W2-A2 | 映射后 eval 目标实体数在 63–71 之间（NXT 统计为 71 个：人名 43、组织 13、地名 15，其中约 8 个是角色称呼，严格去掉后约 63 个；另有 52 个角色名词已在统计时去掉），Notes 列出实际去掉的字符串；dev 约 607–612 个；AMI dev 的 utterance JSON 全部通过 schema 校验；AMI 的计时子集清单已提交；§2.2 G5 行补上 AMI | todo | 若按 §3 末尾的顺序砍掉 E6，本任务 dropped |
| W2-A5 | （仅当 G6 = pass）解码时偏置基线 B0+P（§12）：在 Earnings、LS dev 上出指标；测试集输出并入 W3-A1。 | A | 2026-11-24 | W1-J1, W1-A8 | `results/dev/B0P/` 有 Earnings、LS dev 的指标 | todo | G6 = fail 时设为 `dropped`，Notes 引用 W1-J1 的决策 |

#### W2 · B

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W2-B1 | B3 / B3+L 在 dev 上跑通，并补齐改词类指标：<br>- 在指标库里加 VM 口径 HER（agwer，用 D-009 的归一化）、W−、HER_reg、实体 break rate（§13.1），有单测；<br>- B3：N-best 大小 ∈ {1, 5, 10}；Earnings、LS dev（AMI 部分见 W3-B3）；<br>- B3+L：N-best 大小 ∈ {1, 5, 10}；只在 Earnings、LS dev 上跑（AMI 没有词表，§10.1）；<br>- 实现检查：下载 `PeacefulData/HyPoradise-v0`，从 LS **train** 的 5-best 中抽 200 条跑 B3，看输出格式和 WER 是否合理；不碰它的 test 文件。 | B | 2026-11-21 | W1-J1, W1-B1, W1-B2, W1-A5, W1-A8 | `results/dev/B3/<dataset>/N{1,5,10}/metrics.json` 和 `results/dev/B3L/<dataset>/N{1,5,10}/metrics.json` 已提交，含上述改词类指标；HyPoradise 抽样检查的结论写进 Notes | todo | |
| W2-B2 | memory.md 优化（§11.6）+ B4 / B4+L：<br>- 每个领域从 dev 中分层随机抽 80 句作选择集（每个 cluster 都有，种子 0），其余作训练集，清单提交到 `memory/splits/`；<br>- 按 §11.6 的忠实复现要求实现 corrector 和 Algorithm 1；<br>- 如果 4 个 epoch 后选择集分数没有严格高于空 memory，判为"写不出有效的 memory"：[人] 写 expert memory，并写决策。 | B | 2026-11-24 | W2-B1, W1-A8, W0-B1 | `memory/earnings21.md`、`memory/librispeech.md` 已提交（AMI 部分见 W3-B3）；`results/dev/B4/`、`results/dev/B4L/` 有指标；memory 字节数和优化器调用次数写进 Notes | todo | 读 gated 的 `memory_opt.py` 要先有 W0-B1 的访问权限 |
| W2-B3 | agent v0（§11.5）：<br>- ReAct 循环、`n_audio` 预算、轮数上限、重复调用去重；<br>- 输出非法时修复一次，仍失败就 abstain；<br>- `finish(edits \| abstain)` 的 JSON schema（≤3 处，每处 ≤4 词）与 `structured_outputs` 约束；<br>- 最终门限（§11.4，含实现细则）；<br>- 按领域定 θ（§11.2），定下后 W3-A2、W3-B1 都用它，不再改。默认取法：θ ∈ {0.3, 0.5, 0.7} 中，低置信 span 覆盖 B0 实体错误（LS 为稀有词错误）最多、且 span 内的词不超过全部词 20% 的那个；<br>- 逐句日志（§15.4），含 `evidence_sources`、Whisper 的 `hints`、`forced_abstain_reason`；<br>- 把 `agent/stubs.py` 换成 W2-A1 的正式工具。 | B | 2026-11-25 | W1-J1, W2-A1, W2-B2, W2-A3 | Earnings dev 和 LS dev 上 `n_audio=2` 跑完；`results/dev/Ours/` 有指标；日志通过 `schemas/log.schema.json` 校验；各领域的 θ 和暂定的 τ₁、τ₂ 写进 Notes | todo | |

#### W2 · J

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W2-J1 | [人] M2：带着 gate 结果和 dev 初步数字找 TA 对一次。时间在 W0-J3 的邮件里约好，在 11-23 至 11-25 之间（11-25 是感恩节前一天）。 | A+B (driver: A) | 2026-11-25 | W1-J1 | TA 反馈写进 §6；需要改计划的反馈已写成决策；driver 已更新 §1 和 §2.1 的 M2 | todo | |
| W2-J2 | [人] E0 错误分类：从 Earnings dev 的 B0 实体错误和 LS dev 的稀有词错误中共抽 200 条，按 §14.2 的 EA-1…EA-5 标注。两人各标 100 条，另取 20 条两人都标，算一致率。另随机抽 100 个 Earnings 实体标签核对（R6）。 | A+B (driver: B) | 2026-11-21 | W1-B3, W1-A8 | `results/E0/taxonomy.csv`（只含 utt_id 和标签，不含参考原文）已提交；各类计数、一致率、标签错误率写进 §8.1 | todo | agent 可以准备标注表 |

### 3.4 W3（2026-11-26 → 12-02）→ M3

感恩节周，按半周排期：11-26、11-27 不排工作（D-020，W0-J1 时由两人确认）。W3-A1、W3-A3 是离线解码，可以在假期里无人值守地跑。

#### W3 · A

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W3-A1 | 测试集前端与 B0/B1/B2 解码（Test-A、LS test-clean/other、AMI eval）：<br>- 完整前端，输出与 W1-A5 相同：1-best（即 B0）、N-best（beam 10、nbest 10）、ForcedAligner 词时间戳与逐词置信度；log-probs 不整集缓存（§11.3⑤）；<br>- B1：Whisper large-v3；<br>- B2：OWLS 1B/4B/9B greedy（AMI 只跑 9B）；<br>- B2+L（§12）：只跑 Test-A 和 LS；<br>- B0+P（若 G6 = pass）；<br>- OWLS 先在 CPU 上加载，再转 bf16（附录 B 第 9 条）；<br>- 按 W2-A3 的方法，在各测试划分的计时子集上补测 `whisper_full.gpu_s`（只计时，不算指标）。<br>冻结前只生成输出，不看任何指标（§0.2 第 7 条）。 | A | 2026-11-30 | W0-A1, W1-A2, W1-B6, W1-B7, W1-A5, W2-A4, W2-A3, W2-A5 | 每个测试集的 utterance JSON 条数等于清单段数，全部通过 schema 校验；B1、B2、B2+L 的输出条数相同；各系统每音频小时的 GPU 秒写进 Notes | todo | 无人值守的 GPU 任务 |
| W3-A2 | B5 固定级联（§12 的定义）在 Earnings、LS dev 上跑通（E6 不含 B5，AMI 也没有词表）：m ∈ {1, 2, 3}（`listen_span` 的结果按前 3 个 span 算一次，三档共用），k 固定为 5（即 `lookup_terms` 的默认 top-k）；每次工具调用的输出和每处修改的 Δ 都记进日志，以便 W3-B1 换门限后离线重选；可选（Could）B5a。 | A | 2026-12-01 | W2-A1, W2-A2, W2-B3, W2-A3 | `results/dev/B5/` 有每个 m 在 W2-B3 暂定门限下的指标；日志齐全；计时子集上有 `gpu_s` | todo | m 由 W3-B1 与门限一起选定；m、k 写进 freeze-v1 |
| W3-A3 | Test-B 前端（E1 的 Test-B 部分和主终点 P1/P2 用）：29 个电话会，约 24.9 h；与 W3-A1 相同的完整前端，B0 即其 1-best；同样在 Test-B 的计时子集上补测 `whisper_full.gpu_s`。冻结前不看指标。 | A | 2026-12-01 | W1-A2, W1-B7, W1-A5, W2-A3 | Test-B 的 utterance JSON 条数等于 W1-A2 的 Test-B 清单段数，全部通过 schema 校验；GPU 秒写进 Notes | todo | 无人值守，可以和 W3-A1 排在一起 |
| W3-A4 | B6 best-of-K：B4+L 以 T=0.7 每句采样 16 个，K ∈ {2,4,8,16} 取前 K 个（嵌套，不另采样）；两种选择器 B6-vote 和 B6-ctc（§12）；只在 Earnings、LS dev 上跑，dev 只用种子 0。 | A | 2026-12-01 | W2-B2, W2-A1, W2-A3, W3-B1 | `results/dev/B6/` 有两种选择器 × K 的成本–准确率点；计时子集上有 `gpu_s`；B6-ctc 已用 W3-B1 定下的门限 | todo | 采样可以提前做，只有选择那一步要等门限 |

#### W3 · B

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W3-B1 | 调参与冻结（只在 dev 上；目标见 D-017）：<br>- agent 的 prompt；τ₁/τ₂ 按领域在日志上离线选，含 AMI（用 W3-B3 的日志）；θ 用 W2-B3 定下的值（AMI 的由 W3-B3 定），不再改；B5、B6-ctc 用同一组 θ、τ₁、τ₂；<br>- 在 W3-A2 的日志上按定下的门限离线选 B5 的 m；<br>- 实现失败模式指标（§13.1）；画 dev 上的 risk–coverage 曲线；<br>- 写 `configs/freeze-v1.yaml`。 | B | 2026-12-01 | W2-B3, W2-A2, W3-A2, W3-B3 | `configs/freeze-v1.yaml` 已提交，D-017 的 x 已由两人确认并写进该文件；每个要在测试集上跑的配置都有唯一的 `config_id`，并带 `owner_task`（按测试划分写成 {划分: 任务 ID}，每个划分只归一个任务；例如 B5 的 Test-A、LS 归 W4-A2，Test-B 归 W4-A1；B3、B4、Ours(n_audio=2) 的 AMI eval 归 W4-A1）、`experiments`（用到它的实验）和 `datasets`（要跑的测试划分）；同一配置在多个实验中只给一个 `config_id`（E2 第 1、4、6 步就是 E1 的 B4+L、Ours(n_audio=0)、Ours(n_audio=2)；E4d 的 LS"无""100"和 Earnings"有"、E8 的 7B 点都是 E1 的对应运行；E4a 的"去掉 verify"就是 E2 第 5 步）。至少包括：E1 全部系统（LS 上带词表的系统用 N=100；另有 Ours(n_audio=2) 在 LS test-clean、test-other 上的无词表配置）；E2 各步（第 3 步的 datasets 含 Test-B）；E3 的旋钮点（B3、B3+L 的 N ∈ {1,5,10}；B6-vote、B6-ctc × K ∈ {2,4,8,16} × 种子 {0,1,2}，并写明 E1 主表取 K 的规则：dev 计时子集上成本最接近 Ours(n_audio=2) 的那个 K（只看成本，不看准确率；W3-A4 的计时出来后由 W4-J1 的 driver 按此规则取，全部 K 都已冻结）；Ours `n_audio` ∈ {0,1,2,4}，τ 网格在日志上离线套用，不另给 `config_id`）；E4–E8 的全部配置；E10 的 B3、B4，以及不加约束的原版 B4（§11.6）；B5 的 m、k | todo | |
| W3-B3 | AMI 的 B 侧 dev 工作（E6 用）：AMI dev 上跑 B3（N ∈ {1, 5, 10}）；按 §11.6 抽选择集、优化 `memory/ami.md`，再跑 B4；按 W2-B3 的方法定 AMI 的 θ（写进 Notes），再用 W2-B3 的 agent 跑 Ours(n_audio=2)，日志供 W3-B1 按 D-017 选 AMI 的 τ₁、τ₂。 | B | 2026-11-30 | W2-A4, W2-B2, W2-B3 | `memory/ami.md` 和 `memory/splits/` 的 AMI 清单已提交；`results/dev/B3/ami/`、`results/dev/B4/ami/`、`results/dev/Ours/ami/` 有指标 | todo | 若按 §3 末尾的顺序砍掉 E6，本任务 dropped |

#### W3 · J

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W3-J1 | [人] M3 冻结：两人检查 `freeze-v1.yaml` 后，由人打 tag `freeze-v1` 并推送（D-013）。 | A+B (driver: B) | 2026-12-02 | W3-A2, W3-B1, W3-A4, W2-A2, W2-A3, W2-J1 | tag `freeze-v1` 已推送；§4 中每个没有 dropped 的 Must/Should 实验，都能在 `freeze-v1.yaml` 里找到它要跑的全部 `config_id`；冻结记录作为一条决策写进 §5（config 数，以及因为没冻结而放弃的实验）；driver 已更新 §1 和 §2.1 的 M3 | todo | |

### 3.5 W4（2026-12-03 → 12-09）→ M4

#### W4 · A

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W4-A1 | Should 级实验：E5、E6，以及 E7（Test-B 上的 B5）。E6 的 sign test 和 leave-one-meeting-out 用 W4-B2 写的统计函数（W4-B2 在 Notes 写明可用后即可用，§0.1 第 3 步）。 | A | 2026-12-09 | W4-J1, W3-A1, W3-A3, W4-B2 | `results/E5/`：OWLS 1B/4B/9B 在 Test-A、LS test-clean/other 上的实体 EM（LS 为 B-WER）与 WER 曲线，B2+L 的对应数字，以及 Ours、B2-9B、B2+L 相对 B0 各自修好的实体集合的重叠表；`results/E6/`：AMI eval 上 B0、B2-9B、B3、B4、Ours(n_audio=2) 的 WER、W−、HER_reg，跨会议 sign test（WER 和 W− 用 16 场会议，需 ≥13/16；实体指标只用有标注的 11 场，需 ≥10/11）和 leave-one-meeting-out 范围；`results/E7/`：Test-B 上 B5 的指标 | todo | 按 §3 末尾的顺序砍 |
| W4-A2 | E1 和 E3 的 B5、B6 测试集运行（按 freeze-v1）：Test-A、LS test-clean、LS test-other；B6-vote、B6-ctc × K × 种子 {0,1,2} 的旋钮点（E3）。 | A | 2026-12-05 | W3-J1, W3-A1, W3-A2, W3-A4, W2-A3 | freeze-v1 中归属本任务的每个 config_id × 数据集，都有 `results/E1/<run_id>/metrics.json`；计时子集上有 `gpu_s` | todo | |
| W4-A3 | Should 级实验：E4、E8（§14.1），全部按 freeze-v1 的配置；与 E1、E2 相同的配置直接复用它们的运行（§0.2 第 7 条）。 | A | 2026-12-09 | W4-J1, W4-B1 | `results/E4/summary.csv`、`results/E8/summary.csv` 已提交，每个配置一行，含实体 EM（LS 为 B-WER）、W−、HER_reg、每句 GPU 秒；没跑的配置在 Notes 写 dropped 和 D-xxx | todo | 按 §3 末尾的顺序先砍 E8 |

#### W4 · B

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W4-B1 | E2：RQ1 的 2×2 对照（§12），在 Test-A 和 LS test-other 上；第 3 步另跑 Test-B（RQ1 族，§13.3）。 | B | 2026-12-08 | W3-J1, W3-A1, W3-A3, W4-J1 | `results/E2/summary.csv` 有 §12 各步 × {Test-A, LS test-other}，以及第 3、6 步在 Test-B 上的行；每行有实体 EM（LS 为 B-WER）、HER_reg、VM 口径 HER、W−、每句 GPU 秒 | todo | 复用 E1 的 B4+L（第 1 步）、Ours(n_audio=0)（第 4 步）和完整版（第 6 步，含 Test-B） |
| W4-B2 | E3：Pareto 图、等算力插值、测试集统计检验（§13.3–§13.4）、测试集 risk–coverage（§13.2）。统计函数（cluster bootstrap、Holm、跨 cluster 的 sign test、leave-one-cluster-out）在本任务里写，可以在 W3 提前写好（§0.1 第 3 步）。 | B | 2026-12-09 | W4-J1, W4-B1 | `results/E3/` 下有：(1) Test-A、LS test-other、LS test-clean 各两张 Pareto 图（纵轴为 EM 或 B-WER，以及 W−；横轴为每句 GPU 秒，对数）；(2) Ours 对 B3、B3+L、B6-vote、B6-ctc 的同成本差值表（§13.4 第 4 条；10,000 次 cluster bootstrap 95% CI；Ours 的成本超出某条曲线的范围时，按该条取比较点并另报成本比，不外推），以及 Ours 对 B5 等单点系统的比较（§13.4 第 5 条）；(3) §13.3 主终点族、RQ1 族与次要族的 Holm 校正 p 值，以及 McNemar 的 b/c 表；(4) E2 其余对比的差值与 95% CI；(5) Ours 与 B4、B6 的 risk–coverage 曲线、AURC，以及 HER_reg ≤ 5% 时的覆盖率；Owner 已更新 §2.1 的 M4 | todo | |
| W4-B3 | E10：在 HyPoradise-v0 的 `ls_clean` / `ls_other` 原始 WavLM 5-best 上跑 B3/B4（纯文本，VM 原版整句格式），只报告，不回头调参。 | B | 2026-12-09 | W3-J1 | `results/E10/summary.csv` 有 B3、B4 在 ls_clean、ls_other 上的 WER（agwer 默认口径和 D-009 口径各一份），另含不加约束的原版 B4 的 WER，与 HyPoradise、Voice Memory 论文的已发表数字并列 | todo | 冻结后才能跑（§0.2 第 7 条） |
| W4-B4 | Could：E9 蒸馏（§14.1）。 | B | 2026-12-09 | W3-J1 | dev 轨迹池的 80/20 划分清单已提交；1.5B/3B LoRA 在共享存储下的相对路径（权重不提交）和 dev 上相对 7B 的收益保留率写进 Notes；没做则设为 `dropped` 并引用 D-xxx | todo | 时间不够就 dropped |
| W4-B5 | E1 的 B3、B3+L、B4、B4+L 测试集运行（按 freeze-v1）：Test-A、LS test-clean、LS test-other；B3、B3+L 另跑 N ∈ {1, 10}（E3 的旋钮点）；B4+L 另跑 Test-B（主终点 P1/P2）。 | B | 2026-12-05 | W3-J1, W3-A1, W3-A3, W2-A3 | freeze-v1 中归属本任务的每个 config_id × 数据集，都有 `results/<实验ID>/<run_id>/metrics.json`；计时子集上有 `gpu_s` | todo | |

#### W4 · J

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W4-J1 | E1：Ours（`n_audio` ∈ {0,1,2,4}，τ 网格在日志上事后套用）在 Test-A、LS test-clean、LS test-other 上各跑一次（带词表）；Ours(n_audio=2) 另跑 Test-B，并在 LS test-clean、LS test-other 上不给词表各跑一次；汇总 E1 主表。 | A+B (driver: A) | 2026-12-07 | W3-J1, W3-A1, W3-A3, W2-A3, W4-A2, W4-B5 | `results/E1/summary.csv` 覆盖 §14.1 的全部系统 × 测试集 × 词表条件（B0、B1、B2-9B 取自 W3-A1）；每行有分类型实体 EM、E-WER 或 B/U-WER、WER、W−、HER_reg、VM 口径 HER、每句 GPU 秒、各工具调用数、p50/p95 时延，以及失败模式指标（§13.1）；driver 已更新 §1 | todo | |

### 3.6 W5（2026-12-10 → 12-16）→ M5

#### W5 · A

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W5-A1 | [人] 错误分析：至少 100 条 Ours 的修改或弃权样例，按 §14.2 的 FM1–FM6 标注（agent 可以准备标注表）；A 写报告的数据、方法、错误分析三节初稿。 | A | 2026-12-12 | W4-J1 | `results/error_analysis/annotations.csv`（只含 utt_id 和标签）已提交；每类计数和 2 个例子写进草稿；三节初稿在 `report/` | todo | |

#### W5 · B

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W5-B1 | 图表；报告的引言、实验结果、相关工作三节初稿；海报。 | B | 2026-12-14 | W4-B1, W4-B2, W5-A1 | 图在 `results/figures/`；三节初稿和海报源文件在 `report/` | todo | |
| W5-B2 | 记忆探针（§10.3、R7）：对 Earnings dev 和 Test-A 的每个核心实体，以及 LS test-other 中随机 500 个稀有词，遮住这个词，给出所在段的其余参考文本，让 Qwen2.5-7B-Instruct（T=0）补全。只用参考文本，不碰任何系统输出。 | B | 2026-12-14 | W1-B1, W1-B6, W1-B7, W3-A1, W3-J1 | `results/probe/summary.csv` 有 dev、Test-A、LS 分开的逐类型命中率；另报"正确写法既不在 B0 N-best 也不在词表中"的实体子集上的命中率；一句话结论写进 §8.3 | todo | dev 部分可以随时做；测试部分在冻结后做 |

#### W5 · J

| ID | 任务 | Owner | Due | Depends | Done when | Status | Notes |
|---|---|---|---|---|---|---|---|
| W5-J1 | [人] 终稿并提交。 | A+B (driver: B) | TBD | W5-A1, W5-B1, W5-B2, W4-A1, W4-A3, W4-B3 | 已由人提交；driver 已更新 §1 和 §2.1 的 M5 | todo | 截止日由 W1-J2 确认 |

**时间不够时**
- 触发条件（满足任一）：W1-J1 时 W1 的其他任务（W1-J1 本身除外）仍有没 `done` 的；W2-J1 时 agent v0 还没在 dev 上跑通（R10）；W4-J1 晚于 2026-12-07；W1-J2 确认的截止日早于 2026-12-16。
- 砍的顺序：先砍所有 Could，再依次砍 E8 → E6 → E7（Test-B 上的 B5）→ E10 → E5 → E4，最后把 W3 和 W4 压成一周。W1 的触发条件只先砍 E8；是否同时砍 E6（W2-A4、W3-B3 设为 `dropped`，W3-A1 不跑 AMI eval）由两人在 W1-J1 决定。顺序随本计划在 W0-J1 时由两人确认。
- 不砍：E0–E3，以及 E1 中 Test-B 上的 B0、B4+L、Ours（主终点 P1/P2 需要）。

---

## 4. 实验与负责任务

实验没有单独的 Status，进度看负责任务；被砍的实验在实验列末尾加"（dropped，D-xxx）"（§0.2 第 2 条）。设计见 §14。

| ID | 实验 | 优先级 | 负责任务 |
|---|---|---|---|
| E0 | 诊断：G1–G4 的数值；B0 实体错误分类 | Must | W1-B3, W1-B4, W1-B5, W2-J2 |
| E1 | 主结果：B0、B1、B2-9B、B3(+L)、B4(+L)、B5、B6-vote、B6-ctc、Ours（`n_audio` 0/1/2/4）× {Earnings Test-A, LS test-other, LS test-clean}；LS 上带词表的系统用 N=100，无词表条件跑 B3、B4、Ours(n_audio=2)；另含 Test-B 上的 B0、B4+L、Ours(n_audio=2)（主终点） | Must | W3-A1, W3-A3, W4-A2, W4-B5, W4-J1 |
| E2 | RQ1 的 2×2 对照（§12）；第 3 步另跑 Test-B（RQ1 族，D-025） | Must | W4-B1 |
| E3 | Pareto 图、等算力比较、统计检验 | Must | W4-B2 |
| E4 | 工具消融 E4a–E4d（§14.1） | Should | W4-A3 |
| E5 | OWLS 1B/4B/9B 曲线；B2+L；Ours 与 OWLS 各自修好的实体的重叠 | Should | W4-A1 |
| E6 | AMI 压力测试：B0、B2-9B、B3、B4、Ours(n_audio=2) | Should | W4-A1 |
| E7 | Test-B 上的 B5 | Should | W4-A1 |
| E8 | LLM 规模 1.5B/3B/7B；可选 B4∅ | Should | W4-A3 |
| E9 | 蒸馏：RS-SFT + LoRA 到 1.5B/3B | Could | W4-B4 |
| E10 | HyPoradise 原始 WavLM 5-best 上的 B3/B4（纯文本），与已发表数字对齐 | Should | W4-B3 |
| E11 | Llama-3.1-8B 稳健性检查 | Could | - |
| E12 | OWLS 18B-360K（单独报告，不放在 180K 的曲线上） | Could | - |
| E13 | 把 agent 接在 OWLS-9B 的输出上 | Could | - |
| E14 | RECOVER 式基线：只允许改成词表里的实体 | Could | - |
| E15 | AMI 用同系列其他会议的转写建词表 | Could | - |
| E16 | SLUE-VoxPopuli test | Could | - |

---

## 5. 决策记录

**规则**
- 决策列写入后不再修改。理由列只允许在末尾追加，例如 "Q1 answered 2026-11-xx" 或 "superseded by D-xxx"，不改已有文字。
- 只有 Status 单元格可以原地改：`pending` → `active` 或 `rejected`；`conditional` → `active`（条件触发）或 `rejected`（条件未触发）；`active` → `superseded`。每改一次，在自己的 §8 小节记一行。
- 新决策追加到表末尾，ID 取下一个编号（push 时撞号按 §0.2 第 10 条处理）。agent 新写的决策一律先设为 `pending`，确认规则见 §0.2 第 4、5 条。

| ID | 日期 | 决策 | 理由与证据 | Status |
|---|---|---|---|---|
| D-001 | 2026-11-11 | 前端 ASR 用 OWSM-CTC v4 1B | TA 建议。非自回归，速度快。CTC 后验可以直接用于置信度、对齐和验证 | active |
| D-002 | 2026-11-11 | 数据分工：<br>- 主数据集：Earnings-21 + ConEC；<br>- HyPoradise 领域：LibriSpeech；<br>- 误改压力测试：AMI full-corpus-ASR。 | AMI eval 只有 71 个目标实体（附录 A）；ConEC 提供真实的伴随文本。awaiting Q1 | active |
| D-003 | 2026-11-11 | 不用 AMI scenario-only 划分 | scenario-only 的 dev 含 ES2003、TS3006，test 含 ES2014、TS3007。这四个系列在 ESPnet `ihm_train`（`split_train.orig`）里，OWSM v3–v4 和 OWLS 都训练过。dev 的其余系列（ES2011、IS1008、TS3004）是 OWSM 的验证集 `ihm_dev`；test 的其余系列（ES2004、IS1009、TS3003）在 `ihm_eval` 里，没有训练过。所以 scenario-only 的 dev 和 test 都被部分污染（附录 A） | active |
| D-004 | 2026-11-11 | 不用 AASR-Bench | 它评的是"转成干净书面文本"；用 LLM 按 rubric 打分；英文 407 条全是 TTS；没有实体标注；数据卡没有声明许可（附录 D；docs/research/02） | active |
| D-005 | 2026-11-11 | 控制器 LLM 用 Qwen2.5-7B-Instruct（vLLM、hermes、T=0）；1.5B/3B 做消融 | spec 允许 1.5–8B；原生支持工具调用；Apache-2.0 许可 | active |
| D-006 | 2026-11-11 | 输出约束：<br>- 只允许 span 替换（≤3 处，每处 ≤4 词；源 span 可以为空，即插入）或 abstain；<br>- "无证据不改"；<br>- 两级 CTC 门限（§11.4）。 | 控制有害修改，并缓解自我验证偏差；允许插入是为了能修删除错误（EA-4） | active |
| D-007 | 2026-11-11 | `n_audio` ∈ {0,1,2,4} 全部冻结并报告，主结果点为 2；它是成本旋钮，不作为调参对象。替代 GPT 方案的"每句最多 2 次" | 老师要求等算力比较 | active |
| D-008 | 2026-11-11 | 等算力以固定硬件上的每句 GPU 秒为主，FLOPs 为辅 | Kapoor et al. 2024 要求 agent 评估控制成本，并主张用美元成本；固定硬件上的 GPU 秒 × 单价就是美元成本的代理（docs/research/07）。awaiting Q2 | pending |
| D-009 | 2026-11-11 | 所有系统统一用 Whisper `EnglishTextNormalizer`（`whisper_normalizer` 包），另外报告 raw；实体 span 的映射按 §10.2 | Earnings-21 参考是逐字稿 | active |
| D-010 | 2026-11-11 | 统计检验：<br>- 主检验：配对 cluster bootstrap（10,000 次），在 §13.3 预注册的检验族内做 Holm 校正；<br>- 辅助：exact McNemar、跨 cluster 的 sign test。 | AMI 上逐句 bootstrap 会低估 CI（Liu & Peng） | active |
| D-011 | 2026-11-11 | 锁定 `espnet==202611`（Python 3.12–3.13）；LLM 与音频分成两个环境 | API 已改版；依赖有冲突（附录 B） | active |
| D-012 | 2026-11-11 | memory.md 按 Voice Memory 的 Algorithm 1 在 dev 上优化，B4/B5/B6/Ours 共用同一份（B3 不用 memory，D-016） | 让这些系统之间的差异只来自工具 | active |
| D-013 | 2026-11-11 | 测试集纪律：<br>- 调参只用 dev；<br>- `freeze-v1` 之前不在测试划分上计算或查看系统指标（§0.2 第 7 条；数据准备阶段的数量核对和不看系统输出的质检除外）；<br>- `freeze-v1` 之后测试集每个配置只跑一次；<br>- 冻结后要改配置，必须新开决策、重跑所有受影响的系统，并打 `freeze-v2`。 | 防止对测试集过拟合 | active |
| D-014 | 2026-11-11 | 放大基线用 OWLS 1B/4B/9B 曲线；18B-360K 可选（E12），单独报告 | TA 的问题。OWLS 的训练数据与 OWSM-CTC v4 不同，只能在 OWLS 家族内部比规模。18B-360K 比 180K 系列多了 180K h YODAS，不放在 180K 的曲线上 | active |
| D-015 | 2026-11-11 | `redecode` 的形态按 G5 × G6 决定（按领域）：<br>- 某领域 G5 不通过：该领域去掉 LM 选项；<br>- G6 通过：保留 `text_prev` 偏置选项；<br>- 某领域 G5 不通过且 G6 也不通过：该领域去掉整个 `redecode` 工具，`n_audio` 只计 `listen_full`、`listen_span`，B5 也不再调用它；"换 LM 权重重解码"作为负结果报告，附 dev 数字。<br>- G6 只在 Earnings dev 上判定一次，结论同样用于 LS（LS 的 `text_prev` 用 Le et al. N=100 词表，同 B0+P）；AMI 没有词表，按 G6 不通过处理。<br>可选替代：OWSM v4 medium（AED）在不同 `ctc_weight` 下重解码，与 G2 的 fallback 共用模型。 | OWSM 不附带 LM；老师列的工具要有交代 | conditional |
| D-016 | 2026-11-12 | 公平性约定按系统分组（§12）：<br>- B3 不用 memory、输出整句、不过门限；<br>- B4/B4+L 和 B6-vote 用共享 memory，按 VM 原版 prompt 输出整句，再对齐成 span，套用 D-006 的约束和门限 (a)，不用 verify；<br>- B5、B6-ctc、Ours 过完整门限 (a)+(b)；<br>- 门限 (a) 只认本系统在本句实际拿到的来源（§11.4）：没调用 `listen_full` 就不能用前端缓存的 Whisper 整句。 | B3 是无约束 GER 的参照（其 HER 与 §9.2 的 64% / 74% 只作量级参照；与论文同设置的是 B4∅，E8）；B4 要忠实于 VM；RQ1 的干净对比在 E2 的 2×2 内部（D-021），n_audio=0 的一侧不能借用没付成本的音频证据 | active |
| D-017 | 2026-11-12 | 调参目标与冻结范围：<br>- 每个领域在自己的 dev 上调参：在 VM 口径 HER ≤ x 的约束下，Earnings 和 AMI 最大化严格实体 EM，LS 最小化 B-WER；x 由两人在 W3-B1 开始前确定（例如 0.20）；<br>- θ、τ₁、τ₂ 按领域分别选；<br>- `n_audio` 不调（D-007）；<br>- 主表只报 dev 上选定的 τ*；测试集上的 τ 网格只在同一次运行的日志上离线重算，用于画曲线，不得据此挑 τ；<br>- LS 主配置带词表时用 N=100（与 OWLS、Le et al. 的已发表设置一致，B2+L 信息对等），同时报无词表条件（B3、B4、Ours(n_audio=2)）；N=1000 只在 E4d；<br>- E8 的 1.5B/3B 用 7B 优化出的 memory。 | 防止在测试集上挑配置；让 LS 结果可与已发表数字对照 | active |
| D-018 | 2026-11-12 | 成本计量协议（§13.4）：计时子集每个划分 200 句，batch 1，同步计时；缓存命中按首次实测的 GPU 秒计；前端按实际用到的部分计；LLM 按 token 计价 | 让各系统的成本可比；整集 batch 1 计时不可行 | pending |
| D-019 | 2026-11-12 | 预注册主终点（§13.3）：P1 = 严格实体 EM，P2 = VM 口径 HER，都是 Ours(n_audio=2, τ*) 对 B4+L，在 Test-A ∪ Test-B（40 个电话会）上检验。因此 Test-B 上的 B0、B4+L、Ours 升为 Must | Test-A 只有 11 个 cluster，cluster bootstrap 不稳（docs/research/07：少于 20–30 个 cluster 时不稳） | active |
| D-020 | 2026-11-12 | 感恩节周按半周排期：2026-11-26、11-27 不排工作 | 源计划如此。两人确认后改为 `active`；如果照常工作，改为 `rejected` 并恢复整周排期 | pending |
| D-021 | 2026-11-12 | E2 采用 2×2 设计：同一 agent 框架下 {n_audio 0/2} × {verify 关/开}；B4+L 只作参照点 | 原来的递进对照每一步改了不止一个因素，分不清音频工具和 agent 框架的作用 | active |
| D-022 | 2026-11-12 | 基线定义：B5 按 §12 固定调用次数；B6 拆成 B6-vote（纯文本选择）和 B6-ctc（用 verify 选择）；新增 B2+L（E5）；B5a 为 Could | B5 的成本必须确定；VM 无工具也要有等算力版本；OWLS 与 Ours 的词表信息要能对等比较 | active |
| D-023 | 2026-11-12 | 不做 RS-SFT 以外的 RL 微调（PPO、GRPO 等），除非 TA 在 Q4 中要求 | 范围控制 | active |
| D-024 | 2026-11-12 | AMI dev、LS dev-clean/other 是 OWSM 选 checkpoint 用的验证集，仍按 D-017 在各自领域上调参（含 θ、τ₁、τ₂）；冻结后报告 B0 在 dev 与 test 上的 WER 差 | docs/research/03 建议不要在 AMI ihm_dev 上调参（docs/research/05 认为 LS dev-clean/dev-other 可以用来调参），但 AMI 没有别的同领域 dev；在报告里说明 B0 在这些 dev 上可能偏乐观 | active |
| D-025 | 2026-11-12 | 预注册 RQ1 族（§13.3）：E2 第 6 步对第 3 步的严格实体 EM 差和 VM 口径 HER 差，在 Test-A ∪ Test-B 上按电话会做配对 cluster bootstrap，族内做 Holm 校正；为此 E2 第 3 步另在 Test-B 上跑一次（第 6 步在 Test-B 上就是 E1 的 Ours(n_audio=2)） | RQ1 是老师的核心开放问题，只在 Test-A（11 个 cluster）上检验不稳（同 D-019 的理由）；第 3 步只用 LLM，加跑的成本最低 | active |

---

## 6. 待 TA 确认的问题

| ID | 问题 | Status | 回复（日期 + 要点） |
|---|---|---|---|
| Q1 | 数据安排是否可以：主集用 Earnings-21 + ConEC（金融）；AMI 改用 full-corpus-ASR 作误改压力测试；LibriSpeech 作 HyPoradise 领域？附上 D-003 的泄漏说明（scenario-only 的 dev 含 ES2003、TS3006，test 含 ES2014、TS3007，都在 `ihm_train` 里），以及 eval 只有 71 个目标实体的统计。 | open | |
| Q2 | "equal compute" 用固定硬件上的每句 GPU 秒（加 FLOPs）来衡量，在 200 句计时子集上以 batch 1 测量（§13.4），是否可以？ | open | |
| Q3 | OWSM-CTC v4 不附带 LM。用 BPE 级 KenLM 来实现"换 LM 权重重解码"是否可以？如果在 dev 上没用，能否去掉（D-015）？ | open | |
| Q4 | 蒸馏或微调是否可以不做？如果做，只做 RS-SFT + LoRA，不做 RL，是否可以？ | open | |
| Q5 | 有哪些 GPU、多少机时？agent 整套约需 22–26 GB 显存（est.），OWLS 9B 最好用 80 GB 的卡，主机内存最好 ≥ 64 GB。 | open | |
| Q6 | ATLAS（SLT 2026）有没有预印本或代码可以引用、复用？ | open | |
| Q7 | 你们是否试过用 `text_prev` 给 OWSM-CTC v4 做词表偏置？ | open | |
| Q8 | 老师写的是 "HyPoradise domains"（复数）。只用 LibriSpeech，再加上 HyPoradise 原始 5-best 上的纯文本对照（E10），够不够？如果不够，备选：(a) 在 HyPoradise 全部 10 个领域的原始 5-best 上跑纯文本 B3/B4，不需要音频；(b) 加 CORAAL 作第二个带音频的领域（据调研笔记可从 Univ. of Oregon 免费下载，测试约 100–170 条；许可未核实，HF 社区镜像标为 CC BY-NC-SA 4.0），只做描述性报告；(c) 把 E16（SLUE-VoxPopuli）升为 Should。 | open | |
| Q9 | 最终截止日是哪天？交付形式是报告、海报还是展示？ | open | |
| Q10 | M2 能否在 11-23 至 11-25 之间见一次面？ | open | |

---

## 7. 风险登记

| ID | 风险 | 早期信号 | 对策 | Status |
|---|---|---|---|---|
| R1 | 可纠正的错误太少 | G1、G2 | 主线转向有害修改和 abstention；加 AED 的 N-best；主终点合并 Test-A 和 Test-B（D-019） | open |
| R2 | CTC 自我验证偏差（h0 本身就是 OWSM 的最优路径） | G3 | 用 full-sum Δ；两级门限；加 Whisper 作第二验证器；报告 verify 开/关的对比（E2） | open |
| R3 | Whisper 在短片段上幻觉、prompt 泄漏 | dev 上 `listen_span` 造成的 break；失败模式指标（§13.1） | 裁剪时带上下文；设拒绝门限；必须通过 verify；hints 含候选写法时不算独立来源（§11.4） | open |
| R4 | 工具调用格式错误、循环调用 | G4；重复调用率 | strict schema；轮数上限；重复调用去重；失败就 abstain | open |
| R5 | Earnings 切段不准 | dev 上段首尾的插入/删除多；测试划分上参考文本的对齐置信度低 | dev 上逐段检查 OWSM 输出；测试划分只用参考文本的 forced alignment 置信度；超长句再切；必要时用 CTC segmentation 重切 | open |
| R6 | 实体标签有噪声 | W2-J2 的人工抽查 | 按 §10.2 过滤；分类型报告；W2-J2 人工核对 100 个标签 | open |
| R7 | 数据污染 | 纯文本基线修好了 N-best 和词表里都没有的人名 | 记忆探针（W5-B2）；用 B4 作对照；报告里写明 SPGISpeech 与 Earnings-21 同领域，LS 文本来自公版书 | open |
| R8 | 环境冲突、显存不够 | - | 分两个环境，工具走 HTTP 服务；OWLS 先在 CPU 上加载；vLLM 降低 `--gpu-memory-utilization`；备选 Whisper turbo 或 Qwen 3B | open |
| R9 | 归一化不一致 | A、B 的实体计数对不上 | 统一用 `eval/normalize.py`；同时报告 raw | open |
| R10 | 范围过大、进度落后 | W2-J1 时 agent v0 还没跑通 | 按 §3 末尾的顺序砍 | open |

---

## 8. 进度日志

格式：`- YYYY-MM-DD — 做了什么；产出（路径、run_id 或已 push 的 commit）；关键数字；下一步`。每条只写一行，只追加在自己的小节末尾（§0.2 第 1 条）。

### 8.1 共同（J，只由 driver 追加）

- 2026-11-11 — 规划与核实完成，PLAN.md v1；AMI scenario-only 有泄漏（D-003），AMI full-corpus-ASR eval 只有 71 个目标实体，Earnings-21 + ConEC 实体密集且有真实上下文词表，相近预印本有 Agentic-GER、RECOVER；下一步 W0。
- 2026-11-12 — PLAN.md v2：按 5 个角度的审阅修订（任务按 A/B/J 分表、J 任务定 driver、gate 改成表格、测试集纪律、预注册终点、E2 改为 2×2、成本计量协议、Earnings 规划期计数）；下一步 W0。
- 2026-11-12 — PLAN.md v3：按 4 个角度的复审修订（门限 (a) 只认本句实际调用过的来源；预注册 RQ1 族，D-025；LS 无词表条件补进 E1；G5 改用完整 dev 判定；AMI 的 B 侧 dev 工作新增 W3-B3；冻结清单写明 owner_task；共享存储改用 `$P10_SHARED`；W1-B2 减载、记忆探针改归 B；check_plan.py 增加引用和 ID 检查）；下一步 W0。
- 2026-11-12 — v3 推送后，按复审中已完成的一个角度再修 10 处：Whisper 整句不重复计成本、测试划分的计时补测、成本超出基线曲线时的比较点、阈值与决策的确认流程（§0.1 第 2a 步）、owner_task 按测试划分写、θ 在 W2-B3 定下、E10 的原版 B4、W4-A1 依赖统计函数、`listen_span` 的位置匹配、措辞；下一步 W0。

### 8.2 A

（暂无）

### 8.3 B

（暂无）

---

# 第二部分：计划正文

## 9. 项目概述

### 9.1 做什么

1. OWSM-CTC v4 1B 先识别，得到 1-best、N-best、词级置信度和词时间戳。
2. 一个 Qwen2.5-7B 的 ReAct agent 读这些信息和领域 `memory.md`，自己决定调用哪些工具：
   - 查上下文词表；
   - 让 Whisper 重听整句或低置信片段；
   - 加领域 LM 重新解码；
   - 用 CTC 似然给候选打分。
3. 最终只允许两种输出：
   - 小范围替换：最多 3 处，每处最多 4 个词；
   - abstain。
4. 每处替换还要通过一道确定性门限：
   - 替换文本必须出现在某个工具的输出里；
   - 必须通过声学验证。

### 9.2 核心主张

纯文本纠错（GER、Voice Memory）有两个问题：

- 修不了"正确写法根本不在 N-best 里"的实体错误。Voice Memory 论文 Sec. 7.3 和 App. B 自己承认了这一点。
- 容易改坏正确的词。同一篇论文中，static GER（VM 原版 prompt、空 memory，corrector 为 MiniMax-M3）的句级有害修改率在 WSJ 上为 64%，在 LS-clean 上为 74%（Fig. 2）。

我们的主张：加入音频证据和声学验证后，可以同时做到：
- 实体准确率上升；
- 有害修改率下降；
- 在同等算力下优于"每句调用全部工具"的固定级联（§13.4）；
- 也优于单纯放大 ASR（B2）。同等词表信息下的对比见 E5（B2+L）。

### 9.3 研究问题

- **RQ1（老师的开放问题）**
  - 问题：在 agent 框架、输入、memory、输出格式和门限 (a) 都相同，只差音频工具（重听、重解码与 CTC 验证）时，音频工具能否在 abstention 之外进一步降低有害修改率、提高实体准确率？对应 E2 的第 3 步对第 6 步（§12）。
  - 假设：能，而且主要靠验证门限挡掉错误修改。E2 的第 1 步对第 3 步另外给出 agent 框架本身的作用。
- **RQ2（等算力）**：agent 在准确率–成本 Pareto 图上，是否优于以下对照？
  - 固定级联 B5；
  - 同等算力的 best-of-K：B6-vote（纯文本）和 B6-ctc（有验证）。
- **RQ3**
  - 哪些工具真正有用？见 E4，以及 E1 日志中按证据来源的归因（§14.1）。
  - 失败模式有哪些？失败模式指标见 §13.1，人工分类见 §14.2。
- **RQ4（TA）**：把 ASR 放大（OWLS 1B → 4B → 9B），能不能修好同样的实体错误？agent 的收益与放大是否互补？
  - 参数量：我们整套系统约 10.2B（OWSM-CTC 1.01B + Whisper large-v3 1.54B + Qwen 7.62B），OWLS 9B 为 9.31B，量级相当（TA 的口径）。
  - OWLS 的训练数据（180K h，不含 YODAS）与 OWSM-CTC v4 不同，所以"纯规模"的结论只看 OWLS 家族内部的曲线（D-014）。
- **RQ5（stretch）**：把 7B 的轨迹蒸馏到 1.5B/3B，能保留多少收益？奖励的定义见 E9（§14.1）。

### 9.4 与早先 GPT 方案的对应

| GPT 方案中的项 | 本计划 |
|---|---|
| AMI scenario-only 作主测试集 | 不用（D-003）；改用 Earnings-21 + ConEC，AMI full-corpus-ASR 作压力测试 |
| 每句最多 2 次音频调用 | `n_audio` ∈ {0,1,2,4} 全部报告（D-007） |
| 1 次 vs 2 次调用的消融 | E4c（取自 E3 的 `n_audio` 曲线） |
| full-only vs full+span 的消融 | E4b |
| 总是调用 Whisper 的固定管线 | B5a（Could） |
| 纯文本 LLM 对照 | B3、B4 |
| OWLS 9B | B2 的 1B/4B/9B 曲线，加 B2+L（E5） |
| 实体准确率、fix/break、WER、成本 | §13 |
| 错误分类 | §14.2 |
| 分工 | §3 任务看板的 Owner 列 |

---

## 10. 数据

### 10.1 数据集与划分

**Earnings-21 + ConEC（主实验，金融实体）**

- 共 44 个电话会、39.26 h。
- **核心实体**：ConEC 更新后的 wer_tags 中，类型为 PERSON、ORG、GPE、LOC、PRODUCT 的实体（不是 Rev 的原始标注）。"过滤前"只按类型筛选；"过滤后"再按 §10.2 去掉三类。参考实现：`data_prep/earnings21/e21_split_counts.py`。
- EVENT、NORP、FAC 单独报告。从核心实体中移出的金融缩写作为 TERM 类单独报告（§13.1）。
- **上下文**：ConEC 为每个电话会提供一份词表。
  - 格式：`contexts/<id>.txt` 每行 `word count`，全是小写的单词，没有大小写和短语结构；
  - 来源：幻灯片、新闻稿、参会人名单；
  - 中位数 691 个词；
  - 覆盖 82% 的 PERSON 词、66% 的 ORG 词、约 40% 的 PRODUCT 词。
- **划分**（按电话会，互不重叠）：

| 划分 | 电话会 / 时长 | 段数 | 核心实体（过滤前 / 过滤后） | file_id |
|---|---|---|---|---|
| dev | 4 / 4.05 h | 688 | 1,129 / 1,089 | 4364366 Mosaic、4385388 Yeti、4375653 Illumina、4384744 Adtran |
| Test-A = Eval-10 | 11 / 10.32 h | 1,820 | 2,577 / 2,466 | 4366893 Earthstone、4341191 GE、4320211 Monro、4383161 Pilgrim's Pride、4366522 Aldeyra、4367535 Affimed、4346818 Ingersoll Rand、4359971 Constellium、4365024 Nextar Media Group（元数据原文如此，即 Nexstar）、4387332 Zagg、4384964 Eversource |
| Test-B | 29 / 24.89 h | 4,314 | 6,087 / 5,734 | 4365948、4382825、4384683、4344338、4397800、4397829、4360717、4385939、4360366、4363614、4366302、4374910、4387383、4366429、4367318、4330115、4346923、4384198、4359732、4386541、4392809、4385072、4387865、4389907、4394084、4344866、4360674、4361631、4368670 |
| 合计 | 44 / 39.26 h | 6,822 | 9,793 / 9,289 | |

- 段数和实体数是规划期数字（2026-11-11）：由 `e21_split_counts.py` 按规划期规则（§10.2"Earnings-21 切段"下的规划期规则一条）在 ConEC wer_tags 上统计。最终切段规则下的段数由 W1-A2 写进 Notes。
- 各划分的用途：Test-A 跑全部系统（E1）；Test-B 跑 B0、B4+L、Ours(n_audio=2)（主终点 P1/P2 在 Test-A ∪ Test-B 上检验，D-019）、E2 第 3 步（RQ1 族，D-025），以及 B5（E7）。

**LibriSpeech（HyPoradise 的 audiobook 领域，测稀有词）**

- dev：dev-clean、dev-other。词表由 W1-B6 按 Le et al. 的方法自建。
- test：test-clean 2,620 句 + test-other 2,939 句，约 10.5 h（est.，未核实）。稀有词分别为 5,761 / 5,350 个。
- 目标词：Le et al. 定义的稀有词，即训练集前 5k 高频词以外的词。
- 上下文：Le et al. 的词表，N = 100 和 1000。E1 中带词表的系统用 N=100，无词表条件跑 B3、B4、Ours(n_audio=2)；N=1000 只在 E4d（D-017）。
- **注意**：Le et al. 每句的词表 = 该句参考中的全部稀有词 + N 个干扰词（TSV 第 4 列 ⊇ 第 3 列），所以答案一定在表里，词表相当于部分 oracle。自建的 dev 词表同样包含答案。因此 LS 上带词表的结果只说明"答案在候选表里时能不能选对"，现实条件要看无词表的结果。报告里凡是 LS 带词表的结论，都要注明"词表含正确答案"。

**AMI-IHM full-corpus-ASR（TA 建议的会议领域，作误改压力测试）**

- dev：ES2011a–d、IB4001–4004、IB4010、IB4011、IS1008a–d、TS3004a–d，共 18 场会议、9.50 h、8,665 段。
- eval：EN2002a–d、ES2004a–d、IS1009a–d、TS3003a–d，共 16 场会议、9.17 h、7,490 段。
- 段数和时长由 `data_prep/ami/ami_deep.py` 从 AMI manual annotations 1.6.2 的 `segments/*.segments.xml` 统计，不是 lhotse 的 supervision；lhotse 的段数可能不同，不作验收标准。
- 目标词：
  - 人名、组织名、地名共 71 个（43 + 13 + 15，分布在 55 段；其中约 8 个是角色称呼，严格去掉后约 63 个，附录 A），只做描述性报告；
  - Zipf < 3 的稀有词 646 个。
- 上下文：默认不给。E15 可选用同系列其他会议的转写建词表。

**选择理由**

- **Earnings-21 作主集**：
  - TA 提过金融领域；
  - 实体密集：核心实体 6,910 个（Rev 原始标注）或 9,793 个（ConEC 标注）；
  - ConEC 正好对应老师要的 "bias list built from accompanying text"：
    - 词表里有干扰项；
    - 约 18% 的 PERSON 和 34% 的 ORG 词不在词表里，agent 不能只靠查表；
  - 不在 OWSM/OWLS 的训练语料清单里（同领域的问题见 §10.3）。
- **AMI 的定位**：dev 是 OWSM 选 checkpoint 用的验证集，没有参与梯度训练；本计划仍用它调参（D-024）。eval 不在 OWSM/OWLS 的训练清单里；Whisper 的训练数据未知。

### 10.2 处理规则

**Earnings-21 切段（最终规则）**

- Rev 原始参考没有词时间戳，改用 ConEC 的词时间戳（覆盖 67.6% 的词）。
- 分句：在句末标点和说话人切换处切分。
- 时间：
  - 句子的开始时间 = 句中第一个有时间戳的词；
  - 句子的结束时间 = 下一句的开始时间；
  - 句中所有词都没有时间戳时，并入上一句。
- 合并：同一说话人的相邻句合并，每段（含下面的 0.1 s 前置）不超过 29.5 s，避免超过 Whisper 的 30 s 窗口。超过这个长度的单句，在句内有时间戳的词处再切开。
- 切音频时，每段向前多取约 0.1 s，并重采样到 16 kHz。
- 参考文本用 ConEC 的修正版。
- **规划期规则**（只用来复现 §10.1 的数字）：合并上限 30 s；超长句不切（共 106 句，各自成段）；不加 0.1 s 前置。
- **起点脚本**：`data_prep/earnings21/e21_split_counts.py`，与 `conec_stats.py` 的切段逻辑相同，只需要它 docstring 列出的四类输入（Rev GitHub 上的两个元数据 CSV，以及 ConEC 的词时间戳和 wer_tags）。`conec_stats.py` 另外还读 `conec_e21/ctx/<file_id>.txt`（ConEC 的 earnings21 contexts）和 `refs/<file_id>.nlp`（Rev 原始 nlp references），下载时一并放好。两个脚本都只在内存里做统计，还要补三件事：超长句切分、0.1 s 前置、写出清单。原始下载放在 `data/earnings21/raw/` 下（文本侧由 W1-B7 下载，音频由 W1-A2 下载）。

**Earnings-21 实体过滤**

- 删去只由 "the" 或 "and" 构成的实体。
- 以下两类单独统计，不计入核心实体：
  - 金融缩写，仅当类型为 ORG：COVID、COVID-19、EBITDA、GAAP、non-GAAP、SEC（作为 TERM 类报告）；
  - 季度词，仅当类型为 GPE 或 PRODUCT：Q1–Q4（指财季，不是 §6 的问题编号）。
- 两个列表都是封闭的：实体全文转小写，去掉字母、数字、空格、连字符以外的字符后，与列表整条精确匹配。与 `e21_split_counts.py` 一致。
- 发现新的同类误标，先记在 Notes，再写决策加入列表。

**边界检查**

- dev：逐段跑 OWSM，与参考对齐后，只统计每段首、尾各 2 个参考词范围内的插入和删除；有 ≥2 个的段写入 `data_prep/earnings21/flagged.tsv`（只含段 ID 和计数）。阈值在 dev 上定。
- Test-A / Test-B：只用参考文本在段首尾的 forced alignment 置信度标出可疑段，不看任何系统输出；只输出被标段的 ID 和计数（§0.2 第 7 条的例外）。
- 任一划分被标的段超过 10% 时，按 R5 重切，或写决策。

**AMI**

- lhotse 不提供实体标注。实体标注在 AMI manual annotations 1.6.2 的 `namedEntities/` 目录里，是 NITE XML 指针，指向 words 层。
- 起点脚本 `data_prep/ami/ami_deep.py` 把实体映射到 AMI 标注自带的 transcriber 段上，只打印统计，依赖 wordfreq。需要新写代码，按（会议, 说话人）和时间重叠，把实体对齐到 lhotse 的 supervision 上（W2-A4）。
- 去掉 "project manager" 这类被标成 PERSON 的角色名词。`ami_deep.py` 的 ROLE 表是封闭的写法列表，漏掉了 eval 里约 8 个首字母大写的角色称呼（如 'User Interface person'、'Industrial Expert'、'Industrial Engineer'、'U_I_D_'、'Market'），W2-A4 要补上。

**文本归一化（D-009）**

- 实现：`whisper_normalizer.english.EnglishTextNormalizer`（版本写进 `envs/audio.txt`）。参考实现放 `eval/normalize.py`，A、B 共用。
- 实体 span（`tok_start` / `tok_end`）定义在 ConEC 修正参考的原始词序列上。归一化时把参考切成"实体前 / 实体 / 实体后"三块，分别归一化再拼接，由此得到实体在归一化 token 序列中的位置。实体归一化后为空就丢弃，并计数。
- 严格 EM 和 WER 都在这同一份归一化文本上计算，因此不区分大小写和标点。raw 口径另报一份区分大小写的 EM。
- agwer：输入归一化后的文本，并关掉它自己的默认归一化。E10 与论文对齐时，另报 agwer 默认口径。

### 10.3 污染说明（报告里要写明）

**OWSM / OWLS**

- 训练过：AMI train、LibriSpeech 960h、VoxPopuli train、SPGISpeech。
- 验证集用过：AMI dev、LS dev-clean/dev-other（D-024）。
- Earnings-21 不在 OWSM/OWLS 的语料清单里。但 SPGISpeech 也是财报电话会；它没有公布日期范围，而且保留了出现 ≥10 次的人名，所以是否包含同一批 2020 年的电话会，未知。
- OWSM v4 的 YODAS 部分来自 YouTube，无法完全排除重叠。

**Whisper**

- 训练数据未公开。
- Whisper 论文本身用 Earnings-21/22 做过评估。

**Qwen**

- 可能见过公开的 Earnings-21 文本。LibriSpeech 的文本来自公版书（Project Gutenberg），Qwen 很可能见过。
- 对策：
  - 记忆探针（W5-B2）：遮住参考里的实体或稀有词，看 Qwen 能否补出来；Earnings dev、Test-A 和 LS test-other 都做；
  - 用纯文本基线 B4 作对照。

### 10.4 不用的数据与备选

**不用**

- AMI scenario-only：有泄漏（D-003）。
- AASR-Bench：任务不同（D-004）。
- HyPoradise 的 CV / TED-LIUM / LRS2 测试项：
  - 它们是从源数据的训练集里切出来的，而 OWSM 训练过 CV 和 TED-LIUM 的 train；
  - 没有音频 ID。
- WSJ / SWBD / CHiME-4 / ATIS：需要 LDC 授权（未核实，docs/research/05）。

**备选**

- 如果 Earnings-21 切段失败，改用 SLUE-VoxPopuli test：
  - 规模：1,842 句、4.9 h、1,961 个实体；
  - 许可：CC0；
  - 标签：测试集标签自 2024 年起已公开；
  - 污染：OWSM 没见过它；但 SLUE dev 就是 OWSM 的验证集，只能用来调参。
- 如果 TA 认为只有 LS 一个 HyPoradise 领域不够（Q8）：CORAAL 是另一个可以免费拿到音频的 HyPoradise 领域。HF 上的测试文件有 170 条（论文写 100 条）；许可未核实（HF 社区镜像标为 CC BY-NC-SA 4.0，docs/research/05 标为 [U]）。

---

## 11. 系统设计

### 11.1 流程

```text
audio ─► OWSM-CTC v4 1B ─► h0 (1-best), N-best(10，agent 用前 5), 词置信度, 词时间戳
                           CTC log-probs（每句现算，工具服务内按句缓存）
                                       │
             memory.md + 上下文词表 ───┤
                                       ▼
                      Qwen2.5-7B-Instruct（ReAct, T=0, vLLM 工具调用）
        ┌─────────────┬──────────────┬──────────────┬─────────────┬────────────┐
    lookup_terms   listen_full    listen_span      redecode       verify
        └─────────────┴──────────────┴──────────────┴─────────────┴────────────┘
                                       ▼
             finish：{span 替换 ≤3 处，每处 ≤4 词} 或 abstain
                                       ▼
         确定性门限：每处替换须"有证据来源 + 通过 CTC 验证"，否则丢弃
```

### 11.2 前端（每句跑一次，结果写进 utterance JSON）

espnet 202611 的统一接口 `espnet2.bin.s2t_inference.Speech2Text` 提供四种输出：

| 方法 | 输出 |
|---|---|
| `best_path()` | 1-best |
| `__call__()` | N-best（CTC prefix beam search，beam 10、nbest 10）。10 条全存：B3 取前 1/5/10 条；agent、B4、B6 和门限 (a) 用前 5 条（都按下面的规则以 h0 开头） |
| `ctc_log_probs()` | 帧级后验 |
| `espnet2.bin.align.ForcedAligner(model=s2t)` | 词时间戳和逐 token 概率 |

- 词置信度 = 词内 token 概率的最小值。
- 低置信 span = 置信度低于 θ 的相邻词合并而成，再并上前 5 条 N-best 之间有分歧的位置。θ 按领域在 dev 上定（Earnings、LS 在 W2-B3，AMI 在 W3-B3；D-017），之后不再改。span 在运行时由 `h0_words` 和 θ 算出，不写进 utterance JSON。θ 决定看哪些位置、调用哪些工具，所以不能像 τ 那样事后在日志上重选。
- N-best 的第 1 条（prefix beam search 的最优）不一定等于 h0（greedy）。凡是把 N-best 交给 LLM 或门限的地方（B3、B4、B6、agent、门限 (a)），列表一律以 h0 开头：`[h0]` + nbest 中与 h0 不同的前 N−1 条。VM prompt 里的 hypothesis 1 就是 h0。

### 11.3 工具（老师列的 6 类 → 我们的函数）

**① 查 bias list / 检索索引 → `lookup_terms(span, k=5)`**
- 在上下文词表上做三种匹配，返回 top-k 和分数：
  - 精确匹配；
  - 字符 n-gram BM25（bm25s）；
  - 音近匹配：metaphone，以及 g2p_en 音素编辑距离。
- ConEC 词表全是小写单词。多词的人名、公司名可以从 `participant_names`、幻灯片或元数据的 company_name 重建（可选）。
- 成本：CPU，毫秒级。

**② 第二意见 → `listen_full(hints?)`**
- 用 Whisper large-v3 重听整句；hints 作为提示词传入（HF 用 `prompt_ids`，faster-whisper 用 `initial_prompt`）。
- 返回：与 h0 的差异，以及 avg_logprob。
- 前端已经为每句算好不带 hints 的 Whisper 整句（`whisper_full`），所以不带 hints 的调用直接读缓存；成本仍按该句在计时子集上 batch 1 实测的 `gpu_s` 记账（§13.4），也计 1 次 `n_audio`。没有调用 `listen_full` 的系统和句子，不能把 `whisper_full` 当作证据（§11.4）。
- 成本：1 次 Whisper。

**③ 重解码低置信片段 → `listen_span(span_id, hints?)`**
- 按 OWSM 词边界裁剪，两边各留 0.5–1.0 s 上下文，用 Whisper 解码。
- 满足以下任一条件就拒绝：
  - avg_logprob < −1；
  - no_speech > 0.6；
  - 压缩比 > 1.35（HF transformers 的刻度，按 token 计算）；如果用 faster-whisper 或 openai-whisper，阈值为 2.4（附录 B 第 7 条）。
- 成本：约等于 1 次 Whisper。Whisper 可能会把输入补齐到 30 s，片段不一定更便宜，需要实测。

**④ 换 LM 权重重解码 → `redecode(ngram_weight ∈ {0.3, 0.6, 1.0}, hints?)`**
- 做法：OWSM-CTC prefix beam search，加上在 OWSM 的 BPE token 上训练的 KenLM（4-gram）。
- 实现：`Speech2Text(ngram_file=..., ngram_weight=...)`。不要用 `lm_weight`：那是 ESPnet 神经 LM 的权重，需要 `lm_file`；只给 n-gram 文件时，n-gram 的权重会保持为 0，G5 会悄悄失败。
- hints：只在 G6 通过时有效，表示写进 `text_prev` 的词，最多 100 个。
- LM 语料：
  - Earnings：Earnings-22 转写 + ConEC 上下文文档；
  - LS：LibriSpeech LM 语料的子集；
  - AMI：AMI train 转写。
- 工具的形态按 G5 × G6 决定（D-015）。
- 成本：1 次 beam search。

**⑤ forced alignment / CTC 打分 → `verify(candidates)`**
- 在整句的完整 log-probs 上计算 full-sum CTC 对数似然：Δ = log P_ctc(cand) − log P_ctc(h0)。同时给出被改词的对齐概率。
- 实现约定：工具服务在处理一句时保留该句的完整 log-probs（编码器前向算一次，按句 LRU 缓存，处理完就释放；用 fp16 或 fp32，不用 bf16）。不用 top-k 近似：full-sum 打分需要候选 token 在每一帧的概率。
- 成本：在上述约定下约为 0；编码器前向计入前端成本（§13.4）。

**⑥ abstain / accept → `finish(edits | abstain)`**
- 用 vLLM 的 `structured_outputs` 强制输出 JSON。
- `edits` 是最多 3 项的列表，每项为 `{w_start, w_end, replacement}`，`replacement` 不超过 4 个词。`w_start == w_end` 表示在该位置插入（源 span 为空，D-006）。
- 弃权输出 `{"abstain": true}`。

### 11.4 最终门限（确定性代码，不由 LLM 决定）

**适用范围（D-016）**：(a)+(b) 用于 B5、B6-ctc、Ours。B4、B4+L、B6-vote 只用 (a)。B3 不用门限。(a) 只认本系统在本句实际拿到的来源：B4、B4+L、B6-vote、B6-ctc，以及 `n_audio=0` 的 Ours（E1 的 n_audio=0 点、E2 第 3、4 步）不调用 Whisper 和 `redecode`，证据来源只有 N-best 和词表。

一处替换只有同时满足 (a) 和 (b) 才被接受：

- **(a) 有证据来源**：替换文本出现在以下来源之一中（"无证据不改"）：N-best（前 5 条，§11.2）；该系统拿到的整份词表；本句实际调用过的 `listen_full`、`listen_span`、`redecode` 的输出。前端缓存的 Whisper 整句（`whisper_full`）只是不带 hints 的 `listen_full` 的返回值：本句以不带 hints 的方式调用过 `listen_full`（计 1 次 `n_audio`，成本按 §13.4 记账）才算证据，没调用就不算。
- **(b) 通过声学验证**，满足以下两条之一：
  - Δ ≥ τ₁；
  - Δ ≥ τ₂，并且至少有两个独立来源给出同一写法。

τ₂ < τ₁，两者都在 dev 上按领域调（D-017）。设两级门限，是因为 h0 本身就是 OWSM 的最优路径，OWSM 给自己的输出打分会偏高（自我验证偏差）。

**实现细则**

1. **逐处打分**：每处替换 e_i 单独计算 Δ_i = log P_ctc(h0 ⊕ e_i) − log P_ctc(h0)，其中 h0 ⊕ e_i 表示只把这一处换进 h0。按 Δ_i 从大到小依次接受；每接受一处，就以新句子为基准重算其余各处。
2. **长度归一化**：Δ 默认不做长度归一化。G3（W1-B4）同时报告按 token 数归一化后的 AUC；如果明显更高，写决策改用。
3. **证据匹配**：两边都先按 §10.2 归一化。
   - N-best、Whisper、redecode 这类整句来源：替换文本必须以连续词序列出现在该来源中，而且位置对得上：先把来源与 h0 做词级对齐（Levenshtein），替换文本要落在与该 span 对齐的位置上（左右各放宽 1 个词）。
   - `listen_span`：输出只覆盖裁剪的那段音频，所以只与 h0 中被裁剪的那几个词（含两边上下文对应的词）做词级对齐，替换文本同样要落在与该 span 对齐的位置上（左右各放宽 1 个词）。
   - 词表（ConEC 和 Le et al. 都是单词列表）：替换文本中每个与原 span 不同的词，都要在词表里。
4. **独立来源**：按模型家族计，每个家族最多算一个。
   - OWSM 家族：N-best、redecode；
   - Whisper 家族：本句实际调用过的 `listen_full`、`listen_span` 的输出；
   - 词表：`lookup_terms`。
   - 如果某次 Whisper 调用的 hints 里含有该候选写法，这次输出不算独立来源（可能是 prompt 泄漏），该候选只能走 Δ ≥ τ₁。
5. **大小写**：送 verify 之前，把候选转成 OWSM 的大小写风格；小写和首字母大写两种写法都打分，取较高者（附录 B 第 2 条）。
6. **多处修改**：`w_start` / `w_end` 都是 h0 的词下标，左闭右开。两处重叠时只保留 Δ 较大的一处。接受一处后，其余各处的下标按长度差平移，再重算 Δ、重新排序。删除（`replacement` 为空）只有在某个整句来源与 h0 对齐后、同一位置也没有这几个词时才算有证据；词表不能作为删除的证据。B6-ctc 的每个样本只保留通过门限的修改，"Δ 之和"按保留的修改计算。

### 11.5 策略（prompted ReAct）

**服务配置**
- vLLM 0.33，启动参数 `--enable-auto-tool-choice --tool-call-parser hermes`。Qwen2.5 的 chat template 原生支持这种工具调用格式。
- 每个工具的 schema 设 `"strict": true`（0.33.0 上的效果由 W1-B1 确认）。
- temperature 设为 0。

**第一轮给模型看的内容**
- `memory.md`；
- 带置信度标记的 h0，例如 `⟦Kyser Tech|0.31⟧`；
- 前 5 条 N-best 之间的分歧；
- 是否有词表；
- 剩余预算。

**约束**
- `n_audio` 只计 `listen_full`、`listen_span`、`redecode` 三种调用。`lookup_terms`、`verify`、`finish` 不计。
- 每轮最多 3 个并行的工具调用；轮数上限 = `n_audio` + 4（`n_audio=4` 时为 8 轮）。如果 G4 不通过、改用单步策略，就每轮 1 个调用，上限不变。
- 一轮中请求的音频调用超过剩余 `n_audio` 时，按请求顺序执行到预算用完，其余返回 `ok=false`（"预算已用完"），不计成本，记入日志。
- 同一句内参数相同的调用直接返回缓存，并提示模型这是重复调用；这种调用记 `dup_call=true`，不计 `n_audio`，也不计成本。
- JSON 不合法时修复一次；仍失败就 abstain，并记录 `forced_abstain_reason`。

### 11.6 memory.md（复现 Voice Memory 的做法）

**优化方法**：每个领域一份，按 Voice Memory 的 Algorithm 1 在 dev 上优化。
- 从空 memory 开始；
- 每步由优化器提出最多 l 处增、删、改；l 按 epoch 从 4 余弦衰减到 2（Algorithm 1 中 l_e 以 epoch 为下标）。这是对论文 App. A "textual learning rate 4 with cosine decay (floor 2)" 的解读，确切的调度在 gated 的 `memory_opt.py` 里；
- 只有在选择集（80 句，W2-B2 的划分）上的 −WER 严格变好才接受（VM 的 "WER gate"），被拒绝的候选反馈给优化器；
- 跑 4 个 epoch，rollout batch 为 24；dev 中其余的句子作训练集。

**优化器**：也用 Qwen2.5-7B。如果它写不出有效的 memory（W2-B2 的定义），就由人写 expert memory。论文中人工写的 memory（加权 WER 7.43）优于自动生成的（7.52）。

**共享**：B4、B5、B6 和 Ours 共用同一份 memory（D-012）；B3 不用 memory（D-016）。

**B4 的忠实复现要求**
- corrector prompt 逐字照搬公开 notebook 的模板：
  - system = `You are an ASR corrector. Follow this domain memory strictly:` + 换行 + memory + 换行 + `If no rule clearly applies, output hypothesis 1 UNCHANGED (abstain).`
  - user = `"5-best ASR hypotheses:\n" + "\n".join(f"{i+1}. {h}" for i, h in enumerate(nbest)) + "\n\nOutput only the corrected transcript."`（逐字代码见 docs/research/01 的 `llm_correct`）；`nbest` 按 §11.2 以 h0 开头。
  - B4+L 在 5 条假设之后附上词表。
  - 不照搬 notebook 的 `.strip().lower()`：只做 strip，保留模型输出的大小写；与 h0 的对齐在 §10.2 归一化后的文本上做。
- T=0。输入只有 OWSM 的 5-best、memory.md（和 +L 的词表），不给置信度。
- abstain 的判定：归一化后的输出 == 归一化后的 hypothesis 1（即 h0）；判为 abstain 时直接输出 h0，不再对齐。
- 输出是整句：与 h0 对齐得到修改 span，超出 D-006 的约束（多于 3 处，或某处多于 4 个词）就视为 abstain，再过门限 (a)（D-016）。E10 另报不加约束的原版。
- 记录 memory 的字节数和优化器的调用次数。
- 可选（Could）：B4∅（同一 prompt、空 memory，即 VM 的 static GER0，放在 E8）；用 HyPoradise `wsj_score` 的 5-best 文本做冻结前的 VM 复现检查（不是我们的测试集）。

**参考材料与许可**
- 原作者的代码、prompt 和 memories 在 HF 上是 gated 的（CC-BY-NC-SA-4.0，W0-B1），只在本地阅读，不复制进本 repo（不进 `agent/`、`baselines/`、`memory/`、`docs/`）。
- 我们的 prompt 和 memory 自己写，借鉴之处在代码注释里注明出处。
- 公开 notebook（github.com/huckiyang/voice-memory-notebook）的 prompt 模板可以引用（许可未声明，见附录 E）：B4 的 prompt 字符串照用并注明来源 URL，不复制 notebook 的其他内容。
- HER 用 `agwer`（PyPI，MIT，0.4.11）计算。

### 11.7 LLM

- **主力**：Qwen2.5-7B-Instruct，7.62B，Apache-2.0。
- **消融**：Qwen2.5-1.5B（Apache-2.0）和 3B（Qwen Research license）。
- **可选**：Llama-3.1-8B-Instruct（E11），gated 模型，有许可和 AUP。

---

## 12. 基线

| ID | 系统 | 回答什么 |
|---|---|---|
| B0 | OWSM-CTC v4 1B greedy | 不纠错时的基准 |
| B0+P | （仅当 G6 = pass）B0 + `text_prev` 词表偏置：Earnings 每个电话会取 ConEC 计数前 100 个词；LS 用 Le et al. N=100 | 解码时偏置够不够 |
| B1 | Whisper large-v3 单独 | 换一个 ASR 够不够 |
| B2 | OWLS 1B / 4B / 9B greedy | 放大 ASR 能否解决（TA）；三个尺寸组成一条成本曲线 |
| B2+L | OWLS-9B + `text_prev` 词表：LS 用 Le et al. N=100（与 OWLS 论文同设置，可按原口径对照 B-WER 7.39 → 5.32，§13.1）；Earnings 每个电话会取 ConEC 计数前 100 个词 | 同等词表信息下放大 ASR 能否解决（E5） |
| B3 / B3+L | One-shot GER：OWSM N-best（N ∈ {1, 5, 10}，默认 5；按 §11.2 以 h0 开头）→ Qwen 整句改写（HyPoradise 式）；不用 memory、不调用工具、不过门限。"+L" 表示额外把词表作为文本给模型 | 老师指定；无约束 GER 的参照 |
| B4 / B4+L | Voice-Memory 式、无工具：VM 原版 prompt + 5-best + memory.md；整句输出对齐成 span 后，套用 D-006 的约束和门限 (a)（§11.6） | 老师指定；RQ1 的参照点 |
| B5 | 固定级联：每句固定调用 `lookup_terms`（每个低置信 span 一次，k=5）、`listen_full` ×1、`listen_span` ×m（置信度最低的前 m=2 个 span）、`redecode` ×3（`ngram_weight` 0.3/0.6/1.0；按 D-015 去掉的就不调；G6 通过时再加一次 `text_prev`）。`listen_*` 的 hints 用 lookup 结果的前 k 个。所有候选都过 `verify`；LLM 一次看到全部输出后，输出 span 替换或 abstain，再过同一套门限（θ、τ 与 Ours 相同，W3-B1 按领域选）。m 在 dev 上选（W3-A2、W3-B1），k 固定为 5；m、k 写进 freeze-v1。成本 = 上述调用实测 GPU 秒之和 + 一次 LLM 调用 | 老师指定；成本上限；对比"自适应"是否有用 |
| B5a | （Could）每句只调用 `listen_full`（hints = lookup 的前 k 个）+ 一次 LLM 决定 + 同一套门限，即早先 GPT 方案的"总是调用 Whisper"固定管线 | 级联家族的低成本点 |
| B6-vote | B4+L 以 T=0.7 采样 K 次（K ∈ {2,4,8,16}），用纯文本选择器选出输出：逐词多数投票（ROVER 式），平局取 hypothesis 1（即 h0）；不调用任何音频工具；之后与 B4+L 一样对齐、套用约束和门限 (a) | 等算力的 Voice Memory 无工具 |
| B6-ctc | 同一批样本：每个样本与 h0 对齐得到修改 span，送完整门限 (a)+(b)（证据来源只有 N-best 和词表；θ、τ 与 Ours 相同），只保留通过门限的修改；取保留修改的 Δ 之和最大的样本；没有任何修改通过就 abstain | 等算力下的非自适应、有验证的对照 |
| Ours | agent；`n_audio` ∈ {0,1,2,4} 全部冻结，主结果点为 2；τ* 取自 dev；测试集上的 τ 网格只用于画曲线 | - |

B6-vote 和 B6-ctc 共用同一批样本：每句采样 16 个，K 取前 K 个（嵌套）。

**公平性约定（D-016）**
- 所有系统：同一套 dev/test 划分；同一归一化（D-009）；调参只在 dev 上做（D-013、D-017）。
- B3–B6 和 Ours：同一份 OWSM-CTC 前端输出；同一个 LLM（Qwen2.5-7B-Instruct，T=0，B6 的采样除外）；凡是给词表的系统（各 +L 变体、B5、B6、Ours）用同一份词表。
- B3 / B3+L：HyPoradise 式整句改写；**不用 memory**；不调用工具；不过 §11.4 的门限。它是无约束 GER 的参照（其 HER 与 §9.2 的 64% / 74% 只作量级参照；与论文同设置的是 B4∅，E8）。
- B4 / B4+L：用共享 memory（D-012）；VM 原版 prompt 输出整句，对齐成 span 后套用 D-006 的约束；不调用任何工具（包括 verify），只过门限 (a)。
- B6-vote：同 B4+L（共享 memory，整句对齐成 span，只过门限 (a)）。
- B5、B6-ctc、Ours：同一份 memory、同一 span 输出格式、同一最终门限 (a)+(b)；门限 (a) 只认本系统在本句实际拿到的来源（§11.4）。

**RQ1 的 2×2 对照（E2，D-021）**

在 Test-A 和 LS test-other（N=100）上跑；第 3 步另在 Test-B 上跑一次，与 E1 中 Test-B 上的 Ours(n_audio=2)（即第 6 步）组成 RQ1 族（§13.3，D-025）。除所列因素外，其余设置都相同；第 4、6 步用同一个 τ*（D-017）。

1. B4+L（参照点）。
2. （可选）B4+L-span：输入另加置信度标记和 N-best 分歧，输出改为 span 格式；单次调用，不用工具；只过门限 (a)。
3. Agent-text = Ours(n_audio=0, verify 关)：ReAct + `lookup_terms`，最终门限只查 (a)。
4. Ours(n_audio=0, verify 开)。
5. Ours(n_audio=2, verify 关)。
6. Ours(n_audio=2, verify 开) = 完整版。
7. 完整版去掉 memory。

"verify 关" 指不提供 verify 工具，并且最终门限只查 (a)。第 3–6 步构成 {n_audio 0/2} × {verify 关/开}：
- 音频工具在 abstention 之外的作用 = 第 6 步对第 3 步（RQ1）；
- 验证门限的作用 = (4 − 3) 和 (6 − 5)；
- 重听与重解码的作用 = (5 − 3) 和 (6 − 4)；
- agent 框架本身的作用 = 第 3 步对第 1 步。

在 risk–coverage 图上把第 1、(2)、3 步画成点，并报告第 6 步在相同触碰率下的 HER_reg。

---

## 13. 指标与统计

### 13.1 主指标

本文中单独写 "HER" 时，一律指 VM 口径的句级 HER；区段级必须写 HER_reg。

**实体**
- **严格实体 EM**：先对齐，再逐个参考实体判断。实体内每个参考词都对齐为"正确"，且实体内部没有插入，才算对。按类型分别报告。另报 raw 口径（区分大小写）。
- **E-WER**（Earnings）：(S+D+I)/N，只在实体词上计算；插入只计落在实体内部的。与 Earnings-21、ConEC（fstalign，整通电话）和 RECOVER（SCLITE，约 1 分钟的段）只能作量级对照：分段、实体集合和对齐工具都不同。需要严格对比时，用 fstalign 在整通电话上重算 B0 和 Ours。
- **B-WER / U-WER**（LibriSpeech）：按 Le et al. 的定义。与已发表数字对比时，用 fbai `score.py` 的口径：参考稀有词取第 3 列，sclite 代价为替换 4、插入 3、删除 3。OWSM v3.1、OWLS 的已发表 B-WER（如 OWLS-9B 7.39 → 5.32）是 greedy、不做任何文本归一化得到的（docs/research/03）；与它们对照时按同一口径另算一份，D-009 口径的数字不直接比。

**术语**
- Earnings 的 TERM 类（从核心实体中移出的金融缩写）单独报告 EM。
- Earnings 和 AMI：用 wordfreq Zipf < 3 定义稀有词，报告稀有词的 B-WER / U-WER。

**有害修改**
- **W−**：WER 变差的句子所占比例。
- **HER_reg**：改坏的修改区段 ÷ 所有修改区段。
- **实体 break rate**：b/(a+b)。四个计数的含义：
  - a：原本对、改后仍对；
  - b：原本对、改后变错；
  - c：原本错、改后变对；
  - d：原本错、改后仍错。
- **VM 口径的句级 HER**：harmful ÷ (harmful + helpful)，中性修改和未修改的句子都不计入。论文的 64% → 35% 用的就是这个口径。

**整体**：WER、ΔWER。

**成本**（记账规则见 §13.4）
- 每句 GPU 秒（主）；
- 各类工具的调用次数；
- LLM token 数；
- p50 / p95 时延（在计时子集上测）；
- FLOPs（辅，由 token 数和模型配置算出）。

**失败模式指标（RQ3）**：从逐句日志自动计算。E1、E3 中的每个 Ours 配置和 B5 都要报告。
- 过度信任第二个模型：
  - 证据只来自 Whisper（`listen_full` / `listen_span`）的已接受修改所占比例，以及它们的 HER_reg 与其他来源的对比；
  - Whisper 采纳率：在 Whisper 输出与 h0 不同的 span 上，agent 提议采用 Whisper 写法的比例，按 Whisper 对 / 错分开，门限前、门限后各报一次；
  - prompt 泄漏率：Whisper 输出中含有 hints 里的某个词、而这个词不在参考中的调用所占比例。
- 循环：
  - 重复调用率 = `dup_call=true` 的调用 ÷ 全部调用；
  - 到达轮数上限的句子比例；
  - 因 JSON 非法或到达轮数上限而被迫 abstain 的句子比例；
  - 平均轮数。
- 工具归因：每个工具的调用率；按证据来源（`evidence_sources`）分别统计 fix 和 break 的数量。

### 13.2 次要指标

- 实体 fix rate：c/(c+d)。
- 触碰率：被改动的句子所占比例。
- 幻觉实体率：插入了词表干扰项的比例。
- 关键词的 P / R / F1 分数。
- recoverable information ratio ρ：分别相对 N-best oracle 和"工具 oracle"（agent 能看到的所有候选里最好的那个）计算。
- risk–coverage 曲线：报告 AURC，以及 HER_reg ≤ 5% 时的覆盖率。

### 13.3 统计检验

**预注册终点（D-019、D-025；freeze-v1 前写定，之后不改）**

下面的 Ours 都指 Ours(n_audio=2, τ*)。三个检验族各自做 Holm 校正。

- **P1（主）**：Earnings 核心实体（过滤后）的严格 EM，对比 Ours − B4+L。在 Test-A ∪ Test-B（40 个电话会）上，按电话会做配对 cluster bootstrap，10,000 次。
- **P2（共同主终点，安全性）**：同一对比的 VM 口径 HER，Ours 应更低。
- P1、P2 构成主终点族。
- **RQ1 族**（D-025）：E2 第 6 步对第 3 步的严格实体 EM 差和 VM 口径 HER 差，在 Test-A ∪ Test-B 上按电话会做配对 cluster bootstrap（10,000 次）。第 4、6 步用同一个 τ*。E2 的其余对比 (4−3)、(6−5)、(5−3)、(6−4)、(3−1) 和 LS test-other 上的差值，只报差值和 95% CI。
- **次要族**：
  1. Test-A 上，Ours 对 B3+L（N 曲线）、B6-vote、B6-ctc（K 曲线）的 ΔEM，比较点按 §13.4 第 4 条取（Ours 的成本在曲线范围内时插值；超出范围时的取法也见该条）；
  2. Test-A 上 Ours 对 B5 的 ΔEM：B5 是单点系统，不插值，直接做配对 cluster bootstrap，并按 §13.4 第 5 条报告成本比、判定是否支配；
  3. Test-A 上 Ours 对 B4+L 的 ΔW−；
  4. LS test-other 上，Ours 对 B4+L（都用 N=100 词表）、无词表的 Ours 对 B4 的 ΔB-WER 和 ΔU-WER（无词表的 Ours 运行见 E1）。
- 其余指标和 AMI 全部是描述性的。
- 单独报告 Test-A 时，附电话会级的 sign test（11 个电话会需要 ≥10 个同向）和 leave-one-call-out 范围。40 个电话会的 sign test 需要 ≥27 个同向。

**方法**
- cluster 的单位：Earnings 按电话会，LS 按说话人，AMI 按会议。
- 辅助：实体层面的 exact McNemar。
- AMI：只有 16 场会议，其中 11 场有实体标注。跨会议 sign test：WER 和 W− 需要 ≥13/16；实体指标需要 ≥10/11。只下描述性结论。

**统计功效**（`eval/edit_eval.py` 的 exact McNemar；假设 10% 的实体前后结果不一致；不计 cluster 效应）
- Test-A（过滤后 2,466 个实体）：约能检出 1.3 个百分点的净提升。cluster 效应会让 CI 变宽约 1.5–2 倍，所以实际约为 2–2.7 个百分点。
- Test-A ∪ Test-B（过滤后约 8,200 个）：约 0.7 个百分点。
- Earnings dev（1,089 个）：约 2.1 个百分点（G5、G6 的判据用到）；AMI dev（约 607 个）：约 2.8 个百分点（G5）。
- 200 句的计时子集上判不了 G5：Earnings 的 200 段约含 317 个实体，需要约 4.4 个百分点；AMI 的 200 段只含约 14 个实体。所以 G5 用完整的 dev（§2.2）。
- W1-B7 得到最终的实体数后，用同一脚本重算。

### 13.4 等算力协议

1. **测量与结果生成分开**：每个数据集的每个划分固定一个 200 句的计时子集（W2-A3）。在同一张独占的 GPU 上，以 batch 1、同步计时测量，不计模型加载时间。全量结果可以用 vLLM 并发生成。
2. **成本记账（D-018）**
   - 工具结果来自缓存（`cache_hit=true`）时，也按该句在计时子集上 batch 1 实测的 `gpu_s` 计入调用它的系统（前端缓存的 Whisper 整句记在 `whisper_full.gpu_s`，§15.2）。同一句内参数相同的重复调用（`dup_call=true`）不计成本，也不计 `n_audio`。
   - 前端按实际用到的部分计：B0 只计 greedy；B3、B4、B6-vote 计 N-best 搜索；B6-ctc 计 N-best 搜索 + log-probs 的编码器前向（verify 要用）；B5 和 Ours 计 N-best + ForcedAligner + log-probs 的编码器前向。
   - Whisper：前端缓存的整句（`whisper_full.gpu_s`）只计入 B1，以及以不带 hints 的方式调用了 `listen_full` 的句子。带 hints 的 `listen_full`（B5 有词表时每句都带）是一次新的 Whisper 解码，只按该次调用实测的 `gpu_s` 计，不再另计整句。
   - LLM：在计时子集上以 batch 1 测出每个 prompt token、cached prompt token 和 generated token 的 GPU 秒，再乘以各系统相应的 token 数。
   - 每个系统同时报告总成本，以及相对共享 OWSM 前端（1-best + N-best + ForcedAligner）的增量成本。
3. **画曲线**：每个基线家族沿各自的旋钮画出成本–准确率曲线。"准确率"在 Earnings 上指严格实体 EM，在 LS 上指 B-WER。
   - B2：OWLS 1B / 4B / 9B；
   - B3、B3+L：N-best 大小 {1, 5, 10}；
   - B6-vote、B6-ctc：K；
   - Ours：`n_audio`，以及 τ（在同一次运行的日志上离线重算）。
4. **插值比较**：在 Ours 的成本处插值，得到"同成本下基线的最好成绩"。
   - 两者之差的 CI 不含 0，才算 Ours 赢；
   - 否则报告基线要多少成本才能追上；
   - 不外推。Ours 的成本高于整条基线曲线时（B3、B3+L 预计如此：它们只有一次 LLM 调用），比较点取该基线在 dev 上准确率最高的那个旋钮值，在测试集上与 Ours 做配对比较，另报成本比；这说明的是"基线在更低成本下的最好成绩"，不算同成本胜出。Ours 的成本低于整条曲线时，比较点取成本最低的旋钮值（对 Ours 不利，结论偏保守）。
5. **单点系统**（B0、B0+P、B1、B2+L、B4、B4+L、B5）画在同一张 Pareto 图上。如果 Ours 的某个冻结配置成本不高于该系统、准确率更高（差值的 CI 不含 0），就记为"支配"；否则报告成本比和准确率差，不外推。"纯规模"的结论只看 OWLS 家族内部（D-014）。
6. 同样的图再以 W− 为纵轴画一遍。
7. 主表一律用 dev 上选定、写进 freeze-v1 的 τ*；测试集上扫 τ 只用于画 risk–coverage 和 Pareto 曲线，不得据此挑 τ（D-017）。

---

## 14. 实验设计

### 14.1 实验清单

优先级和负责任务见 §4。

**E0 诊断（dev）**
- B0 的实体错误率（G1）。
- 证据覆盖率（G2）：正确写法是否出现在 N-best、Whisper、词表中。
- CTC Δ 的 AUC（G3）；合法工具调用率（G4）。
- 200 条错误的分类（§14.2，W2-J2）。

**E1 主结果**
- 系统：B0、B1、B2-9B、B3(+L)、B4(+L)、B5、B6-vote、B6-ctc、Ours（`n_audio` = 0/1/2/4）；若 G6 通过，另加 B0+P。
- 数据：Earnings Test-A（ConEC 词表）；LS test-other、LS test-clean：带词表的系统（B3+L、B4+L、B5、B6-vote、B6-ctc、Ours，以及 G6 通过时的 B0+P）用 N=100；无词表条件跑 B3、B4、Ours(n_audio=2)（`context` 为 null）；B0、B1、B2-9B 不用词表。另在 Test-B 上跑 B0、B4+L、Ours(n_audio=2)，供主终点 P1/P2 使用。
- 分析（不需要额外算力）：从 E1 日志统计每个工具的调用率，以及每条已接受修改的证据来源（`evidence_sources`），按来源分别报告 fix 和 break 的数量。

**E2**：RQ1 的 2×2 对照（§12）；第 3 步另跑 Test-B（RQ1 族，D-025）。

**E3**：Pareto 图与等算力比较（§13.4），以及 §13.3 的统计检验。

**E4 工具消融**（Should；Earnings Test-A 和 LS test-other；`n_audio=2`；冻结后各跑一次）
- E4a：`lookup_terms`、`listen_full`、`listen_span`、`redecode`、`verify` 各去掉一次。"去掉 verify"的定义同 E2 的"verify 关"，直接用 E2 第 5 步的运行。
- E4b：只用 `listen_full`（= GPT 方案的 full-only）对比 `listen_full` + `listen_span`（= full+span），其余音频工具关闭。
- E4c：`n_audio` = 1 对 2（= GPT 方案的"1 次 vs 2 次调用"），直接取 E3 的结果，不另跑。
- E4d：LS 词表 N ∈ {无, 100, 1000}（"无"和"100"直接取 E1 的运行，只有 1000 另跑）；Earnings 有 / 无 ConEC 词表（"有"取 E1 的运行）。
- 可选：`listen_*` 不带 hints。

**E5**：OWLS 1B/4B/9B 曲线；B2+L；Ours 与 B2-9B、B2+L 相对 B0 各自修好的实体集合的重叠。

**E6**：AMI 压力测试，系统为 B0、B2-9B、B3、B4、Ours(n_audio=2)（AMI 默认不给词表）。

**E7**：Test-B 上的 B5。

**E8**：LLM 规模 1.5B / 3B / 7B：Earnings Test-A 和 LS test-other（N=100）；Ours(n_audio=2)；θ、τ 沿用 7B 的 τ*；小模型用 7B 优化出的 memory（D-017）；7B 点直接取 E1 的运行。可选 B4∅（§11.6）。memory 开/关对 Ours 的影响见 E2 第 7 步。

**E9 蒸馏**（Could）
- 奖励 r = (e0 − e1) − λ·c：e 为该句的词错误数，c 为该句的音频调用次数（按 `n_audio` 口径）。
- λ ∈ {0, 0.25, 0.5, 1}，取学生模型在 dev 选择集上平均 r 最高的。
- 数据：dev 上每句用 7B agent 以 T=0.7 采 8 条轨迹，保留 r 最高且 r ≥ 0 的一条；全部 r < 0 时保留 abstain 轨迹。轨迹池来自 LS dev、AMI dev、Earnings dev，按 80/20 划出选择集。
- 训练：LoRA SFT 到 1.5B / 3B；在选择集上选 checkpoint；只在 dev 选择集上报告，不上测试集（学生模型在冻结后才训练，不在 freeze-v1 里）。
- 不做 RS-SFT 以外的 RL（D-023）。

**E10**（Should）：在 HyPoradise-v0 的 LS（WavLM）原始 5-best 上跑 B3、B4（纯文本，VM 原版整句格式），与已发表数字对齐。只报告，不据此回头改 B3/B4（D-013）。只在冻结后跑。

**E11–E16**：见 §4 的表。

### 14.2 错误分类（E0 和最终分析都用）

**B0 的实体错误**
- EA-1 近音拼写错误，分在词表 / 不在词表两种情况。
- EA-2 切分错误，例如 Snapdragon → snap dragon。
- EA-3 被常用词替换，例如 Yeti → yet he。
- EA-4 删除。
- EA-5 参考文本或标签本身有误。

**Agent 的失败**
- FM1 漏检：错误本身是高置信度的。
- FM2 定位错：裁剪的片段没有覆盖到错误。
- FM3 过度相信 Whisper：包括幻觉和 prompt 泄漏。
- FM4 验证器误放或误杀。
- FM5 注入了词表里的干扰项。
- FM6 循环、格式错误或浪费预算。

---

## 15. 约定

### 15.1 目录结构（建议，W0-J1 确认）

```text
PLAN.md              本文件
AGENTS.md            agent 入口（§0.5）
CLAUDE.md            一行：@AGENTS.md
scripts/             check_plan.py（PLAN.md 的格式检查）
envs/                audio.txt、llm.txt（依赖锁定）；README.md（KenLM 编译步骤）
schemas/             utterance / tool_io / log 三个 JSON schema；examples/（虚构样例）
data_prep/
  earnings21/        切段、实体、词表（起点：conec_stats.py、e21_stats.py、e21_split_counts.py）
  librispeech/       清单与稀有词表
  ami/               lhotse + 实体映射（起点：ami_ne_stats.py、ami_deep.py、ami_series.py）
frontend/            OWSM-CTC 解码、N-best、ForcedAligner、ctc_score
tools/               lookup_terms、listen_full、listen_span、redecode、verify（HTTP 服务）
agent/               ReAct 循环、prompt、最终门限、stubs.py
memory/              <dataset>.md、splits/、优化器
baselines/           B0–B6
eval/                normalize.py、指标（起点：edit_eval.py）、cost.py、统计、画图
configs/             freeze-v1.yaml、dev/（冻结前的配置）、timing_subset/
results/             小的 CSV/JSON 汇总和图（不含参考文本）
report/              报告和海报的源文件
docs/research/       规划期调研笔记 01–07 + README.md
```

不提交的目录：`data/`、`cache/`、`models/`。它们是指向共享存储的软链接（§15.5），每人在自己的 clone 里建。

**`.gitignore`**（前三行不带结尾斜杠：`data/` 这种写法只匹配目录，不匹配软链接）

```text
/data
/cache
/models
exp/
dump/
wandb/
.venv/
venv/
__pycache__/
.ipynb_checkpoints/
*.wav
*.flac
*.mp3
*.ogg
*.m4a
*.sph
*.npy
*.npz
*.pt
*.pth
*.ckpt
*.safetensors
*.bin
*.h5
*.arpa
*.arpa.gz
*.klm
*.parquet
*.arrow
*.zip
*.tar
*.tar.gz
.env
*.env
.netrc
```

可选：装 pre-commit，开 `check-added-large-files --maxkb=1024` 和 `detect-private-key`。

**产物位置**

| 产物 | 位置 | 提交？ |
|---|---|---|
| 原始下载 | `data/<dataset>/raw/` | 否 |
| 段清单、实体、词表、utterance JSON | `data/<dataset>/<split>.*.jsonl`、`data/<dataset>/contexts/` | 否 |
| dev 和测试集上的系统输出 | `cache/hyp/<system>/<dataset>_<split>.jsonl` | 否 |
| agent 的逐句日志 | `cache/logs/<run_id>/` | 否 |
| KenLM 模型 | `models/kenlm/<domain>.bin` | 否 |
| dev 指标、gate 证据 | `results/dev/<system>/...`、`results/E0/<run_id>/metrics.json` | 是 |
| 测试集结果 | `results/<实验ID>/<run_id>/metrics.json`、`results/<实验ID>/summary.csv` | 是 |
| 错误分析、记忆探针 | `results/error_analysis/`、`results/probe/`（只含 ID、标签和汇总） | 是 |
| 冻结前的配置 | `configs/dev/<system>_<短哈希>.yaml`（§15.4） | 是 |
| 图 | `results/figures/`（PDF 或 PNG，每个 ≤1 MB） | 是 |
| memory | `memory/earnings21.md`、`memory/librispeech.md`、`memory/ami.md`、`memory/splits/` | 是 |
| schema | `schemas/*.schema.json`、`schemas/examples/` | 是 |
| 报告和海报源文件 | `report/` | 是 |
| Earnings 边界检查结果 | `data_prep/earnings21/flagged.tsv`（只含段 ID 和计数） | 是 |

### 15.2 接口（W0-J2 定稿）

**utterance 记录（每句一条；下面是虚构样例）**

```json
{
  "utt_id": "e21_4320211_0042", "dataset": "earnings21", "split": "testA", "cluster": "4320211",
  "audio": "data/earnings21/wav/4320211_0042.wav", "seg_start": 812.3, "seg_end": 835.1,
  "ref": "...", "entities": [{"tok_start": 5, "tok_end": 7, "type": "ORG", "text": "..."}],
  "context": {"kind": "call", "id": "4320211", "n": null},
  "h0": "...", "h0_words": [{"w": "Kyser", "t0": 3.12, "t1": 3.44, "conf": 0.31}],
  "nbest": ["...", "..."],
  "whisper_full": {"text": "...", "avg_logprob": -0.21, "gpu_s": null}
}
```

- `dataset` 的取值：`earnings21`、`librispeech`、`ami`（与 memory 文件名一致）。
- `split` 的取值：earnings21 用 `dev`、`testA`、`testB`；librispeech 用 `dev-clean`、`dev-other`、`test-clean`、`test-other`；ami 用 `dev`、`eval`。
- `entities.type` 的取值：PERSON、ORG、GPE、LOC、PRODUCT（核心）；EVENT、NORP、FAC（单独报告）；TERM（金融缩写）；RARE（LS 稀有词，以及 Zipf < 3 的词）。
- `context` 只记默认词表：Earnings 为 `call`（该电话会的 ConEC 词表）；LS 为 `utt`（每句一份），`n` 为 100；AMI 为 null。无词表和 N=1000 的条件由配置覆盖，不另存记录。
- `nbest` 存 10 条，按解码器输出的原顺序。交给 LLM 或门限时按 §11.2 以 h0 开头。低置信 span 不存，运行时由 `h0_words` 和 θ 算出（§11.2）。log-probs 不存（§11.3⑤）。
- `entities[].tok_start` / `tok_end`：本段 `ref` 按空格切分后的下标，左闭右开。W1-B7 输出整通电话的参考词下标，W1-A5 合并时减去该段在 W1-A2 清单里的起始下标。
- `h0_words[].t0` / `t1`：相对段首（`seg_start`）的秒数。
- W1-A2 段清单里的 `call`、`t0`、`t1`，在 utterance 记录里对应 `cluster`、`seg_start`、`seg_end`。LS 的 `cluster` 是说话人 ID，AMI 的是会议 ID。
- `whisper_full.gpu_s`：计时子集上 batch 1 实测（Earnings、LS dev 由 W2-A3，AMI dev 由 W2-A4，测试划分由 W3-A1、W3-A3 补测），其余句子为 null。

**工具 I/O**
- 每个工具都有 JSON schema，并设 `"strict": true`。
- 返回结果统一包含：`ok`、`result`、`latency_s`、`gpu_s`、`cache_hit`、`dup_call`。`dup_call` 表示同一句内参数相同的重复调用，只有它不计成本、不计 `n_audio`（§11.5）。

### 15.3 环境

**env-audio**
- Python 3.12
- `espnet==202611`（要求 Python ≥3.12、<3.14）
- torch 2.14.x 与 torchaudio 2.11.x（espnet 202611 要求 torch ≥2.11、<2.15，排除 2.12.0 和 2.12.1；torchaudio 2.11 兼容之后的 torch 版本；docs/research/06）；实际版本以 `envs/audio.txt` 为准
- transformers、jiwer、whisper-normalizer、jellyfish、bm25s
- kenlm（pip 包只能查询）。训练 n-gram 需要从 KenLM 源码编译 `lmplz` 和 `build_binary`（cmake + boost），编译步骤写进 `envs/README.md`（安装时核实）
- `agwer==0.4.11`
- lhotse、g2p_en（首次运行要下载 NLTK 的 cmudict 和 averaged_perceptron_tagger_eng）、wordfreq、soundfile、librosa、scipy、statsmodels
- Whisper 后端在 W1-A1 选定（默认 HF transformers）。之后所有 Whisper 调用（前端整句、B1、`listen_*`）都用同一个后端。

**env-llm**
- Python 3.12（W1-B1 确认）
- `vllm==0.33.0`（它锁定 torch 2.14.0 和 transformers <5.21）
- 依赖锁进 `envs/llm.txt`

**不要装进 env-audio**
- pyctcdecode：要求 numpy<2，与 espnet 冲突。
- whisperx：要求 torch 2.8，同样冲突。

### 15.4 日志与命名

**run_id**：`<YYYYMMDD>_<system>_<dataset>_<split>_<config_id>`。`config_id` 取自 `freeze-v1.yaml`；冻结前把配置写成 `configs/dev/<system>_<短哈希>.yaml` 并提交，`config_id` 取该文件内容 sha256 的前 8 位。汇总写到 `results/<实验ID>/<run_id>/metrics.json`（dev 上写到 `results/dev/...`，§15.1）。

**配置文件**：`configs/*.yaml` 用 ASCII 键名，例如 `tau1`、`tau2`、`theta`、`n_audio`。

**逐句日志**：放在 `cache/logs/<run_id>/`，不提交。B3–B6 的 LLM 调用也按同样的字段记录。每句记录：
- 每一轮的 messages；
- 每次工具调用的参数、时延、`gpu_s`、`cache_hit`、`dup_call`；Whisper 调用的 hints 原文；因预算用完被拒绝的调用；
- 每次 LLM 调用的 token 数（prompt / cached / generated），以及计时子集上的 LLM GPU 秒；
- 最终的修改：每处的 Δ 和 `evidence_sources`（工具名列表）；
- 门限判定结果；`forced_abstain_reason`；
- 端到端时延。

**随机性**
- agent 用 T=0。
- B6 采样用种子 {0, 1, 2}（dev 只用种子 0），报告均值和标准差。

### 15.5 共享产物

- 共享存储由 W0-A1 建好。两人约定一个共享根目录（共享 GPU 机器上的目录，或私有云盘），各自在本地 `.env`（不提交）里设 `P10_SHARED=<该目录>`；agent 发现没设置时问用户。
- 每人在自己的 clone 里把 `data/`、`cache/`、`models/` 建成指向 `$P10_SHARED/p10/{data,cache,models}` 的软链接（`.gitignore` 的写法见 §15.1，软链接不会被提交）。
- PLAN.md、Notes 和代码里只写 `$P10_SHARED/p10/...` 或其下的相对路径，不写字面的绝对路径（`check_plan.py` 会把以 `/home/`、`/tmp/` 等开头的路径判为 ERROR，按 §0.2 第 11 条就不能提交）。
- 凡是交给对方用的产物，在任务 Notes 里写共享存储下的相对路径和 sha256。
- 需要交接的有：dev 和测试集的 utterance JSON（W1-A5、W1-A8、W2-A4、W3-A1、W3-A3）；Earnings 的文本侧原始下载、实体与词表（W1-B7）；LS 的清单与词表（W1-B6）；Whisper 输出；agent 的逐句日志（从 W2-B3 起）。

---

# 附录

## 附录 A：已核实的事实与来源

### AMI 数据泄漏

- AMI scenario-only 划分：dev = ES2003、ES2011、IS1008、TS3004、TS3006；test = ES2004、ES2014、IS1009、TS3003、TS3007（`data_prep/ami/ami_ne_stats.py` 中的列表，抄自 lhotse 的 `ami.py`）。
- ESPnet 的 `egs2/ami/asr1/local/split_train.orig` 包含 ES2003、ES2014、TS3006、TS3007。
- OWSM 的数据脚本（`egs2/owsm_v1/s2t1/local/data.sh`，v3 起沿用）把 AMI `ihm_train` 用作训练、`ihm_dev` 用作验证；`ihm_eval` 不在训练清单里。
- 因此：scenario-only 的 dev 中，ES2003、TS3006 被训练过，ES2011、IS1008、TS3004 是验证集；test 中，ES2014、TS3007 被训练过，ES2004、IS1009、TS3003 没有训练过。
- 来源：raw.githubusercontent.com/espnet/espnet/master/ 下的这两个文件；docs/research/03。

### AMI 实体数

- 来源：`data_prep/ami/ami_deep.py`、`ami_series.py` 在 AMI manual annotations 1.6.2 上的输出（按 NXT 段统计）。
- full-corpus-ASR eval：
  - 人名 43、组织 13、地名 15，共 71 个，分布在 55 段里（早期估计约 75）。其中约 8 个是 `ami_deep.py` 的 ROLE 表漏掉的角色称呼（'User Interface person' ×2、'Industrial Expert'、'Industrial Engineer'、'U_I_D_'、'Market' 等），严格去掉后约 63 个；
  - 另有 52 个被标成 PERSON 的角色名词（ROLE 表已识别）；
  - EN2002a–d 和 TS3003d 没有实体标注。
- full-corpus-ASR dev：约 607–612 个，其中 IB4004 一场就有 181 个。
- 含目标实体的段较长：中位数 9–16 s，而整体中位数约 2 s。

### Voice Memory（arXiv 2607.26410）

- 句级 HER：WSJ 上从 0.64 降到 0.35，口径已由 agwer 0.4.11 的源码确认。从 Fig. 2 读出的其他领域：LS-clean 0.74 → 0.59，LS-other 0.62 → 0.43。
- 用 Qwen3-30B-A3B 时的加权 WER：原始 8.36，静态 GER 7.66，VM 7.52。也就是说，memory 本身只贡献了约 0.14。
- 论文承认：N-best 之外的实体和稀有词，纯文本修不了。
- 代码仓库 `huckiyang/voice-memory` 是 gated 的（gated: auto，CC-BY-NC-SA-4.0）。公开 notebook 的 prompt 模板见 §11.6。

### Earnings-21

- 44 个电话会，39.26 h；Eval-10 共 11 个，10.32 h。
- 来源：github.com/revdotcom/speech-datasets；HF `Revai/earnings21`（16 kHz wav，CC BY-SA 4.0）。
- 论文：arXiv 2104.11348（Interspeech 2021）。

### ConEC（LREC-COLING 2024）

- 词表覆盖率：PERSON 82%、ORG 66%、PRODUCT 39–40%。
- 每份词表中位数 691 个词；全是小写单词，每行 `word count`。
- 提供词时间戳，覆盖 67.6% 的词。
- 切段（规划期模拟）：6,822 段，中位数 22.8 s。
- 来源：github.com/huangruizhe/ConEC；论文 aclanthology.org/2024.lrec-main.328。该 repo 没有 LICENSE 文件，只作研究用途，不要再分发（附录 E）。

### Earnings-21 各划分的规划期计数

- 见 §10.1 的表。来源：`data_prep/earnings21/e21_split_counts.py`，2026-11-11 运行。

### 已发表的 Earnings-21 基线

| 来源 | 系统 | 整体 WER | PERSON E-WER | ORG E-WER |
|---|---|---|---|---|
| ConEC 论文 | Whisper large | 7.98% | 28.9 | 19.6 |
| Earnings-21 论文 | Rev ESPnet | 11.3% | 42.1 | 31.4 |
| Rev README | Rev ESPnet | 12.8% | 50.1 | 36.0 |
| Rev README | Speechmatics | 16.0% | 51.7 | 44.3 |

- Rev ESPnet 在论文和 Rev 仓库 README 里的数字不一致（README 中 Eval-10 为 12.7%），引用时写明出处。
- ConEC 行用 ConEC 的标注；其余三行（Earnings-21 论文、Rev README）用 Rev 的原始标注；都用 fstalign 打分。

### OWSM v4（arXiv 2506.00338）与 OWSM-CTC（arXiv 2402.12654）

- OWSM-CTC v4：1.01B 参数，80 ms 帧率。
- Open ASR 排行榜：

| 系统 | AMI | Earnings22 | LS clean | LS other |
|---|---|---|---|---|
| OWSM-CTC v4 | 13.09 | 13.89 | 2.56 | 4.86 |
| Whisper-large-v3 | 16.00 | 11.39 | 2.01 | 3.92 |

### OWLS（arXiv 2502.10373）

- 参数量：0.25B / 0.5B / 1.12B / 2.30B / 4.66B / 9.31B / 17.64B。
- 训练数据：180K h，即 OWSM v3.2 的语料，不含 YODAS。18B-360K 另加了 180K h 清洗过的 YODAS。
- OWLS 9B 用 100 个 Le et al. 偏置词做 prompt 偏置后，LS test-clean 的 B-WER 从 7.39 降到 5.32。

### Whisper large-v3 与 Qwen2.5

- Whisper large-v3：1.54B 参数，Apache-2.0。
- Qwen2.5-7B-Instruct：7.62B 参数，原生 32K 上下文，支持 hermes 工具调用。

### LibriSpeech 稀有词

- 来源：github.com/facebookresearch/fbai-speech，`is21_deep_bias`（MIT）；Le et al. 2021，arXiv 2104.02194。
- 稀有词数：test-clean 5,761 个，test-other 5,350 个。
- 每句的词表 = 该句参考中的全部稀有词 + N 个干扰词，所以一定包含答案。
- 没有官方的 dev 词表。
- HyPoradise 的 LS N-best 来自 WavLM（1-best WER：test-clean 1.79%，test-other 3.67%）。其中能找到正确写法的稀有词错误比例：test-clean 41%，test-other 29%。

### HyPoradise（arXiv 2309.15701，NeurIPS 2023 D&B）

- HF `PeacefulData/HyPoradise-v0`，不是 gated 的。许可：数据卡写 MIT，docs/research/01 写 CC-BY-NC-4.0，按非商用处理。

### 统计方法

- Liu & Peng（arXiv 1912.09508）：blockwise bootstrap 的 CI 在 AMI 上约为普通 bootstrap 的 2 倍。
- Kapoor et al.（arXiv 2407.01502）：agent 评估要控制成本，并主张报告美元成本。
- Wang et al.（arXiv 2406.06461）：新方法要与同等预算的基线比较。

### 统计功效表（`eval/edit_eval.py --tables`）

exact McNemar 达到 p<0.05 所需的最小净提升（10% 不一致）：
- n = 500：约 3.2 个百分点；
- n = 1000：约 2.2 个百分点；
- n = 1,089（Earnings dev，过滤后）：约 2.1；
- n = 2,466（Test-A，过滤后）：约 1.3；
- n ≈ 8,200（Test-A ∪ Test-B，过滤后）：约 0.7；
- n ≈ 607（AMI dev）：约 2.8；
- n ≈ 317（Earnings dev 中 200 段的计时子集）：约 4.4。
- 后五行由同一函数在 2026-11-12 计算。

### 相关工作的出处

- RECOVER：arXiv 2603.16411
- Agentic-GER：arXiv 2609.29428
- AgenticASR / AASR-Bench：arXiv 2607.28175
- ATLAS：SLT 2026 程序表 #620，目前没有公开文本。
- ReAct（Yao et al., ICLR 2023）：arXiv 2210.03629。这个编号不在调研笔记里，引用前核实。

更完整的事实清单（逐条标注是否已核实）见 `docs/research/01–07`。注意：02 中 "Voice Memory 代码公开" 的说法已在笔记里更正，以 01 为准。

---

## 附录 B：实现时容易踩的坑

1. **espnet 版本**：用 `espnet==202611`，统一接口是 `Speech2Text`。旧教程里的 `Speech2TextGreedySearch` 和 `s2t_ctc_align` 已经弃用。
2. **大小写**：OWSM-CTC v4 的词表里没有全大写的词。
   - 全大写文本会被拆成单个字母，CTC 分数约等于 0。
   - 模型卡里的对齐示例用的是大写文本，不要照抄。
   - 候选文本要写成模型自己的大小写风格；ConEC 的小写词送 verify 前要还原大小写（§11.4 实现细则第 5 条）。
3. **对齐长度**：`ForcedAligner` 要求"token 数 + 重复 token 之间的 blank"不超过帧数，否则报 ValueError。要对整句做对齐，不要对很短的片段做。
4. **log-probs 的缓存**：verify 需要整句完整的 log-probs，不能只存每帧的 top-k。不要为整个测试集缓存全词表的 log-probs（每小时音频就是几个 GB）：每句现算，在工具服务进程里按句 LRU 缓存，处理完就释放（§11.3⑤）。
5. **数值精度**：`ctc_log_probs` 最后会调 `.numpy()`，用 bf16 很可能报错，打分时用 fp16 或 fp32。这一点是读代码推断的，没有实测。
6. **LM**：OWSM 不附带 LM；n-gram 必须基于 BPE token，不能基于词。KenLM 用 `ngram_file` + `ngram_weight`，不要用 `lm_weight`（§11.3④）。
7. **Whisper**
   - 可能会把输入补齐到 30 s（未核实，需实测）。
   - 压缩比门限在不同实现里刻度不同：HF 的 large-v3 模型卡用 1.35（按 token 计算），faster-whisper 和 openai-whisper 用 2.4。
   - 开启词时间戳会强制使用 eager attention，速度更慢。
   - 提示词可能泄漏到输出里（§11.4 的独立来源规则）。
8. **vLLM**
   - `guided_json` 从 v0.12 起已删除，改用 `structured_outputs`。
   - `tool_choice="auto"` 时，据 vLLM main 分支的文档，只有 `strict: true` 的工具（或服务端 `--tool-strict-level`）的参数才受语法约束。这一点没有在 0.33.0 上核实（docs/research/06），由 W1-B1 确认。
   - vLLM 与音频工具服务共用一张卡时，把 `--gpu-memory-utilization` 降到只够 Qwen 权重（约 15.2 GB）加 KV cache 的比例，否则 OWSM 和 Whisper 会 OOM。
9. **OWLS 9B 的加载**：按默认方式直接加载到 GPU，瞬时显存约 56 GB（读代码估计）。先在 CPU 上加载，转成 bf16，再放到 GPU；在 CPU 上会先以 fp32 建模型，约需 56 GB 主机内存（读代码估计）。OWLS 是 AED 模型，beam search 不支持批处理，基线用 greedy 解码。
10. **装错包**：`pip install ctc-forced-aligner` 装到的是另一个项目。
11. **KenLM 训练**：pip 的 `kenlm` 只提供查询；训练要从源码编译 `lmplz` 和 `build_binary`（调研笔记没有覆盖，安装时核实）。

---

## 附录 C：算力估计（est.，W1 实测后更新）

**显存**

| 组件 | 显存 |
|---|---|
| Qwen2.5-7B（bf16） | 约 15.2 GB，另加每 token 56 KiB 的 KV cache |
| OWSM-CTC v4（fp32） | 约 4 GB |
| Whisper large-v3（fp16） | 约 3.1 GB |
| agent 整套 | 约 22–26 GB（vLLM 需降低 `--gpu-memory-utilization`，附录 B 第 8 条） |
| OWLS 9B（bf16） | 权重约 18.6 GB |

**机时**：dev 音频约 24 h；测试音频约 30 h，加上 Test-B 约 55 h。

| 任务 | 机时 |
|---|---|
| OWSM-CTC greedy | 很快（排行榜 RTFx 约 450–790） |
| OWSM-CTC N-best（prefix beam search） | 比 greedy 慢得多；按 W1-A1 实测的 RTF 估算 dev + 测试 + Test-B 的机时 |
| Whisper 跑完全部测试集 | 1–2 GPU-h |
| OWLS 各尺寸 | 每个尺寸几个 GPU-h |
| agent（vLLM 并发） | 几个 GPU-h |
| 计时子集（batch 1） | 每个系统 × 每个划分 200 句 |
| 合计（含 dev 迭代） | 约 30–60 GPU-h |

---

## 附录 D：相关工作定位

**Voice Memory（arXiv 2607.26410）**
- 纯文本，不用音频。
- 作者承认 N-best 之外的实体修不了。LS-clean 的残余错误中，有 42.9% 是集外专有名词或英美拼写差异。
- 这是本项目的出发点。

**Agentic-GER（arXiv 2609.29428）**
- 流程：找可疑 span → 用 Qwen3-ASR 重听 → 决定保留还是修改；有工作记忆。
- 处理长音频；没有声学验证门限。
- 英文 B-WER 从 14.67 降到 13.64。
- 它的消融显示，单步的局部 GER 几乎没有收益：B-CER 10.91 → 10.80，整体 CER 反而从 3.12 变差到 3.37。

**RECOVER（arXiv 2603.16411）**
- 和我们一样用 Earnings-21。
- 做法：Whisper-small 在多个温度下生成假设，GPT-4o 只修改实体，再用确定性规则过滤。
- 结果：1-Best + GPT-4o 时 E-WER 从 23.81 降到 15.90，实体 recall 70.07 → 80.71，precision 93.25 → 88.74（arXiv 2603.16411 Table 2）。

**CTC-assisted LLM contextual ASR（arXiv 2411.06437）**
- 解码时先用 CTC 过滤热词，再交给 LLM。
- LS 上的 WER/B-WER：test-clean 1.27/3.67，test-other 2.72/8.02。
- 这是解码时一体化的系统，不是事后纠错。

**AgenticASR / AASR-Bench（arXiv 2607.28175）**
- 任务是"口语 → 干净书面文本"，与我们的逐字实体纠错不同（D-004）。
- AASR-Bench：917 条（英文 407 条，全是 TTS）；由 Gemma-4-31B-IT 按 rubric 判分；没有实体标注；数据卡没有声明许可（docs/research/02）。

**HyPoradise（arXiv 2309.15701）**：B3 的 prompt 来源；E10 的数据。

**ReAct（Yao et al., ICLR 2023）**：本项目 prompted 策略的基础（编号见附录 A）。

**我们的差异**
- 用开源的 ≤8B LLM；
- 每处修改都要通过声学验证；
- abstention 经过校准，用 risk–coverage 曲线评估；
- 有成本预算，并做等算力比较；
- 直接和放大 ASR（OWLS）对比。

**ATLAS（作者按 WAVLab 的 bib 为 Someki, Cornell, Wang, Watanabe，正式版的顺序可能不同；SLT 2026）**：目前没有公开文本，等 TA 提供（Q6）。

---

## 附录 E：许可与再分发

repo 保持 private。下表的"能否进 repo"以 private repo 为前提。

| 资源 | 许可 | gated | 能否进 repo |
|---|---|---|---|
| Earnings-21 音频与转写 | CC BY-SA 4.0 | 否 | 音频不提交；报告中引用例句要署名，派生文本按 CC BY-SA |
| ConEC（词表、修正参考、时间戳、wer_tags、PDF） | 仓库没有 LICENSE（论文为 CC BY-NC 4.0） | 否 | 不提交，不再分发 |
| LibriSpeech | CC BY 4.0 | 否 | 音频不提交 |
| Le et al. 词表（`is21_deep_bias`） | MIT | 否 | 不提交（TSV 每行含该句的参考原文，与 §0.2 第 9 条冲突）；放 `data/librispeech/` |
| AMI 语料与 manual annotations 1.6.2 | CC BY 4.0（待核实） | 否 | 音频不提交；署名 |
| HyPoradise-v0 | 数据卡 MIT，笔记 01 写 CC-BY-NC-4.0；按非商用处理 | 否 | 不提交 JSON，只提交汇总 |
| SLUE-VoxPopuli | CC0 | 是（auto） | 不提交 TSV |
| Voice Memory HF 仓库 | CC-BY-NC-SA-4.0 | 是（auto） | 不提交其文件或逐字摘录 |
| OWSM v4 / OWLS | CC-BY-4.0 | 否 | 不提交权重 |
| Whisper large-v3 | Apache-2.0 | 否 | 不提交权重 |
| Qwen2.5-7B / 1.5B-Instruct | Apache-2.0 | 否 | 不提交权重 |
| Qwen2.5-3B-Instruct | Qwen Research License | 否 | 不提交权重 |
| Llama-3.1-8B-Instruct | Llama 3.1 许可 + AUP | 是（人工审批） | 不提交权重 |
| agwer | MIT | 否 | 作为依赖安装 |
| Earnings-22 转写（W2-A2 的 LM 语料） | 未核实 | 否 | 不提交；由它训练的 KenLM 也不提交 |
| LibriSpeech LM 语料（openslr 11） | 未核实 | 否 | 不提交 |
| VM 公开 notebook 的 prompt 模板 | 未声明（调研笔记未核实） | 否 | B4 的 prompt 字符串照用并注明来源 URL；不复制 notebook 的其他内容 |
