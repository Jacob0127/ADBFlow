# AdbFlow M7 v2.1 runtime QA 准备交付报告

| 项 | 值 |
|---|---|
| 角色 / Item | workflow-qa-eng 独立 M7 v2.1 fake-root/runtime QA preparation，Item178 |
| 工作树 / 分支 | `C:/Users/admin38/orca/workspaces/AdbFlow/adbflow-v21-runtime-qa-178` / `qa/adbflow-v21-m7-runtime-qa-178` |
| 创建基线 | `d7440f3d1b28cd931f597900ced90587eb5b6e3f`，from QA branch `Xiaowei/adbflow-v21-runtime-qa` |
| 权威对象 | commit `5b650c9122ea00ec695f8596ef7fb967d375467a` / tree `0258de812450f0782a76f10add8bbe48f1eb0f79` |
| harness source bundle SHA-256 | `a7d8b2bccab414e3708f9775b5b88feb74cca8e720e67b9d999c137b7976ce42` |
| 代码/证据交付 commit | `637b2f5013d836c936c538a932860146a085ba82` |
| 当前产品结论 |`NOT_RUN` / 无 runtime PASS；不签 release、最终 G1/G2、认证或真机授权 |
| 边界 | 未运行 ADB/设备/网络、未接凭据、未访问真实安装根或真实 auth/authority-map.key；未读取 runtime 实现 worktree/code/开发者测试 |

本报告交付的是 QA 自有分支上的计划、矩阵、独立 oracle、未来 adapter seam、harness 和本地执行证据。runtime 候选和公开入口尚未交付，因此没有任何 matrix 条目标成产品 `PASS`。

## 1. 权威归档与来源

新 worktree 只从 exact freeze commit 以 `git cat-file blob` 原字节归档以下规范材料到 `docs/qa/m7-v21/authority/freeze-5b650c9122ea00ec695f8596ef7fb967d375467a/`：contract-v2.md、r1 memo、candidate review、contract_v2.json、contract_v2.schema.json、validate_contract_v2.py、render_contract_v2_doc.py；`SOURCE.json` 钉住原 authority path、Git blob、byte length 与 SHA-256。它们含合同自身的公开合成测试向量，是 spec 归档，不是 runtime 证据。归档 validator/renderer 未执行，也不是独立 oracle。

QA 设计另参考 v1.3 QA plan 的 §2.1 状态计数、§4.3 跨进程线性化、§4.5 纯本地处置、§6 证据格式；所有新 M7 期望来自 frozen contract/schema/memo 与公开合成向量，没有从 runtime 实现或开发者测试降低标准。

## 2. 交付文件

- 计划/矩阵/报告：`docs/qa/m7-v21/runtime-qa-plan.md`、`docs/qa/m7-v21/runtime-qa-matrix.md`、`docs/qa/m7-v21/runtime-qa-preparation-report.md`；规范源归档在 `docs/qa/m7-v21/authority/…`。
- 机器矩阵与证据 schema：`qa/m7_v21/matrix.json`、`qa/m7_v21/evidence.schema.json`；final 证据在 `docs/qa/m7-v21/evidence/harness-selftest.json`、`runtime-preparation.json`、`windows-preflight.json`。
- 独立计算与 fixture：`qa/m7_v21/oracle.py`、`qa/m7_v21/selftest.py`、`qa/m7_v21/render_docs.py`。
- harness 与 seam：`qa/m7_v21/harness.py`、`qa/m7_v21/runtime_adapter.py`、`qa/m7_v21/__init__.py`、`qa/m7_v21/README.md`。
- Windows 能力探针：`qa/m7_v21/windows_fs.py`、`qa/m7_v21/exclusive_holder.py`。
- 其他：`.gitignore` 仅增加 QA fake-root 临时目录忽略项。

## 3. 实际执行命令与结果

