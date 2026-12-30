# 9d6c0f3 unsigned candidate 独立复核

**最终意见：unsigned 技术内容可接受供架构 v2.2 sign/freeze。** H-1/H-2/M-1/F1-R已纳入修复，归档/projection/严格1287/标签回归实际复算，无新静态阻塞；仍非权威、产品、runtime/Windows/OS PASS。

QA起点418e9d27 clean；commit9d6c0f3/treee30b74fce4fdc619346852ed10bc50a7e75584f1/父a862/%G?=N；相对a862恰5文件、相对5b65六含renderer；无runtime/tests/v1/历史。独立三归档：prefixed tar3,297,280/5a2acd81655acd22579a26828ccc10949451f21d16bae15cc7d1333100015960；raw tar3,297,280/7f2401f30da04f5bf8e1dc1ddef9cda4fd37cf7c2a07fa5e994528a911ee72ae；Git zip668,915/5e2272527cba8b095826ea169d751cb9bdef3b7394eff17a87664b9a06ddc007；前缀adbflow-v2.2-r2-9d6c0f3fa1ef/。TAR安全解包，v1 raw46858/3b1577保持。

隔离实跑renderer--check、validator均rc0；projection925cc1174814e249678035f76c6ea82a31fed241f2c0194679a85f1f67052f48、14/46/230/142、v1 canonical LF、markdown reproducible。strict self-test rc0/1287：1287 unique全PASS，empty expected/expected未命中/NO_EXCEPTION/UNEXPECTED/REJECTED_BAD_ACCEPT均0；355逐行IN_MEMORY prefix+932 run-level；名称sorted-newline SHA=3877505e509bbbf80fd42cb3b48a27bab844bf2f343f61809bcae71cac6effe5。offline85与精确耗时未独立执行/仪表化，不冒称。

独立完整集合：b966957+330/absent14、f0f881+406/80、5b65845+442/15、99d1074+213/19、01501242+45/0，均1287；a8621268+19/absent1按worker，本轮未独立完成其日志集差。历史1052不变。

- **H-1 PASS静态：** 首次plan 18字段与immediately previous raw比较；created_at+1秒重算commitment SHA/current raw/self pin在KEY_COMMITTED/COMMITMENT_WRITE_PENDING/COMMITTED均拒；各staging ref/domain/version/len/SHA/HMAC/keySHA漂移拒，同plan walk通过；A-KEY-010恢复静态covered。
- **H-2 PASS静态：** 每个CREATE rollback cut无条件exact new角色/presence/raw闭包；pending-cleared/locator-clear-pending/locator-cleared/facts-verified任意locator/manifest reshape、错pin/partial/mixed拒；完整walk与ROLLED_BACK absent通过。
- **M-1 PASS静态：** phase exact allowed roles；SURPRISE_ROLE、PREPARED AUTH_KEY、KEY_WRITE_PENDING commitment、ABORT residual及错phase泄漏拒；合法staging/final通过。
- **F1-R PASS：** rec/ok/expect_ok共享精确结构化判定，仅None/True成功；False/0/ACCEPT_OK字符串/object/空串失败且拒绝文本不含可冒充ACCEPT_OK子串；19 helper回归与旧callback约束实施。当前1287无假PASS，父0150严格1240/1242保留。

覆盖41 COVERED_STATIC/4 CONTRACT_GAP/7 RUNTIME_ONLY：H-MIG-006、H-CONS-001、E-LOCK-008生产authority及F-DUR-013实际恢复为授权runtime条件；7 BLOCKED不转PASS。旧BC/CE/HCONS/HMIG/ELOCK/P0/P1/AKEY回归保持，强fixture仅结构非OS CSPRNG；cfc41P/45F/7B不继承。真实Windows/OS CSPRNG/强杀/掉电/新runtime SHA93待授权runtime；之后QA审新freeze，最终产品/真机/API37冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-9d6c0f3.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-9d6c0f3.json)。
