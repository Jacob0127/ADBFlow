# AdbFlow v2.2 r2 authoritative freeze 9b702281：正式 QA HOLD 更正复核 addendum

**正式裁定：WITHHELD / BLOCKED。拒绝确认 authoritative freeze。** 审计对象固定为 commit `9b702281064bf4747878869853aba69d3152eb53`、tree `790a11ef4c9c5d73749f1c64974ab6ca797c2683`、唯一父 `8365602a2fdf741b31038403c5db5ed904f69027`，以及 annotated tag `refs/tags/adbflow-v2.2-r2-authoritative-freeze` -> tag object `6152d6ee6a11f0548de75312a5e728f44ae62599`。

本 addendum 更正同分支历史复核 [phase1-v2-hardened-r2-authoritative-freeze-9b70228-review.md](phase1-v2-hardened-r2-authoritative-freeze-9b70228-review.md) 的结论范围。旧报告与旧 [机器证据](evidence/phase1-v2-hardened-r2-authoritative-freeze-9b70228-review.json) 原字节保留，仅作为精确对象、tag、归档和静态工具结果的历史记录；其中“metadata/authority/tag/status/evidence可接受供架构最终确认”不得再作为 freeze confirmation、发布或 runtime 迁移依据。

机器证据：[phase1-v2-hardened-r2-authoritative-freeze-9b702281-hold-addendum.json](evidence/phase1-v2-hardened-r2-authoritative-freeze-9b702281-hold-addendum.json)。本次只读 Git 对象，在系统临时目录用 `git -c core.autocrlf=false archive --format=tar 9b702281...` 建立 shadow；每个探针再复制到独立临时副本。未改写 9b702281、其 tag、candidate 或 runtime。

## B1 确认：无密码学签名对象被标为 `unsigned=false`

精确 Git 对象命令及真实输出：

```text
$ git rev-list --parents -n 1 9b702281064bf4747878869853aba69d3152eb53
9b702281064bf4747878869853aba69d3152eb53 8365602a2fdf741b31038403c5db5ed904f69027

$ git log -1 --format=%G? 9b702281064bf4747878869853aba69d3152eb53
N

$ git cat-file commit 9b702281064bf4747878869853aba69d3152eb53
tree 790a11ef4c9c5d73749f1c64974ab6ca797c2683
parent 8365602a2fdf741b31038403c5db5ed904f69027
author Xiaowei <644986039@qq.com> 1798610688 +0800
committer Xiaowei <644986039@qq.com> 1798610688 +0800

contract: authorize metadata-only v2.2 r2 freeze

$ git cat-file tag 6152d6ee6a11f0548de75312a5e728f44ae62599
object 9b702281064bf4747878869853aba69d3152eb53
type commit
tag adbflow-v2.2-r2-authoritative-freeze
tagger Xiaowei <644986039@qq.com> 1798610706 +0800

AdbFlow v2.2 r2 metadata-only authoritative freeze over reviewed unsigned 8365602a

$ git verify-commit 9b702281064bf4747878869853aba69d3152eb53
rc=1（无输出）

$ git verify-tag 6152d6ee6a11f0548de75312a5e728f44ae62599
error: no signature found
rc=1
```

commit raw object 含 `gpgsig` header？`false`。tag raw object 含 PGP 或 SSH signature block？`false / false`。因此 commit 和 tag 都无密码学签名，`%G?=N` 属实。

但精确 9b702281 的 `src/adbflow/contract_v2.json` 实际值/行文为：

```text
4:     "status": "APPROVED_FROZEN_AUTHORITATIVE",
9117:      "unsigned": false,
11184:     "architect_signoff": {
14: ... "delivery_scope":"Metadata-only freeze authoritative v2.2 r2 over reviewed unsigned candidate 8365602a; ...","unsigned":false,...
14: ... "supersedes_candidate_role":"REVIEWED_UNSIGNED_SEMANTIC_BASELINE_FROZEN_BY_METADATA_ONLY_COMMIT", ...
```

9b702281 的 `candidate_review.architect_signoff` 键为 `status, decision, reviewed_candidate_commit, reviewed_candidate_tree, semantic_projection_sha256, approved_date, approved_counts, scope`，**没有 `signed` 键**；其 `status=APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF`、`decision=APPROVED_FOR_FREEZE_AUTHORITATIVE_STATIC_BASELINE` 是治理语义批准。全契约没有 `cryptographically_signed` 字段；唯一的 `not_covered.independent_qa_signoff.signed` 是 `false`。作为对照，精确父 8365602a 的 `revision.unsigned=true`，且历史 `architect_signoff.signed=false`；freeze 把这个密码学状态布尔值翻成 `false`、删除显式 `signed:false`，却没有产生任何签名。

