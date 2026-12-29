# AdbFlow v2.1 Option1 device_ref r1 review-rework 候选决定备忘

本文件是未签候选的审阅/决策备忘，不构成架构师签发、独立 QA、发布、实现启动、产品 PASS、认证或真机授权。候选仍为 `adbflow-phase1-v2-hardened-r1` / schema `2.1` / `CANDIDATE_PENDING_ARCHITECT_SIGNOFF`；`final_authority=false`、`authoritative_runtime_contract=false`。历史父权威 `90c5b5f0fec5406e94a8342a12598a680a63aec1` 只作历史证据。

## 返工对象与范围

本返工替代未签且 QA HOLD 的 `7939b3ea43f9d446935ff3df78d715f3871f4de9`，覆盖架构师 9 项修正、A/B/C 三点裁决和 QA 额外 4 项。7939 保持 unsigned/HOLD，不能用于 runtime、最终 H0、产品签收或集成。90c、v1、BL-01/02/03、生产 runtime、官方 tests、README、认证、QA 和历史证据均未改。

变更仅限契约 JSON、结构 schema、生成的 `contract-v2.md`、生成的候选 review、本备忘、renderer 与 validator；最终完整提交/tree、成员原始字节哈希、归档命令与实际运行结果由交付回报记录，不在本备忘预填。

## 13 项修正落实

