# AdbFlow v2.1 Option1 新 unsigned 候选 ffa5c7a9 独立 QA 复核

## 1. 结论

**HOLD_REWORK_BEFORE_FREEZE / HOLD，新增高优先级 QA-FFA-01。** 对精确不可变对象 ffa5c7a9530b4437bac2445e4438acbae52b8061 的 Git 身份、七文件范围、双 tar、73 个 LF 成员、离线四入口、428/428 自测、68 键 projection 和新版 90c fixture 均可独立复算。上轮 b077 的 264 个独立探针已逐一重放，**264/264 通过；原 47 个失败场景 47/47 均已转为安全结果**。原 QA-B077-01..08 的指定缺陷均已在 ffa5c7a9 闭合。

但新增 73 个定向探针中有 **8 个 fail-open**，集中为一个新问题 QA-FFA-01：若干 standalone/integrated oracle 只比若干语义字段，不强制候选自身声明的 closed JSON Schema。实际返回包括：带多余字段的 authorization/proof/backup/consumption 记录仍得到授权或成功；缺少必填 epoch_state、带多余字段或 created_at 非 RFC3339 的 provisioning journal 仍返回 PROVISIONING_JOURNAL_PINS_VERIFIED；带多余字段的 authorization evidence 可使 bootstrap **BOOTSTRAP_ACTIVE_CLEARED、active_present=false**。因此本候选的内容可用于架构师复核和定位返工，**尚不足够建议最终权威 freeze**。

该结论不是产品 PASS、QA 签认、runtime/M7 最终集成授权、release、认证、真机/login/API37 授权。候选仍为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，authority.final_authority=false，authoritative_runtime_contract=false；架构和独立 QA signoff 均 PENDING_NOT_SIGNED。所有 K、UUID、serial、state、journal、proof、anchor、backup、时间值均为 QA 合成输入；未读真实密钥、设备、账号、pending、外部状态，未运行 runtime、pytest、ADB 或网络。QA 分支只新增本报告和同名 JSON，旧 b077/42a/84d/7939/90c 报告与证据未改，未 push。

## 2. 精确 Git 身份、范围与归档

- QA 开始对象：branch Xiaowei/adbflow-qa-stage1，base HEAD ca815d2062e765c1c3681885c0f6d5e8dba59b82，tree 2eb0fb74c23ae85986f91a2fcbd0a2b73993450c，status --porcelain=v1 --untracked-files=all 为空。最终新 HEAD 由 worker 回执报告。
- 候选对象：branch contract/adbflow-v2-m7-device-ref，HEAD ffa5c7a9530b4437bac2445e4438acbae52b8061，tree 526630ead94386909367692772590b915508eb05，commit 类型，唯一父 b07732e3c30ea262311437a1abbeb326b422b5c2，初始及最终 status 为空。b077 与 90c5b5f0fec5406e94a8342a12598a680a63aec1 均为其祖先；merge-base(90c, HEAD)=90c。
- 相对 b077 和 90c 均恰为七个允许路径：docs/phase1/contract-v2-candidate-review.md、docs/phase1/contract-v2-m7-device-ref-r1-memo.md、docs/phase1/contract-v2.md、src/adbflow/contract_v2.json、src/adbflow/contract_v2.schema.json、tools/render_contract_v2_doc.py、tools/validate_contract_v2.py。相对 b077 memo 为修改；相对 90c 为六改一增。runtime/tests/README/认证/v1 无路径变化；v1 blob a3486ef9c1443b40993709e0331bde953f830c3f 与 90c 相同。

Git 2.51.2.windows.1 实跑 git -c core.autocrlf=false archive 到 QA 自有 ignored artifacts，不读候选工作区文件作证：

| 归档 | bytes | SHA-256 | 成员 | 实际 |
|---|---:|---|---:|---|
| 无 prefix | 2,048,000 | 68de3fb546172c25b749291b238a949091e2db6c5e0eae01bbd48a4dda870d2d | 82（73 file、9 dir） | 全匹配 |
| prefix=adbflow-v2-m7-device-ref-contract/ | 2,048,000 | 2bd167f0c6fcfdd3dbe040852bd41a25e53f8a280345202d5a9c9517c2c3afe5 | 83（73 file、10 dir） | 全匹配 |

仅成员类型 0/5，无重复、链接、设备或越界名；带 prefix 只额外含根目录 adbflow-v2-m7-device-ref-contract。两边 73 payload 的 type/mode/mtime/uid/gid/uname/gname、长度、SHA 全等，mismatches=[]。安全解包 QA artifacts 后磁盘 73 文件与 tar raw 零差异；73 文件全 UTF-8，CRLF=0、孤立 CR=0、NUL=0。

