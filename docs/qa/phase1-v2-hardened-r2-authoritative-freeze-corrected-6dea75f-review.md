# AdbFlow v2.2 r2 corrected governance freeze 6dea75f：独立 QA 复核

**结论：ACCEPTABLE FOR ARCHITECT FINAL CONFIRMATION；本次未发现需要 HOLD 的 B1、B2、投影、归档、自测或 Owner scope 缺陷。** 本结论仅针对 corrected metadata-only governance freeze 的 exact commit **6dea75f225b86252130b02be914828727a85187a**、tree **51632f327fa57d524b8c77ea8644e310954906c1**、唯一父 **9b702281064bf4747878869853aba69d3152eb53**，以及新 annotated tag **refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected** -> tag object **35c0b5b3387232746beeb76cb205cac3ca1d7cda**。QA 未自行签 independent QA；确认前不授权启动、实现、集成或迁移 runtime。

机器证据：[phase1-v2-hardened-r2-authoritative-freeze-corrected-6dea75f-review.json](evidence/phase1-v2-hardened-r2-authoritative-freeze-corrected-6dea75f-review.json)。QA 从当前仓库精确 Git 对象独立物化临时 shadow，未写 candidate/freeze、旧对象、旧 tag、runtime 或旧报告。worker 报告与 freeze evidence 的 SHA-256 实算为 **c03fc61ef1fbb5a65efc8a25338630a088747114428a659489f3cfca1435336e**、**0640e586b29017b256b3d7e0068c7acce5328604fa81c23c065f3b9558c889d3**，与声明匹配；该匹配只用于核对交付，下列结论来自 QA 独立对象读取、源码审查、归档解析和实际执行。

## 1. Exact Git 对象、签名事实与改动范围

实际命令与返回值：

~~~text
$ git rev-parse HEAD
e328077157f8c6f49ea4efd26d0a5f74e105fda6
$ git rev-parse --abbrev-ref HEAD
Xiaowei/adbflow-qa-stage1

$ git rev-parse 6dea75f225b86252130b02be914828727a85187a^{tree}
51632f327fa57d524b8c77ea8644e310954906c1
$ git rev-list --parents -n 1 6dea75f225b86252130b02be914828727a85187a
6dea75f225b86252130b02be914828727a85187a 9b702281064bf4747878869853aba69d3152eb53
$ git cat-file -t 6dea75f225b86252130b02be914828727a85187a
commit
$ git log -1 --format=%G? 6dea75f225b86252130b02be914828727a85187a
N
$ git verify-commit 6dea75f225b86252130b02be914828727a85187a
rc=1，无 stdout/stderr

$ git rev-parse refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected
35c0b5b3387232746beeb76cb205cac3ca1d7cda
$ git cat-file -t 35c0b5b3387232746beeb76cb205cac3ca1d7cda
tag
$ git rev-parse refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected^{}
6dea75f225b86252130b02be914828727a85187a
$ git verify-tag 35c0b5b3387232746beeb76cb205cac3ca1d7cda
error: no signature found
rc=1
~~~

raw commit 无 gpgsig header；raw tag object 无 PGP/SSH signature block。tag type 为 annotated tag、target 正确，message 明示 **NON-GPG governance anchor**、**Cryptographic signature: NONE**、原 9b702281/tree/tag 保留为 audit，且把 governance approval、unsigned=true、cryptographically_signed=false 与 QA pending 分开。它没有被冒充为 signed tag。

旧 ref 未移动：**refs/tags/adbflow-v2.2-r2-authoritative-freeze** 仍解析到 tag object **6152d6ee6a11f0548de75312a5e728f44ae62599**，peel 仍为 commit **9b702281064bf4747878869853aba69d3152eb53**，其 tree 仍为 **790a11ef4c9c5d73749f1c64974ab6ca797c2683**。Git 为 **2.51.2.windows.1**。

相对唯一父 9b702281，diff status 全部为 M，且精确只有六项：

~~~text
M docs/phase1/contract-v2-candidate-review.md
M docs/phase1/contract-v2.md
M src/adbflow/contract_v2.json
M src/adbflow/contract_v2.schema.json
M tools/render_contract_v2_doc.py
M tools/validate_contract_v2.py
~~~

