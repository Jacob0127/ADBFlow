# AdbFlow v2.1 Option1 device_ref r1 候选审阅与决定备忘

本备忘记录未签候选的复核输入，不构成架构师签发、独立 QA、发布、实现启动、产品 PASS、认证或真机授权。候选标识为 `adbflow-phase1-v2-hardened-r1`，schema `2.1`，状态 `CANDIDATE_PENDING_ARCHITECT_SIGNOFF`；`final_authority=false`、`authoritative_runtime_contract=false`。历史父权威 `90c5b5f0fec5406e94a8342a12598a680a63aec1` 保持只作历史证据。

## 已形成的候选决定

- 候选契约/工具提交：`f41f4501f8b935488fbc6c86b865a42ee6a8bd41`；本备忘是其后仅文档追加，不改变已验证的六个产物。
- 内部 canonical key 保持 `SHA-256(ASCII("adbflow.lock.v1:usb:") || raw serial UTF-8)`，只允许 ACL 保护内部锁、epoch/auth、locator 与 legacy quarantine。
- `K_install` 复用既有 `auth/authority-map.key` 的 exact 32 CSPRNG bytes；既有 `auth/open-approval.key` 只用于原审批摘要，不参与 device_ref。仅在 virgin provisioning 的 canonical 锁下 atomic create-if-absent；已有 authority/approval/anchor/ledger/pending/locator/history/audit 足迹时缺、坏、错长或不合规路径 fail-closed，绝不覆盖、重建或回退。
- 公开/历史 `device_ref` 为 `HMAC-SHA-256(K_install, ASCII("adbflow.install.device_ref.v1") || 0x00 || canonical_ascii)` 的完整 64 lowercase hex；与 `adbflow.install.identity.v2` 显示域、无盐 digest、10-hex alias、16-hex mask、进程临时 key 分离。
- pending、envelope、authorization、intent.list、intent.dispose audit、original_pending 与公开历史只使用 device_ref；r1 audit digest 为 `original_pending_sha256`，定义固定为 immutable redacted snapshot 的 canonical UTF-8 JSON SHA-256。
- 旧 2.0 pending/history/audit 保持旧版本内部证据；active 仅在 canonical 锁/epoch 完整、K 有效且唯一定位时原子迁移到 r1，原字节入 `legacy-quarantine`，保留 intent UUID、phase、write_dispatched、observed_transition、verified、scope、时间戳、original_device 与 provenance。generic/MAP/无盐 legacy display 标成 untrusted，绝不满足新 Popen/write precondition，也不在 public list/export 输出 canonical。
- `intent.dispose` 可由已存 UUID/device_ref 加确认执行；serial 仅可选兼容定位，缺 K 不重 derive。ACL 保护内部 locator 提供 canonical 锁/epoch 定位。
- r1 不支持轮换或原地替换；未来轮换须另签版本化 key generation/device_ref 迁移修订。

## 从 90c 保真的语义

`state_exit`、`modes`、`exit_catalog`（230 行，canonical JSON SHA-256 `956d42993f7112c2798b70d4105bb91f3fe3f30b900768366890eb6837bf99d4`）、`reason_definitions`（46 项，SHA-256 `399b429e681e18556f95ad7e1d72c5ed4bae37b6633e8e32291fe4dc0ce6c1d2`）、`catalog_axes`、`pending_effects`、`reachability_freeze`、`observation_contract`、`truth_model`、写前安全路径、dispatch/marker/overlay、SSID、manual/next、local_state_writes 与 v1 preservation/mapping（142 组合，SHA-256 `bcba5f6032c342c9ddc12c61b943fc0b489e5e47d67becce2f36fa0a28743a12`）逐对象保持与 90c 相同。API37、空认证矩阵、真机写/登录/正例/认证冻结均保持。

