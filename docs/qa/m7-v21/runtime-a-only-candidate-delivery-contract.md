# Item245：M7 v2.1 A-only runtime 候选交付契约与 QA 预检清单

| 项 | 值 |
|---|---|
| 文档 ID | QA-ITEM245-A-ONLY-RUNTIME-CANDIDATE-DELIVERY / 1.0 |
| 日期 | 2026-12-30 |
| QA worktree / 分支 | qa/adbflow-v21-m7-runtime-qa-178；起点 clean HEAD bf8e2e70976aa9492d0539319a5075d947675e4c |
| 当前状态 | **A_ONLY_BINDING_AND_ACCEPTANCE_INTERFACE_READY_WAITING_EXACT_RUNTIME_CANDIDATE** |
| 权威 corrected freeze | commit 6dea75f225b86252130b02be914828727a85187a；tree 51632f327fa57d524b8c77ea8644e310954906c1；contract adbflow-phase1-v2-hardened-r2 / schema 2.2；status APPROVED_FROZEN_AUTHORITATIVE |
| corrected annotated tag | refs/tags/adbflow-v2.2-r2-authoritative-freeze-corrected -> tag object 35c0b5b3387232746beeb76cb205cac3ca1d7cda -> commit 6dea75f2...；ANNOTATED_NON_GPG_TAG；GPG/OpenPGP/SSH 签名均不存在；commit %G?=N |
| 唯一父（audit only） | 9b702281064bf4747878869853aba69d3152eb53（tree 790a11ef...；旧 tag object 6152d6ee...）仅被拒 audit，绝不是权威 freeze 或 runtime/candidate 基线 |
| QA exact review | HEAD 32d3df6e101e9ec5466901ef5437465b6bb66e77；report docs/qa/phase1-v2-hardened-r2-authoritative-freeze-corrected-6dea75f-review.md（SHA-256 a0dab14e...b3d98）；reviewed_at 2026-12-30T15:59:26+08:00；COMPLETED_ACCEPTABLE_FOR_ARCHITECT_FINAL_CONFIRMATION |
| Architect final confirmation | PUBLISHED_CONFIRMED_CORRECTED_FREEZE；confirmed_date 2026-12-30（QA handoff 仅提供日期，不虚构时刻）；治理签核非密码学签名 |
| 正式 independent QA signoff | **PENDING_NOT_SIGNED**；本轮不自行签 independent_qa |
| 当前 A74 | **全部 NOT_RUN（74）**；执行 0、PASS 0、FAIL 0、BLOCKED 0；freeze 确认不等于已执行或 PASS |
| Owner 范围 | A74 = AUTHORIZED_FUTURE_REAL_A_ONLY / NOT_RUN；B14 = DEFERRED_BY_OWNER/NOT_RUN，模拟批准撤回、无 fault/cutpoint/seam；C5 = UNTESTED/UNCLOSED/RESOURCE_UNAVAILABLE/BLOCKED；未测合计 19 |
| 当前总数 | 93：PASS 0 / NOT_RUN 88 / BLOCKED 5；**无 all-93、full runtime、H0、产品、release、认证、API37、真机/设备 PASS，不继承 cfc** |
| 本轮实际执行 | 仅 QA-only 静态自测；未实现/运行 fault、cutpoint、seams、runtime 测试或任何候选代码 |

机器文件：权威 freeze 与双投影规则 `qa/m7_v21/confirmed_freeze_6dea75f2.json`；冻结 blob 集合 `qa/m7_v21/freeze_6dea75f2_protected_blobs.json`；候选交付 schema/模板 `qa/m7_v21/runtime_candidate_delivery.schema.json`、`runtime_candidate_delivery.template.json`；预检记录 schema `qa/m7_v21/runtime_candidate_preflight.schema.json`；A74 绑定 profile `qa/m7_v21/a_only_binding_profile.json`；QA-only 校验/预检实现 `qa/m7_v21/runtime_candidate_delivery.py`；REAL A 证据语义门 `qa/m7_v21/a_only_evidence.py`；Item245 状态 `qa/m7_v21/item245_status.json`。

## 1. 权威 freeze 与双投影公开规则

权威对象是 corrected freeze **6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1**。其唯一父 9b702281064bf4747878869853aba69d3152eb53 及旧 annotated tag 6152d6ee... 保留为被拒 audit 记录，永不作为 runtime/candidate 基线。

公开投影规则来自 `src/adbflow/contract_v2.json#/candidate_review/r2_projection_policy`：选择除十个顶层 metadata keys 外的所有顶层 keys（不递归归一化）；以 compact JSON（ensure_ascii=false、sort_keys=true、separators=(comma,colon)）编码 UTF-8 后取 SHA-256。归一化仅把顶层 status 改为 CANDIDATE_PENDING_ARCHITECT_SIGNOFF 用于 reviewed comparison，不是 freeze raw live。

