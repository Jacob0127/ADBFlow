# Item256：Owner Item255/256 决定落账与 R3 A-KEY-011 草案 v0.1 QA 独立反馈状态

| 项 | 值 |
|---|---|
| 状态 | **ITEM255_256_OWNER_DECISIONS_AND_R3_DRAFT_QA_PARITY_VECTORS_ACTIVE_NO_QA_READY_CANDIDATE** |
| QA 分支 / 起点 | `qa/adbflow-v21-m7-runtime-qa-178` / 上一 clean HEAD `061b0467cec87b08b3a0cc515390c0ac55a59c6a` |
| Owner Item255 | `APPROVED_OWNER_ONLY_TRUSTED_BACKUP_SOURCE_AND_AUTHORIZED_NEW_REVISION_DRAFTING`；只批准 Owner-only 新模式与受控新修订起草/QA vectors，不使 v0.1 成为 norm、不授权 runtime 实现或 PASS |
| Owner Item256 | `OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`；当前无专用 QA Windows 身份/非导出 CNG key/管理 key/受控 registry 资源；不 production enroll、不伪造 actor/READY_BOUND/seams、不再向 Owner 索要/等待 |
| Task-bound QA A74 | `NOT_RUN_UNVERIFIED`；执行 0/PASS 0/FAIL 0/NOT_RUN 74/BLOCKED 0；不是技术 PASS/waiver |
| R3 draft input | main `adbflow-v22-r3-akey011-trusted-backup-draft-v0.1.md` 41,607 bytes SHA-256 `22ff64e5f99935befa7d8a624dc3dfac2224100251fb2a3aec2b6685cda1744a`；manifest 3,460 bytes SHA-256 `dafdd68bca1078539830906fb70fc508c6cef04d7c07716c1909f780bb75c633` |
| Draft status | 明确 `DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY`；不是 norm/未冻结/未实现/非 authority；未改 Architecture 草案或 runtime/candidate |
| QA vectors | 16/16 PASS、rc=0、300 assertions、10 groups、逐条映射 R3-TB-001…016；全部 stdlib/规则级 TEST_ONLY synthetic fixtures |
| Production crypto/durability | `NOT_RUN_UNVERIFIED`：synthetic HMAC 仅 parity，不是 Owner ECDSA-P256/CNG；真实 Owner custody/ACL/介质/断电耐久/runtime 未测试 |
| 当前计数 | A74 0/0/74/0；B14 DEFERRED_BY_OWNER/NOT_RUN、无 seams；C5 未测/BLOCKED；非 A 未测 19；总 93 PASS 0/NOT_RUN 88/BLOCKED 5 |
| Signoff / 声明 | formal `independent_qa_signoff=PENDING_NOT_SIGNED`；无 all-93/full runtime/H0/product/release/认证/API37/设备 PASS；不继承 cfc；6dea/tree/tag 未改；未 push |

## 1. Owner 决定与草案边界

- **Item255**：Owner 批准 A-KEY-011 采用 **Owner-only TRUSTED_BACKUP_SOURCE**，以 Owner 真实备份证明；Architecture 主笔新修订、QA 共拟 independent vectors/oracle。该批准仅确立起草路径与 Owner-only 模式，**不是修订通过/冻结/新 norm**；完整 custody/介质/加密/保留/凭据/恢复仍需 Owner 评审决定。
- **Item256**：Owner 明确当前无专用 QA 身份、非导出 CNG key、管理 key/registry 资源。QA 已接受并落账 limitation，不 production enroll、不伪造 QA actor/READY_BOUND/seam，也不重复索要或等待。最终依赖 task-bound QA actor 的 A74 测试保持 **NOT_RUN/UNVERIFIED**（0 执行/0 PASS），不是技术 PASS，不是 waiver。允许继续 Stage1 preliminary、QA-only schema/validator/静态 oracle、本地 TEST_ONLY vectors。
- 草案输入 bytes/SHA 独立计算均与发布说明一致；完整通读确认状态/内容为非冻结草案，无 HOLD。未修改 Architecture Item255/256 或草案文件。