无新增/删除，无 runtime、official tests、README、v1、history、认证、QA/main 或旧报告改动。**git diff --check 9b702281 6dea75f rc=0**。corrected tree 的 73 个 regular Git blobs 另行读取并与三归档逐件核对。

## 2. B1：密码学真实状态与治理批准已经分离

精确 6dea75f 的 live contract 值：

- status = **APPROVED_FROZEN_AUTHORITATIVE**；authority.final_authority=true、authoritative_runtime_contract=true、architect_governance_signoff=true、cryptographically_signed=false。
- revision.unsigned=**true**、revision.cryptographically_signed=**false**、revision.architect_governance_signoff=**true**、governance_approval_kind=**ARCHITECT_GOVERNANCE_APPROVAL_NOT_OPENPGP_SIGNATURE**；revision.signature_evidence 记录 commit GPG N、commit_has_gpgsig=false、annotated_tag_gpg_verified=false、ANNOTATED_NON_GPG_TAG，并明确 unsigned 只描述无密码学签名而不否认治理批准。
- candidate_review.architect_signoff.governance_approval=**true**、approval_kind=**ARCHITECT_GOVERNANCE_APPROVAL_NOT_OPENPGP_SIGNATURE**、cryptographically_signed=**false**；无歧义 signed 字段。全 contract 唯一键名 signed 的路径是 not_covered.independent_qa_signoff.signed=false，仅属 QA pending；candidate_review.independent_qa_signoff 和 production_implementation_start.independent_qa_signoff 均为 **PENDING_NOT_SIGNED**。
- schema.x-candidate-authority 与 docs 复述同一治理/密码学边界；generated frozen docs 明示 **治理签核不是密码学签名**。tag message 同样明示 governance approval is not a signature。

validator line 4605 要求 live authority 的 true/false 组合；lines 4610-4612 要求 revision.unsigned=true、cryptographically_signed=false、architect_governance_signoff=true、approval kind 与真实签名观察一致，并绑定 exact architect signoff。独立 truth guard lines 4565-4573 再检查 authority/revision/signoff 三层的一致性，且 line 4596 在任何 finding 非空时拒绝。相应自测位于 lines 5248-5254。

在精确 TAR shadow 的独立副本上实跑：

| 反例探针（只改副本） | renderer --check | validator | 实际最终错误 |
|---|---:|---:|---|
| revision.unsigned=false（重启旧混义） | 1 | 1 | ContractError: r2 frozen revision separates cryptographic unsignedness from architect governance approval |
| cryptographically_signed=true（无签名却宣称已签） | 1 | 1 | 同上 |
| architect_governance_signoff=false（把治理批准写反） | 1 | 1 | 同上 |
| 显式加入 architect_signoff.signed=false | 1 | 1 | ContractError: r2 architect governance approval binds reviewed non-GPG baseline, separates crypto, preserves rejected audit and leaves QA pending |

因此 validator 不再强制无签名对象 unsigned=false；它要求真实 unsigned=true，并拒绝错误密码学/治理组合及旧 signed 混义字段。

## 3. B2：renderer、schema、两份文档与独立 truth guard 一致

renderer 的 governance_mode（lines 17-32）只把 status 与 final/runtime authority 的合法组合识别为 frozen_authority 或 unsigned_candidate；其他组合抛错。当前 frozen mode 实际生成：

~~~text
# AdbFlow v2.2 r2 Option1 device_ref 权威冻结契约（FROZEN AUTHORITATIVE / 生成式可读索引）
# AdbFlow v2.2 r2 权威冻结治理复核报告（FROZEN AUTHORITATIVE）
~~~

这两行与实际 6dea75f 的 docs/phase1/contract-v2.md、contract-v2-candidate-review.md 逐字一致，renderer 输出与两份 exact docs 全文字符串相等。frozen 模板 lines 66-67、480-484 使用 final_authority=true、authoritative_runtime_contract=true、unsigned=true、cryptographically_signed=false、architect_governance_signoff=true，并同时输出 raw live 与 reviewed normalized 双值；不再保留旧 false/UNSIGNED/不得冻结/必须重新 freeze 文本。

