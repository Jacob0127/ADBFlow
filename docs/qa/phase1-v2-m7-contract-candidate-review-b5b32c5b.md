# AdbFlow v2.1 Option1 新 unsigned 候选 b5b32c5b 独立 QA 复核

## 1. 结论

**HOLD_REWORK_BEFORE_FREEZE / HOLD。** 对精确不可变对象 b5b32c5beeb0a5afdc326a1d1439edfaad86cf2d 的 Git 身份、七文件范围、双 tar/PAX/成员、离线四入口、801/801 自测、68 键 projection 及真实 90c fixture 均已独立复算。上一轮 QA-FFA-04 的 1–6 位小数秒 profile、非法范围、精确微秒排序和 14 个失败反例已真实关闭；QA-FFA-02、递归数组/完整 registry、fresh consumption、HOLD-1/HOLD-2、QA-B077-01..08 及全部旧回归均保持通过。

**架构师对同一 b5b32c5b 的正式 HOLD 与本 QA 独立复现一致。** 剩余两项均属时间处理，而不是产品/runtime 问题：

1. **QA-FFA-05，高：跨记录 timestamp 身份仍按原字符串字面比较。** 双方分别通过 closed schema、raw bytes/SHA pin 与单记录 trust-time，并协调重算所有 raw/pin 后，四个同 UTC 微秒 instant、仅 Z/offset 表示不同的合法关系仍被误拒。这是合法输入 fail-closed，不是安全绕过，但会错误禁止合法 provisioning/migration。
2. **QA-FFA-06，中/低：合法年份边界加 offset 归一化泄漏 OverflowError。** 9999 年末负 offset 跨到 year10000、0001 年初正 offset 跨到 year0 时，parser 与 schema/trust/provisioning 抛原始 OverflowError，不是受控 ContractError/schema false；可能破坏统一错误边界。

本结论不是权威、QA/product PASS、runtime/M7 最终集成、release、认证、真机/login/API37 授权。对象仍 r1-review-rework-7、CANDIDATE_PENDING_ARCHITECT_SIGNOFF、unsigned/HOLD、final_authority=false、authoritative_runtime_contract=false。所有 K/UUID/serial/state/journal/proof/anchor/备份/时间输入均为 QA 合成值；未读真实密钥、设备、外部状态，未运行 runtime、pytest、ADB 或网络。QA 只新增本报告与同名 JSON；候选、生产代码、v1、90c、tests、README、认证、API37 与旧 d3cf/3e511/ffa5 等证据未改，未 push。

## 2. 精确 Git 对象、范围、双 tar/PAX

- QA 起点：Xiaowei/adbflow-qa-stage1，HEAD d3cfb587f2361439f758779c3b16e966e40bf64b，tree 6c6faad0e3540dcbf8c589ee1becf497b131edab，初始 status --porcelain=v1 --untracked-files=all 为空；最终新 HEAD 由 worker 回执报告。
- 候选：contract/adbflow-v2-m7-device-ref，commit HEAD b5b32c5beeb0a5afdc326a1d1439edfaad86cf2d，tree 584bfbe7cea3395b9e168a7726e1981f9403eefd，唯一父 3e51139ffa30e4f08187509264755a26c226aa8f；3e511 与 90c5b5f0fec5406e94a8342a12598a680a63aec1 均为祖先，merge-base(90c,HEAD)=90c；初始捕获 status clean。QA 全部 hash/解包/重跑只绑定先捕获的不可变 commit；QA 完成后最终观察其他 worker 已在共享候选 worktree 开始下一轮 WIP，contract json/schema/validator 三文件 modified，HEAD/tree 未变，本 QA 未写候选工作区。
- 相对 3e511 与 90c 均恰为七允许路径：docs/phase1/contract-v2-candidate-review.md、docs/phase1/contract-v2-m7-device-ref-r1-memo.md、docs/phase1/contract-v2.md、src/adbflow/contract_v2.json、src/adbflow/contract_v2.schema.json、tools/render_contract_v2_doc.py、tools/validate_contract_v2.py。无 runtime/tests/README/认证/v1 路径；v1 blob a3486ef9c1443b40993709e0331bde953f830c3f 与 90c 相同，state/intents/redaction blob 相同。

Git 2.51.2.windows.1 实跑 git -c core.autocrlf=false archive --format=tar 到 QA ignored artifacts：