## 2. 实际 QA-only 执行

```powershell
py -3.14 -B -m qa.m7_v21.r3_akey011_owner_backup_selftest --output docs/qa/m7-v21/evidence/item256-r3-akey011-trusted-backup-vectors.json
```

实测 rc=**0**、**16/16 PASS、300 assertions**。分组：1=4, 2=1, 3=1, 4=1, 5=1, 6=2, 7=1, 8=1, 9=2, 10=2。逐项：
- 001/002/003/004：PRE_R1 与 LEGACY P0 bundle 正例、P1 OPEN TEST_ONLY wrapper、closed fields/purpose/base64/canonical/tamper negatives。
- 005：durability receipt/custody static model；真实 ACL/介质/耐久 NOT_RUN。
- 006：Owner source manifest/receipt synthetic signature/domain、两角色 registry/window/caller expected digest。
- 007：Owner-only mode/no fallback、source cutoff、independent writer、no runtime self-mint。
- 008：draft-proposed compiled pin/deployment formula/loader context override。
- 009/010：protected request、auth hash/token split、proof pins、8 phases/raw-first journal、consumption create/replay/cross identity 先于 verifier publish。
- 011：rollback/recovery guard（保留 authored consumption、terminal/异 author 拒），并显式标注 TB-009/E-01 pre-r1 文字歧义。
- 012：shared LEGACY migration subset、cross-purpose/private label 拒、ten-step rollback guard；完整 32-field schema/6dea regression NOT_RUN。
- 013/014：cross identity/idempotency/secret-private-path leak、protected outcome 非 public 21-field、errata/authority 常量未变。
- 015/016：Item255/256 状态投影、16 clauses/10 groups meta coverage。

独立 oracle 使用 stdlib 规则模型，不导入 runtime/Architecture/frozen 实现；synthetic Owner key 为 TEST_ONLY HMAC parity tags，不写私钥/真实 Owner key，不生成真实 backup/文件系统介质。生产 ECDSA/CNG、物理介质/断电/ENOSPC、真实 OS ACL/TOCTOU、runtime proof/journal/verifier 与 A74 均 **NOT_RUN/UNVERIFIED**。

## 3. Clause 反馈与 Owner 问题

机器反馈 `qa/m7_v21/item255_256_r3_feedback.json`（45 个 ambiguity IDs）与人类报告 `docs/qa/m7-v21/item255-256-r3-akey011-qa-feedback.md` 按 R3-TB-001…016 提供 expected/parity actual/NOT_RUN/风险/建议。关键 HIGH 歧义：

- **TB-003/006 self-hash/签名**：manifest_digest_input 是算法常量还是自哈希不清；manifest signature omit/empty 未二选一；pin_sha256 可能自哈希；P1 wrapping_profile_id 缺于 TB-003 字段表；role token/optional field/archive_fact_id、fixed root token、build_code_identity 与 Owner source key membership/binding 公式未封闭。
- **TB-005/009/010/012/014 closed schema/errata**：Owner registry 缺显式 key membership；TB-007/008/009/010/012 的 writer/upgrade/protected result/journal/proof/consumption fields 与 reason/exit enums 多处留白；proof_signature 仍为可选未决；**TB-009 rollback 入口与 TB-014 E-01 authored-consumption 要求及 pre-r1 适用范围冲突**；E-01/E-02/E-04 需 exact crosswalk/machine diff。
- **TB-011 migration**：未列 6dea outer 32 fields/八结果/十一 phases/十步 exact schema，只能 parity subset；完整回归 NOT_RUN。
- **C-01…C-05 全部 OPEN Owner decision**：medium/root/access；P0 ACL-only vs P1 加密/封装/profile/key custody；副本/保留/轮换/销毁；Owner admin/source credential custody/isolation；丢失/损坏/换账户离线恢复。QA 不替 Owner 决定，不把任何测试假设当 norm。

