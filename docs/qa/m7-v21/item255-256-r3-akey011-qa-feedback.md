# Item255/256：R3 A-KEY-011 Owner-only Trusted Backup 草案 v0.1 QA 独立反馈

状态：**QA 独立规则级 vectors/oracle 已交付，draft v0.1 仍为 `DRAFT_FOR_GOVERNANCE_AND_QA_VECTOR_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY`；不是 norm，未冻结/未实现，不授权 runtime 或 PASS。**

机器反馈：`qa/m7_v21/item255_256_r3_feedback.json`（16 clauses、45 个 ambiguity IDs、C-01…C-05 OPEN）。独立 oracle/vectors：`qa/m7_v21/r3_akey011_owner_backup_oracle.py`、`qa/m7_v21/r3_akey011_owner_backup_selftest.py`。实际证据：`docs/qa/m7-v21/evidence/item256-r3-akey011-trusted-backup-vectors.json`。当前状态：`qa/m7_v21/item256_status.json`、`docs/qa/m7-v21/runtime-qa-item256-status.md`。

权威输入已只读核对，未改 Architecture 草案：

- 主草案 `C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.1.md`：41,607 bytes，SHA-256 `22ff64e5f99935befa7d8a624dc3dfac2224100251fb2a3aec2b6685cda1744a`。
- 清单 `C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-manifest.json`：3,460 bytes，SHA-256 `dafdd68bca1078539830906fb70fc508c6cef04d7c07716c1909f780bb75c633`。
- 两输入 bytes/SHA 与发布说明一致；全文状态为非冻结草案，与 Item255/256 决定边界一致，无 HOLD。

## 1. Owner Item255/256 决定落账

- **Item255**：Owner 批准 A-KEY-011 采用 **Owner-only TRUSTED_BACKUP_SOURCE**，先用 Owner 真实备份证明，并授权 Architecture 主笔、QA 共拟 vectors/oracle。该批准是草案/修订起草路径，**不使 v0.1 成为 norm，不授权 runtime 按草案实现或宣称 PASS**；完整 custody/加密/保留/凭据/恢复仍须 Owner 在评审中决定。
- **Item256**：Owner 当前不提供专用 QA Windows 身份、非导出 CNG key、管理 key 或受控 registry 资源。QA 标记 **`OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`**；最终依赖 task-bound QA actor 的 A74 实测保持 **`NOT_RUN_UNVERIFIED`**（0 执行 / 0 PASS），不是技术 PASS、不 waiver；QA 不 production enroll、不伪造 actor/READY_BOUND/seam，也不再向 Owner 索要或等待资源。
- 当前允许继续：Stage1 preliminary 只读静态审查、QA-only schema/validator/静态 oracle、本地 TEST_ONLY synthetic vectors。A74 计 0/0/74/0；B14 DEFERRED_BY_OWNER/NOT_RUN 无 seams；C5 未测/BLOCKED；非 A 未测 19；formal `independent_qa_signoff=PENDING_NOT_SIGNED`；无 all-93/full runtime/H0/product/release/认证/API37/设备 PASS；不继承 cfc；6dea/tag 未改。

## 2. 实际 QA-only 验证

```powershell
py -3.14 -B -m qa.m7_v21.r3_akey011_owner_backup_selftest --output docs/qa/m7-v21/evidence/item256-r3-akey011-trusted-backup-vectors.json
```

实测 rc=**0**，**16/16 vectors PASS，300 条 assertions**，10 组均有 vectors（组计数：1=4, 2=1, 3=1, 4=1, 5=1, 6=2, 7=1, 8=1, 9=2, 10=2）。全部为 stdlib/规则级内存 TEST_ONLY synthetic fixtures；Owner source/issuer 签名采用显式 **`TEST_ONLY_SYNTHETIC_HMAC_SHA256_PARITY_ONLY`**，仅验证域绑定/核心字节/错 key 等规则，**不是 ECDSA-P256/CNG 生产实现**。真实生产签名、Owner custody/OS ACL、物理介质/断电耐久、runtime writer/proof/journal/verifier 与 A74 均标 **NOT_RUN/UNVERIFIED**。

规则 oracle 形式化了封闭字段/重复 key/NaN/canonical/base64url、双 purpose payload 分离、Owner registry 两角色、source/receipt 签名域、source cutoff 顺序、writer/upgrade closed business inputs、loader 无 caller override、five/new pin 提议公式、authorization raw hash 与 decision token 分离、consumption create-if-absent、phase/raw-first journal、rollback 保留 consumption、shared migration purpose routing、secret leak scan 与 Item256 状态投影；未导入/复制 runtime 实现。