隔离内存探针只 deepcopy contract 把 status 改为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF、authority 改为 false/false，未写文件。renderer 实际输出 **UNSIGNED CANDIDATE / 生成式可读索引** 与 **（UNSIGNED）** 两个 candidate 标题，双方均含 final_authority=false、authoritative_runtime_contract=false 和不得自签候选边界；rendered_governance_findings 返回空列表。unsigned 分支仍保留。

schema title 实际为 **AdbFlow v2.2 r2 FROZEN AUTHORITATIVE corrected contract envelope and versioned device-reference records**。description、x-authority、x-candidate-authority 与 live contract 一致：状态、final/runtime authority、治理与密码学分离、raw/normalized 投影、Owner scope、pending QA 与禁止 runtime/product/device 声明相互对应，无旧 unsigned candidate title、final_authority=false、不得冻结或 UNSIGNED CANDIDATE 字样。

validator 的独立治理真相逻辑位于 rendered_governance_findings / governance_truth_findings / validate_governance_truthfulness（lines 4500-4596），validate_schema 另有 title/description/x-authority/x-candidate-authority 独立断言（lines 5104-5116）。validate_catalog 在 lines 5004-5013 先读 actual disk docs，再于 line 5009 调 truthfulness guard，之后 lines 5010-5011 才做 renderer equality。相等比较仍保留为 stale-file 检查，但 truth guard 不依赖 renderer equality。

独立手写 truth probe：QA 自己编写了与 renderer 不同的 frozen contract/review prose，含 exact truthful title、true/true authority、unsigned=true、cryptographically_signed=false、architect_governance_signoff=true、PENDING_NOT_SIGNED、exact-freeze review 和双投影值。直接调用 governance_truth_findings 返回 **findings=[]**，证明 guard 接受非 renderer-identical 的真相一致文本；仅把该手写 contract prose 的 final_authority=true 改成 false 后返回两项 finding：omits final_authority=true、contradictory statement: final_authority=false。该正值与负值 test 同时在 1318 strict selftest 内实际通过，见 lines 7763 及 stdout 尾部。

旧 HOLD 反例文件级实跑结果：

| 探针（独立副本） | renderer rc | validator rc | validator 实际最终错误 |
|---|---:|---:|---|
| A 仅把 schema.title 改为 unsigned candidate / false / UNSIGNED / 不得冻结 | 0 | **1** | ContractError: schema title must truthfully identify frozen authority object |
| B 仅把冻结 contract-v2.md 的 final_authority=true 改为 false | 1 | **1** | ContractError: governance truthfulness: frozen contract document omits final_authority=true; frozen contract document contains contradictory statement: final_authority=false |
| C 仅把 schema.x-authority 改为 UNSIGNED CANDIDATE / false / 不得冻结 | 0 | **1** | ContractError: schema r2 authority boundary, signature distinction, QA scope and pending verification |
| D 仅把 live revision.unsigned 改为 false | 1 | **1** | ContractError: r2 frozen revision separates cryptographic unsignedness from architect governance approval |

四类旧 HOLD 反例均被拒；A/C renderer 仍 rc0 是预期的职责分离，因为 renderer 不改 schema，真正门禁由 validator 独立拒绝。E/F/G 三个错误 B1 组合的 rc 与错误见上一节。

## 4. 独立双投影与公开规则

QA 未 import validator 或 worker script。独立读取 exact JSON 后按公开规则：取全部顶层 keys，排除 contract candidate_review.r2_projection_policy.excluded_top_level_metadata_keys 的十个 metadata keys；compact JSON（ensure_ascii=false、sort_keys=true、separators=comma/colon），UTF-8、SHA-256；normalized 只把顶层 status 替换为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF。

| 投影 | status | keys | canonical UTF-8 bytes | SHA-256 |
|---|---|---:|---:|---|
| corrected raw live | APPROVED_FROZEN_AUTHORITATIVE | 102 | 597,386 | **76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d** |
| normalized reviewed comparison only | CANDIDATE_PENDING_ARCHITECT_SIGNOFF | 102 | 597,392 | **d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f** |
| non-status semantic payload | n/a | 101 | 597,345 | **39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0** |

