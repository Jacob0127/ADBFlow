# R3 Trusted Backup v0.4 发布元数据更正

日期：2026-12-30。状态仍为 **DRAFT_V0_4_FINAL_TECHNICAL_TEXT_FOR_QA_REVIEW_NOT_FROZEN_NOT_IMPLEMENTED_NOT_AUTHORITY**。本更正只修正封皮/清单的矩阵摘要引用，不改 v0.4 主草案、矩阵内容、v0.3、冻结 6dea/tag、runtime 或 QA 分支，不改变未冻结、未实现、非 norm 与 A74 NOT_RUN/UNVERIFIED 状态。

## 更正原因

首次发送的 v0.4 封皮在正文写了早期构建的矩阵摘要 37b1f8e8…。随后最终主草案加入精确 reserved-name regex 措辞调整，矩阵随 actual draft bytes/SHA 更新为最终 19,684-byte 版本；补充清单、lead 实测和当前文件均为 21c36ec6…。首封封皮中的 37b1f8e8 已成为陈旧元数据，不能作为 QA 输入身份。

## 最终有效 tuple（QA 应使用）

- 主草案：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.4.md，34,612 bytes，SHA-256 67d3bc036e97a86f7fd7172449a0fd7dd7874e618ddfff24266966ff266ab2d5。
- 45-ID 矩阵：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-ambiguity-resolution-v0.4.json，19,684 bytes，SHA-256 21c36ec68f670f9cd3244887a7a1e632e801ab9f6b29892aaa264a8ec3a6da17。
- 更正后封皮：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.4-qa-review-cover.md，5,542 bytes，SHA-256 6a6fab3c09aa9fb8161223a7a8ef00d4dd66a5528b32e179b2d5d01f6e82dde0。
- 本更正说明：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.4-metadata-correction.md；exact bytes/SHA 由更正后 manifest 绑定。
- 更正后 manifest：C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-akey011-trusted-backup-draft-v0.4-manifest.json；其 exact bytes/SHA 在发布回复与 Orca Item269 记录中公布，并绑定上述文件。

## 作废与保留

- 初始封皮原样保留于 C:/Users/admin38/.orca/bots/bot-2/reports/adbflow-v22-r3-v0.4-qa-review-cover.superseded-302fe0.md，4,910 bytes，SHA-256 302fe0aadde49f9ab2cdcfa5f5b62b14c8c81be7c5687b064550efc9763e44e9。它只作历史输入，不再作为 QA 当前封皮；其中 37b1f8e8… 矩阵摘要作废。
- 初始 manifest（4,562 bytes，SHA-256 80204a63c65b5e6752a2682d625843fc2ae25797ce9d6ae3c80f617378ac4e6e）已绑定旧封皮；更正后 manifest 取代它作为当前绑定。旧 manifest 可保留作历史审计，但其封皮/矩阵摘要组合有歧义，不得用于 QA 输入。
- 主草案与矩阵内容未被本更正修改；v0.4 仍未获 QA 复审确认，GAP-09 五个机器交付义务仍 OPEN，后续仍须 QA/Architecture 对 exact candidate 另审并另行 freeze。