| 归档 | bytes | SHA-256 | tarfile 可见成员 |
|---|---:|---|---|
| 无 prefix | 2,160,640 | 80f22ccd68a483a62f8b4cdec00cb1efa4200523125739316ed666890de69566 | 82 = 73 file + 9 dir |
| prefix=adbflow-v2-m7-device-ref-contract/ | 2,160,640 | 8481fa25450d885e6fe73706c4260e3b2ec6342c414dd6bd0e3a1dce83652076 | 83 = 73 file + 10 dir |

原始 512-byte header 扫描：每个 tar 仅一个 Git pax_global_header（type g、52-byte payload），无 type x/长名/链接/设备；其余仅 73 type0 和 9/10 type5。无 prefix payload region end=2,158,592、尾零2,048（end blocks1,024 + 10,240-record pad1,024）；prefix end=2,159,104、尾零1,536（end blocks1,024 + pad512）。两者均结束于第211个10,240-byte record，因此虽然 prefix 多一个512-byte目录 header，其 blocking pad 少512，总长同为2,160,640。

相对父3e511，七修改成员 payload 共增39,721 bytes：contract +8108、schema +7846、md +4391、review +349、memo +1726、renderer +349、validator +16952。加上 512-byte header/padding 与10,240分块后，无 prefix 长度增40,960，prefix 增30,720；当前 prefix 与无 prefix 等长。没有新增/隐藏成员。双 tar 73 payload 的 type/mode/mtime/uid/gid/uname/gname、大小、SHA 全等，mismatches=[]；解包磁盘与 tar raw 零差异；73 UTF-8、CRLF0、CR0、NUL0；72非空文件LF结尾，tests/__init__.py空（0 bytes / e3b0c442…b855）。

| 实际文件 | bytes | SHA-256 |
|---|---:|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |
| src/adbflow/contract_v2.json | 539,880 | c3e12ea0461ac14846910c036baae0da037ecaf958f0a248e2d60abbd2272c53 |
| src/adbflow/contract_v2.schema.json | 228,605 | 4bec87927613a465bf8253156e3f07188212c1285345c50395fcca2183132b9a |
| docs/phase1/contract-v2.md | 287,346 | 46a09ae6c14bb36f89a8c97f22267d0800b42b193aca216830727897014006b8 |
| docs/phase1/contract-v2-candidate-review.md | 31,053 | c4630c754ff749854f0e5a01cde7f16091167b226c12698a319d2cce350bf493 |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 11,836 | 2a0b732be145cad24a28cc04d93ccac01f16faec125faa317e9bd02fe27f6733 |
| tools/render_contract_v2_doc.py | 38,350 | 47d1e748afea839a9105e3f7b4669fecae44f9f3bf9b982b07170ac233b1f5a1 |
| tools/validate_contract_v2.py | 514,390 | 4fc52ab17384d49f92a9cdaca32dcd5d094af54e7450dc28be3acd7a3f1c9f44 |

## 3. 离线安全、真实执行、自测与 projection

AST/literal 审计仅针对 QA 解包树 renderer/validator。仅安全标准库子集与候选 renderer；无 socket/urllib/requests/subprocess/os/ctypes/ADB、无 eval/exec/compile/open/动态 import；inspect只查签名，https是schema identifier。validator只读包内 contract/schema/v1/生成文档，renderer只写QA clone两文档。安全后才以py -3 -B、白名单环境隔离。

| 实际入口 | rc | 实测 ms | 实际结果 |
|---|---:|---:|---|
| render --check | 0 | 153.024 | 两生成文档匹配 |
| render 写 QA clone | 0 | 167.252 | 写287,346/31,053 bytes；前后SHA与归档完全相同 |
| validate | 0 | 386.962 | VALIDATION_OK；CANONICAL_ARCHIVE_RAW_LF_GATE；14/46/230/142；projection 0269d988…62c6 |
| validate --self-test | 0 | 11,733.729 | SELF_TESTS_OK 801/801 |

实测ms与交付摘录257/191/440/12177不同，属主机负载；rc、计数、hash/projection全匹配。独立直接计数14/46/230/142；68键 compact UTF-8 projection：**385,466 bytes / SHA-256 0269d98878a3a73c49bcc8c436af58dd51a2d4b20761e0cbf405c193c37262c6**，匹配 pin。v1 actual archive raw/LF SHA 3b1577f5…e47e，46,858 bytes。

