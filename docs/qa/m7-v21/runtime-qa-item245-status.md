# Item245：A-only runtime 候选交付契约与证据门——历史快照（已由 Item249/250 三阶段裁定取代）

> **历史状态说明（2026-12-30）**：本文件与 `qa/m7_v21/item245_status.json` 记录 commit `7804f33f14b93d61615968d0f54a20ef293295b2` 的 Item245 接口快照，保留用于历史追溯；旧 selftest evidence `docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json` 原字节未改。当前权威状态与三阶段口径见 `docs/qa/m7-v21/runtime-qa-item250-status.md`、`qa/m7_v21/item250_status.json`、`docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md` 与 `qa/m7_v21/item249_architecture_ruling.json`。旧 READY_FOR_A_ONLY 已被 Item249 废止。

| 项 | 历史快照值 |
|---|---|
| 历史状态 | SUPERSEDED_BY_ITEM249_ITEM250_HISTORICAL_SNAPSHOT |
| 历史快照 commit | 7804f33f14b93d61615968d0f54a20ef293295b2 |
| 起点 clean HEAD | bf8e2e70976aa9492d0539319a5075d947675e4c |
| 分支 | `qa/adbflow-v21-m7-runtime-qa-178`（历史） |
| 权威 corrected freeze | 6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1（未变） |
| 历史 selftest | Item245 42/42 PASS，rc=0（证据保留；不是当前三阶段 Item249 selftest） |
| 历史 A74 状态 | 0 PASS / 0 FAIL / 74 NOT_RUN / 0 BLOCKED（Item249 当前仍相同） |
| B14 / C5 / 合计 | B14 deferred/NOT_RUN；C5 blocked；未测 19；总 93 PASS 0 / NOT_RUN 88 / BLOCKED 5 |
| 声明边界 | formal independent_qa_signoff PENDING_NOT_SIGNED；无 all-93/full runtime/H0/产品/release/认证/API37/设备 PASS |

Item249/250 新增并取代的接口：Stage1 PRELIMINARY_ABI_ONLY/NOT_READY/adaptor NOT_BOUND；Stage2 protected-trust-boundary actor enrollment addendum 与 final compiled pin build；Stage3 QA-only adapter + FINAL_READY_BOUND；external kill 仅 `QA_EXTERNAL_OS_PROCESS_DEATH_RECOVERY` 且只证 process-death recovery 状态机；recovery_child/test-only CONFIG_ROOT 不得进 production/QA entry；新外延须 `NEW_CONTRACT_OR_JOINT_ADDENDUM_REQUIRED/NOT_AUTHORIZED_BY_6DEA_ALONE`。

## 历史快照文件哈希（按 commit 7804f33f14b9 的字节计算）

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `qa/m7_v21/confirmed_freeze_6dea75f2.json` | 7329 | `93ef7b5a3be8e849a4ebd5fdde860324ec4e6ed8c4e5120fd2ac4f02ab355684` |
| `qa/m7_v21/freeze_6dea75f2_protected_blobs.json` | 10377 | `6731688f486c3a98ebb28fd4abff90146d4b1d6bd727b0c5131139b700654bbe` |
| `qa/m7_v21/runtime_candidate_delivery.schema.json` | 35064 | `72016d9aa9a08ed8313484254c8048da6d9017413425bc5b4e017e109357cfd3` |
| `qa/m7_v21/runtime_candidate_delivery.template.json` | 14216 | `a80bbfddb8dd3928c5f2b11a1283ba57862746c426bd00fc80d94fad9ffcf1b0` |
| `qa/m7_v21/runtime_candidate_preflight.schema.json` | 14932 | `569159d2ab1ba664e0b29783b84e3f1d89e34270b9d06766757b8fce1fade032` |
| `qa/m7_v21/runtime_candidate_delivery.py` | 50703 | `980aa4f72fe9aab80558328510eeb1fb3de4e0155a4d21c6528f5cabcb7204f4` |
| `qa/m7_v21/a_only_evidence.py` | 13625 | `3911ca5e32ef3fa7fb55dea8c9d38711148e29cd8cd20c179b7d090697d93ebd` |
| `qa/m7_v21/a_only_binding_profile.json` | 115790 | `63eea58c7dee08335ff1650943eaaef6e14083b1e151c1ff4bdbf07218626719` |
| `qa/m7_v21/runtime_delivery_selftest.py` | 39526 | `05937944ab50a38d40ed2984f4122bdcde68299ae08e61bcaa7b20962b4fa370` |
| `qa/m7_v21/evidence.schema.json` | 18215 | `4ebddb418c1aca7e23b686c95434b01348d5403b3afef097510ad47e8dfb638d` |
| `qa/m7_v21/owner_final_status.py` | 10301 | `4f69d59b891805cde659323ecfcc0ac8562a119194dc54f34542c325dcbb4a72` |
| `qa/m7_v21/owner_final_status_selftest.py` | 12037 | `95dbf5f5fdc6d90324e85cb78469300deab372f65c8cf00570074b6353e60453` |
| `qa/m7_v21/README.md` | 10254 | `bd6ab6578d33571b207ee911fa34a9416b96b96f84d0dc3885a921036e35b00e` |
| `docs/qa/m7-v21/runtime-a-only-candidate-delivery-contract.md` | 30821 | `b0fc778a3e77a9fcd0b0e74286080f9634c05358423a31728ea25b25b9430f2d` |
| `docs/qa/m7-v21/runtime-qa-plan.md` | 24467 | `e6308a914eef53447287fa711034c087d5fa5f544abc76c14a4f02d97e8465a2` |
| `docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json` | 6719 | `2ae130bc6fbd364dc1aef279a9a0b5852178aa0a6ca1ffd58f0114211cfe58f1` |