改变的既有语义对象仅为 M7 所需投影：`operations`（仅 intent.dispose 可选 locator）、`envelope_fields`、`pending_binding_policy`、`pending_intent_schema`、`local_disposition_policy`、`local_disposition_audit_schema`、`b3_authorization_linearization`、`identifier_and_path_policy`、`data_shapes`、`operation_data`、`local_write_semantics` 与 `global_parse_reason`。另有新版本化 provenance、legacy/quarantine/locator schemas、`device_identity_policy` 与 `legacy_2_0_migration_policy`。

## 语义投影

- 90c 历史 pinned 投影：`5c392c04e0cab969cce2e2b10ee26ad6b7cbb8d9a8d6ea725c95d462b9a33e22`。
- r1 新投影（含 ID/schema 与全部 new M7 语义）：`2a93fd3be8a5970d0e1121bd90b1c84d6743920c14de0a9d869e9be9cc761da5`。

## 已执行验证（f41f450 的禁 CRLF Git archive）

在解包后的只读同字节树执行：

| 命令 | rc | 实测结果/耗时 |
|---|---:|---|
| `py -3 tools/render_contract_v2_doc.py` | 0 | 生成 `contract-v2.md` 186563 bytes、review 12051 bytes；0.578 s |
| `py -3 tools/render_contract_v2_doc.py --check` | 0 | 两生成文档匹配；0.980 s |
| `py -3 tools/validate_contract_v2.py` | 0 | 14 operations、46 reasons、230 rows、142 v1 pairs；`CANONICAL_ARCHIVE_RAW_LF_GATE`；1.111 s |
| `py -3 tools/validate_contract_v2.py --self-test` | 0 | `SELF_TESTS_OK 89/89`；保留原 23 类并新增定义/生命周期/legacy/public 注入及实际 HMAC/迁移 oracle 负例；3.530 s |

归档验证中 v1 raw LF：46858 bytes，SHA-256 `3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e`。f41f450 archive 大小 1290240 bytes，SHA-256 `a90548bea9f6f169d6e70da31a5db87c3a1227b19261540a05f90d00ea32235b`。

已核对的六个候选产物字节：

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `src/adbflow/contract_v2.json` | 352746 | `a7a82cd9ed338cd9e4d143802c1aab80b4c2d55ee9c8390ddd6c0e62944f4fee` |
| `src/adbflow/contract_v2.schema.json` | 97621 | `0aa8905ce38e4b61207fad3db4a807b83038b048bc99fbb325067cfd92abfaeb` |
| `docs/phase1/contract-v2.md` | 186563 | `29fd43737d53f8eaf61c83d8065db413dae0dc0302697d6f6a9be0ea73264a11` |
| `docs/phase1/contract-v2-candidate-review.md` | 12051 | `7ee7082356a7684d9f09339a54ed10d3945bca493c3b8ce0e07dfaa29a43913e` |
| `tools/render_contract_v2_doc.py` | 25031 | `118498cb12ed00237ddb0f5f8458958a725f1fe24ed2c1b41e633bea01a35a0f` |
| `tools/validate_contract_v2.py` | 107187 | `e91d5b1f3b996f9b5a1da6262d5f3ff4bfc6da3a38795a3d51b167d4322ed7ae` |

## 交架构师决定的未决点

1. ACL 保护内部 intent locator 是否就是缺 K 时纯本地 disposition 的批准机制。
2. 当只剩无 canonical 的 pending/history/audit 时，任意 exact-32-byte 错 key 与正确 key 无法由运行时区分；是否在首次 r1 provisioning 另设受 ACL 保护的非密钥 key commitment，或只接受带来源验证的备份恢复。
3. active 2.0→2.1 显式提交由哪个受保护迁移命令/恢复触发器授权；r1 已定事务、锁/epoch、quarantine 和 provenance，不新增公开 operation 名。

最终完整 HEAD、最终 archive 哈希及 clean 状态是提交后的交付元数据，由 worker 回报记录；本备忘本身不自签任何状态。
