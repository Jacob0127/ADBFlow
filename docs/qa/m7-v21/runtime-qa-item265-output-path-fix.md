# Item265 — QA-only gate/preflight output_path 修复报告

日期：2026-12-30。结论：**已修复 QA 自有工具的 output_path 发布缺陷并通过路径、gate/preflight、schema/harness 回归；仅影响 QA 工具，不改 candidate/runtime/冻结6dea/官方交付/架构草案，不构成 candidate norm、runtime/A74 或产品 PASS。**

## 1. 准确位置与旧行为

- 引入提交：QA 历史提交 7acf5da（Item249）；本次起点/旧证据对象：6c2a0f5651d60b24b2c372e54fe9ffe5f7ea5512。
- 旧缺陷源：qa/m7_v21/item249_gate.py:471-477，函数 qa.m7_v21.item249_gate.preflight_v2；调用方是 qa/m7_v21/runtime_candidate_delivery.py:preflight_manifest 的透传链。
- 旧顺序：target = Path(output_path).resolve(); temp_target = target.with_name('.' + target.name + '.tmp'); temp_target.write_text(record); target.replace(temp_target)。
- Path.replace 是“源路径搬走并覆盖目标”，不是字符串替换。旧代码把 target 当源、temp_target 当目标，方向完全相反。
- 隔离的纯 QA fixture 复现：目标不存在时，target.replace(temp_target) 抛 FileNotFoundError，而 .tmp 留有新记录；目标已存在时，旧目标被搬到 .tmp 并覆盖刚写的新记录，正式 target 消失。因此旧 output_path 模式不能作为 gate 发布成功证据，严重时会让既有目标消失或留下错误字节。
- 旧式 str.replace 的无锚点风险也独立复现：临时根文本是 sibling 路径前缀时会改写 sibling 目录；替换临时根 basename token 时会改坏目标名/suffix。新实现完全不用字符串替换映射。

## 2. 修复与调用方

新增 QA-only 模块 qa/m7_v21/qa_output_paths.py：

- resolve_contained_output_path：显式绝对 output_root 必须存在；规范化绝对路径，Windows 用 os.path.normcase + os.path.commonpath 按路径组件检查包含关系。相对 target 仅在指定 root 下解释。支持 root trailing separator、重复分隔符、正反斜杠与 Windows 大小写等价；拒绝 root 自身、target 尾部文件分隔符、任何 .. 父组件、绝对 escape、prefix-collision sibling、不同 drive/UNC/device、NUL、ADS、现有目录目标和任一已存在的 symlink/junction/reparse 组件。
- map_temp_target_to_output_root：仅当 target 真正位于显式 temp_root 内时，计算组件相对路径再映射到 output_root；不会改 root token、sibling 名称或 basename。temp root 自身、.. 与 prefix-collision sibling 均拒绝。
- ensure_disjoint_from_protected_roots：QA output root 与 repo/delivery/manifest 所在受保护根不得相同、包含或被包含，避免把 candidate 或官方交付材料作为输出根。
- atomic_write_text / atomic_write_json：用 tempfile.mkstemp 在目标父目录独占创建随机 staging 文件，再次验证 containment，写入、flush、fsync，最后 os.replace(staging, target)。不再使用固定 .target.tmp 或反向 Path.replace。异常清理 staging。
- 明确静态限制：lstat/reparse 检查可拒绝当前可见的 symlink/junction/reparse，但无法消除拥有并发写权限的攻击者在检查与替换之间的 TOCTOU。QA output root 仍须是可信、QA-owned 的 evidence/temporary root；本修复不声称 OS race-free 保证。

调用方更新：

- qa/m7_v21/item249_gate.py:preflight_v2 新增 output_root 参数；output_path 非空时缺 output_root 直接拒绝，随后以 QOP.ensure_disjoint_from_protected_roots(repo, delivery, manifest parent) 与 QOP.atomic_write_json 发布。record 的 schema/semantics 未改。
- qa/m7_v21/runtime_candidate_delivery.py:preflight_manifest 新增并透传 output_root；无 output_path 的既有调用保持兼容，不产生文件。
- 新测试只调用 QA-only synthetic fixture；未调用 runtime/candidate/网络/真实密钥。

## 3. 路径与发布负正矩阵

证据 docs/qa/m7-v21/evidence/item265-output-path-selftest.json，实际 11/11 PASS、49 个实际执行的 condition checks（工具记为 assertions）、rc=0：

