# f2b35c43 d72f unsigned contract 独立静态复核

**最终意见：HOLD_CORRECTIONS_REQUIRED，仅交付/测试计数口径需更正；未发现剩余 oracle 静态阻塞。** f2b35c43d72f42c9c93e52551b3c326b11a29e77 的 CE/F/A-KEY-005 技术内容通过复核，但 worker 三组标签保留数各少1，不能按错误口径原样 freeze。本意见仍非权威、产品、runtime/OS PASS。

QA base clean 1b1cfa4。commit/tree/唯一父b966，N/unsigned候选、clean；相对b966 5文件、相对5b65 6允许文件，无历史/runtime/v1修改。重打tar2,918,400/6bb11f3b4ae3506029d4bd5cf94927c37eadf85708fc1f6809f66894c4a5e2d1、zip593,032/fde263c829cb50850bf243b9d5a1e1f0605b6029996832254726cd4411acb36b，逐字节命中；73普通+10目录含root（9 below），Git/TSV/report73/73，missing/extra/mismatch/tar-zip/unsafe/link/device/duplicate0；LF/CR0，v1 raw46858/3b1577…e47e不改。tar+zip足够contract-only。

独立projection=98 keys/535,594bytes/0cf4c46d6e0a4ceea2977e85eb94182ec3fe52322f6514ef8dcd88064fd48f2a，validator count/size断言存在；14/46/230/142/v1/旧语义不改。离线安全AST；实跑renderer rc0/297.735ms、validator rc0/1054.264ms、selftest rc0/25449.333ms、1052/1052 PASS。

F1/CE02/03/08 closed transition/rollback表+previous raw解码逐字段绑pin，反向/跳步/谎报/终态rollback拒；F2/CE01/04 planned consumption raw pin+WRITE_PENDING/result、terminal/rollback保authored、NOT_APPLICABLE旁路拒；F3/CE06/07 key/commitment write-pending exact final+temp absent forward，错bytes/residual temp拒；F4/CE09历史高水位，dispatched后armed=false拒；F5/CE10 locator-only与receipt-only对称partial forward/rollback；F6 closed manifest/current pointer schema及pointer→manifest→pending/locator raw closure；F7/CE05域特定closed fact roles/order/object/actor绑定；F8三ordinary basis均confirmation=true且false schema negative；F9全部WRITE_PENDING/rollback/rename ambiguity矩阵、ROLLED_BACK正例、profile-matched list/subcheck-only。1052定向含对应正负例。

A-KEY-005：QA独立调用oracle_install_key，01×32、a5×32、ASCII A×32、31zero+01、period2/4拒，ASCII排拒；三组强非周期fixture Accept；候选1052另测period8/16、C0 ascending/fill与CSPRNG provenance正例。静态缺口关闭，real OS CSPRNG仍runtime。

**口径反例（freeze前须改）：** 同一正则在四份完整日志取全部SELF_TEST PASS名做集合：b966971→1052，保留**969**、absent2、新名**83**，969+83=1052；f0f961→1052，保留**892**、absent69、新名**160**；5b65860→1052，保留**854**、absent6、新名**198**。worker的968+83、895+156、853+198都只和1051，各少1。1052名称全唯一、expected非空且observed包含，NO_EXCEPTION/UNEXPECTED/空过0；历史b966971/f0f961/5b65860实际重放PASS。必须更正delivery-evidence/report tests三组retained/absent/new，并加validator名称集合/count断言。按任务“口径不实即HOLD”，其余通过也不能原样接受。

cfc仍41P/45F/7B/0NR；A-KEY-005静态关闭，其余44 COVERED_STATIC不继承runtime，windows ACL/ADS/link/handle/FlushFileBuffers/MoveFileExW/OS CSPRNG/kill/power-cut/重排须新runtime SHA真实fake-root93项，7 BLOCKED不计PASS。修正三组count/交集证据后可重新给unsigned技术接受；本报告不授予权威/产品/runtime PASS。
