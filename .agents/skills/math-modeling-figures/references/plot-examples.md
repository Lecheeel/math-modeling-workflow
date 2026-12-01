# 从 CSV 生成证据图

使用 Python 3.10+ 和 Matplotlib 3.7+。以下从本技能目录运行，换成项目已有的原始观测表或结果表。每个命令输出图、实际绘图值 `*-values.csv` 和 JSON 记录，包含输入路径与哈希、绘图设置和复算摘要。把生成命令、图注和论文位置记在项目记录。不同设定使用各自的输出目录。

| 命令 | 必需 CSV 字段 | 检查及图中内容 |
|---|---|---|
| `observations` | 用 `--group` 和 `--value` 指定原始分组和数字列。用 `--group-label 编码=名称` 写出读者所见组名 | 每个有效值是一个点，箱线总结分布，组名下显示实测数和总数。空值保留在统计分母和导出数据中 |
| `paired` | `id,baseline,candidate` | 同一观测一行。显示候选减对照、零线和描述性均值。须先检查实际配对键 |
| `forecast` | `id,observed,baseline,candidate` | 同一目标观测一行。显示实测对预测、残差及 MAE。设置 `--threshold` 时按大于等于阈值计漏报和误报 |
| `decision` | `parameter,option,value` | 每个参数点使用同一组可行方案。报告相同最优值的网格点，以及相邻且胜者集合不相交的网格区间。曲线连线供阅读 |

输入使用 UTF-8，数值为有限数。可按项目指定单位、方法名和轴标题。需要中文时用 `--font` 指定已安装的字体并检查成图。 `--format` 可选一个或多个格式，默认 PDF。当前样式也可用在独立 Matplotlib 脚本中。 [Matplotlib 样式](../assets/paper.mplstyle)

```text
python scripts/plot_evidence.py observations data.csv --group condition --value measurement --missing NA --unit Hz --output-dir figures --audit-layout
python scripts/plot_evidence.py paired results/paired.csv --output-dir figures --unit score
python scripts/plot_evidence.py forecast results/predictions.csv --threshold 60 --output-dir figures --format pdf svg png
python scripts/plot_evidence.py decision results/weights.csv --direction max --parameter-label "Demand weight" --value-label "Weighted coverage" --output-dir figures
```

`observations` 默认识别空白单元格，可重复设置 `--missing` 为测量列指定其他缺失标记。数字 0 按实测值保留，除非数据字典明确把 0 定义为缺失并据此配置。保留组别原始编码和图上名称的对应关系。导出的 `observations-values.csv` 保留数据记录序号、组别和值。空白值的具体原因由数据说明判定。一列全无有效值时可在表中报告覆盖。

`--audit-layout` 在固定画布上检查缺字告警、画布外文字和同一坐标轴上重叠的刻度。成功时在绘图 JSON 记录画布尺寸和检查项目。失败时给出问题并保留上次导出文件。自定义 Matplotlib 图可以在 Agg 画布上调用 `figure_layout.audit_layout(figure)`。随后按论文里的显示尺寸打开实际导出件，检查图例遮挡、面板含义和灰度可辨性。

预先用实际发布时点和验证划分生成预测结果。告警版须用题意的触发规则，其他规则可按需求修改绘图和复算。若需统计区间、时序轨迹、插值切点或改变可行集合，按项目用已有工具补充合适的计算与图表。报告中注明实际使用的样本、输入、方法或独立推导。