| 投影 | status | keys | UTF-8 bytes | SHA-256 |
|---|---|---:|---:|---|
| corrected raw live | APPROVED_FROZEN_AUTHORITATIVE | 102 | 597386 | 76531e1d473551d18e2f6d83224d4fd9fdac5ee830f120be4cdda26f9e9c2b2d |
| reviewed normalized（comparison only） | CANDIDATE_PENDING_ARCHITECT_SIGNOFF | 102 | 597392 | d5d3b8036c6f2a14dfe6172f82374a8272227c4c2ae274040a91e93e5335370f |
| non-status semantic payload | (status excluded) | 101 | 597345 | 39be17c4c3a7b78072047878430b2f0f210d073f8158618c235237856e14adc0 |
| v1 canonical Git blob LF | n/a | n/a | 46858 | 3b1577f5a18af7b5f3547b8340ff1aa047a0224f8a79bbe515c0713775a3e47e |

目录计数：operations 14、reasons 46、exit rows 230、v1 mappings 142。QA 已独立从 exact Git object/contract JSON 复算以上值与 commit/tree/父/tag/non-GPG 事实；机器资料在 `qa/m7_v21/confirmed_freeze_6dea75f2.json`。

**未来运行必须先同时绑定：**（1）上述 confirmed corrected freeze 完整 identity；（2）exact runtime candidate commit/tree/branch 与 clean archive；（3）runtime candidate delivery manifest 的 exact 文件字节 SHA-256；（4）QA 自己产生的 preflight record 文件 SHA-256 且状态 READY_FOR_A_ONLY；（5）一个针对该 exact candidate commit/tree 与 manifest hash 的 QA-only adapter binding。任一缺失、旧 9b702、旧 cfc、旧 archive、B/C 注入或自报 QA PASS 均不得运行 A74。

## 2. 给新 runtime worker/lead 的简短交付请求（可直接发送）

```text
请在 corrected freeze 6dea75f225b86252130b02be914828727a85187a（tree 51632f327fa57d524b8c77ea8644e310954906c1，adbflow-phase1-v2-hardened-r2 / schema 2.2，APPROVED_FROZEN_AUTHORITATIVE）之上交付一个新的、干净的 exact runtime candidate。不得移动/改写 corrected tag、freeze commit/tree、合同/schema/generated docs/validator/renderer/v1/官方 tests，不得吸收旧 cfc731c9 或未授权修改，不得交付任何生产 fault/adapter/cutpoint/schedule/test-seam 注入入口，B/C 不提供运行入口。

请交付一个 QA-facing delivery manifest，严格遵循 qa/m7_v21/runtime_candidate_delivery.schema.json 与 runtime_candidate_delivery.template.json，包含：
1) exact candidate 40-hex commit/tree、branch、clean worktree 声明、完整 parents 与 freeze->candidate 的完整已知祖先链（含 merge 的各 parent）；
2) 相对 6dea75f 的全部 changed_files（status/path/old+new blob SHA-1）、exact binary diff bytes/SHA-256，以及按 qa/m7_v21/freeze_6dea75f2_protected_blobs.json 核对的 55 个 protected frozen Git blob identities（all_equal=true）；
3) raw TAR、prefixed TAR、Git ZIP 三个交付路径、bytes、SHA-256、prefix、唯一 git -c core.autocrlf=false archive 命令，以及 7 列 member-hashes.tsv（path/bytes/git_blob_sha1/mode/raw_tar_sha256/prefixed_tar_sha256/zip_sha256）；QA 将独立由 exact Git commit 重建三归档并逐成员/安全解包核对，不信自报；
4) exact runtime ABI：Python 版本/依赖、安装或 PYTHONPATH、包布局、公开与 protected 模块/符号/方法签名、输入输出 schema、异常/退出码、构造一次性合成 state root/actor/session/ledger/bootstrap 参数、锁/epoch/迁移/cleanup/recovery 的真实调用顺序、import closure/wheel/package 清单与 ABI 审查材料；
5) OS 边界和 ABI 边界材料：真实非特权 Windows 的 ACL/owner/SDDL、ADS、junction/reparse、hardlink、普通文件/handle/temp/rename/flush、锁/epoch/跨进程、进程观察与 QA 外部终止；明确 C5 无法验证项；静态证明生产 import closure 无 fault/adapter/cutpoint/schedule caller/env/CLI/config/test hook，B/C 无运行入口；
6) candidate 自报只允许 candidate identity、ABI、已知限制与交付清单。不得自报 QA PASS、environment ready、all-93/full runtime、产品/H0/release/认证/API37/设备结论或 independent QA signoff。

QA 收到后会先做独立 preflight（exact identity/祖先/冻结 blob/三归档重建与成员/ABI 签名与无注入静态审查），通过后才会在 QA 分支撰写 QA-only adapter 并绑定 exact manifest hash；未通过或当前无 exact candidate 时 A74 全部保持 NOT_RUN。当前 Owner 仅未来授权 74 项 A 真实非特权检查；B14 deferred/NOT_RUN、C5 blocked，未测 19，仍无任何 runtime/product PASS。
```

