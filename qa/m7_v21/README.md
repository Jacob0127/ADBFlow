# AdbFlow M7 v2.1 独立 runtime QA harness

本目录仅含 workflow-qa-eng 自有 oracle、矩阵、fixture builder、Windows 能力预演和未绑定 runtime adapter 的 harness。它不导入候选 runtime，也没有把任何静态期望或 oracle selftest 计作产品通过。

## 当前结论

- 权威对象：commit `5b650c9122ea00ec695f8596ef7fb967d375467a`，tree `0258de812450f0782a76f10add8bbe48f1eb0f79`，contract `adbflow-phase1-v2-hardened-r1` / schema `2.1`。
- runtime 候选与公开入口尚未交付，93 项矩阵结果只有 `NOT_RUN` 与 `BLOCKED`；`product_runtime_pass=false`。
- `HARNESS_SELF_TEST` 证明独立 oracle 命中冻结向量并拒绝 mutation；它不触实现。
- `HARNESS_ENVIRONMENT_PREFLIGHT` 只在 QA 自有 Windows 临时根测试 OS 能力；symlink 因 WinError 1314 保持 `BLOCKED`。

## 命令

```powershell
py -3.14 -m qa.m7_v21.selftest
py -3.14 -m qa.m7_v21.harness --mode selftest --output docs/qa/m7-v21/evidence/harness-selftest.json
py -3.14 -m qa.m7_v21.harness --mode runtime --output docs/qa/m7-v21/evidence/runtime-preparation.json
py -3.14 -m qa.m7_v21.harness --mode preflight --temp-root qa/m7_v21/.runtime-tmp --output docs/qa/m7-v21/evidence/windows-preflight.json
py -3.14 -m qa.m7_v21.harness --mode runtime --test D-FS-004 --output qa/m7_v21/.runtime-tmp/single.json
```

`--mode runtime` 的退出码：0 仅当所有选中项为 runtime `PASS`；1 有 `FAIL`；2 有 `BLOCKED` 且无 `FAIL`；3 只有 `NOT_RUN`；4 是调用或证据契约错误。`BLOCKED` 与 `NOT_RUN` 永不计作通过。

## oracle 与自测

`oracle.py` 仅用 Python 3.14 标准库独立实现：

- SHA-256 canonical device key、HMAC-SHA-256 device_ref/key commitment/keyed identity domain。
- 合成 K 只来自公开测试向量、固定 QA 字节或 `secrets.token_bytes(32)` 的一次性测试用途。
- UUIDv4 形状/version/variant 检查、真实输出去重摘要与明确的“输出不证明熵”限制。
- 严格 RFC3339：Z/z、合法 offset、1–6 位小数秒、精确 UTC 微秒、0001/9999 边界受控拒绝。
- 关闭 schema 子集验证器：ref、类型、严格 bool/int、递归 items、required/additionalProperties、条件、组合与 date-time。
- 90c IntentStore 六字段 compact ASCII sorted JSON + LF builder；冻结向量为 255 字节，SHA-256 `f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f`。
- JSON V1 原始字节、fact ID 8 次碰撞上限模型、cleanup phase/output 矩阵、公开 surface 多编码秘密扫描器。
- Windows ACL、目录与文件 fsync、O_EXCL/rename、hardlink、junction、ADS、只读和真实跨进程 no-share handle 探针。

mutation selftest 只证明 QA oracle/harness 能识别对应错误，不证明 runtime 正确。冻结归档中的 validator/renderer 仅作规范来源保存，harness 不将其作为独立 oracle 运行。

## future adapter seam

未绑定默认实现是 `UnboundRuntimeAdapter`。它只返回 `NEEDS_RUNTIME_SEAM`，绝不构造 PASS。候选交付后，只在 QA 分支新增 `qa/m7_v21/adapters/<name>.py`，提供 factory 与：

```python
class Adapter:
    def describe(self): ...  # candidate_sha/tree、bound_public_entries、supported_seams
    def invoke(self, context): ...  # 调真实 candidate；返回 status、rc、actual、attestation
```

调用：

```powershell
py -3.14 -m qa.m7_v21.harness --mode runtime --candidate-root <exact-archive-root> --candidate-sha <full40> --candidate-tree <full40> --temp-root <authorized-QA-temp-parent> --adapter qa.m7_v21.adapters.<name>:create --test A-KEY-001 --output <report.json>
```

adapter 必须把真实 runtime 进程运行在 harness 新建的 `m7qa-runtime-…` 空根，并声明全部所需 symbolic seams。任何 `PASS` 还必须带回 candidate_invoked、executed_candidate_sha/tree 与 candidate_rc attestation；harness 不自行把 adapter 返回的期望值当证据。禁止用 mock、同进程假锁、候选内 validator 或复制输出代替真实 runtime/filestate。

公开入口绑定最小证据见 `../../docs/qa/m7-v21/runtime-qa-plan.md`：精确 candidate commit/tree/archive hash、实际公共入口与调用参数、返回/envelope 和 exit 语义、授权 fake-root 选择、secret-safe 观测、允许的子进程生命期/信号控制、OS fault 或 crash 控制能力。symbolic seam 只是 adapter 槽位，不是推测的 CLI 命令名。

## 证据

`evidence.schema.json` 约束每份报告的 authority、harness SHA、candidate SHA/tree、命令、seed、rc、状态、期望、脱敏 actual、耗时与计数。runtime 报告始终写 `product_runtime_pass=false`，因为 fake-root runtime QA 不等于 release/product/certification 结论。字节证据只存长度与 SHA；禁用字段和 Windows 绝对路径会被脱敏。