| 八文件 pin | bytes | SHA-256 |
|---|---:|---|
| src/adbflow/contract_v1.json | 46,858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |
| src/adbflow/contract_v2.json | 525,066 | 9e36efec431f4ca6ac61306e275144761cb28548e7a6307344a4f4b5010c2794 |
| src/adbflow/contract_v2.schema.json | 217,157 | 5a024d37c6fd84963e1a4648659651a93176bdec81c6782ecf415058168a138f |
| docs/phase1/contract-v2.md | 279,485 | 042e0c9e0b82ac697d4e44dd92008ad9881c3f2ce9bc8962fac4e85905582458 |
| docs/phase1/contract-v2-candidate-review.md | 27,760 | 9c885f0c0aac27a80ed8e493c480ee228a58000b452608ea700dd66b53ba2ea4 |
| docs/phase1/contract-v2-m7-device-ref-r1-memo.md | 9,010 | 783dbe5edb3ee59a25a093b7f4e6fef7ec324233a4fe21bdc15a26a3201bf6dd |
| tools/render_contract_v2_doc.py | 35,405 | 1cd41fed38ba86f6a81be8c4b5387857f49ca9a8df5fbd6946e89982fee60b38 |
| tools/validate_contract_v2.py | 445,326 | 532053d182fa672f0a9341aae8f2ad940e18e65d579c6df901fec86e7dca78b6 |

## 3. 离线审计、四入口、自测与 projection

执行前 AST/literal 审计只对 QA 解包树内 renderer/validator。允许 import：__future__、argparse、copy、hashlib、hmac、inspect、json、re、sys、datetime、pathlib、typing、render/render_contract_v2_doc。inspect 仅用于自测检查必需签名，render 是候选 renderer，https://json-schema.org 仅是 schema identifier；无 subprocess/socket/urllib/requests/os/ctypes/ADB、无 eval/exec/compile/__import__/open/input；validator 仅读包内 contract/schema/v1/生成文档，renderer 只写 QA clone 两生成文档。安全审计通过后才以 py -3 -B、白名单环境变量隔离执行。

| 实际入口 | rc | 实测 ms | 实际输出/结果 |
|---|---:|---:|---|
| render --check | 0 | 185.671 | contract-v2.md 与 candidate-review 均 matches generated output |
| render 写 QA clone | 0 | 185.579 | 写回 279,485 / 27,760 bytes；前后 SHA 与归档逐字节相同 |
| validate | 0 | 432.874 | VALIDATION_OK；CANONICAL_ARCHIVE_RAW_LF_GATE；14/46/230/142；projection 44bd4ea2…db0946 |
| validate --self-test | 0 | 11,417.990 | SELF_TESTS_OK 428/428 |

墙钟与交付摘录不同（本轮 render --check 185.671、render 写 clone 185.579、validate 432.874、self-test 11,417.990 ms），这是主机负载差；rc、计数、哈希、projection 无漂移。持续时间不是内容身份。

独立读取合约直接计数：operations=14、reason_definitions=46、exit_catalog=230、v1 reason mapping=46、operation/reason audit pairs=142。按新 validator 的 68 个 semantic top-key 以 UTF-8 ensure_ascii=false/sort_keys=true/compact JSON 独立计算：**373,267 bytes / SHA-256 44bd4ea218dd6e061c3830be7b338bcb50faac7cd8c7ddc3970bab9177db0946**，匹配。相比上轮新增 journal_commit_pin_schema 与 frozen_90c_runtime_pending_intent_schema 两个语义键，故 68 键/373,267 bytes，不再沿用旧 66 键摘要。

428 行实际 stdout 解析：428 唯一名称、428 PASS、expected 非空 428、expected 出现于 observed 428、NO_EXCEPTION=0、UNEXPECTED_EXCEPTION=0。组成：119 结构/schema/contract、85 oracle、64 F1、54 F2、16 F2/M1、58 F3、32 F4。它真实执行了负例，不是空过；但新增 QA-FFA-01 证明其 schema/oracle 交叉覆盖仍有缺口，428 数量本身不足作冻结充分性依据。

## 4. 上轮 264 探针与新增定向探针

以上轮 b077 evidence 中 264 个唯一 id 为清单，将夹具对 ffa5c7a9 的新 API 重建为真实合法正例，并对旧负例协调重 pin 后再攻击目标关系。不是复用旧 observed：新证据保存每个 id 的 prior_status/prior_observed/current_expected/current_observed。结果 **264/264 PASS，缺 id=0，原 47 个 fail-open 全转为安全拒绝**；其中 raw-first 旧坏路径现为正例 RAW_FIRST_COMPLETION，真实六字段 90c 旧反例现被接受，均按修复后安全语义重写 expected。