## 3. Manifest 人类 checklist（对应封闭 schema）

| 类别 | 必须提供并可核验的内容 |
|---|---|
| Identity | manifest_kind=RUNTIME_CANDIDATE_DELIVERY_MANIFEST、schema_version=1.0、delivery_id、delivered_at(RFC3339)、delivered_by_role、delivery_status=DELIVERED_FOR_QA_PREFLIGHT；freeze 对象逐字段等于 confirmed corrected freeze identity（含 contract id/2.2、commit/tree、tag ref/object/kind、non-GPG、projections、14/46/230/142、QA pending） |
| Candidate & ancestry | candidate.commit/tree 各 40-hex lowercase；branch 不得为权威 contract 分支；clean_worktree=true；重复/full parent list；sole_parent 与 parents 一致；ancestry.commits 从 freeze 节点开始、以 candidate 结束，按 oldest->newest 列出每一 commit 的 tree、完整 parents、subject，所有非 freeze parent 均须是已知更早节点，且可含 merge、但明确不得包含旧 cfc commit/tree，也不得重写 freeze；QA 再用 `git merge-base --is-ancestor`、`git rev-list --parents`、`git show -s --format=%T` 实核 |
| Frozen blobs | `frozen_blob_bindings` 必须列出 55 个 protected frozen paths 的 Git mode + blob SHA-1，protected_set_sha256=f51b25f2870d74296a26b70271749d40d17c45784e3f94cf0b6e0b6c88957a6e；受保护范围包括 `contract_v1.json`、`contract_v2.json`、`contract_v2.schema.json`、`docs/phase0/**`、`docs/phase1/**`（生成文档/复核/历史报告）、`tools/**`（validator/renderer/mutation_checks）、`tests/**`（官方冻结 tests）。QA 对 candidate tree 逐件 blob 比对，任何变更/删除/覆盖均拒绝 |
| Delta | `delta_from_freeze.base_commit/tree` 固定；列出相对 freeze 的全部 changed_files（无 rename 检测，status/path/old+new blob）；`changed_file_count` 与列表一致；不得触碰 protected frozen paths 或 `qa/**`；diff command 必须是 `git -c core.autocrlf=false -c color.ui=false diff --binary --no-ext-diff --no-textconv --no-renames 6dea... <candidate>`；QA 实际重算 diff bytes 与 SHA-256，且检查无不安全/越界路径与旧 cfc 吸收 |
| Archives | 三个归档分别记录 format、相对交付路径、bytes、SHA-256、prefix、git_archive_commit、exact command；raw TAR prefix=null；prefixed TAR 与 Git ZIP prefix 相同且以 `/` 结尾；命令必须精确为：`git -c core.autocrlf=false archive --format=tar --output=<OUTPUT_DIR>/raw.tar <commit>`、`git -c core.autocrlf=false archive --format=tar --prefix=<PREFIX> --output=<OUTPUT_DIR>/prefixed.tar <commit>`、`git -c core.autocrlf=false archive --format=zip --prefix=<PREFIX> --output=<OUTPUT_DIR>/git.zip <commit>`。QA 独立重建三个归档并核对 bytes/SHA-256；候选自报 hash 不能代替重建 |
| Member hashes | `member-hashes.tsv` 7 列 exact 顺序：path、bytes、git_blob_sha1、mode、raw_tar_sha256、prefixed_tar_sha256、zip_sha256；row_count=tree regular file count；无重复 path；QA 独立解析 TAR/ZIP，拒绝 absolute/`..`/backslash/drive/duplicate/symlink/hardlink/special/encrypted/PAX path overrides，并逐件比对 Git blob payload 长度/SHA-256、安全解包到 QA 临时目录、核对解包文件集与 Git tree 完全一致 |
| Delivery files | `delivery_files` 必须精确覆盖 6 类角色且各一次：RAW_TAR、PREFIXED_TAR、GIT_ZIP、MEMBER_HASHES_TSV、ABI_DOCUMENT_OR_SIGNATURES、IMPORT_CLOSURE_WHEEL_INVENTORY；路径必须相对、无 host 绝对路径/反斜杠；bytes/SHA-256 与对应声明一致；manifest 自身由 QA 计算文件 bytes/SHA-256，不放入自指 hash |
| Runtime ABI | `runtime_abi` 必填：python_version、dependencies、install_or_pythonpath、package_layout、public_entries、protected_entries、construction（synthetic_state_root/actor_session_binding/ledger_and_epoch/bootstrap_and_registry/confirmation_and_trust_time/cleanup_workspace_and_temp_root）、call_order（lock_epoch_and_authorization/intent_create_arm_write_dispatch/legacy_migration/cleanup/explicit_recovery_resume_rollback/public_list_and_receipt_observation）、observation_surfaces、import_closure（module/source_path/sha256/role）、wheel_or_package_inventory、abi_review_materials、known_limitations。每个公开/protected entry 必须写 exact entry_id/entry_api/kind/module/symbol_or_command/signature/contract_refs/input_schema/output_schema/exceptions/exit_codes/state_root_binding/actor_auth_requirements/lock_epoch_idempotency |
| OS & C boundary | `os_boundary` 逐项声明真实 Windows ACL/owner/SDDL、ADS、junction/reparse、hardlink、ordinary FS handle/temp/rename/fsync、locks/epoch/cross-process、process observation/external termination；`non_verifiable_c_boundaries` 明示 C5 未覆盖资源（例如真实 symlink 权限、ENOSPC、硬断电/存储乱序等未验证项）；b14_not_run_no_fault_or_cutpoint=true、c5_not_claimed=true |
| Injection boundary | `injection_boundary` 所有危险 flags 必须 false：production_fault_adapter_cutpoint_schedule_caller_entry、production_env_cli_config_injection、production_test_hook_or_seam、b_group_runtime_entry_exposed、c_group_runtime_entry_exposed；b_c_runtime_entry=NONE；f_dur_012_is_invalid_artifact_rejection_only=true；process_kill_is_qa_external_action_only=true；列出 QA 静态审查范围/材料。schema/validator 另拒绝 entry 名称或签名中出现 fault/inject/cutpoint/schedule/seam/adapter 等可疑注入参数 |
| Self-report | `candidate_self_report` 仅四类：CANDIDATE_IDENTITY、RUNTIME_ABI、KNOWN_LIMITATIONS、DELIVERY_MANIFEST；qa_pass_claimed/environment_ready_claimed/product_release_h0_certification_api37_device_claimed/independent_qa_signoff_claimed/all_93_or_full_runtime_claimed 全部 false；QA validator 再扫描任何 true claim key 与肯定式 full/93/product/environment 文本声明 |
| Preflight request | qa_preflight_required、qa_independent_reconstruction_required、qa_only_adapter_binding_required、no_runtime_execution_performed_by_candidate、candidate_must_not_self_approve=true；future_execution_scope=A74_ONLY_AFTER_QA_PREFLIGHT_AND_EXACT_BINDING；required_qa_sequence 固定为身份/祖先、冻结 blob/diff、归档/成员、ABI 边界、QA adapter bind、A74 |