validator 反而强制这组混义，精确源码为：

```text
252: CANDIDATE_STATUS = "CANDIDATE_PENDING_ARCHITECT_SIGNOFF"
4401: require(revision["candidate_status"] == AUTHORITY_STATUS and revision["unsigned"] is False and revision["metadata_only_freeze_commit"] is True, "r2 frozen metadata-only revision identity")
4406: expected_architect = {"status": "APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF", "decision": "APPROVED_FOR_FREEZE_AUTHORITATIVE_STATIC_BASELINE", ...}
4407: require(review["candidate_status"] == AUTHORITY_STATUS and review["architect_signoff"] == expected_architect and review["independent_qa_signoff"] == "PENDING_NOT_SIGNED", ...)
4464: require(not_covered["independent_qa_signoff"] == {"status": "PENDING_NOT_SIGNED", "independent_qa_required": True, "signed": False, "claimed_product_pass": False}, ...)
7496: ... contract["authority"]["final_authority"] is True and contract["revision"]["unsigned"] is False
```

隔离 shadow 探针把 `revision.unsigned` 改回真实值 `true`，validator rc=1，末尾为 `ContractError: r2 frozen metadata-only revision identity`；把 `architect_signoff.signed=false` 显式加回，validator rc=1，末尾为 `ContractError: r2 architect freeze signoff binds reviewed unsigned and QA final signoff remains pending`。所以当前 validator 的 rc0 恰恰要求非密码学事实的 `unsigned=false`，并拒绝显式澄清 `signed=false`。

schema 也未定义独立的密码学签名状态：line 4 title 仍是 `"AdbFlow v2.2 r2 unsigned candidate envelope and versioned device-reference records"`；line 5 description 以 `APPROVED_FROZEN_AUTHORITATIVE ... final_authority=true ...` 描述同一 companion；line 13675 `x-authority` 写 `Frozen r2 structural companion over reviewed unsigned 8365602a...`。这些不是可替代 `%G?` 的签名声明，且把“被审 candidate 历史 unsigned”“本 freeze 的治理批准”“本对象是否密码学签名”混在同一组未定义载荷中。下游只读 `revision.unsigned=false` 或 `APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF`，有合理机会误解为 freeze 对象已签名；真实密码学状态不能由治理批准推翻。

## B2 确认：生成文本与 live authority 相反，validator/自测形成假绿

精确 9b702281 的实际生成文本已经自相矛盾：

```text
contract-v2.md:1  # ... 受控修订候选契约（生成式可读索引）
contract-v2.md:5  契约标识：...；状态：APPROVED_FROZEN_AUTHORITATIVE。
contract-v2.md:7  ... 候选状态 APPROVED_FROZEN_AUTHORITATIVE，final_authority=false 且 authoritative_runtime_contract=false；架构签核：{... "status":"APPROVED_FOR_FREEZE_SEMANTIC_SIGNOFF" ...}，独立 QA：PENDING_NOT_SIGNED。本候选不得自签、冻结为权威或迁移 runtime；必须经架构对精确 r2 commit/tree 重新 sign/freeze ...
contract-v2.md:14 ... "unsigned":false, ... "metadata_only_freeze_commit":true, ...
contract-v2-candidate-review.md:1  # AdbFlow v2.2 r2 受控修订候选复核报告（UNSIGNED）
contract-v2-candidate-review.md:3  候选契约：...；状态：APPROVED_FROZEN_AUTHORITATIVE。final_authority=false、authoritative_runtime_contract=false；本对象自签/自冻结/确立 runtime authority 均被禁止。
contract-v2-candidate-review.md:62 当前仅提交 unsigned 候选供架构复核；架构 sign/freeze 与 QA 精确对象复核前不得迁移 runtime。
```

同一句 `contract-v2.md:7` 既打印 live `status=APPROVED_FROZEN_AUTHORITATIVE` 和治理批准，又断言 `final_authority=false`、`authoritative_runtime_contract=false`、不得冻结、必须重新 sign/freeze；live JSON 恰为 `authority.final_authority=true`、`authority.authoritative_runtime_contract=true`、`normative_for_frozen_v2_contract=true`。复核报告同时称对象 `UNSIGNED`、仍只是 `APPROVED_FROZEN_AUTHORITATIVE`，并声明不得冻结。这不是措辞瑕疵，而是同一权威交付物的直接语义冲突。

根因是 renderer 只动态插入 `contract['status']`，其余仍硬编码旧候选文本：

