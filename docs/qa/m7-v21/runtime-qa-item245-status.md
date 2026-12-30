# Item245：A-only runtime 候选交付契约与证据门状态

| 项 | 值 |
|---|---|
| 状态 | **A_ONLY_BINDING_AND_ACCEPTANCE_INTERFACE_READY_WAITING_EXACT_RUNTIME_CANDIDATE** |
| QA 分支 / 起点 clean HEAD | `qa/adbflow-v21-m7-runtime-qa-178` / `bf8e2e70976aa9492d0539319a5075d947675e4c` |
| corrected freeze | `6dea75f225b86252130b02be914828727a85187a` / tree `51632f327fa57d524b8c77ea8644e310954906c1`；adbflow-phase1-v2-hardened-r2 / 2.2；APPROVED_FROZEN_AUTHORITATIVE |
| corrected annotated tag | `refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected` -> tag object `35c0b5b3387232746beeb76cb205cac3ca1d7cda`；ANNOTATED_NON_GPG_TAG；cryptographically_signed=false；commit %G?=N；治理批准非密码学签名 |
| QA exact review | HEAD `32d3df6e101e9ec5466901ef5437465b6bb66e77`；COMPLETED_ACCEPTABLE_FOR_ARCHITECT_FINAL_CONFIRMATION；reviewed_at 2026-12-30T15:59:26+08:00；仅 freeze 对象范围 |
| Architect final confirmation | PUBLISHED_CONFIRMED_CORRECTED_FREEZE；confirmed_date 2026-12-30（仅日期，不虚构时刻） |
| formal independent QA signoff | **PENDING_NOT_SIGNED** |
| runtime candidate | received=false；exact commit/tree=null；delivery manifest SHA-256=null；preflight SHA-256=null；QA-only adapter=未绑定 |
| A74 当前 | **PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0**；runtime tests executed=0 |
| B14 / C5 | B14=DEFERRED_BY_OWNER/NOT_RUN（模拟批准撤回、无 fault/cutpoint/seam）；C5=UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED |
| 当前总计数 | 93：PASS 0 / NOT_RUN 88 / BLOCKED 5；untested_non_a=19；总体 DEGRADED_OWNER_APPROVED_A_ONLY |
| 声明边界 | 无 all-93、full runtime、H0、产品、release、认证、API37、真机/设备 PASS；不继承 cfc |
| QA-only selftest | rc=0；42/42 PASS；scope HARNESS_SELF_TEST；runtime_tests_executed=0 |

机器状态：[`qa/m7_v21/item245_status.json`](../../../qa/m7_v21/item245_status.json)。交付契约与可直接发送的请求/模板说明：[`runtime-a-only-candidate-delivery-contract.md`](runtime-a-only-candidate-delivery-contract.md)。

## 当前关键结论

- 架构发布确认与 QA exact corrected-freeze 复核已完成；这只是 freeze 对象门禁，不是 runtime/product signoff，也不改变 A74 当前 NOT_RUN。
- 当前没有 exact 新 runtime candidate。未运行任何 runtime/fault/cutpoint/seams/A74 测试；未修改生产 runtime/candidate、冻结对象或旧报告/旧证据原始字节；未 push。
- 未来运行必须同时绑定 confirmed freeze identity、exact runtime candidate commit/tree/branch/archives、delivery manifest 文件 SHA-256、QA preflight record SHA-256（READY_FOR_A_ONLY）与 QA-only adapter binding。
- 冻结 contract 唯一明确命名的 protected API 是 `adbflow.protected.virgin_key_provisioning.v1`（另有明确 CLI bindings 与 closed request/result schemas）；其余 protected symbols/signatures 未冻结，必须由 runtime worker/lead 交付、QA 静态核对。
- 现有 harness 的通用 adapter 协议/临时根生命周期/脱敏/计数/退出码/schema 写入、oracle.py、windows_fs.py 与 matrix observation 字段可复用；`adapters/cfc731c9.py` 与 `candidate_worker.py` 绑定旧 cfc ABI/旧符号，不能用于新 runtime。候选到达后需新写 A-only runner、QA-only real-subprocess adapter 与 r2 fixture/OS observer。
- A74 中 F-DUR-012 的 symbolic `FAULT_INJECT` 仅表示 QA 构造畸形持久化 artifacts 后调用真实 recovery/validation 拒绝（无生产 fault seam）；E-LOCK-010/D-FS-011 的 `PROCESS_KILL` 仅表示 QA 外部终止一次性候选子进程（无候选 hook）。

## 当前待办（均需 exact 候选到达后）

1. runtime worker/lead 交付符合 `runtime_candidate_delivery.schema.json` 的 exact manifest、三归档、member-hashes.tsv、ABI/import closure/wheel/package 与边界材料。
2. QA 独立 preflight：Git identity/ancestry、55 个 protected frozen blob、全部 delta/diff、三归档重建与安全解包/member hashes、ABI 签名/无注入静态审查。
3. QA 在 QA-only 分支实现新 ABI 的 adapter/fixture/observer，绑定 exact candidate/manifest/preflight 后，逐项执行 A74 真实非特权 Windows 检查；任何 FAIL 阻断，未测保持 NOT_RUN/BLOCKED。

## 本轮 QA-only 文件与 SHA-256（排除 status 自身）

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

旧评估、旧 A-only 落账（`runtime-qa-owner-final-a-only-decision.md`、`runtime-qa-owner-final-status.json` 等）、旧 cfc runtime/证据与旧 self-test evidence 原字节保留。
