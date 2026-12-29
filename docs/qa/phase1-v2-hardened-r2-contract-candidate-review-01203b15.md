# 01203b15 minimal label-count correction 独立复核

**最终意见：HOLD_CORRECTIONS_REQUIRED。** 01203b159dbc0732eadf07df1cdfd386f04b9791 相对父f2b仅 tools/validate_contract_v2.py 增加74行，未修改contract/schema/docs/renderer或父oracle；父f2b BC-01–BC-11与H-CONS-001 P0仍在，012不能签/freeze。本报告按紧急收口指示，未完成耗时重跑均NOT_RUN。

已完成实际检查：QA起点927ab23 clean；012 commit/tree067bd9a86d91a69945bb8f0ab1833195616d3df7/唯一父f2b/%G?=N；候选worktree clean；git diff姓名状态仅M validator，stat74 additions/0 deletions；contract/schema/generated docs/renderer blob与父相同。因diff仅追加validator，父loaded-oracle直接结果适用的行为未被修改；QA未在本012任务独立执行BC探针。

| 项 | 状态 | 说明 |
|---|---|---|
| 012对象/父链/clean/仅validator74行 | PASS | Git实跑 |
| 012 archive tar/zip/hash/members/LF/v1 | NOT_RUN | 收口要求停止耗时重跑，worker hash不冒充QA独立结果 |
| 012隔离renderer/validator/self-test1052 | NOT_RUN | 未执行 |
| 012实际stdout名称digest cd98377c…bf78与四negative guards | NOT_RUN | 未取得012 stdout；不作为独立确认 |
| 父f2b exact labels | PASS（既有实际输出） | b966969+83/absent2、f0f892+160/absent69、5b65854+198/absent6，均1052；012新集合仍NOT_RUN |

父f2b继承P0：BC-01 rollback用NOT_APPLICABLE/authored null绕过consumption；BC-02 pre-consumption integrated recovery因强制authored bytes循环；BC-03健康LOCATOR_WRITTEN完整hidden pair误拒；BC-04 ACTIVE_SWITCH_WRITE_PENDING闭矩阵未实现；BC-05 HISTORY/TOMBSTONE/CLEAR_WRITE_PENDING exact post-write崩溃误拒；BC-06 CLEARED只核pin/count不核cleared manifest/pointer raw闭包；BC-07 native跳步/逆向仍允许；BC-08 native非CREATE可省old四角色；BC-09 bootstrap ROLLED_BACK terminal可重开；BC-10 virgin footprint schema/oracle15而非规范18缺staging/.pairs/pair-generations；BC-11 fact entry槽未绑定domain/fact_id；H-CONS-001 oracle只比自报SHA/len不解析真实proof/expected，任意非空bytes可自洽消费。均须新候选修oracle/schema与负例后再审。

012 label静态方向与父既有精确集合一致，但不足以放行。真实Windows ACL/ADS/reparse/hardlink/handle/FlushFileBuffers/MoveFileExW/OS CSPRNG/强杀/掉电/乱序仍需新runtime SHA fake-root93项，7 BLOCKED不计PASS。P1边界：本轮未统计012前缀，不能称全部1052带IN_MEMORY标签；按架构观察155行带prefix、其余run-level；强CSPRNG fixture只证结构字节，非OS provenance。

机器证据：[phase1-v2-hardened-r2-contract-candidate-review-01203b15.json](evidence/phase1-v2-hardened-r2-contract-candidate-review-01203b15.json)。
