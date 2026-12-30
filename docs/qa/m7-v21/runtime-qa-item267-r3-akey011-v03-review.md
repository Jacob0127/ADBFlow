# Item267 — R3 A-KEY-011 Trusted Backup 草案 v0.3 独立 QA 复审

日期：2026-12-30。结论：**输入 exact bytes/SHA 与 manifest 绑定均通过，无输入 HOLD；v0.3 仍不是冻结规范、不是 norm、未实现、未授权 runtime。QA 反馈已交付，并记录 8 个精确残余 V03-GAP-01…08；当前不能将 v0.3 视为可冻结或 45/45 已获 QA 确认。**

## 1. Exact 输入与绑定

以下均由 QA 直接从实际文件重算；非 worker 自报：

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| v0.3 主草案 | 39,921 | 1a6222354dcf499ac53e14d707afee16321687659e67f991759a0edb3548f88f |
| 45-ID / residual matrix | 20,837 | d2ae605145baebc8af42f67832192b92e52a9d20fa1beb84938a9e0337e3bb5e |
| v0.3 发布 manifest | 4,361 | a10c631dbf945b9e0394ad14fd70a0c096f2e4adf4236cf38519a582d6be9fd1 |
| v0.3 QA review cover（实际值） | 6,047 | b7f31370070310d77d53c70424f64a99f11ac0704f1c0f8b51643305058ba71e |
| Owner Item263 决策（实际值） | 2,059 | 9ecc38c721f4b971560e70a77170bd98f991a4b2b56ce1b8f7ac8570b813d6d9 |

- Manifest 的 main_draft、ambiguity_resolution_matrix、qa_review_cover 三条 artifact 的 path/bytes/SHA 与实际一致。
- Manifest 的 authority_inputs 全部重算一致：v0.2 draft 51,128 / 1d930adf…f88f；v0.2 matrix 实际 10,317 / 60d9e47b…3b18；Owner 2,059 / 9ecc38c7…6d9；QA v0.2 review 15,797 / 1ed291a8…0312a；QA v0.2 feedback 154,044 / 51f20803…9dd7。
- **V02-HOLD-01 已闭合**：早先 10,315 是错误元数据，v0.3 使用实际 10,317 并明示更正，未改写 v0.2 旧文件。
- 状态保持 DRAFT_V0_3_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY；manifest 明示 draft_is_normative=false、runtime_implementation_authorized=false。

## 2. 实际执行的 QA-only 验证

新独立 oracle：qa/m7_v21/r3_akey011_v03_oracle.py；vectors：qa/m7_v21/r3_akey011_v03_selftest.py；machine feedback generator：qa/m7_v21/r3_akey011_v03_feedback.py。均为纯 stdlib/TEST_ONLY；未导入/运行 runtime，未使用真实 Windows CNG/RSA/AES/ECDSA 密钥、真实 QA SID、Owner 资源或 production enrollment。

实际命令：

    python -B -m py_compile qa/m7_v21/r3_akey011_v03_oracle.py qa/m7_v21/r3_akey011_v03_selftest.py qa/m7_v21/r3_akey011_v03_feedback.py
    python -B -m qa.m7_v21.r3_akey011_v03_selftest --output docs/qa/m7-v21/evidence/item267-r3-akey011-v03-vectors.json
    python -B -m qa.m7_v21.r3_akey011_v03_feedback

结果：**18/18 vectors PASS、284 assertions、10/10 groups、rc=0**。Evidence JSON 22,259 bytes，SHA-256 2b7c9d27b80f95528555aac184ecf9ff0e66526802f9c2c59b72dbfb88266e23。这里的 PASS 是规则/公式/合成签名与显式缺口检测，不是真实 crypto、OS custody、durability、runtime 或 A74 PASS。

回归实测（全部 rc=0）：v0.2 历史 oracle 仍原样保留并运行 11/11、164 assertions（它保留旧 10,315 元数据 HOLD 标签；v0.3 已按实际 10,317 关闭该 HOLD）；qa_output_paths_selftest 11/11、49 condition checks；base selftest 23/23；Item253 selftest 15/15；owner_final_status 28/28；resource 21/21；harness --mode selftest 23 PASS/0 FAIL/0 BLOCKED/0 NOT_RUN。

