# AdbFlow v2.1 Option1 authoritative freeze 5b650c91 最终独立 QA 核验

## 1. 结论

**QA 接受 5b650c9122ea00ec695f8596ef7fb967d375467a 作为权威 M7 v2.1 合同审阅基准（AUTHORITATIVE_FREEZE_CONFIRMED）。** 该结论基于对其唯一父 9ef7c291 的 metadata-only 差分、不可变 Git 对象、双 tar/成员、独立 projection、离线 validator/renderer 及 860/860 自测的复算，不是继承架构报告。

该 freeze **仍不是产品 PASS、runtime 已实现、最终 integrated SHA G1/G2、release、认证或真机/login/API37 授权**。contract 明示 status=APPROVED_FROZEN_AUTHORITATIVE、candidate_only=false、final_authority=true、authoritative_runtime_contract=true；architect signoff APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF，independent QA signoff 仍 PENDING_NOT_SIGNED，仅记录静态技术复核接受。production implementation 仅条件性授权开展 M7 runtime/隔离集成，且待架构确认该 freeze hash scope；product/release/certification/API37/真机正例均 FROZEN_NOT_AUTHORIZED/NO_GO，认证矩阵仍空。

QA 起点 d7440f3d1b28cd931f597900ced90587eb5b6e3f；只新增本报告与同名 evidence JSON；未改候选/runtime/tests/v1/90c/旧报告，未 push，未触真机/真实密钥/网络，未替架构或 QA 产品签核。

## 2. Git、metadata-only 差分与权限边界

- 候选 branch contract/adbflow-v2-m7-device-ref，HEAD 5b650c9122ea00ec695f8596ef7fb967d375467a，tree 0258de812450f0782a76f10add8bbe48f1eb0f79，commit 类型，唯一父 9ef7c29161770e0446014316e20e1fa33f91ae18；parent 与 90c ancestor rc0，merge-base(90c,HEAD)=90c。初始 status clean。
- 相对 9ef7 与 90c 均恰为七允许文件：contract_v2.json、contract_v2.schema.json、contract-v2.md、candidate-review.md、r1-memo.md、renderer、validator；runtime/tests/README/认证/v1 无路径。v1 blob a3486ef9…0c3f 与父/90c 相同。
- 独立递归 JSON 差分：contract 35处变更均在 authority/candidate_review/revision/status/governance_boundaries/not_covered/production_implementation_start 的元数据；schema 18处变更仅 title、description、x-authority、x-candidate-authority 子字段。$defs、type、required、properties、additionalProperties、enum、const、pattern、allOf/anyOf/if-then 等结构/语义零变化。
- validator 77 个顶层函数逐 AST 哈希对比，仅 validate_catalog、validate_schema、self_test 变更；**所有 oracle_* 函数零变化**。前三者为权威状态常量/断言与三条状态元数据 tests，不是 oracle/semantic/test vector 弱化。renderer 仅状态/签核显示文字；生成文档与语义 projection 和父保持一致。
- 权威元数据绑定 reviewed_candidate=9ef7c291、tree=5856dd2dd2def803ad330dc7e5447c4c53083512、semantic_projection=b842c123…f72a4、approved_date=2026-12-30、counts 14/46/230/142。independent_qa_signoff=PENDING_NOT_SIGNED；product_pass=NOT_CLAIMED_NOT_AUTHORIZED；release_status=NOT_RELEASED_NOT_AUTHORIZED；production_implementation_start=CONDITIONALLY_AUTHORIZED…PENDING_ARCHITECT_FREEZE_HASH_SCOPE_VERIFICATION；API37/certification/real device frozen no-go。

## 3. 双归档、PAX、pin 与离线执行

Git 2.51.2.windows.1 实跑 core.autocrlf=false archive：无 prefix **2,222,080 bytes / 3825a61b8f5cc8415c8e18d6bddd5c8886883e0a2853d97e44bee9c590c090f7**；固定 prefix 同长 / **056d4f7a0b75881fd465bfd0b021ee56a89547a0ed4dc852277d6a951ae78de6**。原始 tar header 核查各含一个 Git PAX global header（type g）、73 type0、9/10 type5，无 x/链接/设备；73 payload 元数据/字节双 tar 一致，UTF-8、CRLF0、孤立CR0、NUL0；72非空LF结尾，tests/__init__.py空。

| 文件 | bytes | SHA-256 |
|---|---:|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |
| src/adbflow/contract_v2.json | 547,463 | 0ef43512ede693ab0fc648a6e0a01231c5075f71441cb133daf212ae21110d13 |
| src/adbflow/contract_v2.schema.json | 233,121 | b82819e9410ca6dd23e17fdf62a7385449018069dd2b395c13d548f5076a3d1f |
| docs/phase1/contract-v2.md | 292,406 | 57aba54e348d13f3c2bcad4227712cf8727d9d7e767776c0af6410b49cfdf67e |
| docs/phase1/contract-v2-candidate-review.md | 32,272 | f2d1a26f88a6bf775d1b99c395358d2b75e87ffc3b88f53576ee01b58adbbd3d |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 16,123 | d9f064a9009a997311094cc40a4f8b4fae46f95f5c994e59d2471079992edb60 |
| tools/render_contract_v2_doc.py | 39,692 | 24f50aa08036529e54f68afefea06a2658cf71d0724e382cd2738b5b5a8cf584 |
| tools/validate_contract_v2.py | 544,556 | 59a6913d757d8061d8753e733421f1e70f79cef72cdc7b977853547e3194a114 |

AST/literal 离线审计通过（仅安全标准库/renderer，无网络/process/os/ctype/ADB/eval/open），后隔离 py -3 -B：render-check rc0/198.909ms、render-write rc0/156.245ms且写回字节与归档相同、validate rc0/570.532ms、self-test rc0/12,011.028ms。860行stdout：860唯一名称、PASS860、expected非空且出现于observed860、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。独立计数14/46/230/142；68键 semantic projection **388,118 bytes / b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4** 与父/签核绑定一致；v1 raw/LF gate 46,858 bytes / 3b1577…e47e。

## 4. 最终 QA 判定与后续门槛

QA **接受 5b650c91 为权威 M7 v2.1 合同审阅基准**，因其是经 QA 独立复核的 9ef7 语义唯一 metadata-only freeze，且没有伪造 QA/product signoff。仍保留的限制：independent QA signoff 未签；产品 PASS、runtime/M7 最终集成、release、认证、API37、真机写/login positive 未授权；production implementation 只条件授权并待 freeze hash scope confirmation。后续仍需独立授权的 fake-root/runtime QA（CSPRNG/HMAC provenance、ACL/no-follow、锁内持久化、崩溃恢复），以及新干净 integrated P0 SHA 上的正式 G1/G2 与真机/认证/API37 独立门槛。旧候选/旧报告/90c/历史冻结状态不变。

机器证据：[phase1-v2-m7-authoritative-freeze-review-5b650c91.json](evidence/phase1-v2-m7-authoritative-freeze-review-5b650c91.json)。