模板文件为 `qa/m7_v21/runtime_candidate_delivery.template.json`。模板本身故意不是合法交付（manifest_kind=TEMPLATE_ONLY_...，处处尖括号占位），validator 会拒绝；候选必须复制后替换所有占位并生成真实完整数据，再自行运行 QA 的 schema 校验（若 QA 允许交付前自查，只能验证 schema/形态，**不能**把自查当 QA preflight 或 PASS）。

## 4. 现行 QA harness/候选资产审查与 A74 ABI 绑定现状

已检查 `qa/m7_v21/harness.py`、`runtime_adapter.py`、`candidate_worker.py`、`adapters/cfc731c9.py`、`matrix.json`、`evidence.schema.json` 与 `owner_final_status.py`。结论如下：

- **可以直接复用（QA-only 通用管线）**：`harness.py` 的矩阵加载、每 case 新建/清理 `m7qa-runtime-*` 临时根、`RuntimeAdapter`/`InvocationContext` 协议、结果脱敏 `sanitize`、计数/退出码 0/1/2/3/4、`write_report` 证据 schema 校验、未绑定默认 `UnboundRuntimeAdapter` 返回 NOT_RUN 的 fail-closed 行为。
- **可作为 QA 独立观察/oracle 复用**：`oracle.py`（标准库 HMAC/域/RFC3339/90c 向量/schema/mutation 等独立期望）；`windows_fs.py`（真实 Windows ACL/SDDL、file identity、ADS、junction、hardlink、read-only、共享冲突等能力/文件观察探针）；`matrix.json`（A74 每项可观察不变量、操作步骤、expected safe result、evidence_fields、symbolic capability tags）。
- **不能用于新候选的旧资产**：`adapters/cfc731c9.py` 硬编码旧 candidate cfc731c9 commit/tree/archive 且对任何其他 candidate root 抛错；`candidate_worker.py` 是 cfc 时代 worker，直接 import 旧 `adbflow.m7`、`m7_trust`、`m7_legacy`、`m7_migration` 等模块并含 93 个旧 case 函数，**不得**对新 runtime 运行，也不能假定新 ABI 存在这些符号。旧 harness runtime 路径还写死 r1/5b650 authority 与 cfc parent/archive 元数据；未来 REAL A 证据必须走新的 confirmed r2 + delivery manifest/preflight 绑定门，不能沿用旧报告格式。
- **冻结合同唯一明确命名的 protected API**：`adbflow.protected.virgin_key_provisioning.v1`（`virgin_key_provisioning_policy.public_protected_runtime_entry`；CLI bindings `adbflow protected-key provision-virgin --confirm-virgin-provisioning`、`... recover-virgin --journal-id <uuid> --supplied-pin-ref <protected-internal-ref>`；closed request/result schemas；actions PROVISION_VIRGIN/RECOVER_VIRGIN；exit 0/30/40）。其他 protected runtime 入口的模块/符号/签名并未由冻结合同给出，必须由 runtime worker/lead 在 manifest 的 `runtime_abi` 交付并由 QA 静态核对合同条款；QA 不凭空猜测 CLI/符号名。
- **需要在 exact 候选到达后编写的 QA-only 代码**：
  1. 新的 A-only runner（只允许 A74 白名单，任何 B/C/未知 ID 为配置错误 rc=4；绑定 freeze identity、manifest hash/preflight hash、adapter spec、candidate root/commit/tree，写 REAL_UNPRIVILEGED_WINDOWS 证据并引用新 r2 authority 与 delivery binding）；
  2. `qa/m7_v21/adapters/<new>.py` 的 QA-only real-subprocess adapter（factory `create()`；只包装真实候选 protected/public 调用；调用真实 candidate 进程，返回 status/rc/actual/command/attestation；绝不 mock/同进程假锁/复制 oracle 输出；不向生产注入 fault/cutpoint/schedule/seam）；
  3. 按 exact ABI 构造一次性合成 root/actor/session/ledger/bootstrap/confirmation/时间参数的 fixture builder，以及真实 OS 观察包装（ACL/owner、ADS、junction/reparse、hardlink、temp/O_EXCL/fsync/rename、真实跨进程锁/barrier、QA 外部进程终止等）；
  4. 将 exact 候选的 14 操作与 protected 入口映射到 A74 所需的 entry/operation/observation 表（见下一节与 `qa/m7_v21/a_only_binding_profile.json`）。
