# 研究项目的 Skill 版本

[English](project-versions.md) · [命令入口](../scripts/verymath.py) · [依赖](../scripts/requirements-versions.txt)

在 MathTool 仓库根目录运行以下命令。需要 Python 3.10 以上版本和 Git。每个方法仓库保留完整 Git 历史，研究项目使用另一个目录。下面的示例只读本机仓库，除安装依赖外不需要联网。请使用自己管理的 Python 环境。试用程序按当前环境的 PATH 查找命令。

```bash
python3 -m pip install -r scripts/requirements-versions.txt
VM=scripts/verymath.py
PROJECT=../Cycles
READING=../AI4Math-Paper-Reading
python3 "$VM" plan --project "$PROJECT" --repo "$READING" --skill research-primer --allow-preview
```

项目目录须已存在。计划输出 `plan` 文件位置、版本变化、关联任务、变更路径、依赖、检查项和结果影响。把返回的路径赋给 `PLAN`。可重复指定 `--repo` 和 `--skill`。在已有项目里省略方法时，只查看所给仓库中已选的包。检查上游时加 `--upstream`，每个仓库只查询一次。默认使用本地 HEAD。也可用 `--ref` 选择 Git 提交，并用 `--version` 核对单个包的版本。未明确选择预览版时只接受稳定通道。清单中的预览编号表示开发状态。

## 试用与采用

每条命令都在经核对的同一提交上创建独立的可写副本。结束时核对提交和已跟踪文件，保留输出摘要、耗时及指定数值，清理本次试用的目录。共享版本目录始终只读。研究产物请在自己的课题目录中另行保存。

```bash
python3 "$VM" stage --project "$PROJECT" --plan "$PLAN" --repo "$READING"
python3 "$VM" test --project "$PROJECT" --plan "$PLAN" --run-declared
python3 "$VM" apply --project "$PROJECT" --plan "$PLAN" --approve
python3 "$VM" start --project "$PROJECT" --task limits
python3 "$VM" status --project "$PROJECT" --task limits
```

先阅读候选包的检查指令及其代码，再决定是否执行 `--run-declared`。命令使用本机权限，目录只读不能提供进程隔离。工具不会自行安装运行依赖、启用收费服务或启动模型。试用命令本身的网络、文件和算力使用由使用者检查。未执行的方法会单列，只有明确使用 `--accept-unverified` 才能带着该限制采用。变更涉及协议、未知影响、数学结论、删除、路径迁移或不兼容接口时，先复核旧结果和受影响任务，再用 `--ack-impact` 确认。任务不会随项目切换。

在使用 `--check 方法 "命令和参数"` 自选算例时，命令从候选仓库根目录运行。使用 `--compare` 在旧副本也运行同一命令，比较输出摘要与耗时。只比较前后都支持的调用。以下示例要求计划中已有 `osqp-solver`，运行环境具有该包的依赖。

```bash
python3 "$VM" test --project "$PROJECT" --plan "$PLAN" --compare \
  --check osqp-solver 'python skills/osqp-solver/scripts/solve_qp.py skills/osqp-solver/references/feasible-example.json' \
  --expect osqp-solver '["statistics","objective"]' 1.88 1e-9 0 \
  --expect osqp-solver '["solution","x",0]' 0.3 1e-9 0
```

每项 `--expect` 依次指定方法、JSON 字段与数组下标、期望值、绝对容差和相对容差。使用精确有理数检查 |结果−期望| ≤ 绝对容差 + 相对容差 × |期望|。输出摘要还可能受计时影响。通过一项数值检查只能说明该算例达到了指定要求。使用 `--runtime` 附上允许分享的 JSON，按需记录 `interpreter`、`libraries`、`solver`、`toolchain`、`model`、`seeds`、`data_revision`、`evaluation`、`tolerance` 和 `evidence`。避免提交机器路径、访问凭据或受限数据。环境与原始输入需要另外保存。