```text
tools/render_contract_v2_doc.py
33:  w("# AdbFlow v2.2 r2 Option1 device_ref 受控修订候选契约（生成式可读索引）")
37:  w(f"契约标识：...；状态：{contract['status']}。")
40:  w(f"... 候选状态 {contract['status']}，final_authority=false 且 authoritative_runtime_contract=false；架构签核：{compact(review['architect_signoff'])}，... 本候选不得自签、冻结为权威或迁移 runtime；必须经架构对精确 r2 commit/tree 重新 sign/freeze ...")
441: w("# AdbFlow v2.2 r2 受控修订候选复核报告（UNSIGNED）")
443: w(f"... 状态：{contract['status']}。final_authority=false、authoritative_runtime_contract=false；本对象自签/自冻结/确立 runtime authority 均被禁止。")
445: w(f"... 必须架构对精确 r2 commit/tree 重新 sign/freeze，并由 QA 独立复核同一精确对象后才可迁移 runtime。")
495: w("- 当前仅提交 unsigned 候选供架构复核；架构 sign/freeze 与 QA 精确对象复核前不得迁移 runtime。...")
```

validator 在 line 22 直接 import 同一 renderer，只在 line 4778 生成 expected，再与磁盘文档做字符串相等：

```text
22:   from render_contract_v2_doc import render, render_review
4778: expected_doc = render(contract)
4779: actual_doc = (ROOT / "docs/phase1/contract-v2.md").read_text(encoding="utf-8")
4780: require(actual_doc == expected_doc, "Markdown drift from authoritative JSON")
4781: actual_review = (ROOT / "docs/phase1/contract-v2-candidate-review.md").read_text(encoding="utf-8")
4782: require(actual_review == render_review(contract), "candidate review drift from authoritative JSON")
```

这只能证明生成物与旧 renderer 一致，不能证明文本对 live metadata/真实签名事实为真。schema 方面，`schema_instance_valid` lines 211-225 的 object 分支只处理 required/minProperties/maxProperties/additionalProperties/properties，不处理 `title` annotation；`validate_schema` lines 4861-4869 对 description/x-authority/x-candidate-authority 有子串/字段断言，却没有 `schema.title` 与 live status/authority 的一致性断言。

精确 shadow 的真实运行输出：

```text
$ py tools/render_contract_v2_doc.py --check
contract-v2.md matches generated output
contract-v2-candidate-review.md matches generated output
rc=0

$ py tools/validate_contract_v2.py
VALIDATION_OK {"independent_qa": "PENDING_NOT_SIGNED", "operations": 14, "reasons": 46, "rows": 230, "semantic_projection_sha256": "d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f", "status": "APPROVED_FROZEN_AUTHORITATIVE", "v1_hash_mode": "CANONICAL_ARCHIVE_RAW_LF_GATE", "v1_pairs": 142}
V1_CANONICAL_AUTHORITY_SHA256 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e
V1_CANONICAL_RAW_LF_GATE_OK 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e
MARKDOWN_REPRODUCIBLE_OK docs/phase1/contract-v2.md
rc=0
```

`--self-test` rc=0，独立解析 stdout：1303 PASS rows、1303 unique names、0 malformed，371 个 `IN_MEMORY_CONTRACT_ORACLE_ONLY` prefix 名称与 932 个 run-level 名称，末行 `SELF_TESTS_OK 1303/1303`。所有这些仍是内存模型/validator 自身一致性。父 8365602a 与 freeze 9b702281 都是 1303/1303，1301 个名称相同；freeze 仅替换两项：

- 新增 `frozen authority downgraded to unsigned candidate rejected`、`frozen authority final_authority=false rejected`；
- 移除 `candidate final authority true rejected`、`candidate status upgraded to frozen authority without sign/freeze rejected`。

这些负例只注入 live contract 对象，没有检查 renderer 生成的相反文字或 schema.title。因此 rc=0 不能作为治理文本真实性的证据。

独立临时副本的 truthfulness 探针及真实结果：

```text
探针 A（只改副本 schema.title 为 "QA PROBE CONTRADICTION: unsigned candidate envelope; final_authority=false; authoritative_runtime_contract=false; UNSIGNED; 不得冻结"）
  renderer --check rc=0；validator rc=0。
  结论：公然与 live true 相反的 title 仍被接受，title 被忽略。

探针 B（只把副本 contract-v2.md 的 final_authority=false / authoritative_runtime_contract=false 改为 true；不改 renderer）
  renderer --check rc=1
  contract-v2.md is stale; regenerate with tools/render_contract_v2_doc.py
  validator rc=1；validate_contract_v2.py line 4780
  ContractError: Markdown drift from authoritative JSON
  结论：朝 live truth 的文本修正反而被旧 renderer 自比拒绝。
```