- **当前没有任何 candidate 到达**：以上新 runner/adapter/fixture 均未实现或运行；A74 全部保持 NOT_RUN，等待 exact delivery + preflight + QA adapter bind。

### 4.1 A74 按域所需 entry/operation/observation（逐项映射见机器 profile）

| 域 | A 数 | 候选入口/需要声明与调用的操作族 | 主要观察/证据 |
|---|---:|---|---|
| A 密钥与身份 | 12 | `KEY_PROVISION`（exact virgin protected API；established validation/pre-r1 upgrade 入口需候选声明）、`IDENTITY_DERIVE`、`AUTHORIZATION_REGISTER`、`TRUST_CONSUME`、`RECOVERY_RESUME`、`BACKUP_RESTORE`、`INTENT_ARM`、`INTENT_WRITE`、`INTENT_LIST` | exact-32 key length-only/独立文件 SHA、commitment match、journal phase/pins、ACL/owner、create-if-absent 零覆盖、wrong key 不自我背书、pre-r1 proof/consumption、备份恢复 ref/key 连续、reject 时 zero-write/zero-Popen |
| B HMAC/域/provenance | 10 | `IDENTITY_DERIVE`、`INVENTORY_READ`、`AUTHORIZATION_REGISTER`、`INTENT_ARM`、`INTENT_WRITE`、`AUTH_LIST`、`INTENT_LIST`、`LOCAL_DISPOSE`、`LEGACY_MIGRATE`、`BACKUP_RESTORE` | 独立向量复算、64 lowercase hex 严格拒绝畸形、ref/display/commitment 域分离、keyed provenance 三方一致、placeholder discovery-only/device_ref=null、secret scan 于 CLI/stdout/stderr/log/envelope/pending/history/audit/export、90c->r1 迁移 weak display 不提升 |
| C fact ID/索引 | 7 | `FACT_ID_CREATE`（由真实 migrate/archive 操作创建；候选声明入口）、`PROCESS_BARRIER`、`LEGACY_MIGRATE`、`LOCAL_DISPOSE`、`RECOVERY_RESUME`、`RECOVERY_ROLLBACK`、`LOCK_ACQUIRE`、`FILESYSTEM_OBSERVE` | 多进程 fresh UUIDv4 输出（不只 regex）、禁止从 raw/canonical/K/ref/time/counter/env 派生、ACL index create-if-absent/不覆盖/提交后不释放、migration/archive fact ID 跨记录绑定、collision 重试上限与并发索引无丢项 |
| D Windows 文件安全 | 9 | `FILESYSTEM_OBSERVE`、`KEY_PROVISION`、`INTENT_ARM`、`INTENT_WRITE`、`LOCK_ACQUIRE`、`LOCAL_DISPOSE`、`RECOVERY_RESUME`、`LEGACY_BOOTSTRAP`、`LEGACY_MIGRATE`（含 E-LOCK-010/D-FS-011 的 QA 外部 PROCESS_KILL） | 当前用户 medium token 的真实 ACL/SDDL/owner、regular file/handle identity/link count、junction/reparse、hardlink alias、ADS、directory/坏目录项、只读/权限不足/共享冲突、用户路径/畸形 UUID/点段/斜杠/盘符/UNC/percent/尾缀全拒、temp 名小写 hex/O_EXCL/同目录 fsync/原子替换/清理 |
| E 锁/epoch/并发 | 10 | `LOCK_ACQUIRE`、`AUTHORIZATION_REGISTER`、`AUTH_REVOKE`、`INTENT_ARM`、`INTENT_WRITE`、`KEY_PROVISION`、`LEGACY_MIGRATE`、`LEGACY_BOOTSTRAP`、`TRUST_CONSUME`、`LOCAL_DISPOSE`、`RECOVERY_RESUME`、`PROCESS_BARRIER`、`PROCESS_OBSERVE`、QA 外部 `PROCESS_KILL` | 独立 OS 进程真实持锁、DEVICE_LOCKED 且不抢/不覆盖、auth/approval/revocation epoch 与事实锁内线性化、并发 provision/migration/dispose/bootstrap 单赢、不串 root/task/actor、损坏陈旧 epoch fail-closed、holder 死亡后不能凭 pid/时间抢活锁，只能授权恢复 |
| F 原子持久化/恢复 | 4 | `LOCAL_DISPOSE`、`RECOVERY_RESUME`、`RECOVERY_ROLLBACK`、`LEGACY_MIGRATE`、`LEGACY_BOOTSTRAP`、`PROCESS_OBSERVE`、`FILESYSTEM_OBSERVE`；F-DUR-012 的 symbolic `FAULT_INJECT` 仅表示 QA 写畸形持久化 artifacts 后调用真实恢复/校验入口 | committed journal 用 supplied raw bytes 与 immutable pin；cleanup phase/history/tombstone/locator/manifest/journal 四元组单调前缀，tombstone-only 非法；未知 fault/stage/错 actor/evidence/journal/closed schema extra/missing/非 canonical/截断尾随 byte 在动作前拒且零输出/零 active clear、pre/post hash 相同；显式恢复幂等不重写已提交 bytes、不制造缺失输出、不新发 fact/Popen |
| G 真实 90c bootstrap | 9 | `LEGACY_BOOTSTRAP`（protected explicit bootstrap 入口）、`LEGACY_MIGRATE`、`LOCAL_DISPOSE`、`TRUST_CONSUME`、`INTENT_LIST`、`AUTHORIZATION_REGISTER`、`RECOVERY_RESUME`、`PROCESS_OBSERVE` | 实际 90c 六字段 serializer exact 255 bytes fixture；dev2.0 typed 与 90c v1 分离；仅 owner 或 task-bound QA operator 显式触发无 K/无 locator/无 quarantine bootstrap；普通 startup/list/read/write/auth/只读 recovery 不自动 bootstrap；registry/path/raw bytes 唯一、重复歧义逃逸篡改不完整写错 UUID 输出前拒；有效 K+commitment 禁 bootstrap；weak display 不提升、receipt/tombstone/history canonical-free |
| H dispose/migrate/time/consume | 13 | `LOCAL_DISPOSE`、`LEGACY_MIGRATE`、`LEGACY_BOOTSTRAP`、`TRUST_CONSUME`、`BACKUP_RESTORE`、`INTENT_ARM`、`INTENT_WRITE`、`INTENT_LIST`、`RECOVERY_RESUME`、`RECOVERY_ROLLBACK`、`PROCESS_OBSERVE`、`FILESYSTEM_OBSERVE` | 缺 K local dispose 只凭 stored UUID/ref+显式确认、不依赖 raw serial/transport/新 K；无确认/错 UUID/弱 author 不扩权；有效 K authorized migration 保 90c 六事实或 dev2.0 typed 原字段、不新授权 arm/write、不 promote weak display；pre-r1 proof/backup evidence/registry/authorization closed 校验；RFC3339 1–6 位小数/真实日期/闰日/offset/UTC 微秒 0001–9999 边界、raw 与 pins 原 spelling；append-only consumption 精确 subject_raw、同 journal 幂等、跨 journal/rollback/错 actor 拒；public receipt/audit/history canonical-free；cleanup/tombstone/locator/history/manifest/journal raw pins 全部核对后才动作；r1 禁止自动 rotation |

