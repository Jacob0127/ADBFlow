# AdbFlow v2.1 Option1 新 unsigned 候选 3e51139f 独立 QA 复核

## 1. 结论

**HOLD_REWORK_BEFORE_FREEZE / HOLD，剩余阻塞 QA-FFA-04（RFC3339 时间解析 fail-open）。** 对精确对象 3e51139ffa30e4f08187509264755a26c226aa8f 的 Git 身份、七文件范围、双 tar/PAX/成员、离线四入口、746/746 自测、68 键 projection 及真实 90c fixture 均已独立复算。上轮 QA-FFA-02 nullable numeric、递归数组 items、完整 trust-anchor registry/sibling、fresh consumption 显式 subject_raw，以及 HOLD-1/QA-FFA-01、HOLD-2、QA-B077-01..08 已全部通过新的独立反例与回归。

**架构师对同一 3e511 的 HOLD 与本报告独立复现一致，但本报告另发现同类 RFC3339 范围缺口。** parse_rfc3339 会接受非 RFC3339 的表示式 24:00:00 和 offset 分钟 60–99，并把它们私自进位到另一个 UTC instant；授权、proof、consumption 与 provisioning 都实际返回了成功。同时独立确认架构师指出的任意小数秒截断：7 位、9 位小数被接受并截成微秒，.0000009Z 比 .0000001Z 晚 0.8 微秒却被视为同一 instant，consumed_at 早于 verified_at 的 consumption 仍返回 NEW_SUBJECT_CONSUMED。二者同属严格时间解析根因 QA-FFA-04，均阻断 trust-time freeze。

架构裁定把 r1 收窄为明确 profile：Z/z 或合法显式数字 offset，小数秒仅 1–6 位；7 位及以上必须拒绝，绝不截断；无小数秒为零微秒；本地时分秒、offset 时分与日期仍须严格遵守 RFC3339。当前结果不是权威、产品 PASS、QA 签认、runtime/M7 最终集成、release、认证、真机/login/API37 授权。对象仍 CANDIDATE_PENDING_ARCHITECT_SIGNOFF、unsigned/HOLD、final_authority=false、authoritative_runtime_contract=false。

所有 K、UUID、serial、state、journal、proof、anchor、备份与时间值均为 QA 合成输入；未读真实密钥、设备、外部状态，未运行 runtime、pytest、ADB 或网络。QA 只新增本报告及同名 JSON；候选、生产代码、v1、90c、测试、README、认证、真机/API37 与旧 ffa5/a986/03372/b077/42a/84d/7939 报告证据未改，未 push。

## 2. 精确 Git 对象、范围、双 tar 与 PAX

- QA 起点：Xiaowei/adbflow-qa-stage1，HEAD a986f0d3ffa9f4377154762253d2851d612e8120，tree ec61b82c705455817a2fedf078b56cc059bd112b，初始 status --porcelain=v1 --untracked-files=all 为空；最终新 HEAD 由 worker 回执报告。
- 候选：contract/adbflow-v2-m7-device-ref，HEAD 3e51139ffa30e4f08187509264755a26c226aa8f，tree 4cfbf3993fbef18e98d092b2c5bad3755daa8830，commit 类型，唯一父 03372d8df34ef783e795bab090cd345a43a1e6df；03372 与 90c5b5f0fec5406e94a8342a12598a680a63aec1 均为祖先，merge-base(90c,HEAD)=90c；初始捕获 status clean。QA 所有哈希、解包、重跑和探针绑定先捕获的不可变 Git commit，不读后续工作区 WIP 作证；QA 完成后最终观察候选 worktree 为其他 worker 开始下一轮 WIP，七个允许路径均出现 modified（观察从四个文件扩展到七个），HEAD/tree 未变。本 QA 未写候选工作区。
- 相对 03372 与 90c 均恰为七允许路径：docs/phase1/contract-v2-candidate-review.md、docs/phase1/contract-v2-m7-device-ref-r1-memo.md、docs/phase1/contract-v2.md、src/adbflow/contract_v2.json、src/adbflow/contract_v2.schema.json、tools/render_contract_v2_doc.py、tools/validate_contract_v2.py。无 runtime/tests/README/认证/v1 路径；v1 blob a3486ef9c1443b40993709e0331bde953f830c3f 与 90c 相同，state/intents/redaction blob 相同。