B1 的 `unsigned=true` 与显式 `architect_signoff.signed=false` 拒绝探针见上，均发生在此隔离 shadow，不污染审计对象。

## 独立双投影复算：d5d3 是 normalized reviewed identity，不是 raw freeze live projection

本 QA 用独立 Python JSON 解析，不 import validator。规则：按 contract 源顺序取 keys，排除 validator 在 line 4444 列出的 10 个 `non_semantic` keys；用 `json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":"))` 的 UTF-8 bytes 计算长度/SHA-256。raw 不改 status；normalized 只把顶层 status 替换为 `CANDIDATE_PENDING_ARCHITECT_SIGNOFF`。

| 投影 | top-level status | keys | canonical UTF-8 bytes | SHA-256 |
|---|---|---:|---:|---|
| raw live (9b702281) | `APPROVED_FROZEN_AUTHORITATIVE` | 102 | 597,386 | `76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d` |
| normalized reviewed (9b702281，仅 status 覆盖) | `CANDIDATE_PENDING_ARCHITECT_SIGNOFF` | 102 | 597,392 | `d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f` |

独立对照：实际 reviewed parent 8365602a 的 status 为 `CANDIDATE_PENDING_ARCHITECT_SIGNOFF`，raw projection 也是 102 / 597,392 / `d5d3...370f`。这证明 d5d3 是 reviewed unsigned parent 的语义身份，也正是 freeze validator 用 status 覆盖后得到的 normalized 值。它不是 9b702281 的 raw freeze live projection；后者独立值为 `76531e1d...c2b2d`。

两投影 keys 集合与顺序相同，逐 key canonical value 比较只有 `status` 不同，其余 **101 keys 的 canonical bytes 全部一致**。去掉 status 后，两边都是 101 keys / 597,345 bytes / `39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0`；整投影长度差 +6 bytes 正好来自 status 值 29 -> 35 UTF-8 bytes。validator lines 4447-4449 在算 hash 前强制覆盖 status，lines 255-257 只固定 d5d3/102/597392，lines 4775-4776 只断言这份 normalized projection；raw live projection 没有进入报告门禁。

未来报告与 corrected governance object 必须同时列出 raw live 和 normalized reviewed 两组 status/keys/bytes/SHA，把 normalization 规则及理由公开在 contract/schema/docs，不能只藏在 validator；同时保留对 live status 的独立精确校验，防止用 normalized identity 掩盖对象自身的 status 或治理文字。

## 更正要求与边界

B1 最小修复：无 GPG/SSH 密码学签名时必须保留 `revision.unsigned=true`，另设清晰的 `cryptographically_signed=false`；治理批准放在独立、命名明确且不覆盖密码学状态的 approval 字段。QA 真实签核前 `independent_qa_signoff=PENDING_NOT_SIGNED`、`signed=false`。

B2 最小修复：renderer 应按 live metadata/status 生成真实 `FROZEN AUTHORITATIVE` 文档；若对象保持 unsigned 文本，则 live status/authority、schema.title/description/x-authority 和文档都必须一致表达 unsigned candidate。冻结模式 validator 必须加 truthfulness assertions，拒绝与 live 相反的 `final_authority=false`、`authoritative_runtime_contract=false`、`UNSIGNED`、`不得冻结`/重新 sign-freeze 文字，并断言 schema.title、schema authority metadata 与 live 一致。不能继续只靠 renderer 自比；必须补上述 title/prose/unsigned/signoff 负例，更新自测并如实公开新增/移除名称、计数与名称集合 hash。

治理流程必须从 corrected governance object 产生新 commit 与新 tag；禁止改写 9b702281 或现有 annotated tag，禁止以本 HOLD 迁 runtime。旧报告的 metadata/tag/归档/静态工具记录仍是历史事实，但其“可接受”结论不再是 freeze confirmed 或任何 authority 依据。

QA 独立 signoff 继续 `PENDING_NOT_SIGNED`。Owner runtime 范围仅为 A74 真实、19 未测；B 模拟撤回不得改写。cfc 仍是精确历史归档上的 41 PASS / 45 FAIL / 7 BLOCKED / 0 NOT_RUN，当前 contract-only 对象不继承 cfc runtime PASS；cfc、产品、真机、API37、认证、发布与 runtime migration 全部保持冻结/未授权。本 addendum 不宣称任何 runtime、OS、真机、产品、API37 或 release PASS。

本次新 QA 交付仅为这份 HOLD addendum 与同名 `hold-addendum.json` 机器证据；旧报告/证据、冻结对象、candidate、runtime 和 tag 均保持原字节，不 push。
