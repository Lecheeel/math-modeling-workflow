# 预测、选址与单图验证

两道构造的练习题提供原始输入、计算、图表和成稿。预测使用各决策时点可见的数据。选址将强制覆盖作为可行性条件，另外用权重检验政策取舍。 [题意与推导](../../.agents/skills/math-modeling-workflow/references/examples/other-problems.md)

## 复算和出图

从仓库根目录运行。使用 Python 3.10+。出图需要 Matplotlib 3.7+，只出一张图时运行对应命令。

```text
python examples/evidence/compute_cases.py --output-dir examples/evidence/.build/inputs
python .agents/skills/math-modeling-figures/scripts/plot_evidence.py forecast examples/evidence/.build/inputs/forecast-final.csv --output-dir examples/evidence/.build/figures --threshold 60 --unit count --baseline-label "Latest value" --candidate-label Trend --format pdf svg png --audit-layout
python .agents/skills/math-modeling-figures/scripts/plot_evidence.py paired examples/evidence/.build/inputs/paired-errors.csv --output-dir examples/evidence/.build/figures --unit count --baseline-label "Latest-value error" --candidate-label "Trend error" --format pdf svg png --audit-layout
python .agents/skills/math-modeling-figures/scripts/plot_evidence.py decision examples/evidence/.build/inputs/decision.csv --output-dir examples/evidence/.build/figures --direction max --parameter-label "Weight of demand in C" --value-label "Weighted coverage" --format pdf svg png --audit-layout
```

检查 `.build/inputs/` 的可用信息截止周、开发和最终预测表。两法最终 MAE 都是 9，最新值法漏报一次，趋势法误报一次。选址的等权覆盖为 75 和 60，目标值在权重 1.6 并列，强制覆盖 C 时只有 Y 可行。图表输出含实际绘图值 CSV、计算摘要、输入哈希和固定画布的排版检查。`site-feasibility.csv` 给出各站点的覆盖量、未满足的硬约束和可行性。

## 插图与成稿

把 [练习论文源稿](practice-paper.tex)、[TikZ 示意图源](decision-handoff.tex) 和 [数字抽查清单](paper-audit.json) 复制到 `.build/`。如需用 draw.io 版本，可打开 [可编辑原图](../../.agents/skills/math-modeling-figures/assets/decision-handoff.drawio)，将 PDF 导出为 `.build/figures/decision-handoff.pdf`。安装了 draw.io Desktop 时也可在仓库根目录用命令行导出，将 `drawio` 换成实际桌面端命令。 [插图与成稿指南](../../.agents/skills/math-modeling-paper/references/figure-insertion.md)

```text
drawio --export --format pdf --crop --border 10 --output examples/evidence/.build/figures/decision-handoff.pdf .agents/skills/math-modeling-figures/assets/decision-handoff.drawio
```

在 `.build/` 中编译、提取文本并核对数字。未导出 draw.io 版本时，示例采用 TikZ。打开生成的两页 `practice-paper.pdf`，检查图 1 至图 4 的实际大小、图注及正文引用。

```text
latexmk -pdf -halt-on-error -interaction=nonstopmode practice-paper.tex
pdftotext -enc UTF-8 -layout practice-paper.pdf practice-paper.txt
python ../../../.agents/skills/math-modeling-paper/scripts/audit_numbers.py paper-audit.json
```

可把练习稿中的 `MAE 9` 暂改成 `MAE 8`，再编译和抽查。两项 MAE 会报不一致，源结果都为 9。把数字改回后重新出稿，复验五项数字。