新增 73 个定向探针覆盖 expected 必需参数、新版 raw pin/closed pin schema、全 phase helper、自洽重 pin 的 2099 backup 窗口、迁移/cleanup/bootstrap noncanonical raw、真实 90c dispatched 状态机及 schema/oracle 交叉。总计 **337 唯一探针，329 PASS、8 FAIL**；8 个失败全为 QA-FFA-01，详见下节。其中 F2/F2-M1 六组共 117 个探针全部通过。

## 5. QA-B077-01..08 逐项结论

| 项 | 结论 | 实际关键输出与边界 |
|---|---|---|
| QA-B077-01 F1 expected anchors/actor/root/QA/task/token | **PASS（原缺陷）** | standalone proof/backup 省略 expected actor/root/auth-hash 六例得到 required keyword-only TypeError（例如 missing 3 required … expected_actor_binding/expected_root_binding/authorization_evidence_sha256）；owner/QA/BL03/protected 正例返回 AUTHORIZED_PRE_R1_UPGRADE_VERIFIED；owner/QA backup 返回 VERIFIED_DURABLE_BACKUP_MATCH；错 expected actor/root/token、零/篡改 anchor/actor/source/时间/expiry/consumption/replay 均拒；provisioning/recovery wrong upstream token 拒、missing token 签名拒。额外字段 schema 问题另列 QA-FFA-01。 |
| QA-B077-02/07 F2 relation/raw/schema/counts | **PASS** | journal_raw、committed_journal_pin、full_schema 必收；pin length/SHA/kind/id/phase/closed schema 先验。零 locator pending digest => locator stale pending bytes digest；假 device_ref、换 archive_fact_id、改 raw ref => manifest/locator closed schema invalid；zero raw-member hash => migration manifest raw-member/domain/journal/epoch/fact relationship mismatch；journal backup ID/status/time、2035/2099 扩展均 => migration journal backup evidence ID/status/time relationship mismatch；全部 migration/recovery 单边自洽重 pin 仍拒。 |
| 同上 raw-first/runner | **PASS** | noncanonical/空/长度或 SHA 不符/raw-parsed mismatch journal 即使重 pin 仍拒；删 tool_id 或额外字段的 repinned journal => committed journal closed schema invalid；PREPARED/QUARANTINE_RAW/QUARANTINE_MANIFEST/MIGRATION_PENDING/LOCATOR/ROLLBACK_REQUIRED/ROLLED_BACK 七分支计数防注入均拒；quarantine raw/manifest 正例返回 RECOVERABLE_PRE_SWITCH_ACTIVE_ONLY。 |
| QA-B077-03 F2 helper | **PASS** | oracle_migration_active_slot 对 8 phase 全表正例通过；旧 ROLLED_BACK(old=false,pending/locator=true) => ROLLED_BACK requires complete old active and no partial new output，未知 phase => migration active-slot phase not closed，非 bool 拒。oracle_cleanup_presence 六 phase 正例通过；旧 HISTORY_WRITTEN 无 history、ROLLED_BACK 带 history 及未知 phase 均拒。 |
| QA-B077-04 F2/M1 cleanup | **PASS** | legacy manifest raw SHA 改零/长度 1/ref 改途并重 pin => legacy manifest must bind exact original legacy raw bytes/domain/journal/epoch；receipt facts 丢失并重 pin => legacy runtime v1 receipt safe facts/projection lost or fabricated，直接 bundle 与 integrated 同；R1 last pending b'{}' => pending field set drift，native integrated 重 pin 同拒；真实 closed R1 audit/bundle 正例及 HISTORY_WRITTEN/LOCATOR_TOMBSTONE_COMMITTED/ROLLBACK_REQUIRED 状态返回 RECOVERABLE_* 指定值。 |
| QA-B077-05 F3 registry | **PASS** | 两条不同 canonical/path、彼此合法唯一但共享非目标 intent UUID 的 90c 六字段记录 -> bootstrap authority enumeration registry-wide duplicate/ambiguous intent UUID；目标唯一合法 registry 正例完成六阶段。 |
| QA-B077-06 F3 resume/rollback | **PASS** | RAW_WRITTEN/MANIFEST/LOCATOR_RECEIPT/TOMBSTONE 四中断均可恢复并清 active；输出（除 journal）按 original.bin→manifest→locator→receipt→tombstone；从 PREPARED/初态恢复正例返回 RAW_FIRST_COMPLETION；伪造 TOMBSTONE_WRITTEN 缺前置输出（协调 canonical raw+pin、去 fault）=> bootstrap declared phase missing required prior outputs or has uncommitted future outputs；未知/fault 不匹配拒；删 tool_id 重 canonical+pin => committed journal closed schema invalid；raw noncanonical 或 tamper 拒；wrong actor/token/evidence/output/rollback after clear 拒，合法 rollback 与同 journal rerun 幂等复用 bytes。 |
| QA-B077-08 真实 90c fixture | **PASS** | 从 90c 不可变 blob 独立读 state.py OID cd8a78739382efed93efd4fbb54ee5944b807de1、intents.py OID 741e9ed8e70a9430097b33972692e023e174e47a、redaction.py OID 59a649b7bcab16573c8f5d392d27ff93ae0c370b，三者在 ffa5c7a9 blob 相同。按冻结 canonical domain 与 atomic_json 独立生成六字段 schema_version=1.0 compact ASCII sorted JSON+LF：**255 bytes / SHA-256 f7ec945e517ab6fe52d4bbd76f7b233ace4cc55bac02c81231263b2bb56aed4f / LF1 / CR0**；candidate oracle 返回 canonical 29642c54…3eb。armed receipt 保持 ARMED 未 dispatch/verified=null/NOT_RECORDED；dispatched 六字段迁移保留 write_dispatched=true、observed_transition=false、verified=null，并从 BOOTSTRAP_* 到 active=false 返回 DISPATCHED_STATE_MACHINE_CORRECT。 |