Git 2.51.2.windows.1 实跑 git -c core.autocrlf=false archive --format=tar 到 QA ignored artifacts：

| 归档 | bytes | SHA-256 | tarfile 可见普通成员 |
|---|---:|---|---|
| 无 prefix | 2,119,680 | 0c73a628a2ac71f8ea1f4eb32ba49cd9d8c05128a30f3264c5aa9aefe310b63e | 82 = 73 file + 9 dir |
| prefix=adbflow-v2-m7-device-ref-contract/ | 2,129,920 | ddeabb010424219f2acc03015a6cdc1b396fa25de391d27b8821cd4bc6dd569d | 83 = 73 file + 10 dir |

**PAX 与长度变化独立解释。** 原始 512-byte header 扫描显示每个 tar 只有一个 Git pax_global_header（type g，52-byte payload，含 commit comment），无 type x、长文件名、链接、设备等 type；其余仅 73 个普通文件 type 0 和 9/10 个目录 type 5。当前无 prefix payload region end=2,118,656、尾零 1,024（恰两个 tar end blocks）、额外 blocking pad 0；prefix end=2,119,168、尾零 10,752（end blocks 1,024 + 10,240-block pad 9,728）。父 03372 无 prefix end=2,074,112、尾零 4,608（pad 3,584）；父 prefix end=2,074,624、尾零 4,096（pad 3,072）。Git 以 10,240-byte record 对齐；父两 tar 都落入第203块（2078720 bytes），本轮无 prefix 恰落第207块末（2119680），prefix 多512-byte根目录后跨入第208块（2129920）。

七个修改成员 payload 共增 45,526 bytes：contract +2300、schema +820、md +1851、review +1928、memo +3173、renderer +1964、validator +33490。加上 512-byte header/padding 的块效应后，无 prefix 净增 40,960、prefix 净增 51,200；当前 prefix 比无 prefix 长 10,240。这是 header、内容 padding 与 record blocking 的算术结果，不是额外文件或隐藏成员。双 tar 73 payload 的 type/mode/mtime/uid/gid/uname/gname、大小、SHA 全等，mismatches=[]；安全解包磁盘成员与 tar raw 零差异；73 UTF-8、CRLF0、孤立CR0、NUL0；72 非空文件均 LF 结尾，唯一空文件 tests/__init__.py（0 bytes / e3b0c442…b855）。

| 实际文件 SHA-256 | bytes | SHA-256 |
|---|---:|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |
| src/adbflow/contract_v2.json | 531,772 | 29f4642b9af6f127cdc21d6dab8e016a051be46994dd019fe9c3d4e8dc465841 |
| src/adbflow/contract_v2.schema.json | 220,759 | 6b6c8f801b9cb3b87a07101e8ab925bdd3daf3f701ff860f72768eab906f07a0 |
| docs/phase1/contract-v2.md | 282,955 | 94dacca2726a4577b08cf61f08c7c6dc9cdb6fdcc6d782495c64113a7eee3bab |
| docs/phase1/contract-v2-candidate-review.md | 30,704 | 582b610a618eb0db7c21c7524c017fbccb925332f82ef37d522ef648c4fff51d |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 10,110 | 7bb6545c683563d6ee6a55e4f764d23f10097f299f53c6ee587615a74ed9ae09 |
| tools/render_contract_v2_doc.py | 38,001 | 1c16a11e82413d8ed43e5d341449d29507a3dbbc223e3d97fe1bdfd6687c8575 |
| tools/validate_contract_v2.py | 497,438 | f0e0e9bacb88abc8533a63cb2d7b5680ce3bc91861fc20327faab730017b90f0 |

## 3. 离线安全、四入口、自测与 projection

执行前 AST/literal 审计只针对 QA 解包树内 renderer/validator。仅安全标准库子集与候选 renderer，无 socket/urllib/requests/subprocess/os/ctypes/ADB、无 eval/exec/open/动态 import；inspect 只查签名，https 是 schema identifier；工具只读包内 contract/schema/v1/两生成文档并在 QA clone 写 renderer 输出。安全后才以 py -3 -B、白名单环境隔离。

