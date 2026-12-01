# C 题的图表复盘

这份赛后复盘用于检视从观察到结论的图表选择。完整原始资料说明、论文与图源见独立案例。 [独立案例仓库](https://github.com/Lecheeel/apmcm-2026-problem-c/tree/c3cc28f336a99ccb17a84828607cb3f9a3fef423)

| 案例里的做法 | 可以迁移的判断 |
|---|---|
| 图 2 用同一时间轴比较三段原始 WAV 的波形和声谱。标注稳定谐波、调制条带和密集频带 | 原始材料含形态信息时，让读者先看到特征从哪里来。图中每类只展示一段，声谱按各段峰值归一化，适合比较形态。 [图 2](https://github.com/Lecheeel/apmcm-2026-problem-c/blob/c3cc28f336a99ccb17a84828607cb3f9a3fef423/report/figures/audio_examples.pdf) |
| 图 3 从 Data01 画 108 次记录的点和箱线。第二基频只在双声类有观测，脉冲率的覆盖随组别改变 | 原始观测有助于判断哪些组可比、哪里存在空白。保留各组样本量和测量覆盖，图中注明空组的含义。 [图 3](https://github.com/Lecheeel/apmcm-2026-problem-c/blob/c3cc28f336a99ccb17a84828607cb3f9a3fef423/report/figures/features.pdf) |
| 图 4 上半部用企鹅侧视剪影、海面和带类型的箭头说明发声、接收、距离、可能反射和掩蔽。下半部给保真度曲线与阈值 | 从原始资料简化场景时，先选与模型有关的角色、方向和边界，再把同一个量接到结果。企鹅绘制和传播关系可在图源复查。上半部是非比例示意，下半部阈值交点来自模型。 [图 4](https://github.com/Lecheeel/apmcm-2026-problem-c/blob/c3cc28f336a99ccb17a84828607cb3f9a3fef423/report/figures/sea_paths.pdf) · [绘图源](https://github.com/Lecheeel/apmcm-2026-problem-c/blob/c3cc28f336a99ccb17a84828607cb3f9a3fef423/src/figures.py) |
| 图 6 左边给成对播放数据的观测频率，右边给统一参考条件下的调整差值及区间 | 可以把原始观察和模型结果相邻放置，分别写明分母、参照和不确定性。 [图 6](https://github.com/Lecheeel/apmcm-2026-problem-c/blob/c3cc28f336a99ccb17a84828607cb3f9a3fef423/report/figures/playback.pdf) |

这题适合画传播示意，因为读者需要理解距离和路径。题目只需给出可行方案、精确阈值或数值对照时，可用主图或表直接回答。 [通用图表规划](../../.agents/skills/math-modeling-figures/references/visual-planning.md)

用 Zenodo v1 的 Data01 可试跑通用绘图脚本。以下从工作流仓库根运行，把 CSV 路径替换为下载位置。第二基频的有效数和总数应为平直型 0/44、调制型 0/40、双声型 24/24。 [原始数据](https://doi.org/10.5281/zenodo.21376649)

```text
python .agents/skills/math-modeling-figures/scripts/plot_evidence.py observations "Data01_AfricanPenguins_seasurface_calls_acoustics.csv" --group CallType --value F02 --missing NA --group-label flat=Flat --group-label mod=Modulated --group-label "tv=Two-voice" --value-label "Second fundamental" --unit Hz --output-dir figures --format pdf png --audit-layout
```
