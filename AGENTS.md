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