**开发夹具边界也实测正确。** 十四字段 schema_version=2.0 pretty=696 bytes / 75bdcad38ee05de24ab0a3f944a344bf05206e6a8995fbefd4584a11d7366fc8，只标 dev；以同一对象套 frozen serializer 得 compact=607 bytes / 60442633cf67655c1579e6770e3e8bcdc98f74be3ef32540a354ddb1440bea3，也只是 dev fixture。oracle_dev_v2_contract_pending 仅接受 compact dev fixture（返回 canonical），pretty 被拒；二者作为 oracle_frozen_90c_pending 均被拒，真实六字段 pretty 或错版本也拒，绝不冒充 90c runtime。

## 6. 新阻塞 QA-FFA-01：closed schema 未在 integrated/语义入口强制

独立 JSON Schema 求值（evidence 的 schema-cross 组）确认下列记录无效：authorization、proof、backup evidence、consumption 各加 rogue_schema_extension；provisioning journal 删除 required epoch_state。然后直接传给候选主入口，实际输出如下（均为真实 probe observed，不是静态猜测）：

| 主入口 | 输入 | 实际输出 |
|---|---|---|
| oracle_authorization_with_anchor | closed schema=false，多一个字段 | 返回 actor digest 1111…1111，未拒 |
| oracle_pre_r1_upgrade_proof | closed schema=false，多一个字段 | ACCEPTED_RETURN: AUTHORIZED_PRE_R1_UPGRADE_VERIFIED |
| oracle_migration_backup_evidence | closed schema=false，多一个字段 | ACCEPTED_RETURN: VERIFIED_DURABLE_BACKUP_MATCH |
| oracle_trust_consumption | closed schema=false，多一个字段 | ACCEPTED_RETURN: NEW_SUBJECT_CONSUMED |
| oracle_key_provisioning_journal_integrated | 删 required epoch_state | ACCEPTED_RETURN: PROVISIONING_JOURNAL_PINS_VERIFIED |
| 同上 | 多 rogue_schema_extension | ACCEPTED_RETURN: PROVISIONING_JOURNAL_PINS_VERIFIED |
| 同上 | created_at="not-an-rfc3339-time" | ACCEPTED_RETURN: PROVISIONING_JOURNAL_PINS_VERIFIED |
| oracle_bootstrap_run | authorization evidence 多 rogue_schema_extension | ACCEPTED_RETURN：phase=BOOTSTRAP_ACTIVE_CLEARED、active_present=false、active_raw=null，已完成清槽 |

根因在候选 tools/validate_contract_v2.py：oracle_key_provisioning_journal_integrated（723–763）手写部分字段检查，未对 installation_key_provisioning_journal 调 schema_instance_valid，也没有 created_at/updated_at/epoch/time-order 校验；oracle_authorization_with_anchor（964–1002）、oracle_pre_r1_upgrade_proof（1005–1051）、oracle_migration_backup_evidence（1054–1086）、oracle_trust_consumption（1089–1125）只验语义子集，未拒绝额外键；oracle_bootstrap_run（1611–1663）直接依赖上述 authorization 语义检查并生成/提交预期 artifacts，在清 active 前没有关闭 authorization evidence schema。migration/cleanup/bootstrap 新加的 committed journal raw pin 本身已有效，无需回退；缺的是这些消费记录自身的 closed schema 强制与 provisioning 时间/epoch 校验。