| Test ID 简写 | 覆盖 | 实际结果 |
|---|---|---|
| PATH-01 OLD-REVERSE | 旧 target.replace(temp_target)：目标存在/缺失 | PASS：复现旧目标消失、新记录被覆盖、缺失目标异常 |
| PATH-02 OLD-STRING | 无锚点 str.replace prefix sibling/name token | PASS：复现目录和 basename/suffix 被错误改写 |
| PATH-03 RELATIVE-NORMALIZED | root 内相对路径、重复分隔符、混合斜杠、root trailing | PASS：相对映射到正确 root，规范化正确 |
| PATH-04 ABSOLUTE-CASE | root 内绝对路径、Windows 大小写 | PASS：树内绝对路径和等价大小写被接受 |
| PATH-05 ESCAPE | ..、root 自身、尾分隔符、NUL、ADS、目录目标 | PASS：全部安全拒绝，无发布 |
| PATH-06 DRIVE-UNC | 不同 drive、drive-relative、UNC/device | PASS：全部拒绝 |
| PATH-07 REAL-JUNCTION-SYMLINK | 在 disposable QA root 创建真实 reparse | PASS：真实 NTFS junction 被识别并拒绝，outside sentinel 未写；本环境 symlink 创建返回 WinError 1314，明确记录为 BLOCKED 能力，不伪称 symlink PASS |
| PATH-08 TEMP-ROOT-MAPPING | relative/absolute temp target、name token、prefix/sibling/.. | PASS：仅组件相对映射，保留合法 basename 文本，逃逸拒绝 |
| PATH-09 ATOMIC-PROTECTED | 现有输出替换、staging 清理、protected overlap | PASS：os.replace 发布正确记录、无 staging 残片；candidate/architecture synthetic sentinel 字节未变 |
| PATH-10 HISTORICAL-SOURCE | 只读旧 QA Git 对象 | PASS：旧对象精确定位一次反向 replace |
| PATH-11 CURRENT-GATE-WRAPPER | 当前源码静态核对 | PASS：旧表达式已不存在；gate 使用 output_root/atomic helper，wrapper 透传 |

gate/preflight 集成证据 docs/qa/m7-v21/evidence/item265-runtime-delivery-and-preflight-selftest.json：runtime_delivery_selftest 实测 59/59 PASS、rc=0。新增 QA-ITEM265-ST-059-PREFLIGHT-OUTPUT-SAFE-ATOMIC-QA-ROOT 用现有 QA-only Stage1 synthetic fixture 调用 preflight_manifest(output_path, output_root)，记录仍为 PRELIMINARY_ABI_ONLY / NOT_READY / NOT_BOUND，证明文件原子发布、内容回读一致、无 staging 残留；同时证明缺 output_root 以及 output_root 落在 candidate/delivery root 内均被拒且无输出文件。

## 4. 实际回归与 rc

- py_compile：qa_output_paths.py、qa_output_paths_selftest.py、item249_gate.py、runtime_candidate_delivery.py、runtime_delivery_selftest.py，rc=0。
- qa.m7_v21.qa_output_paths_selftest：11/11 PASS、49 个实际执行的 condition checks（工具记为 assertions）、rc=0，新 evidence 如上。
- qa.m7_v21.runtime_delivery_selftest：59/59 PASS、rc=0，新 evidence 如上；旧 58 项及命令、schema 检查保持，新增第 59 项只涉及 QA 输出路径。
- qa.m7_v21.selftest：23/23 PASS、rc=0。
- qa.m7_v21.item253_selftest：15/15 PASS、rc=0。
- qa.m7_v21.owner_final_status_selftest：28/28 PASS、rc=0。
- qa.m7_v21.resource_selftest：21/21 PASS、rc=0。
- qa.m7_v21.harness --mode selftest：PASS 23 / FAIL 0 / BLOCKED 0 / NOT_RUN 0、rc=0。
- qa.m7_v21.render_docs / git diff --check：rc=0，见最终提交检查。

## 5. 历史输出影响与重跑边界

- 全仓 QA/docs 源码/文档检索仅发现：Item262 的 adefb768 report/evidence 明确记录旧缺陷且该轮调用 preflight_v2 时未传 output_path；旧 QA 证据 builder 自己序列化返回 record。未发现任何已提交的 QA gate/preflight 证据曾通过旧 output_path 分支发布文件。
- 因此过去无 output_path 的 returned-record 检查不受文件改名分支影响；历史 preliminary 结论仍只按各自原始证据/范围保留，不重写、不追溯升级。任何曾给旧 preflight_v2 传 output_path 的临时调用都没有可采信的目标文件，必须作废重跑；当前仓库未发现需保留的此类正式结果。
- 修复后仅重新生成新的 Item265 path/evidence/status 与 59 项 runtime-delivery evidence；未覆盖 Item252/253/254/255/256/262 旧报告或证据。未来 gate/preflight 出文件只可使用本 HEAD 的 output_root + atomic helper。
- 影响范围仅 QA 自有输出路径工具、wrapper 透传、QA测试/计划/状态/报告。冻结 6dea/tag、candidate/runtime、官方交付、架构草案、A74/B/C/seams 均未修改或执行。

## 6. 当前状态

本次修复不改变 Item256/Owner 资源边界或 runtime 结论：A74 0 执行/0 PASS/74 NOT_RUN/UNVERIFIED；B14 deferred/NOT_RUN 无 seams；C5 blocked；共 19 未测；总 93 PASS 0/NOT_RUN 88/BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED。无 READY_BOUND、all-93、runtime/full/H0/product/release/认证/API37/设备 PASS，cfc 不继承，无 push。
