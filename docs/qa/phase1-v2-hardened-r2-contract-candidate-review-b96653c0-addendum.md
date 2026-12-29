# b96653c0 QA 补充/更正：先前接受被新反例限定

**最终意见：HOLD_REWORK / CORRECTIONS_REQUIRED。先前 QA 对 b96653c0 的 unsigned 静态接受已被 CE01–CE10/F1–F9 新反例限定，不再作为可进入架构 sign/freeze 的依据。** 旧报告保持原样；本 addendum 与证据取代其最终门槛意见，直到新候选修正并重新审阅。

QA 分支仍以 cb5b3c35ac30c4b9310a43012dede0e4bfc6d823 为父，仅新增本文与同名 evidence；未修改 b966、runtime、旧报告或旧历史，未 push。此前正项仍成立：b966 是 f0f 唯一 clean unsigned 子对象、6 文件；tar 2,785,280 bytes/599f30a5…f5a3、zip 572,228/e0e2e18c…4018、73普通成员、v1 3b1577、projection d84b2efc…fdd5f0、971/971 数字均复现。口径更正：projection 实际 **94 top keys/515,336 bytes（含 status）**，交付丶report/validator 必须改94并加 count；与 f0 为892/961标签保留，与5b65为854/860保留，不能称全部原标签逐字保留；归档为73 regular+10 dirs（含prefix root，root以下9）。

## 反例与严重度

架构直接调用 b966 oracle 的 CE01–CE10 与 QA 对源码/既有成功调用的核对表明：此前 QA 只证明“正向/已选负例改善”，没有覆盖跨 revision 总状态机、真实崩溃中间态、历史高水位及跨记录闭包，故接受意见不完整。下列均为静态 oracle/high/medium 缺陷，不是 runtime/OS 结果；修复前 HOLD。

| ID | 级别 | 实际 oracle 结果/QA 核对 | 必须修 |
|---|---|---|---|
| F1/CE02/03/08 | 高 | oracle_journal_revision_chain 仅比 pin 身份/hash，未解码 previous raw；planned oracle 无跨 revision transition table。架构实际调用接受 dispatched→PREPARED、previous pin phase谎报 ROLLED_BACK、终态后新 ROLLBACK_REQUIRED。 | 每 profile closed edge/rollback-step 表；解码 previous raw+closed schema+逐字段pin；terminal无出边，逆向/跳步/重开/终态rollback拒 |
| F2/CE01/CE04 | 高 | PREPARED/PLANNED_BEFORE_CONSUMPTION 仅允许无 bytes，无 CONSUMPTION_WRITE_PENDING/result；exact visible consumption 被误拒。NOT_APPLICABLE_ROLLBACK 可让 ACTIVE_SWITCHED无 authored consumption成功。 | planned consumption ref/len/SHA与write-pending/result可恢复；terminal/已消费rollback保留exact authored bytes，禁旁路 |
| F3/CE06/CE07 | 高 | KEY_WRITE_PENDING 拒 exact final key已发布，commitment pending同理，publish到result追加间合法崩溃被当死锁。 | final absent(+temp)或final exact key/commitment+temp absent+raw/ACL/ID验证均合法；published后只forward对应result，不重生/删/回退 |
| F4/CE09 | 高 | planned oracle只看当前old/new，未按历史最高水印限制；durable dispatched后新armed/false计划可绕过。 | 解码全历史pending，dispatch/observed/verified/device等单调；dispatched后永不回false/丢pending |
| F5/CE10 | 高 | bootstrap只建模locator-only partial，receipt-only被prefix门拒，违背paired-stage承诺。 | 同时建模old/new、locator-only、receipt-only exact crash及forward/rollback；或机械证明receipt-only不可观察并收窄合同 |
| F6 | 高 | manifest/current pointer为ad-hoc dict；pointer只查generation_ref/manifest_sha，缺closed schema和全链raw语义。 | 新增closed manifest/pointer schema，canonical bytes/version/intent/generation/state/length/SHA；pointer→manifest→pending/locator/tombstone/list/cleanup统一验证 |
| F7/CE05 | 高 | fact reservation roles为泛化大写串，oracle不解析planned entry raw/角色域；ARBITRARY_ONE/TWO等可过。 | domain-specific closed enum/固定角色集/基数与映射；解析closed entry，验domain/fact/roles/refs/hashes/journal/root/actor/绑定对象 |
| F8 | 中 | ordinary cleanup文字/schema/oracle对confirmation不统一：schema允许false，oracle只测一支。 | 明确每authorization_basis是否需confirmation并让schema/oracle逐branch一致、三basis均测 |
| F9 | 高 | oracle_recovery_integrated仅覆盖部分阶段，其他*_WRITE_PENDING/rollback组合会fallthrough；list oracle吃preformed health bool。 | 全phase×rollback/rename ambiguity闭表；list须由closed pointer/manifest/locator/pending/K缺失profile验证或明确只做subcheck |
| P1 weak key | 中 | oracle_install_key仅拒全零；32×01、32×a5、ASCII A×32、31zero+01等低熵/周期/填充仍被接受。 | 新键CSPRNG provenance；恢复/upgrade也拒重复单字节、短周期、常见测试填充、弱ASCII/zero填充；闭denylist/规则+正负例 |

## 对先前 QA 结论的更正

QA-R2-EXTRA-001..004 的“删当前计划角色/错当前记录ID被拒”仍是有效局部增强，但不能推出跨revision、真实崩溃或历史单调性闭合。f0 12重放与原971计数也只证明已编写用例，不证明 oracle 完整性。cfc映射更正为 **44 COVERED_STATIC / 1 CONTRACT_GAP / 7 RUNTIME_ONLY_PENDING** 的口径：静态覆盖不等于 runtime 修复，A-KEY-005低熵key是剩余合同缺口；7 BLOCKED不继承PASS。真实 Windows DACL/ADS/reparse/hardlink/handle、FlushFileBuffers/MoveFileExW、强杀/掉电/乱序仍须授权新runtime SHA的93项。

交付口径须同步：projection字段记94/515,336/d84b；validator加count断言；历史测试写新候选971/971并重放父f0f961/961、5b65860/860，列69重命名/替换映射；归档记73 regular+10 dirs含root（9 below root）。这些是文档/测试口径修正，不能替代CE/F类oracle修复。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-b96653c0-addendum.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-b96653c0-addendum.json)。