**最小修法。** 所有集成入口在任何返回 trusted/verified、构建 expected artifact、写输出或清 active 之前，调用共享 schema_instance_valid(record, full_schema["$defs"][...], full_schema)：authorization 用 local_operator_authorization_evidence；proof 用 pre_r1_key_upgrade_proof；backup 用 migration_backup_evidence；consumption 用 trust_consumption_record；provisioning journal 用 installation_key_provisioning_journal 并解析/校验 created_at、updated_at、epoch_state/pin 与时间顺序。缺少 full_schema 的公开 integrated 签名应改为必须传入，不能默认跳过。加上述八条负例、合法 owner/QA 正例及 dispatched/armed 状态机回归，再生成新 unsigned commit 和 projection pin；本 QA 不预签未来 SHA。

## 7. 回归、public boundary 与后续权限门

- F4 schema 交叉：30 个普通 R1、普通 legacy、bootstrap 行列中 21 合法/9 非法与独立 reducer 和候选 helper 一致；5 个非法代表行经 integrated cleanup 拒绝。closed journal cross-product 原先闭合，QA-FFA-01 是输入证据/provisioning 的新缺口，不回写 F4 的旧结论。
- H1：public receipt schema 正例通过；注入 raw digest/path/length、canonical、raw_serial、raw pending digest 均拒；redacted snapshot digest 正例及错 digest 拒。仍不公开 raw digest/length/path。
- H2：OS CSPRNG fresh UUIDv4、禁 raw/digest/canonical/K/ref/alias/时间/计数派生、create-if-absent、碰撞 8 次上限、reserved collision、同域/跨域一致正负例通过。静态合同闭合；真实 OS 熵与索引碰撞仍 PENDING runtime/fake-root。
- QA84D-03：placeholder/MAP+null 仅 UNTRUSTED_DISCOVERY_ONLY；placeholder+trusted ref/generic alias 进授权拒；shape-only 缺 provenance/runtime 标签拒；wrong-domain/unsalted digest 拒，per-install domain 正例通过。per-install HMAC/provenance、keyed display、ACL/no-follow、锁内 fsync/rename/disk-full/崩溃恢复仍 PENDING 后续授权 fake-root/runtime QA，静态 oracle 不证明真实文件系统、CSPRNG、HMAC 来源或持久化。
- 90c 兼容无隐藏投影漂移：独立重算 68 键 projection 为 44bd…；state_exit/modes/exit_catalog/reason_definitions/catalog_axes/pending_effects/reachability/observation/truth/write_precondition/dispatch/marker/outcome/SSID/manual/local_state_writes/v1 mapping 等 20 项 canonical JSON 相同；operations 仅 intent.dispose 变；b3/identifier/global_parse_reason 属已审定治理差异。H1/H2/QA84D 六字段 relative 42a canonical SHA 全同。

## 8. 最终建议与条件

当前精确回答是：**HOLD；ffa5c7a9 是可供架构复核的 unsigned 技术输入，但不足建议最终权威 freeze。** QA-B077-01..08 原阻塞均已实测关闭，未继承旧报告通过；剩余阻塞是新增 QA-FFA-01：5 条独立 schema=false 证明和 8 个 integrated/语义入口 fail-open 输出，实质为一个根因。修完 QA-FFA-01 并由 contract worker 形成新的完整 unsigned SHA 后，需重跑这 337 个探针及新增闭合记录负例，再请求架构最终权威 freeze。

即使以后精确新 SHA 经架构 freeze，也仍须另行授权并完成 runtime/fake-root QA，以及针对**精确新 integrated SHA** 的正式 G1/G2，才可能讨论 runtime/M7 final integration、产品 PASS、release、认证、真机/login/API37。本报告不改变 b077/42a/84d/7939/90c 的冻结状态，也不对外发送消息。

机器证据：[phase1-v2-m7-contract-candidate-review-ffa5c7a9.json](evidence/phase1-v2-m7-contract-candidate-review-ffa5c7a9.json)。含双 tar/73 成员明细、八 pin、四条实际 stdout/rc/耗时、428 自测逐项、68 键 projection、337 独立探针、264→旧 47→新结果映射、90c 原始 source/OID/255-byte fixture、QA-B077 闭合与新 QA-FFA-01 全部实际输出。