## 固定、恢复与离线使用

项目根目录的 `verymath.lock.json` 记录提交、方法目录、递归依赖、检查程序、实际配置和已执行的检查。`.verymath/history/` 保存历次选择，`.verymath/tasks/<id>/verymath.lock.json` 固定一个任务。团队可将这些文件纳入私有 Git 仓库。`.verymath/plans/`、`.verymath/trials/` 和 `.verymath/write.guard` 仅供本机管理。不要手改记录。旧版单任务目录可继续传给 `check_skill_version.py --task-dir`，旧格式与项目记录分别保留。

缓存默认在 `~/.cache/verymath/<仓库>/<提交>/`。可设置 `VERYMATH_CACHE`。使用 `status` 给出的入口路径，或在 Co-Math 中运行 `co-math skill-source locate --project "$PROJECT" --task limits --skill research-primer`。缺少副本时按原提交恢复。

```bash
python3 "$VM" restore --project "$PROJECT" --task limits --repo "$READING"
python3 "$VM" status --project "$PROJECT" --revision "$REVISION"
python3 "$VM" plan --project "$PROJECT" --history "$REVISION"
```

`REVISION` 使用项目历史中保存的完整修订号。查看和恢复历史副本不会改变项目选择。要让后续研究采用该历史版本，按新计划重新试用和确认。离线可以核对已保存的文件。指定 `--fetch` 且未给出本机来源时，才会从对应公开仓库请求缺失的 Git 对象。缺失对象不会被其他版本替代。若已有缓存损坏，先选另一个空缓存位置再恢复。共享副本只读，每次使用重新核验。并发采用时以原修订号为准，过期计划必须重建。跨设备共享时应在合并前基于最新共同版本重做检查。

## 保留本地改动

版本选择会拒绝直接使用有改动的工作目录。下面的命令先列出相对 HEAD 有变化的已跟踪文件，未跟踪文件只有逐个使用 `--include` 指定才会加入。忽略项、外部链接和未解决的合并冲突不能加入。保存的是磁盘上的完整文件内容。若同一文件的暂存版本与磁盘版本不同，原暂存区保持原状。

```bash
python3 "$VM" snapshot --repo "$READING" --destination ../reading-local
python3 "$VM" snapshot --repo "$READING" --destination ../reading-local --approve-tree "$TREE"
```

核对首次返回的文件和内容后，将其 `tree` 赋给 `TREE`。两次使用相同的 `--include` 参数。保存时使用本地 Git 身份创建独立快照。把新目录作为 `--repo` 输入，按预览版本试用。快照保留原提交号，通道为 `local`。请自行保管整个快照目录及其 Git 对象，恢复时需提供该来源。原仓库的远端不含这些本地更改。

## 发布与回归检查

公共检查程序以 MathTool 的 `scripts/check_skill_version.py` 为维护来源。九个方法仓库与 Co-Math 分别保存固定副本。修改后对每个仓库运行 `python3 scripts/check_skill_version.py --validate`，再在 MathTool 中运行 `python3 scripts/verify_release_set.py --repos-root ..`。后者要求十个完整仓库在同一父目录下，逐一比对检查程序摘要、公开 ID 和依赖，并重放 2026 年 12 月 21 日的九次扩充。

发布时保持稳定 ID。名称迁移用 `aliases` 与 `migration` 记录。文档修正、兼容扩展、不兼容修改分别更新修订号、次版本号和主版本号。0.x 期间逐项说明兼容范围。输入输出、单位、假设、默认模型、停止规则与验证要求都属于公开接口。使用 `result_impact` 单独说明结果影响。若涉及数学结论，在 `change` 记录受影响版本、旧判断、修正判断和复算范围。仅目录变化默认保留原提交，明确要求重新固定才使用 `--repin`。发布前在对应仓库检查 `python3 scripts/check_skill_version.py --report --base main --summary` 及实际案例结果。