| 命令 | 实际 rc | 结果与范围 |
|---|---:|---|
| `py -3.14 -m compileall -q qa/m7_v21` | 0 | 标准库 Python 3.14 语法编译通过 |
| `py -3.14 -m qa.m7_v21.selftest` | 0 | 23 PASS / 0 FAIL；仅 `HARNESS_SELF_TEST` |
| `py -3.14 -m qa.m7_v21.harness --mode selftest --output docs/qa/m7-v21/evidence/harness-selftest.json` | 0 | 同一 23 项全部 PASS；schema 验证证据 |
| `py -3.14 -m qa.m7_v21.harness --mode runtime --output docs/qa/m7-v21/evidence/runtime-preparation.json` | 2 | 0 PASS / 0 FAIL / 90 NOT_RUN / 3 BLOCKED；未绑定 seam 的全矩阵记录 |
| `py -3.14 -m qa.m7_v21.harness --mode preflight --temp-root qa/m7_v21/.runtime-tmp --output docs/qa/m7-v21/evidence/windows-preflight.json` | 0 | 8 capability PASS / 1 BLOCKED / 清理成功；仅 Windows 环境预演 |
| `py -3.14 -m qa.m7_v21.harness --mode runtime --test D-FS-004 --output qa/m7_v21/.runtime-tmp/single-test-report.json` | 2 | 精确选 1 项，结果仅 1 条 D-FS-004 BLOCKED |
| `py -3.14 -m qa.m7_v21.render_docs` | 0 | 从 93 项 `matrix.json` 重新生成 125KB 可读矩阵 |

所有自测/预演证据都写 `product_runtime_pass=false`。runtime-preparation 报告的 rc=2 是预期未完成信号，不是产品 FAIL，也不是 PASS。没有执行 exact candidate archive，因此不能形成任何 runtime 签核。

## 4. oracle mutation 与独立控制

23 个 selftest 覆盖：冻结 HMAC/commitment/display 向量；错域/unsalted/错 key/错长度/错 canonical 的拒绝；真实 90c 255 字节与 SHA；pretty/timestamp 变更改变 raw；89 字节 raw 与 76 字节 canonical 不同 digest；RFC3339 精确微秒等价、1 微秒序、日历与 UTC 边界；UUID shape/version/variant 和“输出不证明熵”；冻结 JSON Schema legacy 正例与 missing/extra/UUID/version/time mutation；递归 items、nullable numeric/bool、if-then/else、oneOf/uniqueItems；公开 scanner 的 key hex/canonical/commitment 注入不回显秘密；合同相对路径；authority archive 逐成员 length/SHA；8 次 fact-ID collision 上限；全 cleanup tuple 矩阵及 tombstone-only 拒绝；matrix 93 项完整性/无 PASS；evidence schema 的 product PASS/missing/empty seed/status/extra mutation 拒绝。

Oracle 不把 candidate validator 当独立计算，不把 regex 当熵证明，也不把 selftest PASS 写成 runtime PASS。

## 5. 八域覆盖与当前项

| 域 | 数量 / P0,P1 | 关键覆盖 | 当前 |
|---|---|---|---|
| A 密钥与身份 | 12 / 11,1 | CSPRNG exact32、单 key 复用、create-if-absent、缺失/长度/ACL/link/ADS、commitment/备份/升级 journal/无 rotation | 12 NOT_RUN |
| B HMAC/provenance | 10 / 9,1 | 独立向量、域分离、全宽 ref、稳定性/跨安装、native trusted display、placeholder、公开 surface scanner、legacy 不提升 | 10 NOT_RUN |
| C fact ID/索引 | 9 / 8,1 | 真实多输出/source audit、禁派生、ACL index、8 次碰撞、角色绑定、跨域/并发/回滚不重用 | 9 NOT_RUN |
| D Windows FS | 11 / 10,1 | root-confined ACL、regular/no-link/ADS、用户路径、权限/句柄、TOCTOU、临时原子名、fake-root sentinel | 10 NOT_RUN，D-FS-004 BLOCKED |
| E 锁/epoch/并发 | 10 / 9,1 | canonical 锁、真实跨进程竞争、并发 provision/migration/dispose/bootstrap、缺 K 本地访问、多 actor barrier、stale lock | 10 NOT_RUN |
| F 持久化/崩溃 | 14 / 13,1 | raw-first、supplied journal pin、各 artifact 顺序、fsync/rename、short write、ENOSPC、kill、ambiguity、invalid input、幂等/rollback | 12 NOT_RUN，F-DUR-008/011 BLOCKED |
| G 真实 90c bootstrap | 12 / 11,1 | 255B serializer、版本分离、显式 actor/task、no-auto、唯一 registry/raw、故障前缀、resume/rollback、valid K 禁 bootstrap、canonical-free | 12 NOT_RUN |
| H dispose/迁移/时间/消费 | 15 / 14,1 | stored ref 无 K dispose、90c/dev2.0 migration、trust proof/backup/anchor/schema、RFC3339/UTC、append-only、public receipt、cleanup 矩阵、无 rotation | 15 NOT_RUN |

