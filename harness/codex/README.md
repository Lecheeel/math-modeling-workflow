# 可选 Codex Harness

需要 Python 3.10+、可运行且已登录或配置凭据的 Codex CLI，以及本仓库的技能目录。命令从本仓库根目录运行。

## 首次使用到交付

把 `--workspace` 指向含原题、附件和已有材料的目录。运行会先核对当前题，在需要时整理混放材料，再按原题验收。 [第一次使用教程](../../docs/first-use.md)

```text
python harness/codex/run_loop.py --workspace "../我的比赛" --full
```

`--full` 直接使用原题和附件启动。多题同目录时，可补 `--problem "A题"`，也可用题名或文件名。相同 `--workspace` 和 `--name` 重复运行可从已保存的阶段继续。换题或更换原题版本时用新的 `--name`。到轮次上限时，可用例如 `--max-rounds 8` 增加累计预算。终验通过后，项目内的 `delivery/<name>/DELIVERY.md` 指向提交文件和支撑材料。运行状态和候选仍在命令所用目录的 `.modeling-loop/<name>/`。如需上传题目，在交付后从独立的赛题仓库进行 Git 操作。 [赛题 Git 与 GitHub 协作](../../.agents/skills/math-modeling-workflow/references/project-git.md)

## 指定范围的运行

已有 UTF-8 `brief.md` 时可指定要做的一问、论文复核或单图，并写明数据、交付和验收。使用 `--resume` 也可恢复已存在的任一模式。

```text
python harness/codex/run_loop.py --workspace ../practice --brief ../practice/brief.md
python harness/codex/run_loop.py --workspace ../practice --resume --max-rounds 6
```

## 候选和复验

整题模式先由可写会话接手材料。计划在只读会话拟定验收。每轮用可写会话生成候选，再用只读会话按相同条件复验。开发通过后，再用只读会话检查冻结的候选和必要的终验证据。整题模式只打包审核通过并列入清单的文件。脚本保留候选及其文件哈希、复验记录和项目记忆，普通可修问题进入下一轮。真实盲测的访问隔离由数据保管方配置。 [通用迭代规则](../../.agents/skills/math-modeling-workflow/references/iteration.md) · [Codex CLI](https://github.com/openai/codex)

- `--name` 对应 `.modeling-loop/<name>/`，默认 `default`。同名续跑读取 `state.json` 内的原始简述、计划和候选。发生换题或验收标准变化时，用新名字开启。
- `--max-rounds` 是累计开发复验轮数，默认 4。连续两轮无更好候选时结束本次运行。 `--timeout-seconds` 默认 1800，按单次 Codex 调用计。
- `--web-search auto` 提供检索能力，由模型判断需不需要。优先用已配置的 `web_search` MCP，必要时用可用的后备渠道。 `--web-search off` 关闭 Codex 内置 Web Search 和名为 `web_search` 的 MCP 入口。续跑沿用上次取值，也可显式指定。
- 项目根目录的 `PROJECT_MEMORY.md` 为每个命名运行保留自己的摘要区，手写区可继续维护。最终保留证据的结果留在终验报告中。把运行记录和项目记忆按实际任务的共享范围管理。
- 原命令 `python .agents/skills/math-modeling-workflow/scripts/run_loop.py` 在完整仓库中转到当前入口。旧运行目录无需迁移。

| 状态 | 含义 |
|---|---|
| `complete` | 开发和终验通过。整题模式查看项目内的交付清单，其余模式查看 `accepted` 指向的候选 |
| `blocked` | 等待必要的输入、外部复核或参赛队独立工作 |
| `stalled` 或 `round_limit` | 保留已有较好候选和待查问题 |
| `final_unverified` | 打开保留证据后终验未通过。继续开发需要新的独立终验 |
| `error` | 配置、调用、结构化输出或文件核验异常。查相应日志 |
| `interrupted` | 已保存可续跑进度 |

退出码 0 表示通过，1 表示有未通过或待处理项，2 表示配置或运行错误，130 表示中断。需要检查单项能力时可直接在支持 Agent Skills 的会话中使用对应技能。
