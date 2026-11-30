# 插图、引用与成稿

先确定图片在正文回答的问题及放置尺寸。从结果目录导入已校验的图，保留原始生成命令或可编辑源。图注要写出对象、范围、单位、对照及特殊编码。正文在提出结论处按编号引用并解读图中的差异。

## LaTeX

折线图和示意图可用矢量 PDF。照片或栅格图按目标宽度选择 PNG 或 JPEG。将路径替换为论文目录中的真实输出，并用项目既有模板编译。文档导言区需加载 `graphicx`。

```latex
As shown in Figure~\ref{fig:decision}, the preferred site depends on the weight.
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.78\linewidth]{figures/decision.pdf}
  \caption{Weighted coverage for two feasible sites across the evaluated demand weights.}
  \label{fig:decision}
\end{figure}
```

## Typst

SVG 适合统计图和方法图。检查字体可用性。使用 PDF 或其他格式时，核对所用 Typst 版本和目标输出的支持情况。 [图像文档](https://typst.app/docs/reference/visualize/image/)

```typst
The preferred site depends on the weight, as shown in @fig-decision.

#figure(
  image("figures/decision.svg", width: 78%),
  caption: [Weighted coverage for two feasible sites across the evaluated demand weights.],
) <fig-decision>
```

## 以提交稿为准

- 编译或导出实际版本，检查日志和 PDF 中的未定义引用、图字号、裁切、空白及图注跨页。图注和正文的图号都应可定位。
- 按预期尺寸看每张关键图。检查标注、图例、配色、刻度、正负号和嵌入后可读性，复核图与正文使用同一源结果。题面指定的图、附件或信函也从提交文件打开核对。
