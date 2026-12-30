# Item253 scope、errata 与新外延登记

状态：**QA-ONLY 规范落账；不授权/不执行 runtime、不签独立 QA、不改冻结 6dea75f2。** 机器文件为 `qa/m7_v21/item253_scope_errata.json`。本登记是对 Architecture Item253 最终裁定与 Architecture-QA joint addendum v1 的 QA 计划解释，不是对冻结合同的静默扩权，也不清除任何现有 runtime 违约。

权威输入：`C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-item253-qa-actor-addendum-evidence.md`，SHA-256 `38202cc0c4470459ab5cdb9dc166d0c0e2e680b2485865c8ca60c3dc60c229e7`；QA 原字节副本 `docs/qa/m7-v21/authority/item253-qa-actor-addendum-evidence.md`。joint addendum id：`ARCH-QA-ITEM253-JOINT-ADDENDUM-v1`。

## 1. Rollback-vs-consumption P1 文字缺陷

该项按 Architecture Item253 最终裁定与 A8 scope 解释，不修改 corrected freeze：

- 未 authored 的 consumption/journal 不得 rollback。
- rollback 只能在切换前（pre-switch）发生；必须保留 exact authored one-shot consumption。不得删除、释放、替换 journal、回滚 ledger 或借 rollback 重放。
- 一旦 `ACTIVE_SWITCHED`，rollback 禁止；`NOT_APPLICABLE_ROLLBACK` 禁用 rollback。
- 该解释适用于未来 QA 计划/证据判定；任何 runtime 若删除/释放 consumption 或切换后 rollback，仍是违约，不得以本 errata 或 6dea 背书。

## 2. H-MIG-002 完整 21-field public envelope（P2）

完整 21-field protected public result 是 **P2 可选扩展**，不是 A74 本身阻断项。它不能从 6dea 静默推导；未形成新契约前不得声称 runtime 已满足，也不得把该扩展的非阻断解释为任何 H-MIG-002 或迁移行为已经通过。

## 3. 全机 single pending

全机 single pending 不是 6dea 的保证，也不是已冻结能力。该事实本身不是额外 A74 blocker，但不能据此声称具备全机唯一 pending，或 waiver 既有违约。

## 4. 真正 backup manifest / durable verifier（P0）

真实 backup manifest 与 durable verifier 格式是完整 A74 的 P0 未闭合项，必须由 Owner/Architecture 给出新规范。私有常量/标签 `ADBFLOW_90C_V1_DURABLE_BACKUP_V1` 不是规范；需共同规范、独立 verifier/oracle 与独立 vectors。未批准前保持 OPEN，相关 A74 不得计 PASS。

## 5. A-KEY-011 proof-source / upgrade

6dea 没有正向 proof-source anchor/upgrade 路径。A-KEY-011 在现有契约下 **OPEN / fail-closed**，不得 WAIVE 或 PASS。Architecture/QA 可以另行提出新契约候选与独立 vectors/oracle；可信 backup/canonical policy 与 custody 资源由 Owner 决定。批准前 runtime 不得自创 norm，affected limited-scope 结果只能是 NOT_RUN / BLOCKED / PARTIAL。

## 6. QA actor enrollment rules

Architecture-QA joint addendum v1 提供缺失的 QA-only 入网规范；QA 已共同 ratify 并发布 actor enrollment schema/validator 1.1 与独立 T01–T15 oracle。此发布只闭合“规则与 QA-only verifier”，不闭合实际 Owner/QA Windows principal、非导出 CNG key、受保护 config root、registry generation、compiled pin final build、可调用 runtime ABI 或真实 OS/进程边界。TEST_ONLY fixture 永不视为 production enrollment。

## 7. External kill 边界

只有 Stage3 QA-only adapter 可启动 QA 自有一次性 candidate 子进程，记录 PID/退出状态，由 QA 从 OS 外部终止，再调用公开/声明 protected recovery ABI。仅 A74 `E-LOCK-010`、`D-FS-011` 允许此动作，evidence tag 固定为 `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY`。

该动作只证 process-death recovery 状态机，不是候选测试 hook/seam，不计 B14 模拟，也不计 C5；不证明 REAL_POWER_LOSS、REAL_WINDOWS_ENOSPC、磁盘 cache/flush、物理耐久、storage reorder 或内部微切点命中。若要求确定性内部微切点，未命中保持 NOT_RUN/BLOCKED，需新的 Owner 授权、隔离基础设施与契约。

## 8. 不变边界

- corrected freeze：commit `6dea75f225b86252130b02be914828727a85187a` / tree `51632f327fa57d524b8c77ea8644e310954906c1` / tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`，未修改。
- A74：PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0；未执行 runtime 测试。
- B14：DEFERRED_BY_OWNER/NOT_RUN；模拟批准撤回；无 fault/cutpoint/seam。
- C5：资源不可用、未测/未闭合；合计 19 未测。
- formal `independent_qa_signoff=PENDING_NOT_SIGNED`；无 all-93/full runtime/H0/product/release/certification/API37/device PASS；不继承 cfc。

本登记不构成 runtime 违约 waiver。任何 New Contract / Joint Addendum 的获批，仍需对最终 exact candidate/manifest/archives 单独 preflight；本文件不产生 READY 或 FINAL_READY_BOUND。