仅 status 值不同，其余 101 keys 的 canonical value bytes 完全相同；非 status payload 在 raw 与 normalized 中相等。独立读取实际 reviewed parent 8365602a，其 raw status 已是 CANDIDATE_PENDING_ARCHITECT_SIGNOFF，原始投影即 102 / 597,392 / d5d3…370f；它不等于 corrected freeze raw 76531e…c2b2d。**d5d3…370f 是 reviewed normalized / parent 语义身份，不是 corrected freeze 的 raw live 投影。**

规则不是 validator 私有知识：contract candidate_review.r2_projection_policy 与 schema.x-candidate-authority.r2_projection_policy 的完整对象独立比较相等，并明确列出 excluded keys、选择规则、canonical serialize 规则、raw/normalization 值、101-key payload、normalization purpose。生成 review line 5 公开 raw live、reviewed normalized、bytes/keys 和 101-key payload，并明示 normalized “不是 freeze raw live”；生成 contract 也记录 status-normalized identity。validator lines 4999-5003 分别固定 raw、normalized、nonstatus，要求两 hash 不同、除 status 外全部相等，并绑定 contract metadata。

TAR 与 ZIP 的 validator 实跑均输出 raw live **102/597386/7653…c2b2d**、reviewed normalized **102/597392/d5d3…370f**、nonstatus **101/597345/39be…dc0**，rc=0；与 QA 独立算法逐字节一致。

## 5. Owner runtime 范围、授权边界、v1 与计数

live contract production_implementation_start.runtime_qa_scope、schema.x-candidate-authority.runtime_qa_scope 与 generated docs 一致记录：

- **A：74** 项真实检查仅在 future corrected freeze confirmed + exact authorized runtime SHA 后才获准；当前 **NOT_STARTED_NOT_YET_PERMITTED**，不是已执行或 PASS。
- **B：14** 项 **DEFERRED_BY_OWNER/NOT_RUN**；simulation_approval_withdrawn=true；fault/cutpoint seams authorized=false、implemented=false。e2432 模拟批准撤回，不得以模拟、fault、cutpoint 或 seams 重写状态。
- **C：5** 项 **NOT_RUN_RESOURCES_UNAVAILABLE**；B+C 合计 **19 NOT_RUN**；all_93_pass_claimed=false。没有 all-93、完整 runtime、H0、产品、release、认证、API37、设备或真机声明。

QA formal independent_qa_signoff 仍 **PENDING_NOT_SIGNED**、not_covered signed=false、claimed_product_pass=false。production_implementation_start.runtime_implementation_started=false、runtime_migration_authorized=false；product_pass=NOT_CLAIMED_NOT_AUTHORIZED、release_status=NOT_RELEASED_NOT_AUTHORIZED、final G1/G2 not claimed pending；real-device write/login/positive、certification、API37 production 均为 FROZEN_NOT_AUTHORIZED_NO_GO。governance implementation_authorized_by_this_file=false、authoritative_runtime_replacement=false。

cfc 的 41 PASS / 45 FAIL / 7 BLOCKED / 0 NOT_RUN 仍仅绑定精确历史 cfc731 archive，不能继承为 r2/future runtime PASS。legacy semantic_projection_sha256=6a7b12894b595fcaf5ad8bc556d4e8a834dd27826a7b8a8cdfc6a458bdc8ab66 只作遗留兼容锚；当前 r2 pin 是 d5d3…370f，live raw 独立为 76531e…c2b2d。

canonical Git blob src/adbflow/contract_v1.json 为 **46,858 bytes / 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e**；live 计数为 **operations 14 / reasons 46 / exit rows 230 / v1 pairs 142**。TAR、ZIP、raw TAR 中 validator 均输出 CANONICAL_ARCHIVE_RAW_LF_GATE、V1_CANONICAL_RAW_LF_GATE_OK 和 MARKDOWN_REPRODUCIBLE_OK。

## 6. 三归档独立重建与成员审计

QA 在全新 temp 中分别运行（无手写打包、无第三方 zip 生成器）：

