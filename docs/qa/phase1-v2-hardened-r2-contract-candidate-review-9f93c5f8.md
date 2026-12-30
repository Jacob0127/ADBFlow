# 9f93c5f8 unsigned candidate 独立复核

**最终意见：unsigned 技术内容可接受供架构 v2.2 sign/freeze，附明确 runtime obligations。** exact Git 完整对象9f93c5f8c999d7cd2b19b374d0740f85833793a1；B-1/B-2/B-3已纳入，归档/projection/strict1301本轮复算无新阻塞；仍非权威、产品、runtime/Windows/OS PASS。

QA起点6faf42ad clean。Git rev-parse消解邮件HEAD转写差异：commit9f93c5f8c999d7cd2b19b374d0740f85833793a1、tree87f9543cb4438fd816c3190e6cd490678b47fd58、唯一父014a8345a8fc67d5907b2267e940031b0ab56a8f、%G?=N；相对014a恰5允许文件、相对5b65六含renderer；无runtime/tests/v1/历史。三归档独立命中：prefixed tar3,317,760/382286ed551e38cb9d4239499e41b402dc220e0595c6665e38b6270d9c73f0e5；raw tar3,317,760/9d4208a7ada1d94b7f1ed68b1d97bf1b96bdcaccddc2b81b3f3075ae6da874f8；Git zip672,876/55d97a9cff1b4a92abab2c70f13f94118254811026ff97442d9615d02a5bd439；prefix adbflow-v2.2-r2-9f93c5f8c999/。TAR安全解包，v1 raw46858/3b1577保持。

隔离renderer--check、validator均rc0；projection3bb6c009786f97f498cb55d12a0b2a2b6cd91346a9928f96fbf4e72a17497a60、14/46/230/142、v1 canonical LF、markdown reproducible。strict self-test rc0/1301：1301 unique全PASS，empty expected/expected未命中/NO_EXCEPTION/UNEXPECTED/REJECTED_BAD_ACCEPT均0；369逐行prefix+932 run-level；名称sorted-newline SHA=94f0908406895bf618e5813e250135b2f092dfab286853a01043527c12d052fa。offline85与精确耗时本轮未独立执行/仪表化，不冒称。

独立完整集合：b966957+344/14、f0f881+420/80、5b65845+456/15、99d1074+227/19、01501242+59/0，均1301；014a1297+4/0等其余按worker，本轮未逐一集差。历史1052与旧严格计数不改。

- **B-1 PASS：** 源码3147在native CREATE rollback且old_observed is observed时拒，独立于is None；所有cut不接受同对象身份别名。缺失/None/空/错旧态/presence/raw拒，distinct正确旧态内容通过。合同限定distinct显式对象及可信immutable CREATE_ARM快照内容pins；same-content Python copy来源无法由单值oracle证明，真实provenance由runtime不可变存储/可信读取承担，不冒称静态不可伪造来源。
- **B-2 PASS：** acceptance_result捕获repr及UTF-8 backslashreplace encode的BaseException；KeyboardInterrupt/SystemExit/恶意repr/孤立代理项不逃逸，固定REJECTED_BAD_VALUE:NON_BOOLEAN:64hex且passed=False，无ACCEPT_OK marker。None/True exact accept，其它拒。
- **B-3 PASS：** negative_exception_observation用type(exc) is exact TypeError/ValueError/KeyError/ContractError；同名Fake/子类不冒充，真正exact builtin按精确标签通过，正标签exact equality。合成TypeError文本不误计，negative guards重跑，4项新direct与旧helper保持。
- **回归：** R-1闭键集/正walk、R-2 distinct要求、H-1 18字段plan、H-2 planned角色/raw闭包、M-1 phase roles、F1-R sink；BC/CE/HCONS/HMIG/ELOCK/P0/P1/A-KEY保持。强fixture仅结构，不证OS CSPRNG。

覆盖41 COVERED_STATIC/4 CONTRACT_GAP/7 RUNTIME_ONLY；四gaps H-MIG-006/H-CONS-001/E-LOCK-008/F-DUR-013，七BLOCKED不计PASS，cfc41P/45F/7B不继承。真实Windows/OS CSPRNG/强杀/掉电/new runtime SHA93待授权runtime；之后QA审new freeze，产品/真机/API37/认证/release冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-9f93c5f8.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-9f93c5f8.json)。