说明：`qa/m7_v21/a_only_binding_profile.json` 的 `operation_families` 给出每个 symbolic capability 的 candidate entry 绑定要求/operation/observation/现有支持与剩余 QA 工作；`a74_coverage` 逐项列出 74 个 ID 的 family、合同条款、observable invariant、expected safe result、evidence_fields 与“需新 QA-only adapter”。矩阵原有 93 项历史字段不改；旧 B/C 计划不因本 profile 获得执行权限。

### 4.2 两个容易误读的 symbolic tag 的 A-only 限定

- **FAULT_INJECT 仅出现在 F-DUR-012**：它指 QA 在一次性合成根内写入未知 fault/stage、closed schema extra/missing、错 actor/evidence/journal、非 canonical/截断/尾随 bytes 等**畸形持久化输入**，然后调用真实 recovery/校验入口，观察动作前拒绝与零输出。**不是**生产 fault injection；禁止实现/调用任何 fault adapter、cutpoint controller、schedule injection、storage/runtime port、seam factory 或 caller/env/CLI/config 注入开关。
- **PROCESS_KILL 仅出现在 E-LOCK-010 与 D-FS-011**：它是 QA 对 QA 自有一次性候选子进程的外部 OS 终止动作，用于观察持锁者死亡/临时落盘/恢复行为；不是候选提供的 kill hook 或生产 seam。当前本轮未实现/运行任何 runtime 进程或终止实验。