~~~text
git -c core.autocrlf=false archive --format=tar --output=<temp>/raw.tar 6dea75f225b86252130b02be914828727a85187a
git -c core.autocrlf=false archive --format=tar --prefix=adbflow-v2.2-r2-authoritative-freeze-corrected-6dea75f/ --output=<temp>/corrected.tar 6dea75f225b86252130b02be914828727a85187a
git -c core.autocrlf=false archive --format=zip --prefix=adbflow-v2.2-r2-authoritative-freeze-corrected-6dea75f/ --output=<temp>/corrected.zip 6dea75f225b86252130b02be914828727a85187a
~~~

| 归档 | 重建 rc | bytes | 实算 SHA-256 = 声明 |
|---|---:|---:|---|
| raw TAR | 0 | 3,399,680 | **5e5031aace820ffaf277d37a130c09879e28746c5fa195254f40094df0260c69** |
| prefixed TAR（prefix 为 adbflow-v2.2-r2-authoritative-freeze-corrected-6dea75f/） | 0 | 3,399,680 | **e6e332b560477df423f22f368908bce000b0821d5cf444ff1f82b9fd906502bb** |
| Git built-in ZIP（同 prefix） | 0 | 702,948 | **4d7cb1ec4068b8384b79796f99997601e879f3f0b526b8a8783c9453045833e0** |

三份 hash/bytes 全部命中。raw TAR 82 entries = 73 regular + 9 dirs；prefixed TAR 与 ZIP 各 83 entries = 73 regular + 10 dirs（含 prefix root dir）。逐成员解析结果：

- Git tree 与三归档 regular paths 完全相同，missing/extra/duplicate/unsafe path 均为 0。
- TAR symlink/hardlink/special/PAX path 或 linkpath override 为 0；PAX 唯一 header 是 global comment=**6dea75f225b86252130b02be914828727a85187a**，member PAX keys 仅 comment。ZIP encrypted/strong-encryption/patched flag、symlink/special 为 0。
- ZIP 每个 payload 重算 zlib CRC32 与 central directory CRC 相同，crc mismatch=0，testzip() 返回 None；TAR 格式无逐成员 CRC 字段，采用完整 payload SHA-256/Git blob 逐件核对。
- raw TAR、prefixed TAR、ZIP 与 exact Git blobs 的 73 份 payload 长度/SHA-256 差异均为 0；中文/UTF-8 内容、LF 逐字节保持，validator raw-LF gate 通过。
- worker member-hashes.tsv 实算 SHA-256 **ff5b461750fc6e01cf8dad7ffaffff58b3f9551c1874f50220546114b6e192ad**；73 rows、73 unique paths，path/bytes/Git mode/Git blob SHA/raw TAR SHA/prefixed TAR SHA/ZIP SHA 七列逐项与 QA 独立结果一致，零 mismatch。
- 三归档均先做路径/type/duplicate/override 检查后安全解包到全新目录；每个解包恰 73 regular files，symlink/reparse/other/missing/extra/payload mismatch 全为 0。Git archive 容器自身的权限位是 TAR 0664、Windows built-in ZIP external_attr Unix bits 0；它们不是 Git mode。Git tree 与 member-hashes.tsv 的 mode 列均为 100644 且 73 行全匹配，所有 payload 与执行结果一致。

## 7. TAR/ZIP 真执行、strict selftest 与 offline unittest

在 prefixed TAR 和 Git ZIP 各自全新的隔离解包目录，分别真实运行：

~~~text
py tools/render_contract_v2_doc.py --check
py tools/validate_contract_v2.py
py tools/validate_contract_v2.py --self-test
PYTHONPATH=<该次解包>/src py -m unittest discover -s tests -p test_*.py
~~~

TAR 与 ZIP 的 renderer 均 rc=0，实际两行 contract-v2.md matches generated output / contract-v2-candidate-review.md matches generated output。validator 均 rc=0，输出 VALIDATION_OK、双投影/101-key值、status frozen、independent_qa PENDING_NOT_SIGNED、14/46/230/142、v1 canonical LF and MARKDOWN_REPRODUCIBLE_OK。raw TAR supplementary renderer/validator也 rc=0。