| 实际入口 | rc | 实测 ms | 实际结果 |
|---|---:|---:|---|
| render --check | 0 | 193.310 | 两生成文档匹配 |
| render 写 QA clone | 0 | 155.129 | 写 282,955 / 30,704 bytes；前后 SHA 与归档完全相同 |
| validate | 0 | 361.632 | VALIDATION_OK；CANONICAL_ARCHIVE_RAW_LF_GATE；14/46/230/142；projection 62c719af…e27d |
| validate --self-test | 0 | 10,837.214 | SELF_TESTS_OK 746/746 |

实际 ms 与交付摘录 227/178/436/11002 不同，属主机负载；rc、计数、hash/projection 全一致。独立直接计数 operations=14、reasons=46、exit rows=230、v1 reason mapping=46、operation/reason audit pairs=142。按新 validator 68 semantic keys 独立计算 compact UTF-8 projection：**377,931 bytes / SHA-256 62c719af7222f27f44ff5ea8c01121a58247821da7f8943f98f7696a918fe27d**，匹配 pin。v1 actual archive raw/ LF SHA 3b1577f5…e47e，46858 bytes；旧语义、F4、H1/H2、QA84D-03 静态和真实 90c fixture 无回归。

746 行 stdout：746 唯一名称、PASS 746、expected 非空 746、expected 出现于 observed 746、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。组成：119 结构/schema/contract、152 QA-FFA-02、49 QA-FFA-03、85 oracle、70 F1、54 F2、16 F2/M1、58 F3、32 F4、42 QA-FFA-01、65 HOLD-2、4 RFC3339。新增 152 确实做 nullable numeric 全字段/数值/关键字矩阵；49 确实做递归空/非数组/多层 items、对象/引用/条件与 registry selected/sibling协调反例；但 RFC3339 只有 4 条正/oracle 用例，未覆盖 24:00、offset minute60–99 及 7位以上小数截断，故总数量通过不抵消 QA-FFA-04。

## 4. 新修复逐项结论

### 4.1 QA-FFA-02 nullable numeric：PASS / CLOSED

独立 evaluator 与 candidate schema_instance_valid 在七处 nullable numeric 字段 × 八值全部一致，共 56 条 agreement；总 QA-FFA-02-nullable 组 65 条全部通过。七字段：package_entry.version_code、legacy_2_0_quarantine_envelope.epoch_pin、protected_internal_intent_locator.epoch_pin、installation_key_provisioning_journal.epoch_pin、protected_internal_legacy_intent_locator.epoch_pin、legacy_migration_journal.epoch_pin、locator_cleanup_journal.epoch_pin。值：null、0、1、-1、True、False、1.0、字符串 "0"；前三个为合法，其余严格类型/最小值拒。minimum/maximum/exclusive/multipleOf 只作用非 bool 数值实例，null 按 type/条件。

真实集成正例：UNINITIALIZED_VERIFIED + epoch_pin=null provisioning 返回 **PROVISIONING_JOURNAL_PINS_VERIFIED**；migration 协调 manifest/locator/journal raw、pin、locator/current epoch 后接受；cleanup 协调 locator raw/pin/current epoch 后返回 **IDEMPOTENT_CLEARED_SAME_JOURNAL**。PINNED+null、负数、bool true/false、float1.0、字符串、未知 epoch_state、epoch 错配与 phase 错配均拒；provisioning invalid cases带协调 raw/pin且 INPUT_UNCHANGED=True，无成功摘要/声明转移。

### 4.2 递归 items 与完整 registry/sibling：PASS / CLOSED

独立 Standard-style evaluator 与 candidate 在 16 个递归合成 schema 用例全部一致：合法多层对象/嵌套数组、null anyOf；空外数组、超 maxItems、空内数组、非数组嵌套项、嵌套额外/缺 required、pattern、$ref sibling minLength、ref enum、nullable integer 的 bool/负值/上限、uniqueItems、if/then/else、cell extra 均按预期拒。candidate schema_instance_valid 已递归 items/$ref与全部适用关键词，不再只看顶层。

Trust-anchor registry 直接做 10 个变体，各协调重算 registry canonical bytes/SHA、authorization/evidence 的 registry SHA 与 proof 的 auth evidence raw SHA，再同时送入 authorization、proof、consumption、bootstrap，共 50 条全 PASS 且输入不变：selected entry extra、selected 删 never_public、sibling qa_proof extra、sibling 删 never_public、追加 anchor_id=not-a-uuid/kind=ISSUER/extra garbage、sibling 非法 anchor_kind、selected zero digest、sibling zero digest、sibling reverse/invalid active window、duplicate sibling anchor_id。前五种 schema invalid 在语义摘要前拒；zero/非法窗口/重复由全 sibling 遍历拒；bootstrap 对所有这些变体均未清 active、未返回 state。