## 4. 本轮文件、bytes 与 SHA-256

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `qa/m7_v21/r3_akey011_owner_backup_oracle.py` | 88,665 | `3f51e990810240ecb4d10e197b9a9da645129383411c08873a4de7f620fa8e11` |
| `qa/m7_v21/r3_akey011_owner_backup_selftest.py` | 56,329 | `39b26992495195f68fc0ed9003239c5767dd7579e61cadf87f6c556498a948e6` |
| `qa/m7_v21/item255_256_r3_feedback.json` | 45,630 | `54070d5b2dd99d1a5523f9d53f9e4f1c5049b3a27859c51985fb69956175c493` |
| `docs/qa/m7-v21/item255-256-r3-akey011-qa-feedback.md` | 15,379 | `396e8802f45b611afcffa8995ddecffeb300faa6cb7d1048e2410b815a7d1b27` |
| `docs/qa/m7-v21/evidence/item256-r3-akey011-trusted-backup-vectors.json` | 49,590 | `3ea9e49ef732e2c82d69d02480ad29cfb1ff3cd42ccbcc36f31b3852af887408` |
| `docs/qa/m7-v21/evidence/runtime-qa-item256-legacy-58-selftest.json` | 9,934 | `e67399380d4c4ad01d7d33910b3bef0e75bb1f388c7dbf9aa7639555b2fa256c` |
| `qa/m7_v21/matrix.json` | 214,005 | `93236a7d5dbb779e86814d49ce1b87152829ae5db01790510efa24bbd57df572` |
| `docs/qa/m7-v21/runtime-qa-matrix.md` | 143,731 | `0fd4f175d94c33ba607ba857aa1144dd83c7aaea60e4400c24cf38451295144f` |
| `qa/m7_v21/a_only_binding_profile.json` | 143,109 | `f9694cf3e871fbd61dbd81cb7fd2eb7ee39f55c081f1539d9ab1e182a5462382` |
| `docs/qa/m7-v21/runtime-qa-plan.md` | 49,504 | `14995ddc2decc3941d897fd1989ab86b399b966c88f44127b6656144f1e6a0b6` |
| `qa/m7_v21/README.md` | 20,912 | `85d2bf4087fb6a75317d61d79b752a2a39a0926823405b9ac5bad17e6203edd8` |
| `docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md` | 48,290 | `eedd08764d97c4cd3a7b97fc62651ebb982dda8004cb67b2a60cf4fdf602e4cd` |
| `qa/m7_v21/item253_scope_errata.json` | 6,562 | `1ff4863d400283733d2643167ac60f7ff23571078b6ced215f6fe095d4a59ece` |
| `qa/m7_v21/item254_status.json` | 13,876 | `bb47ecd1c19c649d692f2cf237c626bf23d7c11b1acdb6aaa8c2dd48414e0838` |
| `qa/m7_v21/runtime_delivery_selftest.py` | 65,980 | `5715ff3ed5561107f7d4b55d97998bde6b3f4b646cae1f8d002a71edd40c4583` |

同时更新 `qa/m7_v21/render_docs.py` 与矩阵生成文件；当前机器状态为 `qa/m7_v21/item256_status.json`。旧 Item245/250/253/254 evidence 字节未改；本分支未 push。

## 5. 下一步与保留边界

Architecture 应按反馈修订 draft v0.2，先解决 HIGH 歧义并以机器 diff/crosswalk 冻结 closed schemas；Owner 须决定 C-01…C-05。之后 contract worker 在独立新分支/commit 生成候选，QA 在 exact candidate 重跑完整 parity/runtime-independent/6dea regression 后，才可讨论新 authority；runtime 只能在新 authority 获批后实现。Item256 下 QA 不 production enroll、不索要/等待 Owner QA 资源、不伪造 actor/READY；A74 仍 **PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0**，B14 deferred/NOT_RUN 无 seams，C5 resource unavailable/BLOCKED，非 A 未测 19，formal signoff PENDING。未执行 runtime/A74/B/C/seams，未修改冻结 6dea/tag/runtime/candidate，未提前宣称修订通过/冻结或任何产品/runtime/H0/release/认证/API37/设备 PASS；旧 cfc 不继承。
