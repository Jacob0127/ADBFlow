# 014a8345 unsigned candidate 独立复核

**最终意见：unsigned 技术内容可接受供架构 v2.2 sign/freeze，附明确 runtime obligations。** R-1/R-2/F1-low已纳入修复；归档、projection、strict1297与实际标签集合独立复算，无新静态阻塞。仍非权威、产品、runtime/Windows/OS PASS。

QA起点9de0c0f9 clean；commit014a8345/tree089f0086335c6bd287fee6046fd139797c42b549/父9d6c0f3f/%G?=N；相对9d6恰5允许文件、相对5b65六含renderer；无runtime/tests/v1/历史。三归档独立命中：prefixed tar3,307,520/ea395d3773be90c9cf396c95e964e7bdb8f25bdc5d34a231946fcfcc6949e49a；raw tar3,307,520/6db9ec1dc36f96e48f0cbf3466201a765b47a918174a9a5b423b3ac95eaf73c1；Git zip671,288/a884263ac3cc553f53efb1d2524571b8ae8575030d83b73594fc842a1f47af9d；前缀adbflow-v2.2-r2-014a8345a8fc/。TAR安全解包，v1 raw46858/3b1577保持。

隔离renderer--check与validator均rc0；projection4ec58125650f82e40aef2e1045456c115cb45cc0d2ff6c97817420f91863d5aa、14/46/230/142、v1 canonical LF、markdown reproducible。strict self-test rc0/1297：1297 unique全PASS，empty expected/expected未命中/NO_EXCEPTION/UNEXPECTED/REJECTED_BAD_ACCEPT均0；365逐行prefix+932 run-level；名称sorted-newline SHA=36435900049b67d6fcff0a812033dd3e0205e85569fea05a9e5dae8b08aab7ac。offline85与精确耗时本轮未独立执行/仪表化，不冒称。

独立完整集合：b966957+340/14、f0f881+416/80、5b65845+452/15、99d1074+223/19、01501242+55/0，均1297；9d6/a862/012等其余按worker，本轮未独立完成。历史1052不改。

- **R-1 PASS静态：** observed与separate old_observed键集闭合到journal planned old/new refs并集，值匹配前拒未知路径；七CREATE rollback cut rogue/extra residual均拒且零推进。合法planned ABSENT省略/显式None、正walk、ROLLED_BACK absent保留。
- **R-2 PASS静态：** 每cut要求separate old_observed原始immutable state；首ROLLBACK_PLAN_PERSISTED省略不再回退observed；缺失/None/错态/presence/raw拒，正确mapping与后续cuts通过。
- **F1-low PASS：** 非布尔拒绝编码固定NON_BOOLEAN+safe有界repr hash，恶意ACCEPT_OK类名/抛错repr/字符串子类不注入marker不抛错；negative bad仅ContractError诊断或精确builtin类，合成TypeError目标文本不误计PASS；新增10项helper回归保持，当前1297无假PASS。
- **回归保持：** H-1 18字段plan绑定、H-2已规划role/raw闭包、M-1 phase-exact roles、F1-R shared strict sink；BC/CE/HCONS/HMIG/ELOCK/P0/P1/A-KEY保持，强fixture不证OS CSPRNG。

覆盖41 COVERED_STATIC/4 CONTRACT_GAP/7 RUNTIME_ONLY_PENDING；A-KEY-010在H-1直接负例后静态covered，四gaps H-MIG-006/H-CONS-001/E-LOCK-008/F-DUR-013，七BLOCKED不计PASS，cfc41P/45F/7B不继承。真实Windows/OS CSPRNG/强杀/掉电/new runtime SHA93待授权runtime；之后QA审new freeze，产品/真机/API37/认证/release冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-014a8345.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-014a8345.json)。