**TAR strict self-test：rc=0。** 实际 1318 PASS rows、1318 unique names、0 FAIL，379 个 IN_MEMORY_CONTRACT_ORACLE_ONLY 名称 + 939 run-level 名称；空 expected=0、malformed expected=0、expected missing=0、observed 含 UNEXPECTED=0、NO_EXCEPTION=0、REJECTED_BAD_ACCEPT=0；末行 SELF_TESTS_OK 1318/1318。stdout 255,697 bytes、SHA-256 **6239d07132a90fa286cb24e785ac8710b868773be506574da276e214a1a4eed3**；sorted-newline name-set SHA-256 **3e34e502a9cfd0f75dccf43f2e858f3c1d136817b7b828151476e7bf781d2791**。

**ZIP strict self-test：rc=0。** 同样 1318/1318 unique PASS、379 prefixed + 939 run-level、全部 quality counters=0、name-set SHA-256 同为 **3e34e502a9cfd0f75dccf43f2e858f3c1d136817b7b828151476e7bf781d2791**；stdout hash 同为 6239…eed3。TAR 与 ZIP 两套独立解包得到的 name set 与 stdout 字节相等。

**offline unittest：TAR 与 ZIP 分别真实执行并各自 rc=0、Ran 85 tests、OK。** TAR 报告 21.700s，ZIP 报告 21.751s；执行前再次由 Git archive 重建并核对 TAR/ZIP hash，再分别解包到全新目录，PYTHONPATH 仅指向该次解包自己的 src，未使用已安装包或 worker 日志。透明诊断：QA 第一次 unittest 调用遗漏 PYTHONPATH=src，只收集 9 个 loader errors（8 errors，rc=1）；该次未计作 85 项结果，已保留在 evidence.execution.initial_unittest_discovery_without_PYTHONPATH_diagnostic，随后按项目 src-layout 正确运行两次 85/85。

## 8. 与旧 9b702281 的名称比较及 13 个历史版本实际重放

独立用 Git archive 物化旧 9b702281 并实际运行它自己的 strict self-test：rc=0、1303 PASS rows、1303 unique、末行 SELF_TESTS_OK 1303/1303。旧 1303 仅是 rejected object 的历史静态工具一致性，不是 corrected freeze 的证据或任何 PASS 继承。

corrected 1318 与旧 1303 的独立名称集合比较：**1303 retained、15 new、0 old-only/removed/replaced**。15 个新名称实为：

~~~text
IN_MEMORY_CONTRACT_ORACLE_ONLY Owner runtime QA scope is 74 permitted group-A real checks, 14 B deferred/NOT_RUN, 5 C unavailable/NOT_RUN, 19 untested, no all-93 PASS
IN_MEMORY_CONTRACT_ORACLE_ONLY frozen renderer mode satisfies independent truthfulness guard with both projection values
IN_MEMORY_CONTRACT_ORACLE_ONLY raw live and reviewed normalized projections independently recomputed and never conflated
IN_MEMORY_CONTRACT_ORACLE_ONLY truth guard accepts independently authored live-consistent prose rather than renderer-identical text only
IN_MEMORY_CONTRACT_ORACLE_ONLY truth guard rejects B1 unsigned=false conflation while accepting unsigned=true and governance approval true
IN_MEMORY_CONTRACT_ORACLE_ONLY truth guard rejects contradictory schema.title even when renderer documents are unchanged
IN_MEMORY_CONTRACT_ORACLE_ONLY truth guard rejects opposite final_authority=false frozen document prose
IN_MEMORY_CONTRACT_ORACLE_ONLY unsigned candidate renderer mode keeps UNSIGNED titles and false authority statements
frozen architect governance approval false rejected
frozen cryptographic unsignedness conflated with governance approval rejected
frozen cryptographically_signed=true without GPG evidence rejected
frozen owner QA B simulated approval reinstated rejected
frozen schema contradictory unsigned-candidate title rejected
frozen schema description contradictory final_authority=false rejected
frozen schema x-authority contradictory unsigned candidate text rejected
~~~

13 个历史隔离重放均实际完成，不是参考 worker JSON：每个 commit 从精确 Git archive 新解包，运行该版本自己的 tools/validate_contract_v2.py --self-test。结果：

