# AdbFlow v2.2 r2 unsigned contract b96653c0 独立静态复核

## 最终意见

**unsigned 技术内容可接受供架构对 v2.2 r2 进行 sign/freeze。** b96653c039b714856ee733f1ceb578e7f0f2e059 已修复 f0f 被直接探针否定的静态 closure 缺口，未发现剩余签署前阻塞。它仍非权威、产品 PASS、runtime 完成或 Windows/OS 已证；架构生成新 signed/frozen 对象后 QA 必须复核该对象，之后只能在新 runtime SHA 用真实 fake-root/Windows 证据重跑全部93项。

本任务只读精确 Git 对象/归档，未查看修改启动 runtime、未用 real secret/ADB/网络/设备、未 push。QA 起点 clean HEAD 29e49cdf97f9318c1a561a79a96e5de6ec9730e2，旧 f0 报告/evidence 保持不动。

## Provenance 与归档

commit b96653c039b714856ee733f1ceb578e7f0f2e059；tree c8e28f66b0c26543dac3aba6c33af486ddbee307；唯一父 f0f219edd90e998a9fd93573a1854e304a9a0c62，历史权威根5b650c91；签名状态N、候选 worktree clean、unsigned/CANDIDATE_PENDING_ARCHITECT_SIGNOFF/final=false/authoritative=false。相对 f0f 与5b65均只改6允许文件：contract_v2.json/schema、contract-v2.md/candidate-review.md、renderer、validator；无runtime/tests/README/v1/冻结历史/QA-main。

core.autocrlf=false archive 到QA忽略artifacts：tar/renderer等命令均rc0；tar实际2,785,280bytes/599f30a52dff54978246e45337717c50e2c13cde62b6c3825746b2e47ae1f5a3；zip572,228bytes/e0e2e18c27630e4ded55b1166ab7c96231934c4f2ea752314fbadc748a054018，均与交付逐字节相同，prefix adbflow-v2.2-r2-b96653c039b7/。两归档73普通文件/10目录；与Git blobs、member-hashes.tsv、delivery-report.members 73/73一致；missing/extra/mismatch/tar-zip-diff/unsafe path/duplicate/link/device/ADS均0。TAR原始g1/type0 73/type5 10、mode0664全73、uid/gid0/root、mtime1798576152、PAX完整commit；ZIP CRC全过、71 deflate/2 stored、DOS create_system/unix mode0/date 2026-12-30 04:29:12。内容归档mode不作ACL证据。73文件UTF-8无NUL、CRLF0/孤立CR0、总2,717,632bytes，唯一空tests/__init__.py，其余LF结尾；v1 raw46,858bytes/3b1577f5…3e47e与父完全一致。tar+zip足够contract-only交付，不需无prefix第三份。

## Authority、projection、文档

状态unsigned/candidate-only，无架构/QA冒签。旧5b65、f0历史、b842旧projection不改；14/46/230/142与历史结构相等，无旧schema属性/required删除。独立重算projection d84b2efc19aa435349148d24e008578eb11428a423babee885f2b696abfdd5f0与交付一致。独立重建对象实际94个top keys（含status）/515,336bytes；交付文字称93-key为1项口径差但hash可复现，不阻塞。raw SHA：contract8b8b0406…ab1d/736,047；schema5f59a8db…650/336,443；renderer d14867b9…8de4/35,777；validator7fd0604b…d8ba/680,680，皆LF。离线AST无危险import/call/open；隔离hook实跑renderer--check rc0/290.518ms、validator rc0/792.205ms（v1 raw LF与markdown reproducible）、self-test rc0/21,301.794ms，971 PASS/0 FAIL。工具/文档/schema一致性通过；未盲信worker日志。

## 10项结论

