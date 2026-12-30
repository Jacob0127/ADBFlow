# a862c4c3 QA 补充更正：整体接受受限、H-1/H-2/M-1/F1-R 未闭合

**最终意见：HOLD_CORRECTIONS_REQUIRED。先前 QA 对 a862c4c3 的 unsigned 静态整体接受及“撤销 ZIP HOLD即可供 freeze”已被 H-1、H-2、M-1、F1-R 新反例限定，不再作为架构 sign/freeze 依据。** ZIP provenance 修正本身仍有效；原报告及 ZIP addendum 保留不改，本 addendum/evidence 取代其最终门槛意见。

## 直接源码/反例确认

- **H-1 P0 virgin plan跨revision TOCTOU：源码确认。** _test_only_oracle_virgin_key_provisioning_state约3411–3432解码previous raw并核身份/phase，但约3470–3495 derive_planned_commitment_bytes从**当前** journal.created_at/planned fields重建承诺；后续staged/final/KEY_COMMITTED/COMMITMENT_WRITE_PENDING只验当前视图，从未将当前14字段计划与previous_journal不可变计划比较。架构直接反例：revision3 KEY_COMMITTED/COMMITMENT_WRITE_PENDING保持K1/HMAC与合法previous rev2，只改current created_at+1秒、planned_commitment_sha及current raw/self pin，被接受VIRGIN_PHASE_STATE_VERIFIED。须首次authored plan后锁死计划/commitment raw/created_at/source/staging refs及HMAC，后继逐字段同值；加各revision drift负例。A-KEY-010不得继续声称COVERED_STATIC。
- **H-2 P0 CREATE rollback cut可改形：架构直接oracle与源码路径确认。** ROLLBACK_NEW_PENDING_CLEARED及后续pending已清/verification cuts正确期望pending ABSENT/locator等角色，但NEW角色整体pin比较在部分step跳过；ROLLBACK_REQUIRED仅old_ok即可返回AUTHORIZED_FACT_PRESERVING，观察的locator可换成任意reshape bytes。保持raw/pin/previous/original old不变仍接受，直到最终ROLLED_BACK exact target才拒；pending未清前reshape有拒。须为每step/crash cut定义完整allowed old/new/mixed/ABSENT角色矩阵并**每step无条件**验生成raw pins/闭包，四cut均负测且保留正walk。
- **M-1 P0/高 unknown output role静默忽略：源码确认。** 约3458只outputs.get四个已知角色，后续只验这些值，未检查set(outputs)等于phase allowed roles。KEY_WRITE_PENDING staging {KEY_TEMP_STAGING:K1, SURPRISE_ROLE:bytes}及VIRGIN_PREPARED加未知角色均返回VERIFIED。须按phase/mode给exact closed output-role matrix（允许项及absent/present），额外、拼错、错phase/泄漏角色fail-closed，零状态变更。
- **F1-R证据严格性：源码/架构确认。** 当前1269无实际假PASS，acceptance_result已把False/0/object编码REJECTED_BAD_ACCEPT；但通用rec仍expected in observed判passed，且ok会把字符串/其他值转为以REJECTED_BAD_ACCEPT:开头的observed。后者仍含ACCEPT_OK子串：若回调返回字符串ACCEPT_OK，会被误记PASS；旧expect_ok约4997仍result is not False，也可能放过真值。须PASS汇点用exact equality或结构化passed bool，不接受子串；ok只None/True且非bool不得成功，收严/替换旧expect_ok，并经实际ok→rec汇点回归False/0/'ACCEPT_OK'/object全部FAIL。

## 正项、覆盖与边界

ZIP证据修正继续成立：交付664383/e31dd7d3…4c06可复现，tar/raw hash、projection5459f4ed…a16b、v1、1269打印与337+932作用域不变；这些正项不能抵消未覆盖P0。41 COVERED_STATIC/4 GAP/7 RUNTIME从逐ID派生，但H-1使A-KEY-010 covered不可靠；H-2/M-1/F1-R须修后重新派生。H-MIG-006/H-CONS-001/E-LOCK-008/F-DUR-013仍为runtime authority/durability条件，需修后确认分类。cfc41P/45F/7B不继承；Windows/OS CSPRNG/强杀/掉电/new runtime SHA93、四gaps与七BLOCKED仍待授权runtime，产品/真机/API37冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-a862c4c3-sr-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-a862c4c3-sr-addendum.json)。
