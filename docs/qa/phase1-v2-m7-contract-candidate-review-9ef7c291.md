# AdbFlow v2.1 Option1 新 unsigned 候选 9ef7c291 独立 QA 复核

## 1. 结论

**ACCEPTABLE FOR ARCHITECT REVIEW AND FINAL AUTHORITY FREEZE. HOLD 已解除。** 对精确不可变对象 9ef7c29161770e0446014316e20e1fa33f91ae18 的 Git、七文件范围、双 tar/PAX、离线四入口、860/860 自测、projection 与全部回归均独立复算；QA-FFA-05 跨记录 instant 等价与 QA-FFA-06 年界 OverflowError 均已闭合，2,312 个独立探针全通过，无剩余 QA-FFA 阻塞。

建议范围严格为：**该完整 unsigned SHA 的静态合同/工具技术内容可接受供架构复核与最终权威 freeze；它仍未签权威，不是 QA/product PASS、runtime/M7 最终集成、release、认证、真机/login/API37 授权。** 后续授权 fake-root/runtime QA 与精确新 integrated SHA 的正式 G1/G2 仍待。对象仍 r1-review-rework-8、CANDIDATE_PENDING_ARCHITECT_SIGNOFF、unsigned/HOLD、final_authority=false、authoritative_runtime_contract=false。所有 K/UUID/state/journal/proof/anchor/时间为 QA 合成值；未读真实密钥/设备/外部状态，未运行 runtime/ADB/网络。QA 只新增报告和同名 JSON；候选、生产代码、v1、90c、tests、README、认证、旧 d3cf/6cef 报告均未改，未 push。

## 2. Git、归档、PAX 与实际文件

- QA 起点：Xiaowei/adbflow-qa-stage1 HEAD 6cef355a7cba8d1378a83061e7cd669610a96f34，初始 clean；最终新 HEAD 由 worker 回执报告。Git 2.51.2.windows.1。
- 候选：contract/adbflow-v2-m7-device-ref，HEAD 9ef7c29161770e0446014316e20e1fa33f91ae18，tree 5856dd2dd2def803ad330dc7e5447c4c53083512，唯一父 b5b32c5beeb0a5afdc326a1d1439edfaad86cf2d；b5b 与 90c 均为祖先，merge-base(90c,HEAD)=90c，初始 status clean；v1 blob a3486ef9…0c3f 与 90c 相同，runtime state/intents/redaction blob 相同。
- 相对 b5b 与 90c 均恰为七允许文件：contract json/schema、生成 md/candidate review/r1 memo、renderer/validator；runtime/tests/README/认证/v1 零路径变化。
- git -c core.autocrlf=false archive 到 QA ignored artifacts：无 prefix **2,201,600 bytes / 0522438a00c7d470eb459bec358023753658fd082aee49fcc637601dfef407e2**；固定 prefix **2,201,600 bytes / 3dc7db1184067a6f26b02bf2f0fd7c7dc16fe4ff45dc13ce5a4829546b2ae0ed**；均与交付匹配。
- 原始 tar header：仅 1 个 Git pax_global_header（type g、52-byte payload）、73 type0、9/10 type5；无 type x/长名/链接/设备。双 tar 73 payload 的 type/mode/mtime/uid/gid/uname/gname、大小、SHA 全等；解包磁盘与 raw 零差异；73 UTF-8、CRLF0、CR0、NUL0；72 非空文件 LF 结尾，tests/__init__.py 空。父 b5b 与本轮均按 10,240-byte record 对齐；本轮两 tar 等长且 prefix 多512-byte目录 header由较少blocking pad抵消，无隐藏成员。

| 实际文件 | bytes | SHA-256 |
|---|---:|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |
| src/adbflow/contract_v2.json | 542,761 | 1fdeb3e13dadea181fa646f3e7044ecad67082beddc28cee3ee7697539f64836 |
| src/adbflow/contract_v2.schema.json | 230,611 | 6883c5501cea8b314ea62d8313a7777fb86c716b441a8bce01d034f7e2955bf4 |
| docs/phase1/contract-v2.md | 289,170 | 5b580801d3b8fe0364185a3a61ff00aae639f141ad5117e81209e1b32fc5a47e |
| docs/phase1/contract-v2-candidate-review.md | 31,823 | 748eb48bf9138d0858e84aba796580b85330a90a1c82f20e3930702e17527b38 |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 13,941 | 55fb49a5117d16067ca22a7f262f24f681c3c9306f2df867119995a32ef38b2f |
| tools/render_contract_v2_doc.py | 39,129 | 3152003320b19aa3efff6989969e7d348cc784338bfb2890b8696b47114325a7 |
| tools/validate_contract_v2.py | 538,182 | 486becb29cce7fb7e9aa40748a8736d34434b93e80a265b1d7d7b3fc9e2eaf10 |