合计 93 项：P0 85、P1 8；current 90 `NOT_RUN / NEEDS_RUNTIME_SEAM`，3 `BLOCKED`。合同条款路径已逐条对照冻结 `contract_v2.json`，0 个悬空路径。

### 当前 BLOCKED 及最小条件

1. **D-FS-004，symlink/reparse no-follow runtime 变体**：真实 `os.symlink` 在当前 runner 报 WinError 1314；需给隔离 QA 账户启用 Windows Developer Mode 或 SeCreateSymbolicLinkPrivilege，并交付 runtime seam。junction、hardlink、ADS 已实际可创建/观测，不能替代 symlink 结论。
2. **F-DUR-008，ENOSPC/配额**：需获准的隔离 QA 小卷、配额或文件系统故障 harness，且不得在真实安装根填盘；还需 runtime fault/entry seam。
3. **F-DUR-011，真正掉电/存储乱序**：需授权隔离 VM 或可切断的 QA 假卷及 power-cut 观测能力；进程 kill 或合成 short write 不能冒充掉电。

其余 runtime 项当前 `NOT_RUN`，原因统一是 exact candidate 与可调用公共入口未交付；缺 capability 的项不能靠 mock 降级。

## 6. Windows 能力实际预演

在 `qa/m7_v21/.runtime-tmp` 下创建唯一 `m7qa-win-` 子根，真实执行后全部删除，证据仅留脱敏状态：

- PASS：regular O_EXCL + file fsync + os.replace；directory-handle FlushFileBuffers；protected current-user DACL + owner + child inheritance（icacls 限本 QA 目录、pwsh SDDL 只解析为布尔）；read-only 写拒；hardlink same file ID/st_nlink；junction mount-point tag 0xA0000003；NTFS ADS create/enumerate/read count=1；两个真实进程 no-share handle 竞争，第二个 CreateFileW 得到 WinError 32。
- BLOCKED：file symlink WinError 1314；没有静默 skip 为 PASS。
- 未尝试系统全局安全策略、真实安装 key/state、填盘或断电；这些保持第 5 节条件。

## 7. 未来 exact candidate 的最小公开 seam 与门禁

lead 需提供 exact clean integrated P0 完整 commit/tree/archive SHA，并证明它从 H0 叠加权威 v2.1 contract 与 BL01/02/03 集成变更。QA adapter 需得到实际 public entry/ABI/argv/env/envelope/exit、授权 fake-root 调用方式、真实 process/Popen spy、阶段/rename/fsync 观测、受保护 provisioning/dispose/migration/bootstrap/resume/rollback/trust entry 与 OS CSPRNG/锁/文件原语源码审查范围。具体 CLI 不由本准备猜。

adapter 的每个 PASS 要有 candidate_invoked、executed SHA/tree、真实 candidate rc 和外部 file-state 观测；symbolic seams 只是能力槽位。缺 fault/power/capability 则继续 BLOCKED。即使 future fake-root runtime 93/93 PASS，也只意味着授权 fake-root 范围通过；之后仍须从 H0 叠加权威契约和 BL01/02/03 集成产出新干净 integrated P0 SHA，由 QA 对 exact object 正式 G1/G2。当前不签任何产品 PASS、release、认证或最终 G1/G2。
