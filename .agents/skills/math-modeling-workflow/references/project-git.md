# 赛题 Git 与 GitHub 协作

需要版本管理或协作时，在赛题自己的 Git 根和 GitHub 仓库操作。工具包可以作为同级目录或安装到会话支持的技能路径。首次整理和建模交付都可在本地完成。有 Git 协作或上传需求时再走下列步骤。

1. **确认赛题根。** 从原题、要求清单、项目记忆和 `DELIVERY.md` 定位对应项目。执行 `git -C "<项目根>" rev-parse --show-toplevel`。返回路径须与项目根相同。返回的是父仓库时，可在授权范围内使用已有的正确赛题仓库，或在已选赛题目录执行 `git init`。若当前目录同时是工作流本体，先把本题整理到独立目录。保留已有项目历史和引用。
2. **选要共享的文件。** 打开交付清单和当前 Git 状态。按用户的共享范围挑选可复算的代码、说明、必要的可共享输入和指定成果。逐路径暂存，在提交前用 `git -C "<项目根>" diff --cached --name-status` 检查暂存清单。工具包副本、运行缓存、临时稿、凭据和受限数据留在本地。暂存有其他工作时，先辨清归属，保留其状态。
3. **确认远端再推送。** 从用户指定的地址或已明确用于本题的仓库取得 GitHub `所有者/仓库`。用 `git -C "<项目根>" remote get-url --push --all <远端名>` 核对全部实际推送地址。核对仓库的可见性和材料的可共享范围。`Lecheeel/math-modeling-workflow` 及其维护副本用于发布工作流更新。用户已授权新建赛题仓库时，在该题目录和用户确认的 GitHub 归属下建立。目标有歧义时，先准备可分享的本地成果，再确认必要的仓库地址或可见性。
4. **完成授权范围内的 Git 操作。** 让暂存、提交和推送命令都以 `git -C "<项目根>"` 为起点，并在推送时明确远端和分支。推完核对目标仓库、分支和提交号。持续协作时可在项目记忆记录本题的已验证仓库和分支。

例如，工具包克隆在外层，`modeling-project/` 在其下。若在子目录检查时返回工具包路径，先在赛题项目中初始化独立 Git，再核对。可在工作流仓库根运行只读检查工具，Windows 路径含空格时保留引号。第一条检查本地边界，第二条同时校验标准 GitHub 推送地址。将目录、远端名和仓库名换成实际值。其他远端形式按同一口径核对实际目的地。

```text
python .agents/skills/math-modeling-workflow/scripts/check_project_git.py "modeling-project"
python .agents/skills/math-modeling-workflow/scripts/check_project_git.py "modeling-project" --remote origin --expected "team/problem-a"
```

检查通过后仍要逐项核对暂存清单。以浏览器上传或 GitHub API 提交时，按同一规则核对目标仓库和实际选中的文件。
