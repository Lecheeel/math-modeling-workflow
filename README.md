# 数学建模竞赛工作流

面向数学建模竞赛的审题、证据、图表、成稿和评审技能。用原题判断覆盖，用可复算的结果判断结论。把时间投入最可能改变答案的对照、数据或约束。

## 从赛题跑到交付

打开含赛题和附件的目录，给模型一句话。

> 使用 `$math-modeling-workflow` 完成当前目录的赛题。从首次整理开始，持续求解、复验、出图和写稿，拿到按原题核验的交付文件再结束。

在工作流仓库根目录，也可用已配置的 Codex CLI 一次启动。把路径换成含题目和附件的目录。

```text
python harness/codex/run_loop.py --workspace "../我的比赛" --full
```

首次启动会整理题包并定验收，随后按需计算、检索、制图和成稿。原命令重跑可续接。通过终验后，打开项目中 `delivery/default/DELIVERY.md` 查看提交文件和支撑材料。 [第一次使用教程](docs/first-use.md) · [Codex Harness 用法](harness/codex/README.md)

将题目上传 GitHub 时，使用该题独立的 Git 仓库。先核对实际 Git 根和推送地址，再提交本题拟共享的成果。 [赛题 Git 与 GitHub 协作](.agents/skills/math-modeling-workflow/references/project-git.md)

## 选一个入口

| 你要做什么 | Skill |
|---|---|
| 审题、处理数据、求解、反复复验或推进整道题 | [math-modeling-workflow](.agents/skills/math-modeling-workflow/SKILL.md) |
| 用结果出证据图，画机制或方法示意，检查已有图表 | [math-modeling-figures](.agents/skills/math-modeling-figures/SKILL.md) |
| 写论文、建议函或备忘录，插图、核交叉引用或按题面评审 | [math-modeling-paper](.agents/skills/math-modeling-paper/SKILL.md) |

复制需要的整份技能目录到所用工具支持的 Skills 路径。每份目录包含入口和按需参考资料。也可以在会话里请模型读取相应的 `SKILL.md`。在识别此仓库技能的 Codex 会话中，用 `$math-modeling-workflow` 等名称调用。 [Agent Skills 规范](https://agentskills.io/specification)

例如，“对照原题和当届规则，找出第三问的必交结果。先复算一条可用基线，再验证哪项假设会改变答案。”只做图时可以直接说，“用这份结果表画候选和基线的配对差值，给出 PDF 和图注，保留实际绘图值。”

## 自动推进

对允许 AI 承担的工作，先定验收，再循环处理当前最影响答案的问题。每轮实算并复验，选择保留、修正或回退。关键结果改变时，复查受影响的小问、图表和文稿。开发通过后对冻结候选做终验，用到保留证据时维护其独立性。 [迭代规则](.agents/skills/math-modeling-workflow/references/iteration.md)

跨轮使用 `PROJECT_MEMORY.md` 记录进度、待办、跟踪事项和关键决策。模型根据待决问题选择复算、推导或检索。仅在规则、口径、方法或反证存在实质缺口时考虑联网。 [项目记忆与检索指南](.agents/skills/math-modeling-workflow/references/project-memory-research.md)

需要命令行自动续跑时，可用 Python 和已配置的 Codex CLI。原命令路径在完整仓库内仍可用。 [Codex Harness 入口与续跑](harness/codex/README.md)

## 练习与验证

- 2026 亚太杯 C 题赛后复盘包含非洲企鹅叫声分析、英文论文、八张图和可复算源码。 [查看 C 题案例](examples/apmcm-2026-c/)
- 用快速筛读、技术细读和同题比较练习评审，先找关键答案，再复核值得推荐的发现。需要分数时可按题调整模拟百分表。 [评委阅读习惯与同题盲评](.agents/skills/math-modeling-paper/references/judge-reading.md) · [评分与扣分](.agents/skills/math-modeling-paper/references/review.md)
- 复算预测和选址，生成证据图并自检排版。用可编辑的 draw.io 或 TikZ 方法图编译练习稿，再从实际 PDF 抽查数字。 [可运行算例](examples/evidence/README.md)
- 横州洪水案例用于练习题末交付件、共同观测分母和分类净变化。 [横州案例](.agents/skills/math-modeling-workflow/references/examples/hengzhou.md)
- 查看美赛、亚太杯和国赛的规则入口、评委点评及公开获奖案例。实赛查当届赛道的规则和题面。 [赛事来源](.agents/skills/math-modeling-workflow/references/contest-sources.md)
- 查看从已有技能和 MathModelAgent 借鉴的做法、改动和实测范围。 [调研与复用验证](docs/reuse-review.md)