### 4.3 Fresh consumption subject_raw：PASS / CLOSED

oracle_trust_consumption 的 subject_raw 已无默认值（inspect 确认 NO_DEFAULT）。fresh decision 在 existing=None 时强制 type bytes 且 exact len/SHA：省略参数在签名层 TypeError；显式 None、伪造 subject_id + f*64 + len1 且 None、伪造 pins 配原 bytes、错一字节/长度/hash 均拒。production AST 调用仅两处：migration journal pins 显式 evidence_raw、provisioning 显式 proof_raw；无暗中空/默认 bytes。自身 fixture 的 omitted 也是预期负例。

正例：owner 精确 proof_raw 返回 **NEW_SUBJECT_CONSUMED**；task-bound QA 精确 proof_qa raw 正例通过；authorized BL03 精确 proof_bl03 raw 正例通过。仅 existing 非 None 的 exact same-journal closed record 幂等重放可显式 None，返回 **IDEMPOTENT_EXISTING_SAME_JOURNAL**；same-journal 配错 bytes 仍拒；cross-journal 配 None 拒，不能用作新消费。15/15 QA-FFA-03-consumption 探针通过。

## 5. RFC3339 offset、范围与小数秒：FAIL，剩余 QA-FFA-04

**已正确部分。** 独立 31 条 RFC 通过用例包括 Z/z/+08:00/-05:00/-00:00，等价 offset 解析到同一 UTC instant；授权 issued_at +08:00 正例返回 d1，proof +08:00 窗口返回 AUTHORIZED_PRE_R1_UPGRADE_VERIFIED，consumption +08:00 等 instant 正例返回 NEW_SUBJECT_CONSUMED，provisioning 协调 canonical raw、KEY_PROVISIONING pin、消费记录 bytes与 offset 后返回 PROVISIONING_JOURNAL_PINS_VERIFIED。6 位小数 .000001/.000009Z 精确保留微秒并可排序，+08:00 与 Z 归一同 instant；verified .000001、consumed .000009 和 verified=consumed 正例通过；not_after 等号、now 早于 verified 1 微秒、naive/缺 offset/非法日期/畸形时间等负例拒。源码/contract/docs 已不再称 UTC-only，口径称 Z/z 或显式 offset归一 UTC。

**新 fail-open 1：RFC3339 范围接受非法进位。** parse_rfc3339 第936–945 行只用两位数字正则，随后信任 datetime.fromisoformat；后者接受 ISO8601 扩展。实际输出：

| 输入/入口 | 实际输出 |
|---|---|
| parse 2026-12-29T24:00:00Z | ACCEPTED → 2026-12-30 00:00:00+00:00 |
| parse 2026-12-31T24:00:00Z | ACCEPTED → 2027-01-01 00:00:00+00:00 |
| parse 2026-12-29T00:30:00+08:60 | ACCEPTED → 2026-12-28 15:30:00+00:00（私自进位成 +09） |
| parse +08:61、+08:99、-08:60 | 均 ACCEPTED，分别归到 15:29、14:51、09:30 UTC |
| authorization issued_at=2026-12-29T00:30:00+08:60 | ACCEPTED_RETURN actor digest 1111…1111 |
| proof verified_at=2026-12-28T24:00:00Z | ACCEPTED_RETURN AUTHORIZED_PRE_R1_UPGRADE_VERIFIED |
| consumption consumed_at=2026-12-28T15:10:00-08:60 | ACCEPTED_RETURN NEW_SUBJECT_CONSUMED |
| provisioning created_at=2026-12-28T24:00:00Z | ACCEPTED_RETURN PROVISIONING_JOURNAL_PINS_VERIFIED |

RFC3339 的 local time-hour 是 00–23，numeric offset 的 hour/minute 均受 RFC3339 范围；24:00:00 和 offset minute60–99 不属于该 profile。contract_v2.json:15007–15008 明确称 strict RFC3339、畸形拒绝，candidate review 第34行称严格解析，所以这是实际实现/声明/可用 Oracle 成功不一致。

