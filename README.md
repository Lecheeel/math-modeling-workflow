# 数学建模竞赛工作流

给参赛队和评阅者使用的一份中文 Skill。它覆盖从题面拆解到数据处理、建模、结果验证、图表和成稿复审。设计目标是让一位不了解项目的评委能定位每项答案、判断证据强弱，并看清作品的关键贡献。

## 开始使用

打开本仓库后可调用 `$math-modeling-workflow`。也可以将 `.agents/skills/math-modeling-workflow/` 整个目录复制到其他项目的 `.agents/skills/` 下，或直接阅读工作流。 [Skill 入口](.agents/skills/math-modeling-workflow/SKILL.md)

适合交给 Skill 的请求：

- 根据原题和当届说明，列出所有必交成果，给出做题顺序和最先要验证的假设。
- 只复核第 2 问的预测划分、基线和误差口径，指出结论的证据边界。
- 用现有结果做一张可投稿的对照图，按成稿大小检查单位、图例和区间。
- 扮演评委，按原题审核这份 PDF，定位漏答、证据薄弱和附加交付件。

## 内容

- 审题、基线、创新、验证、写稿与交付顺序。 [主工作流](.agents/skills/math-modeling-workflow/SKILL.md)
- 按题型选择模型与验证。 [数据、建模与验证](.agents/skills/math-modeling-workflow/references/analysis-validation.md)
- 图表生成、摘要、指定交付件与评委复审。 [图表与论文](.agents/skills/math-modeling-workflow/references/writing-review.md)
- 美赛、亚太杯、国赛的官方入口与获奖作品观察。 [赛事来源](.agents/skills/math-modeling-workflow/references/contest-sources.md)
- 复制到实际工作中用的轻量记录和可选绘图配置。 [工作表](.agents/skills/math-modeling-workflow/assets/workbook.md) · [Matplotlib 样式](.agents/skills/math-modeling-workflow/assets/paper.mplstyle)

本仓库由 `math-modeling-award` 的评委复审、表单与协作经验，结合 `math-modeling-contest` 的精简任务流程、实证核对与来源调研整理而成。实赛按当届赛事与赛道的规则确定使用范围。
