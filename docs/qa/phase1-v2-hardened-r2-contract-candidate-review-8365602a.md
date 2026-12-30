# 8365602a unsigned candidate 独立复核

**最终意见：unsigned 技术内容可接受供架构 v2.2 sign/freeze，附明确 runtime obligations。** exact对象8365602a2fdf741b31038403c5db5ed904f69027；B2-MED与B-3已修复，TAR/ZIP解包工具与strict1303实际运行；仍非权威、产品、runtime/Windows/OS PASS。

QA起点53eeaaa2 clean。commit8365602a/treec117d44db2d9513defb4093c5abde55b3d929adc/父9f93c5f8/N；相对9f93五允许文件，无runtime/tests/v1/历史。三归档命中：prefixed tar3,328,000/526e2eebba063bf3546638296693a881ea41f70698d0f70916f649d3c69f60b4；raw tar3,328,000/02e7594a33293c81a72ae3805fe4bf66edc7a0317e4731e46fd594dade1a8e73；Git zip675,319/6cb96f5d16116db5461fbecaff167ea0bf0bef9c4a52158250a80c567ab3eb1c；prefix adbflow-v2.2-r2-8365602a2fdf/。v1 raw46858/3b1577保持。

TAR/ZIP分别安全解包运行：renderer--check、validator均rc0；projection d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f、14/46/230/142、v1 canonical LF、markdown reproducible。strict self-test两解包均实际完成1303/1303 PASS。stdout：1303 unique全PASS，empty/未命中/NO_EXCEPTION/UNEXPECTED/REJECTED_BAD_ACCEPT均0；371逐行prefix+932 run-level；sorted-newline SHA=315407fc76a41d71f3df0eea3e003e2175db6e2232675aa31a923bbd4731d53b。offline85与精确耗时本轮NOT_RUN/未仪表化。

独立完整集合：b966957+346/14、f0f881+422/80、5b845+458/15、99d1074+229/19、01501242+61/0，均1303；014a1297+6/0、9f931301+2/0等按worker未逐一重跑。历史旧计数不改。

**B2-MED PASS：** 模块加载时固定_NATIVE_ACCEPTANCE_SHA256与fallback digest，acceptance_result闭包绑定native callable；repr/backslashreplace/native digest/64lowerhex shape全在BaseException内，异常/非法形状固定fallback。QA恶意__repr__重入把validator.hashlib换成抛KeyboardInterrupt或返回ACCEPT_OK假hasher，两种均实际返回固定REJECTED_BAD_VALUE:NON_BOOLEAN:610646dcca09574e14ae4427e0b72a4767e5811a87e2206c8900748d6df997af；无逃逸/无marker/sink=False，finally globals_restored=true。None/True accept，其它拒。诚实限定同进程Python不能防任意并发篡改。

**B-3 PASS：** ContractError坏参数__str__/__repr__抛KeyboardInterrupt实际返回UNEXPECTED_ContractError_STR_SAFETY；同名fake/子类不冒充exact builtin/ContractError，真正exact类正常；negative guards保持。

B-1/R-1/R-2/F1-low/H-1/H-2/M-1/F1-R及BC/CE/HCONS/HMIG/ELOCK/P0/P1/A-KEY保持。旧6a7是遗留锚，当前r2 pin/gate=d5d3…370f。覆盖41 COVERED_STATIC/4 CONTRACT_GAP/7 RUNTIME_ONLY；四gaps E-LOCK-008/F-DUR-013/H-CONS-001/H-MIG-006，七BLOCKED B-HMAC-005/C-FACT-004/C-FACT-005/D-FS-004/F-DUR-007/F-DUR-008/F-DUR-011不计PASS，cfc41P/45F/7B不继承。真实Windows/OS/新runtime93及G1/G2待授权，产品/真机/API37冻结。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-8365602a.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-8365602a.json)。
