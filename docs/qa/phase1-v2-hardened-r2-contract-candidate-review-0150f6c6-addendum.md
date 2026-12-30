# 0150f6c6 QA 补充/更正：先前接受已被新反例限定

**最终意见：HOLD_CORRECTIONS_REQUIRED。先前 QA 对 0150f6c6 的 unsigned 技术接受已被 SR-01–SR-04 及 F1–F4 新证据限定，不再作为架构 sign/freeze 依据。** 旧报告保持原样；本 addendum/evidence 取代其最终门槛意见。原归档/投影/1242数字仍成立，但1242非严格全通过：实际日志2条 ACCEPT_OK:False 被ok()误记PASS，严格为1240/1242。

## QA直接确认的P0

**SR-01源码确认。** exact0150 validator _test_only_oracle_virgin_key_provisioning_state 在VIRGIN_PREPARED/KEY_WRITE_PENDING分支只有final/staging输出可见时才检查actual_key；PREPARED带non-null actual_key且outputs空绕过并返回VIRGIN_PHASE_STATE_VERIFIED。KEY_WRITE_PENDING live final exact+key_temp None进入published forward分支，但未独立要求final observation绑定actual_key/identity。须PREPARED要求actual_key=None；KEY_WRITE_PENDING区分final absent/temp absent、exact final+no temp+verified read、exact temp+final absent；abort-only仅全absence，unknown/mixed fail-closed。

**SR-02源码确认。** validate_commitment_plan只查domain/version、planned key SHA、HMAC hex、长度正整数、SHA regex；未从确定可恢复canonical commitment bytes派生比较planned byte_length/SHA。错误长度1或错误64hex在K未发布时仍可能携带错计划至不可逆发布。须定义确定canonical planned commitment raw并比较len/SHA/HMAC；无法重算时K absent/staging fail-closed；错len/SHA各阶段负例。

**SR-03架构直接oracle结果。** CREATE_ARM old absent/new pair present，证明Popen未启动后回滚需删新pair回old absent，但rollback矩阵只PRESENT→PRESENT；ROLBACK_PRE_POPEN schema强制old角色非空，无法ROLLED_BACK到absent。须CREATE-specific old absent矩阵、new absent终态/pointer删除raw-first crash cuts；或明确terminal abort，不能同时声称可回滚。

**SR-04架构直接反例。** popen_possible_after_crash必填但恢复未消费；可设true且popen_admission NOT_REQUESTED仍rollback。须true⇒OUTCOME_UNKNOWN/forward-only/pending保留/禁rollback；false也需可靠admission观察；补true rollback拒/合法forward。

## F类证据质量

- **F1高，实际确认。** validator:6229附近ok()把False转为ACCEPT_OK:False，rec按expected子串在observed判PASS。QA exact0150日志两条：H-CONS-001 no public oracle_* entry accepts authority/context/registry/expected/callback parameters；H-MIG-006 monkeypatched seal sentinel cannot enable any public authority oracle，均PASS但observed=ACCEPT_OK:False。严格1240/1242。ok须仅None/True成功，False/其他失败，并加helper regression。
- **F2中。** validator:2180 oracle_bootstrap_expected_artifacts公开收expected_registry_id/SHA；policy却称无public oracle接收caller expected registry/digest，扫描False被F1伪PASS。改private/test-only或收窄政策，并allowlist/参数覆盖一致。
- **F3中低。** schema/oracle要求PAIR_COMMIT_POINTER/DEVICE_REF_CURRENT_POINTER并链验，旧文仍只写intents pointer或把device_ref index称immutable而mutate/cleanup替换。统一device_ref current→intent current→manifest→pending/locator/tombstone；每已提交pointer版本immutable，only planned old/new raw-pin journal可替换，每device_ref唯一current slot。
- **F4低中。** E-LOCK-004缺locks_ok=False/并发负例只有正walk；flush仅拒NOOP marker无真实primitive；protected-read ACL/ADS/identity为bool决策表；H-MIG-002无public envelope执行；ordinary actor caller字段未认证。可轻量补的lock/confirmation应补，其余标model-only由runtime实证。

## 覆盖/边界

H-MIG-006/H-CONS-001/E-LOCK-008可保留runtime production authority closure条件；SR01/02使A-KEY-010/011有确定性静态反例，不能后置runtime；F-DUR-013须SR修复后重派生。39/6/7摘要受F1假PASS/SR影响，须重derive。cfc仍41P/45F/7B，7 blocked不转PASS；真实Windows/OS CSPRNG/强杀/掉电/93项仍待授权new runtime SHA。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-0150f6c6-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-0150f6c6-addendum.json)。