| Vector group | 内容 | 结果 |
|---|---|---|
| 1 Purpose | canonical purpose/subject/operation mapping；发现 UTF-8 顺序冲突 | PASS |
| 2 Tokens/paths | UUIDv4、fact/copy/auth/proof/consumption/audit token、固定路径；发现 r3audit 无 audit_entry_id/path | PASS |
| 3 Build | wheel NFC/POSIX/唯一 dist-info/RECORD 排除/generated pin 排除/排序/SHA；build input manifest external hash/no-self-hash | PASS |
| 4 P1/keys | 唯一 P1 profile、384-byte wrapped DEK、12 nonce、16 tag、32 DEK、AAD/降级负例；三角色 public-only keys/custody envelope | PASS |
| 5 Durability | >=2 copies、各 copy observation、false/missing/mismatch 拒成功、FAIL/BACKUP_VERIFICATION_FAILED/30 与已写 true 标志 | PASS |
| 6 Proof/journal | epoch、previous_journal_pin、planned/authored consumption、两 digest_input；artifact_pins/auth 名称残余 | PASS |
| 7 Owner authority | Owner signed decision 结构/窗口/token 域；nonce 与 state-use create-if-absent、跨 journal replay 拒；ledger schema 残余 | PASS |
| 8 Root/C03/C05 | volume/relroot/只读 descriptor/root binding；offline recovery/retention/retirement 负例与 authority 残余 | PASS |
| 9 ABI/Owner | 禁 raw K/private/path/callback/authority 注入/optional proof signature；C-01…C-05 全 A 已写入草案规则 | PASS |
| 10 Governance | exact inputs、45 IDs、GAP-09 obligation、6dea 32/13/11/6/24 baseline | PASS |

## 3. V02 GAP / HOLD 处置

| V0.2 item | QA v0.3 结果 |
|---|---|
| V02-HOLD-01 | CLOSED：实际 10,317-byte 元数据更正已核对 |
| V02-GAP-01 | PARTIAL：canonical enum/mapping 已写，但 allowed_purposes 顺序自相矛盾 → V03-GAP-01 |
| V02-GAP-02 | PARTIAL：strict UUID/token/path 已写；r3audit 依赖缺失的 audit_entry_id/路径 → V03-GAP-02 |
| V02-GAP-03 | 规则文本闭合，生成模块/dist-info/inventory/SHA/build-input formula 通过 synthetic parity；真实 build/wheel NOT_RUN，machine candidate 未交付 |
| V02-GAP-04 | PARTIAL：P1 核心参数闭合，但 ciphertext typed/长度与注册表新角色/custody locator 未全闭 → V03-GAP-03/04 |
| V02-GAP-05 | 规则文本闭合；false/missing/mismatch 阻断成功及已写不得谎报零写通过规则模型；真实 flush/介质/断电 NOT_RUN |
| V02-GAP-06 | PARTIAL：多数字段/epoch/previous pin 已展开；artifact_pins/auth 字段名与 ledger/retirement/recovery 表仍不闭合 → V03-GAP-05/06/07/08 |
| V02-GAP-07 | PARTIAL：decision/token 主公式与重放逻辑明确；Owner nonce/state ledger 精确/storage 与 recovery nonce authority 未闭 → V03-GAP-06/08 |
| V02-GAP-08 | PARTIAL：r3vol/T_RELROOT/root binding/双 copy grammar 已写；reserved-name 省略写到 C03 lineage/C05 authority 仍未闭 → V03-GAP-07/08 |
| V02-GAP-09 | OPEN CONTROLLED CANDIDATE OBLIGATION：v0.3 自己明确未交 machine schema/validator/diff/legacy regression，未冒称已实现 |
| V02-GAP-10 | Owner C-01…C-05 全 A 已写入为草案规则，不再是 Owner 待决；精确 registry/root/lineage/retirement/recovery 残余见下，真实资源仍 NOT_RUN |

## 4. 精确残余与建议

| Residual | Severity | 精确问题 | 建议 |
|---|---|---|---|
| V03-GAP-01 | HIGH | §2 要 allowed_purposes 恰为 [PRE_R1_KEY_UPGRADE, LEGACY_90C_MIGRATION] 且称按 UTF-8 字节升序；实际 UTF-8 升序是 [LEGACY_90C_MIGRATION, PRE_R1_KEY_UPGRADE] | 明确选择列出的语义顺序，或改为真正 UTF-8 顺序；pin schema、canonical hash 与 vectors 同步 |
| V03-GAP-02 | HIGH | §3 要求 r3audit:<audit_entry_id>，但 v0.2 audit required fields 加 v0.3 additions 没有 audit_entry_id，且无 r3audit 固定路径/存储映射 | 添加 audit_entry_id、固定 path 映射及 manifest/copy/proof/retirement pin |
| V03-GAP-03 | MEDIUM | wrapped payload 的 ciphertext_b64url 无明确 T_B64URL/canonical round-trip 规则，也未明确 decoded length 必须等于 logical_payload_byte_length | 冻结 unpadded canonical base64url 与长度公式，加 padding/length/tamper vectors |
| V03-GAP-04 | HIGH | 新 OWNER_ADMIN/WRAP_KEY registry entry 的 exact public-key/key-id 字段、key_usage/key_protection_profile enums 未列；custody evidence raw bytes 的 storage/path/loader contract 未定 | 发布 per-role closed entry table 与 custody evidence locator/retrieval pins |
| V03-GAP-05 | HIGH | §7 说 artifact_pins required 但另有 exact definition 留给 candidate；§7.2 T_LEN 列 authorization_evidence_byte_length，§7.3 又用 authorization_evidence_record_byte_length，未声明覆盖/重命名 | 给 artifact_pins closed shape/type/nullability，并冻结唯一 auth byte-length 字段名及 crosswalk |
| V03-GAP-06 | HIGH | Owner nonce ledger 给字段但无 storage path/encoding/reopen contract；state-use ledger 为 inline 简写、缺少完整 record identity；owner_admin_signature_b64url 无统一显式 canonical DER base64url 类型 | 发布完整 closed ledgers、storage/custody/reopen 规则与统一签名编码类型 |
| V03-GAP-07 | MEDIUM | T_RELROOT 用 COM1…LPT9 省略号而非 exact reserved-name regex；C-05 三 flags 说在 manifest/pin/journal 固定或由 policy 推导，字段位置可选 | 冻结 exact reserved-name regex；明确 flags 哪些是哪些记录的 closed fields，或明确均非 JSON 字段 |
| V03-GAP-08 | HIGH | lineage_generation 要单调但无 previous-fact link/ledger/authoritative maximum；retirement 无 action→confirmation 精确映射与 admin signature domain；recovery nonce 要 fresh 但无 create-if-absent ledger/replay guard | 定义 protected lineage/rotation 与 recovery-nonce ledger 或 previous-fact pins；补 retirement mapping 与两记录签名域 |