1. **stale release**：移除生效的 `governance_boundaries.architect_release_confirmation`；旧 `APPROVED_2026-12-28` 仅保留在 `historical_90c.historical_release_confirmation_trace`，scope=`HISTORICAL_90C_ONLY_NOT_AUTHORITY_FOR_R1`、`applies_to_r1=false`。validator 有现状、历史误用与重注入负例。
2. **缺 K legacy dispose**：新增 key-independent `internal_legacy_intent_locator`（仅 UUID、stored internal canonical、raw member/manifest refs、epoch、untrusted display scope；无 raw serial/K/device_ref）与 canonical-free `legacy_local_disposition_receipt`。外部 envelope 的 device_ref/device 为 null；reason 复用 `LOCAL_DISPOSITION_RECORDED`，outer PASS/0、verified=null、零调用，safe legacy facts 保留但不输出 alias/mask/canonical/raw bytes/旧 raw digest；raw 原件存 ACL `.original.bin`+manifest。r1 audit 不吸收 legacy，不伪造 ref。
3. **K commitment（裁决 B）**：`auth/authority-map.commitment.json` 是 closed ACL 内部 sidecar，存 `HMAC-SHA-256(K_install, ASCII("adbflow.install.key_commitment.v1") || 0x00)` 的 full 64 lowercase hex，恒定时间验证，不用于派生、不进任何公开面。封闭状态覆盖 virgin、key-only incomplete、verifier-only corrupt、r1 footprint 缺项 unavailable/corrupt、pre-r1 key 无来源升级拒绝、ACL/path error、exact32 mismatch。virgin 在独占锁和 ACL-first 可恢复 journal 中成对创建 K+commitment；错误统一 INTERNAL_ERROR/FAIL/30/null、零 Popen/写、pending unchanged。不能 hash 当前任意 K 追认。
4. **locator（裁决 A）**：r1 locator 仅 UUID、device_ref、内部 canonical、exact r1 pending JSON V1 bytes 的 length/SHA256、origin/provenance、epoch state/pin 和封闭 capability labels；无 raw serial/K/target。每个 pending 可变事实变化必须在同 journal 原子更新 pending+locator digest/length；archive/dispose 同 journal 产生 canonical-free tombstone、清 active pending/locator。恢复只接受完整 pending+locator 或完整 history/receipt+tombstone且无 active。缺/陈旧/孤儿/重复/篡改/epoch 错映射 INTERNAL_ERROR、不自动修；锁冲突仍 DEVICE_LOCKED；epoch_pin=null 仅 verified uninitialized，绝不 wildcard。legacy key-independent variant 与 2 共用同一 ACL no-follow 路径。
5. **raw/manifest 分离**：quarantine 成员为 `legacy-quarantine/<class>/<uuid>.<raw_sha>.original.bin`，metadata 为独立 `.manifest.json`（raw member ref、字节长度/SHA、origin contract/version/type、storage class、内部 canonical、工具/版本、fact/journal UUID、epoch、never_public）；wrapper 不再含 `original_payload`。`original_record_sha256`/length 只 hash 原始 member 字节；locator hash canonical r1 pending V1 bytes；audit hash canonical redacted snapshot；named byte-stream fixture 固定非规范 whitespace、key order、Unicode `café`（raw 89/`466a…4a27` vs canonical 76/`0932…57b9`）与 partial write 44/`045e…276`。
6. **显式迁移治理（裁决 C）**：仅 state-root owner 或授权 QA harness 操作者明确选择，永不自动。受保护 operator/recovery entry 不混入 14 普通 ADB 操作，不收用户路径；需要显式确认、closed authorization evidence、canonical lock、auth/epoch、唯一 locator、有效 K+commitment 和已验证 durable backup/source。closed migration journal 记录 actor/root/evidence、tool/contract 版本、input/output hash/length、epoch、fact/journal UUID、phase；普通命令遇未完成 journal 即 fail-closed，仅同一授权主体显式幂等恢复/回滚，不 double migrate、不重写 quarantine、不丢 fact、不触新写。启动/list/read/auth/dispose-read/write 均不触发。
7. **auth weak display**：r1 authorization/register/list/revoke/approve-open 的 alias 仅 `^device-[0-9a-f]{10}$`、masked_serial 仅 `^\[REDACTED_HMAC_[0-9a-f]{16}\]$`；generic/MAP/key-slice/process temp 均拒绝；inventory discovery 另界。validator 与 oracle 逐字段拒绝 weak alias/mask。
8. **provenance exact token**：provenance 只允许 `record_origin=NATIVE_R1|LEGACY_2_0_MIGRATED`、`display_trust=TRUSTED_KEYED_METADATA_V1|LEGACY_UNTRUSTED_DISPLAY_PRESERVED`；不存在的旧泛化 token 已从契约/生成物移除，validator 有重注入负例。旧 audit 字段统一称 `original_pending_canonical_sha256`（仅 legacy 内部），r1 为 `original_pending_sha256`。
9. **测试门槛**：validator 新增 stale release、public raw digest 侧路、commitment 全状态/错 K/恢复、legacy receipt/lookup/locator、locator digest 更新/孤儿/重复/epoch/tombstone、raw-byte partial/reserialize/tamper、弱 auth、显式授权/no-auto/journal recovery 的结构注入与执行 oracle；全部为内存契约/独立 HMAC/字节检查，不代表 runtime ACL/journal/磁盘实现已经过 QA。
10. **QA-EXTRA-1 public provenance 摘要旁路**：公开 migrated pending provenance 仅 `provenance_version`、record origin、origin contract/schema、display trust、derivation、tool version、opaque random `migration_fact_id`；移除公开 raw-record SHA/长度/manifest/original 路径。public legacy receipt 仅 opaque random `archive_fact_id` 与 safe facts；raw digest/长度/path/journal 留在 ACL manifest/journal/locator。
11. **QA-EXTRA-2 K 身份/来源**：明确冻结 7939 runtime 只有 `auth/open-approval.key`，未证明存在 `auth/authority-map.key`；r1 保留唯一 `authority-map.key` 决策但将其列为授权 M7 runtime 实现/授权 BL-03 整合前置，不从 7939 推定既有键。pre-r1/authority-map key 升级必须由有权限 operator 提供可信备份/来源或现有受保护 keyed alias/masked 对候选 K 的一致性证明；无证明 fail-closed，不 hash 任意现存 K。
12. **QA-EXTRA-3 planned display**：明确 `adbflow.install.identity.v2` keyed display 是 r1 runtime 待改要求，不是冻结 7939 已实现的 `redaction.py`（后者无盐/临时 MAP 显示仅 legacy/untrusted）；公开 schema 已封闭 HMAC 形状。
13. **QA-EXTRA-4 归档口径**：最终采用完整 40 位提交和固定 prefix 的 `git -c core.autocrlf=false archive --format=tar --prefix=adbflow-v2-m7-device-ref-contract/ --output=<temp>`，同时报告 Git 版本、prefix、实际 tar 哈希与 bytes；成员原始 LF 字节哈希/长度和精确 commit/tree 才作内容锚定。无 prefix 与带 prefix 的 tar 容器哈希只作不同命令口径的构建观测，不互作复现门槛。

## 保留语义与未签门

14 operation 名称/顺序保持，除 `intent.dispose` 已授权的可选 stored locator 外与 90c 相同；46 reason、230 行 exit、142 v1 mapping 逐对象保持（历史哈希 `399b…c1d2`、`956d…99d4`、`bcba…3a12`）。Option A、三态/verified、Popen 不可逆、post-Popen marker 零例外、M2 纯本地与 B3 canonical lock/epoch、SSID、API37 与真机/认证冻结不变。新 r1 semantic projection 由新契约重算并 pin 为 `cbf083955c7a2ce31a52232952d06b0e8235acf93cecabf6c3f9c10fd39846e6`；旧 7939 projection `2a93…61da5` 仅历史未签值。

架构师签发、独立 QA、release、实现启动、产品 PASS、认证和真机均保持 PENDING/未授权。运行本候选的 renderer/validator/自测只能证明静态候选与内存 oracle 一致，不能替代未来授权 fake-root 的 ACL、no-follow、原子 journal、崩溃恢复或真实设备证据。