801行stdout：801唯一名称、PASS801、expected非空801、expected出现于observed801、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。组成：119结构/schema/contract、152 QA-FFA-02、49 QA-FFA-03、55 QA-FFA-04、85 oracle、70 F1、54 F2、16 F2/M1、58 F3、32 F4、42 QA-FFA-01、65 HOLD-2、4 RFC3339。新增55条真实覆盖7/9位小数拒绝、微秒排序/窗口、proof/anchor/consumption/provisioning、范围/hour24/second60/非法日期等，不是空过；它未覆盖本次新增的跨记录等价 offset 与年界 OverflowError，故801总数不能抵消新阻塞。

## 4. QA-FFA-04 分数秒与范围：PASS / CLOSED

独立收集 contract 与 schema 内全部 format=date-time 节点：**79/79 pattern 完全一致**，等于独立预期正则与 trust_time_policy.pattern。正则限制日期/月日结构、T/t、本地 hour00–23、minute/second00–59、可选小数1–6位、Z/z 或 ±HH:MM（hour00–23、minute00–59）。contract trust_time_policy、生成的 contract md、candidate review、r1 memo、renderer、validator 与 caller/docs 审计口径统一，均明确1–6位、7位以上拒绝且绝不截断、精确微秒UTC；无 UTC-only 误称。

独立 parser/time 探针共102条全通过（另有上轮 rfc45条全通过）：

- 合法：无小数=0微秒；.1/.01/.001/.0001/.00001/.000001/.999999 分别精确 pad 到100000/10000/1000/100/10/1/999999；1–6位正确；.000001Z<.000009Z；闰年2024-02-29、最小/最大本地时间、±23:59、t/z大小写与正/负offset归一相同UTC instant且保留微秒。
- 7/8/9/12位小数、空小数点、双点/多小数段、缺/多日期时分秒数字、缺sec、空格分隔、naive/缺offset、Z+offset、offset无冒号/单数字/多余冒号、hour24/25/99、minute/second60/99、非数字/负字段、offset hour24/99、offset minute60/99、非法月日/非闰2月29/2月30/4月31均按受控结果拒绝。上一轮14个失败输出现全部拒绝，不再返回授权摘要、proof verified、consumption consumed或provisioning verified，也不再清active。

精确微秒关系：now==verified_at接受、now早1微秒拒、now==not_after拒、consumed早于verified 1微秒拒、consumed==verified接受、consumed晚于verified 1微秒接受、consumed==not_after拒、verified==not_after拒；anchor active_from等号接受、早1微秒拒、active_until等号拒、早1微秒接受；journal created==updated exact、created晚1微秒拒、updated future1微秒拒；proof/consumption合法6位顺序/等号/offset正例通过。provisioning六位微秒窗口返回PROVISIONING_JOURNAL_PINS_VERIFIED；7/9位created/updated、hour24、offset minute60、naive、逆序均closed schema或时间守卫拒绝且INPUT_UNCHANGED=True。

## 5. 剩余阻塞 QA-FFA-05：跨记录等价 instant 仍按字符串字面比较

在双方分别通过closed schema、trust-time、exact raw bytes/SHA和committed pin后，实际四个合法关系仍被拒：

| 合法同 instant 关系 | 实际输出 |
|---|---|
| provisioning consumption consumed_at=2026-12-29T08:20:00+08:00；journal proof_consumed_at=2026-12-29T00:20:00Z；raw/pin协调重算 | CONTRACT_ERROR: provisioning journal proof consumption ID/journal/operation/time binding mismatch |
| migration evidence verified_at=08:10+08、not_after=2026-12-30T08:00+08；journal等价Z为00:10Z、次日00:00Z；evidence/consumption/journal raw与pin协调 | CONTRACT_ERROR: migration journal backup evidence ID/status/time relationship mismatch |
| migration consumption consumed_at=08:20+08；journal backup_consumed_at=00:20Z；raw与pin协调 | CONTRACT_ERROR: journal backup consumption exact immutable pin mismatch |
| migrated v1 pending updated_at=2026-12-28T08:00:00+08:00；created_at=2026-12-28T00:00:00+00:00 | CONTRACT_ERROR: frozen 90c runtime v1 migration projection mismatch/fabricated facts rejected |

根因仍是原字符串直接!=：tools/validate_contract_v2.py:828 journal.proof_consumed_at vs consumption.consumed_at；:779 journal.backup_verified_at/not_after vs evidence；:786 journal.backup_consumed_at vs consumption；:517 migrated.updated_at vs legacy.created_at。虽已验证各自parse，跨记录身份没有使用同一归一化UTC微秒helper。