这些残余不抹去 v0.3 已取得的主要收敛：GAP01 mapping、GAP02 UUID/path（除 r3audit）、GAP03 build/build-input、GAP04 P1 核心/三角色、GAP05 durability failure、GAP07 token domain/replay 规则都已有显著精确化；但矩阵所报 45/45 CLOSED_IN_V0_3_DRAFT_TEXT 不等于所有 exact schema 足够无歧义。Machine feedback 中 QA 处置为 **26 IDs confirmed、14 IDs with residual gaps、5 IDs text-confirmed but controlled machine delivery open**。

残余涉及 IDs：003-03、006-03、003-04、004-02、007-03、004-01、005-01、005-02、013-04、009-02、009-03、010-02、013-01、013-03。另有 011-01/02/03、014-03、016-01 是 GAP-09 machine-delivery obligation，不是文本矛盾。其余 26 IDs 标记 CONFIRMED_IN_V0_3_RULE_TEXT；机器 JSON resolution_feedback_45 保留全部 45 行原 issue、v0.3 basis、QA disposition、residual IDs 和 evidence。

## 5. Owner C-01…C-05 与 Item256

- v0.3 正式纳入 Item263 全 A：固定 Owner 只读受保护根、唯一 P1 CNG-protected payload、至少两份持久副本与离线审计 retention/destruction、admin/source/wrap 三角色独立非导出 key 与 public-only runtime、offline fail-closed 新 fact recovery。
- v0.3 §10 明确 v0.2 的 OPEN_OWNER_DECISION 已不再是 Owner 待决；这是草案规则纳入，不等于真实 Owner CNG/TPM/ACL/volumes/copies/offline destruction/recovery 已存在或测试。
- Item256 保持 OWNER_RESOURCE_NOT_PROVIDED_ACCEPTED_LIMITATION：A74 0 executed/0 PASS/74 NOT_RUN/UNVERIFIED；B14 deferred/NOT_RUN 无 seams；C5 blocked；共 19 未测；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5；formal independent_qa_signoff PENDING_NOT_SIGNED；无 READY_BOUND、all-93、runtime/full/H0/product/release/认证/API37/device PASS，不继承 cfc。

## 6. 交付物与边界

- Oracle：qa/m7_v21/r3_akey011_v03_oracle.py，69,865 bytes，SHA-256 eca6972a2f1eb56bc40846904a528272d0287c17c9d9f227379b5e7b1e9b6fc5。
- Vectors：qa/m7_v21/r3_akey011_v03_selftest.py，52,735 bytes，SHA-256 743a0d20574e9dbf489a59d6ff7735da99f9b4813dd039f909fac74c6e229fa7；实际 18/18 PASS、284 assertions、rc=0。
- Evidence：docs/qa/m7-v21/evidence/item267-r3-akey011-v03-vectors.json，22,259 bytes，SHA-256 2b7c9d27b80f95528555aac184ecf9ff0e66526802f9c2c59b72dbfb88266e23。
- Machine feedback：qa/m7_v21/item267_v03_feedback.json，75,893 bytes，SHA-256 7ed41cb5bdb91497867e790b9585155287a8be1fd8dc61cac67f005f00d92ce3。
- 状态：qa/m7_v21/item267_status.json。旧 v0.1/v0.2 oracle、evidence、feedback 与 Item262 报告原字节保留。

收敛顺序：Architecture 关闭 V03-GAP-01…08 并发布新的 exact text/hash → contract worker 在独立 controlled branch 交 machine schemas/validator/oracle/crosswalks/6dea regression（GAP-09）→ QA 对 exact candidate 独立复核 → Architecture/QA 另行 freeze 后才可授权 runtime 实现。当前 v0.3 不是 norm，不能由 runtime 自创实现或声称 R3/A74 PASS。未 push，未改 Architecture v0.3、冻结 6dea/tag、runtime/candidate 或旧 v0.2 证据。