## 3. R3-TB-001…016 逐条款反馈

下表 `PARITY PASS` 均指 QA synthetic rule vectors 命中期望正负例，**不表示 runtime、生产签名、真实介质或 revision 通过**；机器文件保留每条 exact expected/actual/NOT_RUN 与 ambiguity IDs。

| Clause | Parity actual（rc=0） | 关键歧义 / 修订建议 | 真实项状态 |
|---|---|---|---|
| R3-TB-001 | Owner-only 模式 synthetic 正例；QA harness/BL03/protected canonical/virgin/hash-K 全拒；TEST_ONLY≠production | **Q-R3-TB-001-01** delegated trust-admin 与固定 `STATE_ROOT_OWNER` actor_kind/绑定公式不一致；需明确委托身份映射或版本化 enum。**-02** 禁回退 reason/exit/写入语义需冻结 | 真实 Owner 身份/key/资源 NOT_RUN |
| R3-TB-002 | 严格 pre-upgrade 顺序正例；同事务/未来/缺失/多解/错 root-K-purpose 拒；upgrade 不能自铸 | **Q-R3-TB-002-01** `<` vs `<=`、skew、UTC 微秒与 source cutoff proof 未定义；建议固定 `source_created≤cutoff≤receipt<manifest<PREPARED/now`。**-02** 仅时间戳不能证非同一事务，需独立 writer receipt/nonce/audit proof | 真实 pre-existence/medium NOT_RUN |
| R3-TB-003 | PRE_R1/LEGACY P0 manifest positive；缺/多字段、错版本/UUID/pins/canonical/base64/signature 全拒 | **Q-R3-TB-003-01** `manifest_digest_input` 可能是自哈希循环或算法常量；建议冻结为常量标签/外部 pin，禁止嵌入自身 SHA。**-02** signature omitted/empty 二选一未定；选 omitted core。**-03/04** subject_kind enum、archive_fact_id、role token/optional field 需 exact closed | 生产 ECDSA/真实 raw 未验 NOT_RUN |
| R3-TB-004 | key/legacy payload 严格分离；P0 stored=logical；P1 only TEST_ONLY wrapper OPEN；receipt durability/pins/signature 静态负例拒 | **Q-R3-TB-004-01** P1 `wrapping_profile_id` 在 TB-004 要求却未列于 manifest 表；C-02 未定。**-02** role token/文件布局未冻结。**-03** 静态 receipt 不能证明物理 durability，需另列真实 OS/介质测试 | 真实 ACL/ADS/reparse/hardlink/TOCTOU/flush/medium NOT_RUN |
| R3-TB-005 | Owner source manifest/receipt synthetic 域绑定正例；wrong key/domain/tamper、QA/BL03 actor、role swap、duplicate/zero/window 拒 | **Q-R3-TB-005-01** 6dea registry 无明确 public key/key_id/algorithm 字段，anchor binding 公式未给，无法单凭 registry 证 key membership；需冻结 key membership/绑定公式。**-02** C-04 custody、同 SID 防自签仍 OPEN；**-03** proof issuer signature artifact 留白 | 生产 ECDSA-P256/CNG/custody NOT_RUN |
| R3-TB-006 | 草案提议 deployment binding 公式独立重算；registry/root/policy/profile/purpose/build/digest/pin SHA/context override 负例拒 | **Q-R3-TB-006-01** `pin_sha256` 若含自身会循环；明确 exclude-self core。**-02** fixed_config_root_id/source root token/anchors/bindings/build_code_identity exact encoding 未定。**-03** P1 wrapping profile/version 未 pin、allowed_purposes 子集规则未定 | 真实 build/loader/custody NOT_RUN |
| R3-TB-007 | closed writer business request 正例；raw K/path/actor/digest/callback/extra 与缺/弱 confirmation 拒；无 K 输出、无 upgrade proof/consumption | **Q-R3-TB-007-01** action/purpose/confirmation/result/reason 未完整封闭；建议 v0.2 冻结。**-02** idempotent vs conflict、verify-durable 只读语义未定。**-03** 独立 timing 需可验证 receipt/nonce/audit，不仅时间戳 | 真实 protected writer/key/handle/medium NOT_RUN |
| R3-TB-008 | closed upgrade request 正例；全部 caller override/missing/weak confirmation 拒；fail/complete protected result 封闭、非 public 21-field、无 K 泄漏 | **Q-R3-TB-008-01** result/exception field names、status/reason/exit enum 留给 candidate（“30 或新枚举”不封闭）。**-02** RECOVER/ROLLBACK selector 可给或内部选，两路径需 exact schema。**-03** confirmation JSON 表示及 installation digest DTO 规则需冻结 | 真实 protected ABI NOT_RUN；Item256 不造 QA actor |
| R3-TB-009 | 8 phases 顺序、raw revision/previous pin、K 不变、authored consumption 先于 verifier publish；tamper/旧 verifier 拒；rollback authored/pre-commit 保留 consumption，terminal/异 author 拒 | **Q-R3-TB-009-01 HIGH** TB-009 的 rollback 入口文字与 TB-014 E-01 “须已 authored consumption” 及 pre-r1 适用范围不完全一致；需 exact 状态机。**-02** journal full closed fields、rollback_step enum、raw_first arrays 未列全。**-03** issuer proof/signature 与 TB-010 连带待定 | 真实 journal/commit/verifier/crash NOT_RUN |
| R3-TB-010 | proof kind/owner source/所有 pins/single-use/time 正负例；auth raw hash 与 token 分开；ledger create/replay/cross identity；consumption 先于 publish | **Q-R3-TB-010-01 HIGH** proof signature/issuer artifact 仍是“若采用签名”可选语；必须明确必选/省略及域/核心。**-02** proof/auth evidence slash 字段名与 decision token 只是示例，需 closed schema/crosswalk。**-03** consumption planned/authored exact schema、fsync/path token 未冻结 | 真实 proof/ledger/trusted backup verify NOT_RUN |
| R3-TB-011 | LEGACY raw 六字段 canonical、shared manifest/payload/receipt、r3 evidence parity subset 正例；cross-purpose/private label/pins 拒；ten-step rollback guard 保 consumption | **Q-R3-TB-011-01 HIGH** “兼容/升级 6dea 外层 32 字段”未给 exact 32 字段/crosswalk，完整 schema NOT_RUN。**-02** `legacy_migration_journal/R1_LEGACY_MIGRATION`、八结果/十一 phases/十步 exact machine schema 未列出。**-03** evidence/consumption path exact field names 待冻结 | 完整 32-field/6dea migration runtime NOT_RUN |
| R3-TB-012 | fail-closed flags、cross journal/identity、same-journal replay、Writer/upgrade error、secret/private-path scanner 正负例 | **Q-R3-TB-012-01 HIGH** failure reason/exit/state 枚举为替代方案非 closed set；observed_transition 类型未固定。**-02** same request/journal/idempotency/rollback conflict answers 未定。**-03** safe protected result/DTO allowlist 与 Owner task=null 语义需明确 | 真实失败/恢复/OS identity NOT_RUN |
| R3-TB-013 | 静态 P0/P1 custody/receipt 字段正负例；P1 仅 OPEN TEST_ONLY wrapper；真实 durability 明确 NOT_RUN | **C-01…C-05 全部 OPEN_OWNER_DECISION**：medium/root/access、加密 profile/key custody、副本/保留/轮换/销毁、Owner credential custody/isolation、丢失/损坏/换账户恢复均不得静默决定（详见 `4） | 无 Owner custody/介质/QA 资源，NOT_RUN/UNVERIFIED |
| R3-TB-014 | auth hash/token 分裂、protected outcome 非 public envelope、rollback consumption、authority 常量未变均验证；QA 明确使用 pre-r1 authored-consumption 假设 | **Q-R3-TB-014-01 HIGH** E-01 与 TB-009 rollback 入口/pre-r1 适用文字需统一。**-02** E-02 old/new crosswalk 未列。**-03** E-04 要求 machine diff，但 v0.1 无 candidate schema/diff | 仅规则/errata 反馈；真实 candidate NOT_RUN |
| R3-TB-015 | Item256 状态投影：`OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION`、A74 0/0/74/0、不索要/等待、无 fake actor/READY、允许静态工作 | **Q-R3-TB-015-01/02** 将 Item256 limitation 与 synthetic/A74 边界统一写入 matrix/status，candidate 冻结前后分离 Owner custody、真实 Owner 与 QA actor 资源门 | 无 runtime/A74；formal signoff PENDING |
| R3-TB-016 | 16 vectors / 300 assertions / groups 1–10 / 全 16 clauses mapped；draft inputs SHA 独立核对；TEST_ONLY HMAC parity 非生产 | **Q-R3-TB-016-01 HIGH** 缺 closed 32-field/full journal/proof/result schema 与 C-01…05 决定，所以仅 parity subset，不宣称完整规范/实现通过 | 全部真实项 NOT_RUN/UNVERIFIED |

## 4. C-01…C-05 Owner 待决问题、风险与 vectors 假设

| Owner decision | QA 建议/约束（不是替 Owner 定案） | 未定风险 | QA 仅用测试假设 |
|---|---|---|---|
| **C-01** medium/volume/location/access | 固定非 state-root、Owner custody、ACL/current-user-or-owner-only、regular/no-link/no-reparse/no-ADS、durable medium、read-only handle；冻结 root ID/token 到真实挂载的映射 | 任意 path/env、弱 ACL、ADS/reparse/junction/hardlink、TOCTOU、卷替换或备份不可恢复 | `TEST_ONLY_OWNER_BACKUP_ROOT_ID`；静态 custody model；真实 OS NOT_RUN |
| **C-02** encryption/wrapping | 明说 P0 ACL-only 是否允许，或强制 P1；冻结 profile/version/算法/key custody/unlock boundary；不得用测试 wrapper 冒充批准加密 | raw K/legacy 介质泄露、算法降级/自创 profile、无法 unwrap 或密钥与 runtime 隔离不足 | P0 仅配静态 parity；P1 wrapper `TEST_ONLY_WRAPPER_PARITY_ONLY_NOT_A_PRODUCTION_PROFILE` 且 OPEN |
| **C-03** copies/retention/rotation/destruction | 明确至少独立副本数、保留/轮换/销毁审计、重签是否新 fact/新 generation、旧 backup audit-only 永不被静默覆盖 | 单副本丢失、重签绕过 source cutoff、旧 backup 被静默销毁/覆盖、无法追溯 | `durable_copy_generation=1` 且模型无 overwrite/delete；真实保留/销毁 NOT_RUN |
| **C-04** Owner admin/source credential/key custody | 指定独立受保护管理/source 身份、非导出 CNG 或专用 key、ceremony 操作员、runtime 隔离、registry/pin 批准人；证明普通同 SID 进程不能自签 | issuer/source 分离只剩 JSON 标签、私钥可导出、runtime 冒充 Owner ceremony、编译 pin 可被替换 | 仅 synthetic 两 key/role（HMAC parity）；生产 ECDSA/CNG NOT_RUN |
| **C-05** lost/corrupt/account-change recovery | 默认 fail closed；仅 offline Owner ceremony 新 backup fact + 新授权/新 audit，不自动重建旧 proof；旧 ledger/audit 保留，换账户隔离 | 新 source/账户无缝接管旧 proof，静默恢复绕过 cutoff/消费连续性 | missing/corrupt/多解 fail closed；无自动修复；真实 recovery ceremony NOT_RUN |

未形成 Owner 决议前，R3 candidate 不得把 P0/P1、副本/保留、key custody 或 recovery 处理写成默示 norm。静态 JSON/receipt/oracle 也不证明硬断电、磁盘 cache/flush、介质寿命、ENOSPC、storage reorder 或真实 ACL。

## 5. 建议 Architecture v0.2 收敛顺序

1. 冻结 TB-003/004/009/010/011 的 closed field names、canonical/signature core、omit/empty、pin self-hash 规则、journal/proof/result/32-field migration crosswalk。
2. 解冲突：明确 TB-009 rollback 与 TB-014 E-01 的 exact allowed phases，尤其 pre-r1 是否必须已 authored consumption、`COMMITMENT_COMMITTED` 是否绝对不可逆。
3. 冻结 Owner registry source key membership/binding 公式、P1 wrapping profile 条件字段、pin 的 build/source root identity 编码、writer/upgrade/protected result closed schema 与稳定 reason/exit。
4. 提交 C-01…C-05 Owner 决定，并将决定及 policy/version 纳入新修订与 compiled pin；不要重复向 Owner 索取 Item256 已拒供的 QA 资源。
5. 由 contract worker 在独立受控新分支/commit 产出候选 schema/validator/docs + full machine diff/crosswalk；QA 在 exact candidate 上重跑 oracle/负例与 6dea regression，再经治理确认新 authority；runtime 只能之后实现。

本反馈不修改冻结 6dea/tag，不修改 Architecture 草案或 runtime/candidate，不 production enroll/使用真实 Owner key/QA SID，不执行 runtime/A74/B/C/seams，不宣称 draft approved/frozen 或 revision PASS，未 push。