修法：closed schema与exact raw/pin验收后，所有跨记录timestamp身份/绑定经统一parse-to-UTC-microsecond helper比较，保留原始bytes与格式，不为比较改写raw/pin。覆盖 journal↔consumption/evidence、迁移pending created/updated及全部类似跨字段；加入Z/z/+08:00/-05:00两端等价正例、不同instant拒、仅改offset但保留旧pin拒。当前4/4合理正例失败，故HOLD。

## 6. 剩余阻塞 QA-FFA-06：年界归一化泄漏原始 OverflowError

profile合法匹配年份0001–9999，但归一UTC可能越出Python datetime范围。实际输出：

- parse 9999-12-31T23:59:59-23:59、9999-12-31T23:59:59.999999-23:59、0001-01-01T00:00:00+23:59、0001-01-01T00:00:00.000001+23:59 均抛 **UNEXPECTED_OverflowError: date value out of range**，不是ContractError。
- schema_instance_valid(format=date-time)对最大年末负offset与最小年初正offset同样泄漏OverflowError，而不是返回false。
- oracle_trust_time 与 provisioning integrated entry 对上述边界继续泄漏OverflowError，未形成受控fail-closed/零状态变化契约。
- 正例边界：9999-12-31T23:59:59.999999Z、0001-01-01T00:00:00Z、最大年+23:59、最小年-23:59、±00:00均正常接受；oracle_journal_epoch_time对合法min/max UTC边界接受。故问题是越界归一化异常处理，而非整个端点不可支持。

parse_rfc3339在:938–945只捕获fromisoformat的ValueError，parsed.astimezone(timezone.utc)在try外可抛OverflowError；schema与oracle调用者只捕获ContractError，原异常泄漏。修法：捕获OverflowError并转换为受控ContractError；schema必须返回false、trust/integrated入口必须受控拒绝并零变更，或用范围安全整数microsecond算术。明确支持normalized UTC范围[0001-01-01T00:00:00Z,9999-12-31T23:59:59.999999Z]，越界受控拒；加入边界正例/offset溢出负例贯穿parser/schema/trust/provisioning。

## 7. 全回归、后续范围与最终意见

独立共 **2,293 唯一探针：2,279 PASS、14 FAIL**；14失败严格分为 QA-FFA-05四条合法offset等价误拒与 QA-FFA-06十条OverflowError，没有新fail-open放行。上轮3e511完整 **2,166/2,166 PASS**（含上轮14失败全部闭合）；ffa5 **337/337**、b077 **264/264** 与旧8/47失败均安全。QA-FFA-02 nullable numeric、数组items递归、完整registry/sibling、fresh consumption subject_raw、HOLD-1/QA-FFA-01、HOLD-2矩阵、真实冻结90c六字段255-byte/f7ec… fixture、raw-first bootstrap、global UUID、legacy/receipt/last pending、F1/F2/F3/F4、H1/H2/QA84D03静态全保持。真实CSPRNG/HMAC provenance、ACL/no-follow、锁内持久化/崩溃恢复仍为后续授权fake-root/runtime QA；静态oracle与self-test不替代。

**最终意见：HOLD；b5b32c5b 已关闭 QA-FFA-04 的截断/范围及全部前轮项，可作为架构复核和精确返工输入，但尚不足最终权威freeze，剩余 QA-FFA-05（高）与 QA-FFA-06（中/低）。** 两项修复后需新完整unsigned SHA，重放本轮2,293探针、扩展后的跨记录offset/边界矩阵与≥801自测，再由架构决定freeze。即使未来精确SHA获架构freeze，仍非权威/产品PASS/runtime/M7最终集成/真机/认证/API37；fake-root QA与精确新integrated SHA正式G1/G2仍待。本报告不对外发送消息、不写候选、不替架构签发。

机器证据：[phase1-v2-m7-contract-candidate-review-b5b32c5b.json](evidence/phase1-v2-m7-contract-candidate-review-b5b32c5b.json)。含Git/diff、双tar/PAX/blocking/73成员/八SHA、rc/time/stdout、801自测逐项与分组、68键projection、2,293探针、上轮2,166/337/264重放、79 date-time pattern、时间矩阵、两个新阻塞的字段行/实际输出/修法。