## 3. 离线审计、四入口、自测与 projection

AST/literal 安全审计仅针对解包 renderer/validator：无 network/process/os/ctypes/ADB/eval/exec/open/动态导入；inspect仅签名，https仅schema identifier；安全后才隔离执行。实际：render-check rc0/180.106ms、render-write rc0/147.936ms且写回289,170/31,823 bytes与归档同SHA、validate rc0/383.241ms、self-test rc0/12,403.246ms。耗时与交付摘录231/221/454/11276不同属负载，rc/计数/hash一致。

独立计数14/46/230/142；68键 projection **388,118 bytes / b842c1235b712562e58429a8d533db436df27f82311f59ed847e7ba6060f72a4**。860行 stdout：860唯一名称、PASS860、expected非空且出现于observed860、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。组成：119结构/schema/contract、152 QA-FFA-02、49 QA-FFA-03、55 QA-FFA-04、59 QA-FFA-05、85 oracle、70 F1、54 F2、16 F2/M1、58 F3、32 F4、42 QA-FFA-01、65 HOLD-2、4 RFC3339。新增59条真实覆盖跨记录等价offset、raw保留/pin拒绝、legacy receipt/R1 audit/bootstrap关系与年界受控拒绝。

## 4. QA-FFA-05 跨记录 instant：PASS / CLOSED

上轮四个合法等价被误拒现全部转绿：provisioning consumption 08:20+08 vs journal 00:20Z；migration evidence offset vs journal Z；migration consumption offset vs Z；migrated pending updated_at +08 vs created_at Z。均在 raw bytes/SHA/committed pin 与 closed schema 验收后比较，输入 raw 原字符串保持不变，不归一化存储。

扩展17/17：oracle_instants_equal 对 Z/z/+08:00/-05:00/.000000 等价真、1微秒/1秒差假；oracle_timestamp_aware_equal 递归嵌套 dict/list 等价真、差1微秒假且不修改输入；provisioning 跨记录差1微秒拒、raw改写而留旧pin拒；legacy receipt created_at 等价offset接受、差1微秒拒；R1 audit original_pending offset 与 last-pending Z 的 audit/cleanup bundle 接受；bootstrap journal expected timestamp等价offset接受。AST扫描实现中 timestamp字段跨记录直等不再残留（仅contract policy字符串断言命中），统一走归一化微秒helper。

## 5. QA-FFA-06 年界溢出：PASS / CLOSED

parse_rfc3339 现捕获 fromisoformat 与 astimezone 的 ValueError/OverflowError 并转 ContractError；oracle_utc_now同样受控。实际23条边界探针全通过：9999-12-31T23:59:59±负offset、0001-01-01T00:00:00+正offset及带小数版本在 parser/schema/trust-time/consumption/provisioning均受控拒绝、无原始OverflowError、schema返回false、输入零变化。9999-12-31T23:59:59.999999Z、0001-01-01T00:00:00Z、最大年+23:59、最小年-23:59、±00:00等合法边界接受，oracle_utc_now最大/最小带offset越界均受控拒；journal min/max UTC边界正例接受。

## 6. 全回归与最终范围

独立 **2,312 唯一探针全 PASS，failed=0**。上轮 b5b 完整2,293/2,293（原14失败全闭）；3e511 2,166/2,166；ffa5 337/337；b077 264/264及旧47失败全保持。QA-FFA-04 14类非法、nullable numeric、递归数组items、完整registry/sibling、fresh consumption subject_raw、HOLD-1/QA-FFA-01、HOLD-2、真实90c六字段255 bytes/f7ec945e… fixture、raw-first/bootstrap、global UUID、legacy/receipt/last pending、F1/F2/F3/F4、H1/H2/QA84D03静态均无回归。

最终意见：**9ef7c291 的 unsigned 技术内容可接受供架构复核与最终权威 freeze 建议；QA 不替架构签发。** 它仍非权威、QA/product PASS、runtime/M7最终集成、release、认证或真机/API37；runtime CSPRNG/HMAC provenance/ACL/no-follow/锁内持久化/崩溃恢复留后续授权 fake-root QA，精确新 integrated SHA 的正式 G1/G2 仍待。旧 b5b/3e511/ffa5/90c 与历史冻结状态不变。

机器证据：[phase1-v2-m7-contract-candidate-review-9ef7c291.json](evidence/phase1-v2-m7-contract-candidate-review-9ef7c291.json)，含2,312探针逐项、前轮重放、860自测逐行、projection、Git/tar/hash与闭合项。