1 **PASS** Provenance/archives：链、6文件范围、unsigned/status、tar/zip/hash/73成员/Git/manifest/report/security/LF/meta/v1全部复算；无隐藏/不安全成员。
2 **PASS** Authority/version/projection/gendoc：d84b与14/46/230/142、旧b842/5b65、unsigned pending、schema/oracle/doc一致。
3 **PASS** A/B/C：contract6245–6253只认generation+manifest+唯一current pointer，direct intents/&lt;device_ref&gt;.json明确永不活跃；migration10828输出r2 generation pending+pointer。旧finish/rollback与Closed2.0文本已清除；ACTIVE_SWITCHED只terminal不可finish/rollback，rollback只pre-switch/authored rollback_step。冻结90c仅六字段1.0 exact serializer/path；607B compact dev2在r2 protected bootstrap入口直接拒。ordinary OS-ACL actor+confirm不需recovery；protected recovery独立anchor/evidence discriminator。
4 **PASS** B1 virgin：新scopes010/011经真实authorization/anchor/registry/time通过，旧五scope误拒消失；顺序revision/真实previous raw+pin/phase-edge；PREPARED跳COMPLETED、COMPLETED重开、伪造prev hash均拒；隐藏staging/pins、lost-K仅受控ABORT/no-regenerate、旧proof journal virgin_only=false及nullable对齐。
5 **PASS** B2 native：old/new必须精确四角色PENDING+LOCATOR+GENERATION_MANIFEST+COMMIT_POINTER；decoded planned pending的phase/write_dispatched/observed/verified/scope/time与journal匹配；仅hidden无current pointer不commit；durable dispatched后forward不可回滚；CLEARED必须history/audit+tombstone+generation manifest/current pointer且active absent。
6 **PASS** B3 bootstrap/migration：bootstrap追加唯一revision ref/external pin/actual prev raw hash，same-ref rewrite与dummy length1/all-zero prev拒；locator-only/receipt-missing显式完成或移除rollback、active clear last。migration输出r2/2.2 generation，ACTIVE_SWITCHED六角色全pin及old absent，consumption record identity、PREPARED PLANNED_BEFORE_CONSUMPTION先journal后consume、positive rollback/ROLLED_BACK保留single-use。
7 **PASS** B5/B6：ordinary清理有独立OS actor正例且不要求/伪造recovery。closed fact_index_reservation_journal kind/schema及FACT_INDEX_ENTRY raw pin、roles/object_refs/object_sha256等长且实际raw SHA配对被oracle验证；fake/unequal/unbound拒；同root跨domain/actor/task限定，不承诺跨独立root。actual90c audit token在main/inline共享；registry独立ACL config root；旧proof升级历史化；in-memory模型边界明确。
8 **PASS** 重放/额外probe：旧12中001–006/009/012新守卫拒绝，010/011合法通过；旧脚本007/008 flag来自其陈旧assertion condition=false（捕获正例已含完整role），非候选缺陷。QA从当前成功调用捕获完整raw/prev raw并重算raw/pin做4个额外mutation：删native PAIR_COMMIT_POINTER、删ACTIVE_SWITCHED R1_LOCATOR、删CLEARED TOMBSTONE、改authored consumption event ID，**4/4 ContractError**，分别报精确role set/consumption relation mismatch。修复非只贴case。
9 **PASS_STATIC_TRACE_RUNTIME_PENDING** cfc45：仍41 PASS/45 FAIL/7 BLOCKED/0 NOT_RUN，读旧QA evidence与f0逐ID映射，不读runtime实现。DQ-CFC-001/004/005/009静态assignment缺口已由新scope/phase/raw/role/pointer/rollback/reservation oracle与额外probe闭合；DQ-CFC-002/003/006/007/008/010保持可表示/oracle覆盖，cfc原API/真实Windows/fault资源必须新runtime SHA重验；7 BLOCKED不转PASS，不称cfc已修。
10 **PASS** 自测971：971行PASS/971 unique、expected全非空且是observed子串，NO_EXCEPTION/UNEXPECTED/重复/空过0。相对f0 961，892同名保留，79旧名被重命名/加强并有79新名，净+10；相对5b65 860有117新名、净+111。旧r2前缀改名是加入IN_MEMORY边界，不是删除回归；新增定向含f0探针、role negatives、ordinary/recovery、fact reservation、bootstrap immutable/dummy/locator partial、positive rollback、actual90c audit token/direct dev2拒。

## 后续门槛

架构现在可进入对b966 sign/freeze决策；本接受仅unsigned静态技术内容。新signed/frozen commit/tree生成后QA须复核新对象；新受权runtime SHA实现后，才用真实Windows DACL/ADS/reparse/hardlink/handle identity、FlushFileBuffers/MoveFileExW、强杀、隔离ENOSPC/short-write/掉电/乱序与fake-root入口重跑93项。7 BLOCKED资源仍须授权；产品/release/认证/真机/API37不在本次通过范围。机器证据见 evidence/phase1-v2-hardened-r2-contract-candidate-review-b96653c0.json。