## 5. 未来 QA preflight 与 A74 证据验收

QA 收到 manifest 后先调用 `qa.m7_v21.runtime_candidate_delivery`（或等价手工步骤）生成 `qa_m7_v21_runtime_candidate_preflight` 记录（schema `qa/m7_v21/runtime_candidate_preflight.schema.json`），任何 FAIL 即阻断，不创建 adapter binding、不运行 A74。Preflight 必须包含：

1. `FREEZE_OBJECT_AND_TAG_IDENTITY`：Git 对象、tree、唯一父、corrected tag ref/object/target、`%G?=N`、无明显 PGP/SSH signature；非密码学治理批准与 QA pending 边界；
2. `CANDIDATE_IDENTITY_BRANCH_CLEAN`：candidate commit/tree/parents/branch tip、HEAD、clean worktree、tree regular file count；
3. `ANCESTRY_AND_NO_CFC_ABSORPTION`：freeze 是 candidate ancestor；完整 oldest->newest 已知 parent 链与 manifest 逐节点相等；旧 cfc 不是 ancestor、旧 9b702/old tree/tag 不重写；
4. `FROZEN_BLOB_IDENTITY`：55 个 protected frozen paths 与 6dea75f blob/mode 逐件相等；
5. `DELTA_FILE_LIST_AND_DIFF`：Git diff --name-status/--no-renames 与 manifest 完全一致；不得触碰 protected freeze/qa 路径；exact binary diff bytes/SHA-256 实算一致；
6. `ARCHIVE_REPRODUCTION_TAR_ZIP`：QA 用三条 exact git archive 命令自行重建 raw/prefixed TAR/Git ZIP；bytes/SHA-256 与 manifest 及候选交付归档文件均逐字节一致（不相信候选自报）；
7. `MEMBER_HASHES_AND_SAFE_UNPACK`：三归档逐成员的 path/length/SHA-256/Git blob SHA-1/mode 核对；拒绝 special/symlink/hardlink/encrypted/越界/重复成员；安全解包到 QA 临时目录后文件集/payload 与 Git tree 相等；member-hashes.tsv 行/列/值/bytes/SHA-256 实算一致；
8. `ABI_SIGNATURE_AND_ENTRY_SURFACE`：QA 静态核对每个公开/protected entry 的模块/符号/签名/输入输出 schema/异常/退出码/root 绑定与合同条款；特别核对 `adbflow.protected.virgin_key_provisioning.v1` 和 A74 每类所需 entry/operation/observation；确认轮子/包/import closure 与清单一致；
9. `PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY`：静态审查生产 import closure/wheel/package 与入口签名，确认无 fault/adapter/cutpoint/schedule/test seam caller/env/CLI/config 注入；B/C 无运行入口；F-DUR-012 可仅通过畸形持久化输入验证，QA 外部进程终止不构成候选 seam；
10. `QA_ADAPTER_BINDING`：只有 exact candidate commit/tree + manifest hash + READY 静态 ABI 审查后，才在 QA 私有分支写 `qa/m7_v21/adapters/<name>.py` 并在 preflight 记录 exact `adapter_spec`；adapter 只以 fresh real subprocess 调用真实候选，QA 观察外部 OS/文件/进程结果，不能 mock/同进程假锁/复述 oracle；不接受未公开的候选自测入口或生产后门；
11. `A74_NOT_RUN_AT_PREFLIGHT`：preflight 记录永远写 `runtime_execution_performed=false`、A74 PASS/FAIL/NOT_RUN/BLOCKED = 0/0/74/0，preflight 不是 A74 结果或 signoff。

