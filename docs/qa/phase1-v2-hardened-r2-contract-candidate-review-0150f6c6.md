# 0150f6c6 完整 HOLD 返工 unsigned candidate 独立静态复核

**最终意见：unsigned 技术内容可接受，供架构对 v2.2 r2 进行 sign/freeze，并附带明确的 runtime closure obligations；仍不是权威、产品 PASS、runtime/OS 通过。** 0150f6c68bdf192357c8c71ef7b5759069b9d051 已移除可伪造 Python authority/sealed 模型，将无法由静态同进程证明的6项明确归为 CONTRACT_GAP/runtime protected-component义务，其余39项静态覆盖、7项RUNTIME_ONLY_PENDING诚实分列。此前 f87 P0 private-seal 伪造在0150已不可用。

QA起点4344e87 clean；commit/tree9b1ac883ef6ea3d63f406f0e0e49eb5a5949a667/父f87a2f5e/%G?=N；相对f87恰5允许文件，相对5b65六文件含renderer；无runtime/tests/v1/历史修改。独立重打tar3,235,840bytes/42c4c4cf1c38468d58999a9452f438b6875a221d32e9293ff3c362426f88e731、zip657,170/310e9c3fb0e6f2d0414a23ef3d44903b9c2dcec72c897f7aefc54f7520ccca46均命中worker；TAR精确解包。UTF8/LF/CR0；v1 raw46858/3b1577保持。

隔离audit-hook实跑renderer --check rc0两文档匹配；validator rc0输出projection6a7b12894b595fcaf5ad8bc556d4e8a834dd27826a7b8a8cdfc6a458bdc8ab66、14/46/230/142、v1 canonical LF gate、MARKDOWN_REPRODUCIBLE_OK；self-test实际完成1242 PASS/0 FAIL。独立从实际stdout提取：1242 unique全PASS，empty expected0，expected未命中0，NO_EXCEPTION0，UNEXPECTED0；310行逐行IN_MEMORY_CONTRACT_ORACLE_ONLY，932 run-level；sorted-newline名称集合SHA=f7052e6b2e60b32444e1ac3f45b8e4fbb385a15c55ae4a881b9de6b672da3fc2。本轮未测精确耗时与85 unittest，均不冒称QA实测；worker数字仅参考。

独立完整名称集合：99d1093→1242保留1074/absent19/新168；b966971→1242保留957/14/285；f0f961→1242保留881/80/361；5b65860→1242保留845/15/397，均和1242。f87a/589c集合仅参考worker未独立取得日志，不冒称实算。历史1052计数保持。

## P0/P1审查

- **P0-1 authority PASS（诚实化）。** 实际字节中已无 ProductionTrustComposition、ProtectedAuthorizationContext 及两私有seal定义/可导入符号；生产trust observation模型为test-only内部验证，公共入口不再收/返回可伪造authority对象。H-MIG-006/H-CONS-001/E-LOCK-008明确列入CONTRACT_GAP：独立ACL config加载、受保护handle axes、非callable compiled dispatch与keyed/OS/process capability必须由授权runtime protected component实现；不能以同进程静态类型冒充。该诚实缺口是可审计的后续runtime条件，不阻断unsigned合同方向。
- **P0-2 fact-index PASS静态。** auth/opaque-fact-id-index/<fact_id>.json为同root全局slot，跨域同UUID碰撞；migration4/archive5角色为域特定closed集合，定向负例验entry raw、role/record/fact_id/intent/journal/refs/hash、碰撞重试、restart/rollback保留与错误slot/role；旧domain路径不残留。
- **P0-3 device_ref pointer PASS静态。** manifest/current pointer携带device_ref，closed device_ref_current_pointer schema及intents/.pairs/<device_ref>.device-ref-current.json路径；native/migration/cleanup角色含DEVICE_REF_CURRENT_POINTER，canonical raw及pointer→manifest→pending/locator/tombstone链正负例，直接slot仍禁。
- **P0-4 ABORT PASS。** actual_key必须None且final/staging absent；live key+empty outputs拒，正确abort正例。
- **P1-5/6 rollback PASS静态。** history/tombstone提交后仅forward CLEARED，仅prehistory可ROLLED_BACK；migration六closed role、10-step observed raw pin walk、integrated exact manifest/current/device_ref closure，缺/非canonical/错state-gen-ref/repin拒。
- **P1-7 weak-key PASS静态。** 新规则覆盖零填充/dominant/重复周期/低distinct熵/ASCII/C0/截断repeat等，强非周期fixture仅结构正例；真实OS CSPRNG provenance仍runtime-only。
- **P1-8/9 PASS静态。** candidate_iteration/schema/docs pin统一为unsigned候选；protected provisioning request/result closed，请求仅业务输入、无raw key/path/actor-root-epoch/authority/callback，结果固定exit/state/reason与非CLI/非device-write/无raw key/outside14ops flags。
- **P1-10 PASS。** derive_static_absorption_matrix由逐ID disposition派生，当前39 COVERED_STATIC/6 CONTRACT_GAP/7 RUNTIME_ONLY_PENDING，6 gaps为H-MIG-006/H-CONS-001/E-LOCK-008/A-KEY-010/A-KEY-011/F-DUR-013。cfc仍41 PASS/45 FAIL/7 BLOCKED/0 NOT_RUN，7 blocked runtime-only；无runtime PASS继承。

结论：这些6 gaps不需要以伪造静态authority或sealed对象来“关闭”；合同已诚实要求授权runtime protected component，属明确后续条件。因此可从契约审阅进入架构sign/freeze，但不能把0150称为runtime完成。新signed/frozen对象后QA须复核；新runtime SHA真实Windows ACL/ADS/reparse/link/handle/FlushFileBuffers/MoveFileExW、OS CSPRNG、强杀/掉电/乱序及93项必须重跑，7 BLOCKED不转PASS，产品/真机/API37继续冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-0150f6c6.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-0150f6c6.json)。
