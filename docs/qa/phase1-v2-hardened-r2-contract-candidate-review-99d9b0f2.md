# 99d9b0f2 BC/H-CONS unsigned candidate 独立复核

**最终意见：HOLD_CORRECTIONS_REQUIRED。** 99d9b0f2804ae447792e739436b2d42987c91b1b 的归档、projection、1093自测、标签digest/计数、BC-01–BC-11定向及多数H-CONS负例通过；但 QA发现剩余P0：oracle_trust_consumption接受调用方任意callable subject_validator，仅检查callable并通过其返回值，没有绑定compiled proof/evidence validator身份。恶意 lambda obj,raw: True 可与调用方自供expected ID/digest及shape-valid伪造proof配合绕过语义验证。

QA起点e214862 clean；HEAD99d9b0f2/tree3125d0d0065b3a14fea29e318067f9b80e3db587/唯一父012/%G?=N；相对012恰5文件（contract JSON/schema、generated docs、validator），相对5b65六允许含renderer；候选clean、unsigned pending。独立重打tar2,959,360 bytes SHA dace750c518fad55ea1168625a0a1c25df8d7567cfc654f0aeadb7d6714afb98、zip602,185 SHA60101c86e860c302cb88ccccd7b32f3ec58a3f9edeac133fe6ca3035aef6954c，匹配worker；tar已安全解包检查工具。

独立projection重算98 keys/539,344bytes/SHA335959af8d6f8e7c2aa0c660e47c74a839957d59617b7483dc8a20d846c44088；旧f2b/01298/535594/0cf4不混。v1 raw46858/3b1577不改。隔离工具环境下renderer --check、validator均通过，validator输出projection335959…、14/46/230/142与MARKDOWN_REPRODUCIBLE_OK；self-test实际完成1093 PASS。实际stdout独立计算：1093行全PASS、1093 unique、empty expected0、expected missing0、NO_EXCEPTION0、UNEXPECTED0；184行名称带IN_MEMORY_CONTRACT_ORACLE_ONLY，909行run-level；完整名称sorted-newline SHA=b1109a4989e0b83ae0e7c5e1361578c9e3a43cdd6e038b858e17355876cd84f7。

独立完整PASS名称集合：b966971→1093，保留966/absent5/新名127，和1093；f0f961→1093，889/72/204，和1093；5b65860→1093，853/7/240，和1093。历史1052计数保留。候选1093定向明确覆盖BC01–11和H-CONS负例；旧CE/F/A-KEY静态边界未继承runtime PASS。最终不因这些正项放行，而由下述新P0阻断。

## 剩余P0：H-CONS callable注入

tools/validate_contract_v2.py:1440 oracle_trust_consumption(... subject_validator: Callable[[dict,bytes],object])。函数约1461只做 not callable(subject_validator)；约1478对canonical/shape-valid subject调用 validation_result = subject_validator(subject_obj, subject_raw)，唯一判定是None/False才拒绝。实现没有：

1. subject_validator白名单/compiled function identity或内部闭包选择；
2. 忽略调用方参数而由候选内部按subject_kind选用oracle_pre_r1_upgrade_proof或oracle_migration_backup_evidence；
3. 证明expected_subject_id/raw digest/len来自独立编译配置而非同一调用方；
4. 防恶意 lambda obj,raw: True。

因此closed schema可挡住畸形字段，却挡不住一个closed-shape但密码学/issuer/backup语义伪造的proof/evidence：攻击者自洽填expected ID/len/SHA并提供true callable，函数继续验证caller所给registry/actor后返回NEW_SUBJECT_CONSUMED。这是callable-trust边界反例，静态source path已定位；现有1093中H-CONS负例只传真实/拒绝validator或错字段，没有恶意true callable case。

修法：移除公共callable参数；在oracle内部按schema_def/kind固定分派compiled oracle_pre_r1_upgrade_proof或oracle_migration_backup_evidence，并由受保护composition提供独立expected schema/ID/raw digest/len；对恶意lambda/替换validator/闭shape伪造proof加P0负例，有效exact正例及same-journal None idempotent边界保留。修复后新候选须重审。

## cfc/runtime边界

cfc仍41P/45F/7B，不继承PASS。真实Windows ACL/ADS/reparse/hardlink/handle/FlushFileBuffers/MoveFileExW、OS CSPRNG、强杀/掉电/乱序须新runtime SHA fake-root93项，7 BLOCKED未授权不计PASS。强非周期fixture仅结构/字节差异，不证明OS provenance；1093是contract static，不是OS/runtime通过。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-99d9b0f2.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-99d9b0f2.json)。