只有 preflight 状态为 `READY_FOR_A_ONLY` 且 `qa_only_adapter_binding.status=BOUND`，才允许未来 A74 执行。未来每条 REAL A 证据（`scope=REAL_UNPRIVILEGED_WINDOWS`、`evidence_label=REAL_UNPRIVILEGED_WINDOWS`、`owner_final_class=A`）必须同时引用：

- 报告级 `authority`：r2/2.2 + 6dea75f commit/tree + tag/ref/object + 双投影/101-key + non-GPG/QA pending；
- 报告级 `runtime_candidate_delivery`：manifest path/bytes/SHA-256、preflight record path/SHA-256/id、preflight_status=READY_FOR_A_ONLY、adapter_binding_status=BOUND、adapter_spec、candidate branch/commit/tree、archive SHA/bytes；candidate.adapter 与 report candidate 精确匹配；
- 每条 result：`authoritative_freeze_commit/tree`、`runtime_candidate_commit/tree`、`delivery_manifest_sha256`、`preflight_record_sha256` 与报告级/candidate 精确一致；PASS 必须 actual/evidence 有 `runtime_process_invoked=true` 且 rc 为整数，NOT_RUN/未执行/not_run 项不得计 PASS；counts 必须等于结果状态 tally；
- 拒绝：缺失 freeze/candidate/manifest/preflight 绑定、r1 5b650 或旧 9b702/旧 tag/旧 tree、旧 cfc commit/tree/archive、B14/C5 result 或 PASS、未测项计 PASS、重复结果、`full_runtime_gate_satisfied=true`、`no_93_pass_claim=false`、`product_runtime_pass=true`、full/93/product/H0/release/certification/API37/device/environment-ready 声明，以及 `a_only_scope_pass=true` 但未恰好 74 个唯一 A PASS 的声明。任何 A 项 FAIL 立即阻断 A-only 降级覆盖结论；未执行/被资源阻断保持 NOT_RUN/BLOCKED。

A74 未来通过的报告最多只能写“74 项 A 真实非特权范围通过，B14 deferred、C5 unavailable，未测 19，完整 runtime gate 未满足”，不能写 M7 runtime/93 项/产品/H0/release/认证/API37/真机/设备 PASS。正式 independent QA signoff 仍 PENDING_NOT_SIGNED，由有权 QA 流程另行处理；本轮不自行签。

## 6. 本轮实际验证与保留

- 新增 QA-only selftest：`py -3.14 -B -m qa.m7_v21.runtime_delivery_selftest --output docs/qa/m7-v21/evidence/runtime-qa-item245-delivery-selftest.json`；覆盖 confirmed freeze/protected blob 集合、A74 绑定 profile、模板拒绝、合成临时 Git candidate 的独立 archive 重建/安全解包/member TSV 核对、manifest 负例、preflight 篡改归档负例、REAL A 证据正例与 22 类证据负例；结果见对应 evidence JSON。
- 保留全部旧评估、旧 A-only 落账文件、旧 cfc runtime/evidence、旧 self-test evidence 原始字节；未修改冻结对象、生产 runtime/candidate、旧报告或历史矩阵语义字段；未运行任何 runtime/fault/cutpoint/seam 测试。
- 当前机器状态与计数见 `qa/m7_v21/item245_status.json` 与 `docs/qa/m7-v21/runtime-qa-item245-status.md`；Item245 等待新 runtime worker/lead 交付 exact candidate manifest 后，QA 才能开始独立 preflight、编写新 ABI 的 QA-only adapter、绑定并逐项执行 A74。