**新 fail-open 2：架构师 HOLD 的任意小数秒截断，本 QA 独立确认。** 正则允许无限位数，datetime.fromisoformat 只保留微秒并截断高位。

| 输入/入口 | 实际输出 |
|---|---|
| parse .0000009Z 与 .0000001Z | 两个不同 datetime 调用的实际值相同，比较不等断言返回 TRUNCATED_TO_SAME_MICROSECOND |
| parse 7 位 .1234567Z / 9 位 .000000009Z | ACCEPTED_RETURN，均截成零微秒，而不是拒绝 |
| subject verified_at=.0000009Z，candidate consumed_at=.0000001Z，提供 exact subject bytes 且 verified 晚0.8微秒 | oracle_trust_consumption 返回 NEW_SUBJECT_CONSUMED，违反 verified_at<=consumed_at |

这不是显示格式问题，而是 accept-then-truncate 把先后/边界变成相等或反向，阻断可信时间冻结。RFC3339 独立报告中这 14 个失败归属同一根因；其它 2,152 个探针通过。

**修法。** 正则捕获并用显式整数范围验证：local hour 00–23、minute 00–59、second 00–59（若未来支持 leap second 必须单独有明确策略）、offset hour 00–23、offset minute 00–59；小数秒只接受 1–6 位，7位以上直接拒绝，禁止截断/字符串切片掩盖格式。无小数秒为0微秒。用 exact microsecond instant 比较 verified_at<=consumed_at、verified_at<not_after、now窗口、anchor窗口、journal时间；禁止 datetime.fromisoformat 的 24:00/offset分钟进位及超6位截断进入信任层。必须同步收紧所有带 format date-time 字段的 schema pattern、contract time_policy、生成文档、renderer/validator、负例与合法6位 reverse/equal/offset正例，重出 projection、selftests 与完整新 SHA。

## 6. 前轮回归、public boundary 与最终授权范围

上轮 03372 的完整 1,975 个 id 全部存在并重放，**1,975/1,975 PASS**（上轮两个 QA-FFA-02 失败已闭合）；ffa5 337/337、b077 264/264 全在其内，旧8与47失败均安全。独立总计 **2,166 探针：2,152 PASS、14 FAIL，全部失败集中在 QA-FFA-04**。QA-B077-01..08、HOLD-1/closed schema与 provisioning raw pin/time/epoch、HOLD-2 同表矩阵、真实冻结 90c 六字段 **255 bytes / f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f / LF1 / CR0** armed/dispatched fixture、bootstrap raw-first、全局 UUID、legacy/receipt/last pending、fault/resume/rollback 全部无倒退。

F4 30+5、H1 10、H2 12、QA84D-03 11 与 90c 语义/projection 对照继续 PASS；H1 不公开 raw digest/length/path，H2 禁派生且留 runtime 熵证明，QA84D-03 placeholder/trusted-ref 静态方向仍闭合。真实 OS CSPRNG/HMAC provenance、Windows ACL/no-follow/reparse/ADS、锁内持久化/崩溃恢复仍是后续授权 runtime/fake-root QA，静态 oracle 不替代。

**最终精确意见：HOLD；3e51139f 的 unsigned 技术内容已闭合 nullable numeric、数组/registry、fresh consumption 及全部旧回归，可供架构复核与精确返工，但尚不足最终权威 freeze，唯一剩余 QA-FFA-04 为严格 RFC3339 范围与小数秒精度 fail-open。** 修复后须提交新的完整 unsigned SHA，重放本轮 2,166 探针、扩展后的时间矩阵及 ≥746 自测。即使精密新 SHA 日后架构 freeze，也仍不是权威/PASS/runtime/M7最终集成/真机/认证/API37；后续授权 fake-root 与精确新 integrated SHA 的正式 G1/G2 仍待。本报告不对外发送消息、不写候选、不替架构签发。

机器证据：[phase1-v2-m7-contract-candidate-review-3e51139f.json](evidence/phase1-v2-m7-contract-candidate-review-3e51139f.json)。含 Git/diff、双 tar/PAX/块padding/73成员/八SHA、实际rc/time/stdout、746自测逐项与分组、68键projection、2,166独立探针、上轮1,975/337/264重放、nullable/items/registry/caller审计、架构师 HOLD 及 QA-FFA-04 字段/行/输出/修法。
