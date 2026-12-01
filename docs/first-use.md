# 第一次使用数学建模工作流

把含题目和附件的文件夹作为工作目录。里面即使已有一份 `math-modeling-workflow` 副本，题面、数据、笔记也可以先放在手边，交由模型盘点和整理。

## 1. 从工作目录启动

Skill 已被工具识别时，用这句话开始完整工作。

> 使用 `$math-modeling-workflow` 完成当前目录的赛题。从首次整理开始，持续求解、复验、出图和写稿，拿到按原题核验的交付文件再结束。

需要先看看目录和清单时，可改成“使用 `$math-modeling-workflow` 整理当前题包，整理好后给我项目入口、各问要求和缺件”。

如果工具没有自动发现子目录里的 Skill，让模型读取 `math-modeling-workflow/.agents/skills/math-modeling-workflow/SKILL.md` 后执行同样请求。其他工具也可以把整个 Skill 目录放到它支持的位置。一个目录里有多道题时，在请求里写明要做哪道。

## 2. 打开整理后的工作目录

例如，打开的文件夹里有工具包副本、`Problem A.pdf`、`原始附件/` 和一份往年题。模型核对题目和附件说明后，可以把当前题整理为下面的样子。

```text
我的比赛/
├── math-modeling-workflow/             工具包
├── 往年题.pdf                         原位置
└── modeling-project/                 以后打开这个目录
    ├── PROJECT_MEMORY.md             当前题、进度、待办
    ├── problem/
    │   ├── Problem A.pdf
    │   └── requirements.md           原题位置、资料索引、各问要求与交付
    └── data/
        └── raw/
            └── 原始附件/              保留字典、数据文件及相对路径
```

确认属于本题且可移动的散放材料归位。若一份数据已经被现有代码引用，模型会登记可用原路径，或按任务需要保留源文件并复制。两个 `data.csv` 内容相异时，先保留各自来源，再确认题目对应的版本。已有工作目录时沿用其结构。后续需要时再建立 `src/`、`results/` 和 `paper/`。

打开 `problem/requirements.md` 能看到要解答什么、从哪里取输入、要交什么以及怎样核验。特别看题末或当届规则是否要求信函、备忘录、附表或程序。缺件和有疑问的版本应写清影响了哪一问。回到项目时，模型会核对项目记忆和当前题的要求清单。可以继续打开外层目录并指明 `modeling-project/`。如果直接打开内层，确保所用工具能从相应的 Skills 路径读取技能。

例如，若题目要求提交选址表和一页建议函，可以这样登记。

| 题面位置 | 所需输入 | 应交成果 | 怎样核验 |
|---|---|---|---|
| 第 2 问，选一个能满足覆盖要求的站点 | 需求表、站点覆盖和预算 | 推荐站点和覆盖表 | 按推荐站点复算覆盖，核对预算 |
| 题末，向调度部门写一页建议函 | 推荐站点、成本和实施限制 | 一页建议函 | 建议、数字和调整条件能追到模型结果 |

## 3. 接着做题并查看交付

整题请求会从这份清单继续求解、做图、写稿和复验。进度记录在 `PROJECT_MEMORY.md`。终验通过后，打开模型给出的提交文件清单。继续被中断的会话时，可以说“读取 `PROJECT_MEMORY.md`，接着做到交付验收”。

命令行可以直接从首次混放目录启动。在工作流仓库根目录运行下面的命令，把路径换成你打开的目录。恢复时在相同目录重复命令。

```text
python harness/codex/run_loop.py --workspace "../我的比赛" --full
```

有几道题时可以加 `--problem "A题"`，用题号、题名或文件名定位。终验通过后，项目内 `delivery/default/DELIVERY.md` 会指向提交文件。 [Codex Harness 用法](../harness/codex/README.md)

## 4. 和队友用 GitHub 协作

从实际赛题目录建仓库或继续使用该题已有的仓库。即使 `modeling-project/` 放在工作流仓库里面，也先核对 Git 显示的根目录。如果返回外层路径，先在赛题目录建立独立仓库。上传时核对该题的 GitHub 仓库地址和暂存文件。 [赛题 Git 与 GitHub 协作](../.agents/skills/math-modeling-workflow/references/project-git.md)

需要了解模型怎样判定首次使用、处理移动冲突或留存交接，查看 Skill 内的操作说明。 [首次整理与项目接手](../.agents/skills/math-modeling-workflow/references/project-intake.md)