| Commit | 实际 rc | PASS rows | unique names | 实际末行 |
|---|---:|---:|---:|---|
| 8365602a2fdf741b31038403c5db5ed904f69027 | 0 | 1303 | 1303 | SELF_TESTS_OK 1303/1303 |
| 9f93c5f8c999d7cd2b19b374d0740f85833793a1 | 0 | 1301 | 1301 | SELF_TESTS_OK 1301/1301 |
| 014a8345a8fc67d5907b2267e940031b0ab56a8f | 0 | 1297 | 1297 | SELF_TESTS_OK 1297/1297 |
| 9d6c0f3fa1efccbda4a6e53270e06fddb8864a0c | 0 | 1287 | 1287 | SELF_TESTS_OK 1287/1287 |
| a862c4c3638819d151955b5602e58e1e7e220066 | 0 | 1269 | 1269 | SELF_TESTS_OK 1269/1269 |
| 0150f6c68bdf192357c8c71ef7b5759069b9d051 | 0 | 1242 | 1242 | SELF_TESTS_OK 1242/1242 |
| f87a2f5eb56988cfcc62b3e4d6c7c8a8bc34b2d0 | 0 | 1167 | 1167 | SELF_TESTS_OK 1167/1167 |
| 589c90e865d7da680cffc1b663372f99b41e2ff4 | 0 | 1106 | 1106 | SELF_TESTS_OK 1106/1106 |
| 99d9b0f2804ae447792e739436b2d42987c91b1b | 0 | 1093 | 1093 | SELF_TESTS_OK 1093/1093 |
| 01203b159dbc0732eadf07df1cdfd386f04b9791 | 0 | 1052 | 1052 | SELF_TESTS_OK 1052/1052 |
| b96653c039b714856ee733f1ceb578e7f0f2e059 | 0 | 971 | 971 | SELF_TESTS_OK 971/971 |
| f0f219edd90e998a9fd93573a1854e304a9a0c62 | 0 | 961 | 961 | SELF_TESTS_OK 961/961 |
| 5b650c9122ea00ec695f8596ef7fb967d375467a | 0 | 860 | 860 | SELF_TESTS_OK 860/860 |

这些是 13/13 已实际完成的逐版 self-test static replay；没有未执行的列项。它们不是各历史版本全部 runtime/product/device 行为的重放，也不改写旧 tag/report 或创造 PASS 继承。

## 9. 正式范围与限制

接受供架构最终确认的是 exact corrected metadata-only governance freeze：commit/tree、non-GPG annotated governance tag、B1 真实密码学状态与治理批准分离、B2 renderer/schema/docs 真相与独立 truth guard、公开双投影、Owner 当前 runtime scope、v1/catalog preservation、三归档可重建性与静态工具执行。没有发现需要 HOLD 的反例。

1318 项 strict self-test 是 **IN_MEMORY_CONTRACT_ORACLE_ONLY / static tool evidence**；85 项 unittest 是离线本地静态单元测试；如常通过只证明精确 corrected archive 内这些工具/模型一致性，不替代授权 runtime、真实 Windows ACL/ADS/reparse/hardlink/handle/FlushFileBuffers/MoveFileExW/OS CSPRNG/强杀/掉电/乱序/设备验证。当前没有 all-93、完整 runtime、H0、产品、release、认证、API37、真机或设备 PASS，也没有独立 QA signature。

formal independent_qa_signoff 继续 **PENDING_NOT_SIGNED**；产品与 runtime 未授权。Architect 仍需 final confirm exact corrected commit/tree/scope；之后才可依据 Owner scope 对 exact authorized runtime SHA 启动 A74 真实检查。B14 仍 DEFERRED_BY_OWNER/NOT_RUN、模拟批准撤回且无模拟/fault/cutpoint/seams；C5 unavailable；19 未测、无 all-93 PASS。确认前不启动、实现、集成或迁移 runtime。

本次只在 QA 分支追加本复核报告与对应机器证据；旧 9b702281、旧 tag、candidate、runtime、旧报告及历史证据均保持原字节，不 push。
