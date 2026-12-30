# Item253：task-bound QA actor 入网与后置 adapter 绑定的最小可实现联合规则

状态：**ARCHITECTURE INPUT — 只读取证与联合 addendum 草案；未修改或执行任何候选、契约、schema、测试或 QA 资产。**

本报告回答两个不同问题：冻结的 6dea 授权层已经保证什么，以及要把 QA actor 安全接入一个 exact runtime build 还缺哪些新增规则。核心建议是采用 **受保护 registry 先形成、compiled pin 随最终生产构建固定、QA-only adapter 最后绑定** 的顺序。不得先冻结一个不含真实 QA actor 的最终 hash，再以配置或运行时参数替它“晚入网”。

## 1. 取证对象和结论

| 对象 | 实际取证结果 |
|---|---|
| Frozen corrected authority | commit 6dea75f225b86252130b02be914828727a85187a / tree 51632f327fa57d524b8c77ea8644e310954906c1；contract adbflow-phase1-v2-hardened-r2 / schema 2.2。核对 src/adbflow/contract_v2.json、contract_v2.schema.json、docs/phase1/contract-v2.md 中的 authorization evidence、trust registry、trust consumption、production trust composition、virgin provisioning、migration、cleanup、bootstrap 规则。 |
| QA Item245 文件当前实际版本 | 工作树 HEAD 7acf5da75060785b334c1af280f1c57d14844f47，clean。runtime-a-only-candidate-delivery-contract.md 已更新为 1.1 和 Item249 三阶段口径，SHA-256 0d54b7a816475bd2bbaf26b4ab45aed84c465307474f5ddbcd8478a362f86e9b。旧 READY_FOR_A_ONLY 已从当前枚举废止。 |
| QA 当前机器规则 | runtime_candidate_delivery.schema.json 41,279 bytes / SHA-256 a31526f89c96ebfc2599979af8dfd9b914f88303c05db9762481381e0b868e84；runtime_candidate_preflight.schema.json 22,412 bytes / b034f633f77b137b732aab586f0c40a93c736bf91d9473aafa7a7ecab3ddd98c；runtime_actor_enrollment.schema.json 9,355 bytes / da6244d0de5244865d54fdcf537ce33d6a8e21f4029b3c5cc8f4398e08f8be3b。runtime_candidate_delivery.py SHA-256 e46d25b4eae78e279d953fed444c55cf3a42f66563ed5ea1a8b12846bc43ccee。 |
| Runtime candidate | commit 68e51b8817cb30355e3166e0328e3d08db0d6559 / tree d5bae6cd4ae0c649ff2a2fe5e9d9c1e7232a92d4；以 Git 对象只读检查 m7_deployment、m7_trust、m7_provision、m7_bootstrap、m7_consumption_r2、m7_migration_r2、m7_native、runtime-delivery 和报告。contract 三文件 blob 与 6dea 相同。 |

三个判断决定后续设计：

1. **6dea 已有足够的封闭字段表达独立 QA registry、多 entries、owner/QA/backup anchor、task 绑定、窗口和 single-use consumption，但没有 actor_binding_digest 的生成算法，也没有 QA principal/credential 的登记与轮换记录。** 不能把空白处当成已授权。
2. **68e 只实现了当前 Owner SID 的单 entry 编译 pin。** m7_deployment.py:25-31、53-62 固定 registry ID、长度、SHA、actor binding 和唯一 anchor；bootstrap、provision、native、migration、consumption 多处比较 entries[0] 或直接写死 STATE_ROOT_OWNER。m7_provision.py:57-61 定义的 actor_binding_digest 是 SHA-256(“adbflow.authorization.actor_binding.v1” || 0x00 || SID)，该 domain 不在 6dea 中，且不带 task。它是 68e 的实现选择，不是冻结 authority，更不能给 QA 复用。
3. **QA 当前 schema 已能表达 PRELIMINARY 与 FINAL，但 actor enrollment schema 只能证明候选提交了一份形状正确的声明。** 它把算法放在自由文本里，把 proof_kind、verifier_ref、allowed_authorization_source 留成任意非空字符串，task 正则也比 6dea 宽，且没有 registry 的 ID/path/raw hash、anchor_kind、pin 的完整坐标。item249_gate.py 的 validate_actor_enrollment_addendum 没有打开实际 registry，也不从最终二进制重算 pin；_stage2_summary_public 还直接写 identity_matches_final_candidate=true。它适合作为阶段骨架，不能单独作为入网信任证明。

**最小路线：** Owner/trust admin 先办理真实 QA actor、专用 Windows 身份/非导出凭据和独立 registry；Architecture+QA 联合发布本报告附录 A；生产构建把该精确 registry 的 pin 编入源码和最终归档；QA 再写 adapter 并对这个最终 exact candidate 做 FINAL_READY_BOUND。任何入网、轮换、撤销、任务窗口修正或 pin 变化都产生新的 registry generation、新的 compiled pin、新的 exact build、manifest、addendum 和 preflight。保持最终 hash 不变的动态晚入网不属于 6dea 能力，必须另立 versioned registry 契约。

## 2. Frozen 6dea 已经支持的字段、枚举和边界

### 2.1 独立 registry 和 anchor

configured_trust_anchor_registry_schema 是 closed object。顶层 required 为 record_type、schema_version、contract_id、registry_id、registry_version、configured_at、configured_by、source_binding_digest、entries、never_public；分别固定为 configured_trust_anchor_registry、2.2、adbflow-phase1-v2-hardened-r2、UUIDv4 形状、r2、严格 RFC3339、STATE_ROOT_OWNER 或 AUTHORIZED_QA_HARNESS_OPERATOR、64 lowercase hex、至少一个 entry、never_public=true。

每个 entry 的 closed required 字段是 anchor_id、anchor_kind、anchor_binding_digest、allowed_actor_kind、allowed_authorization_source、qa_harness_ref、backup_source_kind、active_from、active_until、status、never_public。现有枚举如下：

| 字段 | 6dea 已支持值 | 约束和备注 |
|---|---|---|
| anchor_kind | ISSUER, BACKUP_SOURCE | 签发身份与备份来源不能交换角色。 |
| allowed_actor_kind | STATE_ROOT_OWNER, AUTHORIZED_QA_HARNESS_OPERATOR, AUTHORIZED_BL03_MIGRATION_SOURCE | 本 addendum 只新增 QA 使用规则，不改 BL03。 |
| allowed_authorization_source | REAL_STATE_ROOT_OWNER_LOCAL_AUTHORIZATION; REAL_STATE_ROOT_OWNER_TRUSTED_BACKUP; REAL_STATE_ROOT_OWNER_PROTECTED_CANONICAL_CONSISTENCY; REAL_STATE_ROOT_OWNER_DURABLE_BACKUP; QA_TASK_OPERATOR_AUTHORIZED_HARNESS; QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP; QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP; AUTHORIZED_BL03_TRUSTED_MIGRATION_SOURCE | 每个 entry 只有一个 source。不同 source 或 role 需要不同 entry。 |
| qa_harness_ref | null 或 task_[0-9a-f]{8,32} | QA actor 必须非 null 且匹配；owner/BL03 必须 null。这里是 task_ 后 8 至 32 个 lowercase hex。 |
| backup_source_kind | null, OWNER_TRUSTED_DURABLE_BACKUP, QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE, AUTHORIZED_BL03_TRUSTED_BACKUP_SOURCE | BACKUP_SOURCE entry 要与 evidence 的备份来源 exact match；ISSUER entry 为 null。 |
| status | ACTIVE, RETIRED | 没有 REVOKED 或 SUSPENDED 枚举。撤销的持久表示是新一代 registry 中 RETIRED。 |
| active_from / active_until | 严格 RFC3339，1 至 6 位小数；UTC microsecond 归一化 | active_from < active_until；使用时刻要求 ACTIVE 且 active_from <= now < active_until。到 active_until 当刻即过期。 |
| anchor_binding_digest | 64 lowercase hex | 必须非零；具体算法不由 6dea 定义，见第 3 节。 |

operation/evidence 对 QA source 的匹配也应保持细分：普通本地 protected entry（provision、bootstrap、cleanup recovery 等）是 QA_TASK_OPERATOR_AUTHORIZED_HARNESS；历史 pre-r1 trusted-backup proof 是 QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP；migration_backup_evidence 的 QA issuer/source 是 QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP。迁移 backup evidence 的 QA backup_source_kind 是 QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE。不能用普通 local source 冒充 durable backup，也不能用同一个 ISSUER anchor 同时冒充 BACKUP_SOURCE。

trust_anchor_policy 要求 registry 来自 independent-current-user-ACL-config-root，不能放在 state root、proof、evidence 或 caller 输入中。完整 registry 和所有 siblings 都必须通过 closed schema；anchor_id 在整份 registry 内唯一，任意 sibling 的额外字段、零 digest、坏窗口、重复 ID 或错误角色都会使当前选择也失败。6dea 没有禁止多 entries；一个可用 registry 可并列 owner local issuer、QA issuer、备份 issuer/source 和审计用 RETIRED entries。数组 uniqueItems 不等于 anchor_id 数据库唯一约束，运行时仍须显式检查 anchor_id 唯一。

### 2.2 production trust composition 和 compiled pin

production_trust_composition_policy 指定的固定相对文件是 trust-anchors.registry.json，根模式 INDEPENDENT_ACL_PROTECTED_CONFIG_ROOT。当前 68e 将它解析为 default_state_root().parent / “trust-config”；在 Windows 上 default_state_root 是 Known Folder LocalAppData 下的 AdbFlow/phase1，因此配置根是同一 Known Folder 下的 AdbFlow/trust-config。这个绝对布局是 68e 的实现，不是 6dea 的跨平台固定路径。

6dea 的 compiled_pin_fields 恰为 registry_id、registry_sha256、config_root、relative_path、deployment_binding_digest。它要求生产包独立固定这些值，caller 不能改；加载时必须做 root-confined no-follow、当前用户 ACL/owner、regular file、link count=1、无 ADS/reparse、pre/post identity、bounded raw bytes、严格 JSON（含重复 key 拒绝）、canonical raw pin、完整 schema/all siblings，再按内部 actor 上下文选择唯一 anchor。deployment_binding_digest 的名字和 required pin 地位已冻结，**其公式没有冻结**；68e 也没有这个字段。可发布 addendum 必须补公式，否则不能声称五字段 pin 完整。

6dea 没有定义 canonical JSON 的 separators，但 68e 的 runtime_schema.canonical_v1_bytes 使用 UTF-8、keys 排序、紧凑 separators、no NaN、无末尾 newline。联合规则可把这个已实施编码固定为 registry/raw-pin 规则；6dea 原始 policy 的“exact raw SHA”仍优先。QA 的 final manifest core 使用另一条已明确的 canonical 规则，不应混用。

### 2.3 QA actor 在各记录中的已有位置

| 记录 | QA actor 已有字段或现状 |
|---|---|
| local_operator_authorization_evidence | actor_kind=STATE_ROOT_OWNER 或 AUTHORIZED_QA_HARNESS_OPERATOR；QA 只允许 QA_TASK_OPERATOR_AUTHORIZED_HARNESS 或 QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP，qa_harness_ref 必须 task_<hex>；包含 actor_binding_digest、state_root_binding_digest、actor_trust_anchor_id、registry ID/hash、operation_scope、issued_at、explicit_local_selection=true、single_transaction=true。 |
| pre_r1_key_upgrade_proof | issuer_kind 可为 QA；QA 的 authorization_source 固定 QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP；带 actor/issuer/source anchor、registry ID/hash、task、verified_at/not_after、single_use。 |
| migration_backup_evidence | issuer_kind 可为 QA；QA 的 source/backup kind 为 durable-backup 值与 fixture 值；有 issuer_anchor_id、backup_source_anchor_id、registry、task、actor/root、subject raw pins、verified_at/not_after、single_use。 |
| trust_consumption_record | actor_kind 可为 QA；持久字段包括 subject raw pins、actor_binding_digest、state_root_binding_digest、qa_harness_ref、authorization evidence SHA、registry ID/hash、actor_trust_anchor_id、installation_binding_digest、authority epoch、journal/operation；append-only、create-if-absent，rollback 永不释放。 |
| ordinary_r1_cleanup_actor | actor_kind 可为 QA，context_origin=TASK_BOUND_FAKE_ROOT_ACL_HANDLE，task 非空；只用于 fake/temporary root，仍需 explicit local confirmation。 |
| native/bootstrap/migration/cleanup journal | schema 有 actor_kind、actor_binding_digest、qa_harness_ref、root/epoch/anchor/registry pins；不同 schema 的可空性不同，不能用一个泛化 dict 代替逐 schema 校验。 |
| protected virgin provisioning | request/result 是 6dea 已命名并有 closed schema 的 protected API；允许初始 owner 或 task-bound QA operator on fake root。请求只有 request_id/action/confirmation/journal pin 等业务输入，不含 actor/task/anchor/digest/registry；结果是独立 protected result，不是普通 CLI envelope。其他 protected 入口的完整模块/签名/输入结果 schema 未被 6dea 固定，须最终 ABI 声明。 |

authorization_context_and_consumption_binding_policy 已规定 installation_binding_digest=SHA-256(ASCII(“adbflow.authorization.installation_binding.v1”) || 0x00 || exact32 K_install)，只存 ACL internal。它把 registry/anchor、actor、root、installation、task、operation、epoch、journal 和 subject raw 绑在一起。运行时必须从实际 protected handles、有效 K、当前 epoch 和受保护安装记录推导这些值；proof/evidence/candidate 不能自报期望值。
## 3. 缺失定义：actor binding、origin proof 和生成者

### 3.1 先区分“标识”“证明”和“授权”

6dea 中的 actor_binding_digest 是 64 lowercase hex 的绑定标识。它出现在 issuer/evidence/journal/consumption 中，并与 registry issuer anchor 的 anchor_binding_digest 相比。它本身**不是 bearer secret，也不是签名**；公开输入算出的公开 hash 不会被当成授权。授权来自三件事同时成立：受保护 registry/compiled pin 只接受该值；运行时从真实 OS handle、专用 principal 和受保护 enrollment 得到当前 actor；证据、journal 和消费记录全部等于同一个内部上下文。候选即使会计算这个 hash，也没有可覆盖它的入口。

68e 的 SHA-256(domain || SID) 只把 owner 账户与固定值绑定，不含 task，不使用独立 QA 凭据；m7_trust.py 中的通用字符串分支在 validate_authorization、_configured_anchor、validate_backup_evidence、consume_subject、trust_context_from_raw 的函数开头无条件是 raise caller-constructed ... unavailable。它们不是可调用的 QA 支持。实际 bootstrap、provision、migration、consumption 等路径继续写死 owner constants。报告中的“部分 QA registry support”只能指字段形状，不能指运行能力。

### 3.2 可直接发布的 QA actor_binding_digest 算法

建议新增 v2 domain，避免与 68e 未冻结的 owner v1 冲突。Owner/trust admin 在办理 enrollment 时生成一个 UUIDv4 enrollment_id，并从 QA 受保护 principal 的公钥读取 credential_key_id。输入 tuple 的 canonical raw bytes 为：

    canonical_v1_json({
      "schema_version": "qa_actor_binding.v1",
      "enrollment_id": "<trust-admin UUIDv4>",
      "actor_kind": "AUTHORIZED_QA_HARNESS_OPERATOR",
      "qa_harness_ref": "task_<8..32 lowercase hex>",
      "os_principal_id": "<dedicated Windows SID, S-...>",
      "credential_key_id": "<64 lowercase hex>"
    })

    actor_binding_digest =
      lowercase_hex(SHA-256(
        ASCII("adbflow.authorization.actor_binding.v2") || 0x00 || canonical_raw_bytes
      ))

credential_key_id 是 QA principal 的 non-exportable CNG ECDSA P-256 公钥或证书公钥的 canonical SubjectPublicKeyInfo UTF-8/DER bytes 的 SHA-256，不是私钥标识口令。tuple 不含 candidate commit/tree、wheel/archive、adapter 源码/hash、proof、journal、registry hash、临时 state-root 路径或 K_install。任务由 qa_harness_ref 绑定；root、installation、epoch、operation 由 6dea 的独立字段绑定，避免同一 actor 因临时目录不同而产生不稳定身份，也避免把一个 root 的授权迁到另一个 root。

一个 QA enrollment 的 enrollment_id、SID、key、task 组合生命周期内不变。更换其中任一项就是新 enrollment/new actor digest；即使旧 task 文本仍由任务系统有效，也不得把新凭据挂到旧 enrollment。认证密钥轮换必须产生新 enrollment ID 或明确的新 credential generation 并重新走本算法；本最小规则直接采用新 enrollment，避免定义可变 tuple。

QA ISSUER anchor 的 anchor_binding_digest 必须等于上述 actor_binding_digest；同一 enrollment 可以为不同 authorization_source 建多个 issuer entries，但每个 entry 仍须独立 anchor_id。BACKUP_SOURCE 不是 actor 身份，建议另定义：

    backup_source_binding_digest = lowercase_hex(SHA-256(
      ASCII("adbflow.authorization.backup_source_binding.v1") || 0x00 ||
      canonical_v1_json({
        "enrollment_id": enrollment_id,
        "actor_binding_digest": actor_binding_digest,
        "source_principal_id": dedicated backup/service principal SID,
        "source_key_id": backup key public-key SHA-256,
        "backup_source_kind": frozen enum value
      })
    ))

migration_backup_evidence.backup_source_anchor_id 指向 BACKUP_SOURCE entry，其 backup_source_binding_digest 等于该 entry 的 anchor_binding_digest。签发与备份执行若由不同权限完成，应使用不同 key/principal/anchor；若 QA 在同一受保护服务中承担两种角色，它也至少要有角色分离的 key 与 sibling entry，运行时不得把 issuer_anchor_id 当作 backup_source_anchor_id。

registry 顶层 source_binding_digest 和 pin 中 deployment_binding_digest 同样缺少冻结公式。若联合 addendum 要覆盖完整现有字段，可固定以下最小公式：

    source_binding_digest = SHA-256(
      ASCII("adbflow.trust.registry_source_binding.v1") || 0x00 ||
      canonical_v1_json({registry_id, trust_admin_key_id, signed_provisioning_record_sha256})
    )

    deployment_binding_digest = SHA-256(
      ASCII("adbflow.trust.deployment_binding.v1") || 0x00 ||
      canonical_v1_json({config_root, relative_path, registry_id, registry_sha256})
    )

后一个 digest 是 pin 坐标的自校验值，不是安装身份或 OS ACL 证明。真正的 current-user/TASK principal 身份仍由 live handle 与 registry entry 检查。若不接受这两个补充公式，就应在 addendum 明说 source_binding/deployment_binding 的生成仍是待定，不得宣称五字段 pin 已闭合。

### 3.3 谁生成，怎样证明不是 candidate 自报

最少需要三个职责，不能由 candidate 同时承担：

| 职责 | 谁持有或执行 | 产物 |
|---|---|---|
| Owner/trust admin | Owner 指定的独立受保护管理身份和非导出管理密钥；不能是 candidate 进程、普通 Adapter 或 caller | 分配 enrollment_id/anchor_id，计算 actor_binding_digest，生成 registry generation，写独立 config root，编译/发布最终 build。永久保留 provisioning audit。 |
| QA harness principal | 为当前 task 建立的专用 Windows principal/profile（最好一次性 VM/账户），持有 non-exportable CNG P-256 key；普通 owner/candidate/caller 不能以该 token 或读其私钥 | 对 enrollment tuple hash 和 Owner 新鲜 challenge 签名，证明持有对应私钥；运行时只以该真实 principal/受保护服务身份得到 QA context。 |
| Architecture + QA | 两个命名 ratifying parties；不是 candidate 自签 | 批准联合规则和本次 enrollment addendum，绑定 registry raw SHA、compiled pin、final build/manifest。QA 再独立写 adapter 和 preflight。 |

建议 enrollment 证明是 companion protected record，而不塞进 6dea 的 closed journal schema。其 canonical payload 至少有 kind、schema_version、enrollment_id、registry_id、registry_generation、task、SID、credential_key_id、actor_binding_digest、active window、allowed roles/sources、created_at、trust_admin_key_id。Owner 管理密钥签 domain “adbflow.trust.qa_enrollment.v1”；QA key 签 domain “adbflow.trust.qa_enrollment_possession.v1” 下的 record SHA+challenge nonce；管理方验证签名、challenge 未重放、OS SID/key/ACL 后发出 completion signature。负责生成 registry 的代码先验证这两个签名，再写 raw bytes。生产 runtime 不必每次做在线签名验证：最终 exact build 的 compiled pin 和真实 SID/受保护 root 已是运行边界；签名证明用于入网当时防止 candidate/fixture 自签。

68e 当前没有 trust admin key、QA PoP、enrollment_id、enrollment record 或生产/测试 digest domain 隔离。测试 fixture D2 不得使用上述 production v2 digest 伪作 QA enrollment。测试如要计算 v2 向量，应只验证独立 QA oracle，并使用明确的 TEST_ONLY principal/key、独立 compiled fixture 和临时 root；production wheel、Q1 最终 archives、compiled pin、protected RPC 不接受这些值。所谓“候选自己算出相同公开 hash”不是漏洞，因为 runtime 不接受该字段；真正要禁止的是候选决定 digest、task、anchor、registry 或期望值。

同当前 Windows 用户的一个普通可读 key/HMAC 文件不能证明 actor 独立：同 SID 的任意同权限进程都可读取或冒充。若不用专用 OS principal，至少必须有不可被 ordinary caller 读取的受保护成功服务/系统级 credential，并只通过受保护 IPC 暴露业务操作；然而最终身份仍应落到专用 SID 或服务身份。把 secret 放在候选源码、环境变量、Adapter 参数或临时 state root 均不合格。

### 3.4 task、anchor、active window 和生命周期

1. task_<hex> 以 6dea 的 ^task_[0-9a-f]{8,32}$ 为唯一合法形状；拒绝 uppercase、缺 task_、7 位、33 位或任何非 hex。QA 当前 enrollment schema 的 16..64 必须收紧，不能据此放行 6dea 不接受的值。
2. 一个 task 由 Owner/trust admin 分给一个 enrollment。再次构建同一 enrollment/task 的新 final candidate 可以作为新 addendum/build generation；一旦 enrollment RETIRED、撤销或 task 被重新分配，task 字符串不得给另一 principal/key/enrollment 再用。需要新任务时取新的 task_<hex>。
3. 同一部署/受保护 config root 同时只允许一个有效 QA actor enrollment 和一个匹配的 task。可以为不同 issuer source 设多个 sibling anchor，但其 enrollment_id/SID/key/task/actor digest 必须一致；同一 (anchor_kind, allowed_actor_kind, allowed_authorization_source, backup_source_kind) 只能选出一个 active anchor。Owner entries 可并存，但选择依据必须是内部 protected execution context，不能是 caller 给 anchor_id。
4. active_from 和 active_until 由信任管理员在 enrollment 时给出，使用紧迫 UTC、严格 RFC3339、最多六位小数，要求 active_from < active_until，并在每次使用以归一化 microsecond now 检查 active_from <= now < active_until。窗口应覆盖构建/部署/测试，不得超过 task 租期；过期不能靠文件时间、本机宽松时钟或延长配置来续用。续期是 registry 新 generation、新 pin、新 build/addendum。
5. status=RETIRED 是新 generation 的撤销状态；6dea 不提供 REVOKED 枚举。撤销必须轮换/销毁 QA principal 的凭据或禁止其登录，并发布不含旧 active entry 的新 generation。只改内存状态、只删本地文件、或只在报告写 revoked 不够。
6. 轮换生成新 enrollment、新 actor digest、新 anchor IDs、新窗口及新凭据，通常新 task；旧的 raw registry/addendum/pin/build 永久保留为 audit-only。新 generation 可在原固定 config root 原子替换，旧二进制因 compiled ID/raw SHA 不符而拒绝新文件；新二进制也拒绝旧文件。两者不能混搭。
7. “旧 pin 失效”能由新 build、QA 门禁和部署清理共同保证，不能由离线旧二进制自己获得远程撤销。若旧 binary 被复制并继续配旧 registry/旧凭据，它仍可能运行。因此撤销必须由 OS 禁用 principal、删除/隔离 executable/archives/config、更新 QA registry 和 preflight 状态共同完成。若要求在线/离线旧构建也自动失效，就必须另立可验证撤销日志或联网状态契约。
8. 历史 journals、已消费 ledger、证据和 audit 不重写、不删除，也不因轮换释放 consumption。6dea 的 recovery 只允许同一原 authoring actor/task；新 actor 不能接管旧 journal。旧凭据遗失或轮换导致未完成 journal 时，默认保持 fail-closed，需新的 Owner/QA 裁定定义托管恢复；不能用“重建 actor digest”掩盖连续性断裂。

## 4. 最终 compiled pin 的时点和三阶段流程

### 4.1 最小且与 6dea 相容的顺序

| 时点 | 责任方 | 输入和动作 | 可得到的结论 |
|---|---|---|---|
| 0. 规则和资源 | Architecture+QA+Owner | 发布附录 A；建立专用 QA SID/一次性 profile 或 VM、CNG key、Owner trust admin key、独立 config root 和受保护部署工具。 | 规则可执行、有人有权办理；尚无 READY。 |
| Stage1：tentative candidate | Runtime worker/lead | 提交 stable ABI、tentative exact manifest、当前构建三归档/member hashes。源码可以仍是 owner-only pin 或明确声明 QA pin 待注入；不得含 Adapter 源码/hash。 | QA 只做 PRELIMINARY_ABI_ONLY / NOT_READY / adapter NOT_BOUND / actor NOT_ENROLLED；A74 禁止。 |
| Stage2a：enrollment | Owner/trust admin；QA 提供 PoP；Architecture+QA 批准 | 分配 enrollment/anchor/task 和窗口；写包含 owner 与 QA issuer/backup siblings 的 immutable registry generation；记录 raw length/SHA。此阶段记录是受保护部署产物，不是候选自签。 | 得到一个确定的 registry，而不是一个可变的 actor 名称。 |
| Stage2b：final production build | Trusted build pipeline | 从 exact registry 验证 ID/raw SHA/完整 schema 后生成 compiled pin；把 pin 常量/生成源码放入最终生产源码和 wheel/package 输入；再提交、打包三归档、构建 manifest。QA adapter 仍未写入构建输入。 | 产生新的 exact final commit/tree/pin/build inventory/archive hashes。 |
| Stage2c：addendum completion | Architecture+QA；Owner/trust admin 提供证据 | 对以上精确 registry、pin、final build、manifest core 出 addendum；manifest 的 stage2_actor_enrollment_ref 引用其 bytes SHA。 | 最终 build 的 actor enrollment VERIFIED；尚无 adapter BOUND。 |
| Stage3：adapter 和 final preflight | QA | 依 stable ABI 写 QA-only real-subprocess adapter，只读/调用最终 exact candidate；完成 12 项静态 preflight、ABI/无注入/local evidence exclusion、final identity 重算和 adapter binding。 | 只有全部满足才是 FINAL_READY_BOUND；此前最多 PREFLIGHT_BLOCKED/NOT_READY。 |
| 未来 A74 | QA | 以 final preflight+adapter 对 A74 白名单做真实检查。 | 才可累计 A74；B14/C5 不在授权范围。 |

pin 是 production build 的一部分：建议在最终 commit 中写入由受保护 pipeline 生成的不可变常量模块（registry_id、raw SHA+可选 length、config root token/路径、relative path、deployment binding digest）。内容必须进入 Git tree 和三个重现归档；若 wheel 还有独立构建 metadata，也必须进入 final build inventory。先构建再在外部 JSON 补 pin 而无新 hash，或仅在运行目录放一份普通配置，均不满足“compiled”。

Stage2 后任何 source blob、生成模块、wheel/package inventory、archive bytes/hash、manifest、registry raw、pin 或 addendum 字节改变，都使旧 addendum/preflight/adapter binding 失效。必须新 final candidate/hash/manifest/addendum，再对最终对象重做 Stage3。QA adapter 的源码/hash 不属于 actor_binding_digest，也不属于候选构建；它只由 Stage3 preflight binding 固定。

### 4.2 为什么不能在旧 final pin 上动态晚入网

6dea 把 expected registry ID/raw SHA 固定为 production composition package 的一部分，并禁止 caller/operation 替换。若运行时收到新 registry 后自行接受新 actor，或从环境/配置动态读 expected hash，就改变了 producer/trust anchor；不是给现有机制加一条记录，而是取消 exact compiled pin 的含义。保持源码/wheel/archive/manifest hash 不变、只在 config root 增加 QA entry，会让旧 pin 与 raw SHA 不同而失败；让运行时忽略 raw SHA 又会移除冻结的防替换边界。

最小替代就是本报告的“新 registry generation → 新 pin → 新 exact final build”。若业务硬要求 candidate hash 永不变化，必须正式设计并签署 versioned enrollment 机制：例如编译期只固定 trust-admin root key 和有界 successor policy，运行时验证带递增 registry generation 的签名 registry，并把最高已接受 generation 存在受保护、不可回滚的位置；旧 generation 和 revocation 永久拒绝。它需要新 schema、新 compiled fields、防 downgrade/跨 root 状态和新的 QA 证据，不能从 6dea 推导，也不能称为本项最小改动。
## 5. PRELIMINARY 与 FINAL preflight：现行可用字段和必须补充的规则

### 5.1 当前 QA schema 已能表达阶段，不需要另造一套阶段枚举

runtime_candidate_delivery.schema.json 已有 delivery_stage=STAGE1_TENTATIVE_EXACT_MANIFEST 或 FINAL_POST_STAGE2_EXACT_BUILD_MANIFEST，delivery_status=DELIVERED_FOR_QA_PRELIMINARY_PREFLIGHT 或 DELIVERED_FOR_QA_FINAL_PREFLIGHT，abi_stability 声明 stable ABI、candidate_supplies_qa_adapter_source_or_hash=false、STAGE3_QA_ONLY_AFTER_FINAL_BUILD。Stage1 的 stage2_actor_enrollment_ref 必须为 null；final 必须非 null 并含 addendum_id/addendum_sha256/actor_binding_digest/task_anchor/qa_actor_kind/compiled_pin_sha256/owner_only_pin_used=false。

runtime_candidate_preflight.schema.json 的 preflight_phase 只有 STAGE1_PRELIMINARY_ABI_PREFLIGHT 和 STAGE3_FINAL_READY_BOUND_PREFLIGHT；status 只有 PRELIMINARY_ABI_ONLY、FINAL_READY_BOUND、PREFLIGHT_FAIL、PREFLIGHT_BLOCKED；readiness_status 只有 NOT_READY 或 FINAL_READY_BOUND。result_scope 永远为 PREFLIGHT_ONLY_NO_RUNTIME_TESTS_NO_A74_RESULTS，runtime_execution_performed=false。records 的 required 含 kind、schema_version、preflight_id、started_at、finished_at、phase、status、readiness、execution/a74 allowed、actor_enrollment_status、result_scope、runtime_execution_performed、manifest、freeze、candidate、checks、archive_verification、abi_review、local_evidence_exclusion、stage2_actor_enrollment、qa_only_adapter_binding、current_a74、unfrozen_extensions、claims。

| 记录 | PRELIMINARY | FINAL 尚不满足时 | FINAL 全部满足 |
|---|---|---|---|
| delivery_stage/status | STAGE1_TENTATIVE_EXACT_MANIFEST / DELIVERED_FOR_QA_PRELIMINARY_PREFLIGHT | FINAL_POST_STAGE2_EXACT_BUILD_MANIFEST / DELIVERED_FOR_QA_FINAL_PREFLIGHT | 同左，且 addendum 真值匹配 |
| preflight_phase | STAGE1_PRELIMINARY_ABI_PREFLIGHT | STAGE3_FINAL_READY_BOUND_PREFLIGHT | 同左 |
| status | PRELIMINARY_ABI_ONLY | PREFLIGHT_BLOCKED 或 PREFLIGHT_FAIL | FINAL_READY_BOUND |
| readiness_status | NOT_READY | NOT_READY | FINAL_READY_BOUND |
| execution_ready / a74_execution_allowed | false / false | false / false | true / true |
| actor_enrollment_status | NOT_ENROLLED_STAGE1_PRELIMINARY | NOT_ENROLLED_OR_INVALID 或门禁拒绝 | VERIFIED_STAGE2_ENROLLED_FINAL_BUILD |
| stage2_actor_enrollment | null | null 或不接受的不完整 summary | 完整 summary，与 addendum/registry/final build 一致 |
| qa_only_adapter_binding.status | 必须 NOT_BOUND、adapter_spec=null | NOT_BOUND 或未通过静态审查即不能 BOUND | BOUND，adapter_spec 指向 QA-only real-subprocess adapter |
| current_a74 | PASS 0 / FAIL 0 / NOT_RUN 74 / BLOCKED 0 | 同左 | 同左；preflight 不执行 A74 |

PRELIMINARY 阶段不得传 addendum_path 或 adapter_spec，不能有 PASS 的 QA_ADAPTER_BINDING check，不能叫 READY_FOR_A_ONLY、READY、FINAL_READY_BOUND 或 BOUND。final 缺 addendum、registry/compiled pin 证明、最终 exact identity、静态 ABI/无注入/local evidence exclusion 或 adapter 时只能阻断；不能把“结构检查通过”写成 final ready。

12 个 check ID 已固定为 FREEZE_OBJECT_AND_TAG_IDENTITY、CANDIDATE_IDENTITY_BRANCH_CLEAN、ANCESTRY_AND_NO_CFC_ABSORPTION、FROZEN_BLOB_IDENTITY、DELTA_FILE_LIST_AND_DIFF、ARCHIVE_REPRODUCTION_TAR_ZIP、MEMBER_HASHES_AND_SAFE_UNPACK、ABI_SIGNATURE_AND_ENTRY_SURFACE、PRODUCTION_INJECTION_BOUNDARY_AND_NO_B_C_ENTRY、LOCAL_EVIDENCE_AND_TEST_ONLY_IMPORT_EXCLUSION、QA_ADAPTER_BINDING、A74_NOT_RUN_AT_PREFLIGHT。final 要十二项全部 PASS。PRELIMINARY 的 ABI/无注入通常是 preliminary static review，不等于 Stage3 PASS。

当前 A74 是 PASS=0、FAIL=0、NOT_RUN=74、BLOCKED=0；Owner 总表 93 项中 B14 deferred/not-run、C5 unavailable，未测 19；无 candidate ready、无 FINAL_READY_BOUND、无 adapter BOUND。不要把它表述成 74/0 已通过。

### 5.2 谁可写、谁可签、哪些记录必须重算

Manifest 只能由 RUNTIME_WORKER 或 LEAD_PROXY_FOR_RUNTIME_WORKER 提交，内容限于 candidate identity、ABI、限制和 delivery inventory，不能自报 QA PASS/ready。PRELIMINARY/FINAL preflight 由 QA 独立生成；Architecture 确认 corrected freeze 和三阶段裁定，Architecture+QA 共同 ratify Stage2 addendum。Owner/trust admin 提供 registry、pin 注入和部署证据；QA 提供 PoP、adapter 和最终 preflight。稳定 ABI 由 runtime 声明，QA 不替候选创造入口。

当前 preflight schema 没有 cryptographic signature 字段。因此签核必须保持为 schema 外部的签名 envelope/ratified addendum/QA evidence，不往 closed preflight object 添加 sig 字段。reviewer_role、ratifying_parties、status 和 raw record SHA 是内容证据，不自动等于密码学签名。若 QA 要机器强制签名，需正式 schema/verifier 修订。

QA 验证至少重算：manifest 文件 bytes/SHA、Git commit/tree/ancestry/frozen blobs/diff、三归档重建和 member hash、wheel/import closure、final build identity、final manifest core SHA、addendum 原始 bytes SHA、registry raw canonical bytes/length/SHA/ID、实际 compiled pin 是否等于从最终构建重算的值、各阶段 identifier 是否 exact equal。不得相信候选或 addendum 自己写的 raw SHA、archive SHA 或 identity=true。

### 5.3 QA 当前 enrollment schema 的具体不足

| 当前字段 | 缺口 | 最小规则 |
|---|---|---|
| task_anchor / qa_registry_entry.task_anchor | 正则 ^task_[0-9a-f]{16,64}$ 比冻结格式宽 | 统一为 ^task_[0-9a-f]{8,32}$，同一记录所有 task 必须相等。 |
| allowed_authorization_source | 任意 1..300 字符串 | 改成 Q1 允许的 QA source 枚举，并与 anchor kind/record type/role 做条件约束。 |
| anchor_assignment | 只有 anchor_id、anchor_binding_digest、allowed_actor_kind、lifecycle；没有 anchor_kind、source、backup kind、registry ID/hash | 至少一个 QA ISSUER 与所需 BACKUP_SOURCE siblings；全部带完整字段和唯一性。 |
| actor_binding_digest_generation | 任意 1..3000 字 | 机器校验 v2 domain、精确 tuple schema、canonical bytes 和重新计算的 digest；文本说明只能作附件。 |
| actor_binding_digest_proof | proof_kind/verifier_ref 任意字符串；唯一实质要求是 VERIFIED | Owner completion signature、QA PoP signature、nonce、key IDs、signed raw SHA；verifier 重验，不接受字符串 VERIFIED。 |
| qa_registry_entry | 只有抽象 entry SHA/status/task/source；没有 config root、path、raw length/SHA/ID、all sibling digest | 绑定整个 raw registry 和 entry index/ID；entry_sha 不能代替 raw pin。 |
| anchor lifecycle | 只给日期格式和 status ACTIVE，没有严格 UTC/6 位小数/时间关系验证的完整冻结语义 | 与 trust_time_policy 一致，窗口必须包住记录/build，不得以 expired anchor 入网。 |
| compiled_pin | 只有 compiled_pin_sha256 和字段字符串 injection point | 给出 pin 文件 canonical bytes 及五字段值，核验它进入 final candidate tree/wheel/archive。 |
| revocation_rotation_policy | 方法为自由文本，只有布尔值和 policy hash | 绑定新 enrollment/key/anchor、旧 RETIRED、新 registry/build、离线旧构建清理；policy hash 应指向可执行的 closed policy。 |
| final manifest binding | 哈希规则清楚，但 gate 只信 addendum 中的值 | QA 独立重算 core；final manifest 不匹配即 POST_STAGE2_* 错误。 |

在此 schema 收紧并由 QA validator 实现前，可把上述内容作为版本化 companion addendum 发布并人工/独立验证，同时继续用现有 delivery/preflight schema 记录阶段；不得把“通过了宽松 schema”宣传为入网证明，也不得伪造额外字段塞进 closed QA record。更稳妥的是 QA 发布 enrollment schema 1.1 及 selftest，再由 Architecture+QA 批准该版本。

## 6. Runtime 68e 的现状和实现清单

### 6.1 当前状态

| 领域 | 68e 实际状态 | 对 QA 的影响 |
|---|---|---|
| deployment pin | m7_deployment.py 固定一个 registry UUID 11111111-1111-4111-8111-111111111111、836 bytes、SHA f9bd9024066eaaccf51597d8e9dd58951862ae9ce83d7acf54ea4d746c93d198、owner SID-derived binding 9d18ea57...、一个 anchor UUID；validate 只接受该匹配。 | CURRENT_OWNER_READINESS_ONLY，不含 QA entry/credential/task。没有五字段完整 pin 的 deployment_binding_digest。 |
| registry generator | prepare_trust_deployment.py 用当前 SID 算不可冻结的 v1 binding，configured_by=STATE_ROOT_OWNER，固定日期/source digest，只写一个 owner local ISSUER，写入 AdbFlow/trust-config。 | 不可扩展为 caller 注入 actor；需要受保护 trust-admin provisioner 和 immutable generations。 |
| generic QA trust code | m7_trust.py 有 QA source/task/anchor 字符串比较，但 validate_authorization、_configured_anchor、validate_backup_evidence、consume_subject、trust_context_from_raw 在入口即主动 raise。 | 不能把这些死分支计为 QA support，不能通过取消 raise 就完成安全接入，仍需真实 context 和 caller boundary。 |
| provision | _actor_binding 取当前 SID，_trusted_anchor 只匹配 STATE_ROOT_OWNER/local/null task，_evidence 写死 owner；ProtectedVirginKeyProvisioning 每次 load 单 pin。 | 未实现 QA_TASK_OPERATOR_AUTHORIZED_HARNESS 的 task-bound virgin/provisional/recovery。 |
| bootstrap/native/migration/clearance | m7_bootstrap._actor 返回 COMPILED_ACTOR_BINDING；m7_migration_r2._local_auth 可内部生成 owner evidence；native ordinary cleanup 使用 _owner_binding/CURRENT_USER_ACL_HANDLE；多处检查 entries[0]。 | bootstrap/migration/recovery/cleanup 都无法由 QA actor 在同一套规则下运行；entries[0] 会在多 sibling registry 上误选或误拒。 |
| backup/consumption | m7_consumption_r2._expected 在内部构造 migration_backup_evidence，issuer/actor/backup source 都写 compiled owner binding，issuer_anchor_id 和 backup_source_anchor_id 都写唯一 owner anchor；prepare_migration 随后写 approvals。 | 这是 owner 本地实现，不是独立 backup issuer/source 证据。QA 路径不得把同 actor 自动生成 evidence 当自证；需真正的 role-separated backup credential/anchor 和不可伪造 source evidence。 |
| delivery/QA status | runtime-candidate-6dea-report.md 明确 PARTIAL/owner-only/QA actor NOT implemented；build_delivery_draft.py 的 draft_kind=NOT_DELIVERABLE 并列出 QA actor pending。 | 当前不是 Stage1 schema-valid delivery，更不是 final exact candidate；A74 禁止。 |

### 6.2 给 Runtime worker 的最小实现清单

1. **集中做一个内部 actor context。** 不导出、不接受 caller 传入、不放进普通 CLI/environment/config override。其至少包含 actor_kind、enrollment_id、actor_binding_digest、qa_harness_ref、authorization_source、OS principal SID、credential/service identity、live anchor_id、registry ID/raw SHA、state-root binding、installation binding、current epoch state/pin/revoked、operation scope、observed time。Owner 和 QA 是同一内部类型的不同受保护来源，不能用 proof 里的 self-described 字段填它。
2. **从真实边界推导，而不是从请求读。** 在独占 device/provisioning lock 内，以 root-confined/no-follow/live-ACL/identity recheck 打开固定 config root、registry、state root、installation key/commitment 和 epoch ledger。QA 必须运行在已登记的专用 Windows SID 或受保护 QA 服务身份下，且当前 state root 是 enrollment 绑定的一次性任务 root；production/runtime 没有 TEST_CONFIG_ROOT/env 选择器。owner 则从实际 SID/ACL 得出 owner context。SID 不同、root lease 不同、nonce/task 阴影、第二 root、stale/revoked epoch 均拒绝。
3. **把 QA enrollment 变成受保护资源。** 在固定 config root 内由 Owner/trust admin provisioner 写入 registry generation 和相应只读 enrollment metadata；QA 私钥由专用 principal/CNG/服务保管，不进 state root、wheel、日志、stdout 或 adapter 源码。runtime 只读必要的公钥/ID/SID 绑定；服务边界以实际 peer token 或同受保护运行时身份证明，不接受 caller 自称 task。
4. **重写 registry loader 为多 entry。** 删除 entries[0] 语义；验证全 sibling closed schema、anchor ID 全局唯一、非零 digest、source/time/kind/source/task/backup-kind 合法、目标 role 精确匹配且唯一。compiled pin 应在内部由生成源码加载并与 live raw ID/bytes/SHA/path/root/deployment binding 比对；不得把 hash/path/registry 作为公共参数。loader 两边不达到 live pin 就零状态失败。
5. **统一所有入口。** ProtectedVirginKeyProvisioning 的 virgin/initial/recover；KeyFreeBootstrapDisposition 的 forward/resume/rollback；NativePairStore create/arm/update/ordinary cleanup；AuthorizedLegacyMigrationR2 prepare/resume/rollback；ProtectedConsumption 的 evidence/consume；所有 recovery entry 都调用同一 resolver。QA ordinary cleanup 必须是 TASK_BOUND_FAKE_ROOT_ACL_HANDLE + explicit local confirmation；recovery 必须 same authoring actor/task/anchor/registry。任何入口不能为 QA 写死 owner source 或把 task 留 null。
6. **业务输入保持封闭。** 现有 virgin request 已给出可复用模式：只接 request_id/action/confirmation/受保护 journal pin/必要业务 raw subject；拒绝 raw K、user path、actor_kind、task_anchor、anchor_id、binding/registry digest、expected hash、policy authority、callback。其他 protected API 的稳定入口、signature、closed input/output schema、exception、exit codes 必须写进 Stage1 ABI；没有冻结完整公共结果前不得假冒普通 14 操作 envelope。建议 companion result 只返回 state/reason/exit、request/journal ID、write/transition/verified 和必要的安全绑定；不含 key、目标敏感数据或内部可伪造 capability。完整 protected result 是 Item249 已标的新外延，不能声称由 6dea 自动满足。
7. **不再内部自证 backup source。** migration_backup_evidence 由有权的 issuer 针对真实 backup source 生成/验证，issuer 与 source anchor/key/principal 分离；同一 runtime 不能在需要独立 source 时临时造一份 VERIFIED_DURABLE_BACKUP_MATCH 再自称可信。QA durable-backup fixture 只能按明确的测试资产边界创建，仍要由受保护 source context 签发并受 exact anchor/time/subject raw/consumption 约束。
8. **把绑定写入全部 journal、receipt、ledger。** 每个新 revision 从同一 context 写 actor_kind、digest、task、source、anchor、root/installation、epoch、operation；续跑时重读旧记录并逐字段相等。记录格式按各自 frozen schema 做 closed validation，不把 extra key 塞进旧记录。普通 cleanup 不复用 recovery evidence；恢复路径不自动把 ordinary 提升成 recovery。
9. **消费和恢复严格单调。** auth/trust-consumption/<subject-id>.json create-if-absent/append-only；同 journal 同主体可幂等，跨 actor/task/root/epoch/registry/source/journal 或 rollback 后重放拒绝；旧 pin/旧 generation/旧 credential 不释放 consumption。轮换后的新 actor 不接管旧 journal。锁持有顺序和崩溃阶段符合各自 schema，不能用 caller-supplied pin 代替实际提交字节。
10. **保留生产/测试隔离。** QA-only external kill 由 adapter 从 OS 外部执行，候选不增加 fault/cutpoint/kill-after-N/seam/env 开关。recovery_child、test-only CONFIG_ROOT、fixture principal/key/registry 不进生产 wheel/import closure或 QA final entry。真实 QA principal/registry 是部署资源，不是编译出的测试开关。
11. **把 pin 产生放在可信构建。** Trust-admin provisioner 发布 registry bytes；可信构建读取并在最终源码生成 pin；同一 pipeline 重算 raw ID/hash/length/canonical/all siblings，把 pin 写入最终 commit 和三归档。任何构建后再替换 pin 的做法都触发新 exact build，不得静默覆盖。
12. **完成真实 OS/进程证据。** 至少证明 QA SID 与 owner SID 不同（或受保护服务的 peer identity）、私钥不可导出、同 SID普通进程不能调用 QA context、跨 root/epoch/registry 拒绝、ACL/ADS/reparse/hardlink 原生失败，且 protected public surface 无 actor override。仅静态 fake-root oracle 不计真实 boundary 通过。
## 7. 哪些现在可发布，哪些必须新增资源或正式修订

| 分类 | 可立即处理的内容 | 边界 |
|---|---|---|
| Architecture+QA 现在可联合发布，不改 6dea | 采用附录 A：在 6dea 已有字段/枚举内收紧 QA source/task/window/all-siblings 规则；定义 actor v2、backup-source、source-binding、deployment-binding 公式；规定 Owner/trust admin 生成、QA PoP、registry generation 和固定构建时点；规定 Stage1/Stage3 用法、旧记录不可跨 build 复用、runtime 清单和测试。 | 这是 6dea 明确要求的新联合规则，不能声称 6dea 已包含 enrollment 算法。发布后若代码/schema 未实现，只能得到未满足，不能计 PASS。 |
| Owner/QA 必须提供的资源、凭据和角色 | 专用/一次性 QA Windows principal 与其 profile/VM；不能导出的 CNG key 和独立 Owner trust-admin key；单独受保护 config root；enrollment/POA ceremony；可信 registry writer；可信构建读取 pin；恢复/销毁/保留程序；真实 Windows 负例环境。 | 没有这些，只能用 fake-root fixture。fixture D2、同 SID普通进程、普通文件 secret 或 candidate 自签不能替代。 |
| QA 合同/验证器应正式更新 | runtime_actor_enrollment.schema.json 收紧到 1.1；item249_gate.py 重验算法、枚举、registry raw bytes、五字段 pin、final build/archives 和真实签名证据；selftest 增加下列负例。必要时为 provisioning-only API 之外的其他 protected entries 发布版本化 closed request/result ABI。 | 当前 QA schema 的阶段骨架可继续使用；不改其现有 closed preflight 结构时，应把更严格规则/签名作为外部 companion evidence 明示，不能偷塞字段。 |
| 只有需要新能力时才改冻结 6dea 或改其 version | 新 registry record_type/额外字段（例如每 entry key ID、generation 链、REVOKED 状态）、在线撤销、无重编译动态入网、跨 actor 接管旧 journal、把测试 seam 升为生产入口、增加公共 envelope 或新操作。 | 本报告最小路线不需要修改 6dea；改 6dea 会改 corrected authority/tree，不属于本项联合 addendum。 |

补协议算法和更严 QA 使用条件是允许的 joint addendum；修改 6dea 现有 enum/required/closed schema 才是正式冻结修订，必须由对应 Owner/Architecture 权限重新确立 authority，不能用本报告或 worker 改文件。

## 8. 主要风险与最小测试矩阵

| 风险 | 必须保持的安全行为 |
|---|---|
| key 遗失或 QA 中途退出 | enrollment 不可从新 SID/key 自动重建；旧 journal 只能原 actor 恢复。凭据应纳入 HSM/非导出备份和托管政策；若无法恢复，保持 fail-closed 并保留证据，不能生成替代 actor 或释放 consumption。 |
| 盗用、轮换、撤销 | 新 enrollment/key/anchor/window，旧 entry RETIRED，新 registry/build，禁用旧 principal，隔离旧 build/config。离线旧副本无法被新 build 加密撤销，必须靠 OS 和部署回收；需要在线撤销时另立契约。 |
| replay | task/actor/root/installation/epoch/source/operation 全绑定；consumption append-only；旧 addendum/preflight/adapter 对任何 rebuild 失效；signed enrollment nonce/challenge single-use。 |
| 同用户混淆/self-attestation | 单靠同 SID、候选计算的公开 hash、runtime 自己的 VERIFIED 字符串或 adapter 自报均不形成独立 actor。采用专用 SID/受保护服务、Owner 写 registry、QA PoP、独立 QA gate。 |
| 跨 root/安装/任务/构建 | root/installation 单独从 live handle/K 推导；一次性 QA root 与 enrollment 绑定；不把 actor tuple 做成可移植的 root 授权；一个 active QA enrollment/task 对一个部署。 |
| old anchor、过期窗口和时钟 | 严格 RFC3339 UTC microsecond，边界半开；RETIRED/过期/未来均拒。未知或明显不可信的时钟走 fail-closed，不能拿文件时间替代。 |
| registry sibling、替换、降级 | 全 siblings closed validation；exact ID/raw SHA/canonical pin；新旧 build 不接受对方 registry。动态 versioning 若引入，需要 monotonic anti-downgrade，不能只验签名的新文件。 |
| task 重用 | 一个 task 只属一个 enrollment；退休后不复用给其他 actor。相同 enrollment 的新 build仍须新 addendum/preflight，不能用旧 hash 继承 QA 结论。 |
| issuer/source 混用 | QA ISSUER 与 BACKUP_SOURCE 使用不同 anchor/key/role；证据分别比 issuer_binding_digest 与 backup_source_binding_digest；同 anchor 自证拒绝。 |
| adapter 伪作 actor 或污染构建 | Adapter 是 QA-only Stage3 外部代码，候选不提供源码/hash；它只以真实 subprocess 调用稳定 ABI，不注入 fault/config root/actor fields；adapter binding 不跨 build。 |
| pin 构建不确定性 | pin 生成源码进最终 commit，归档从该 commit 重建；轮子 metadata/时间戳/生成物若改变 inventory 就是新 build。QA 不信自报 hash。 |

最小测试矩阵（每条都应由 QA 独立 oracle/真实 protected handle 证据验证，不以候选自测代替）：

| 编号 | 场景 | 预期 |
|---|---|---|
| T01 | 正例：独立 registry 同时含 owner ISSUER、QA ordinary ISSUER、QA backup ISSUER、QA BACKUP_SOURCE、一个 RETIRED audit entry；全部 sibling 合法且 pin exact。 | registry 加载成功；内部 QA context 只选一个正确 QA role，owner 请求不漂移成 QA。 |
| T02 | 独立实现用固定 tuple 重算 actor v2；正向 proof 使用 Owner completion signature 和 QA PoP。 | digest 字节完全一致；篡改 enrollment/SID/key/task/source/window/任何签名 byte 均拒。 |
| T03 | caller/raw request 增加 actor_kind、task、anchor、digest、registry、pin、expected hash、policy 或 callback；candidate 计算正确公开 digest。 | closed request 拒绝，零状态/零返回 capability；candidate 自算不获得授权。 |
| T04 | fixture D2/测试 SID/key/domain、Owner 自己伪造的 QA 记录、只有 text VERIFIED。 | production v2/registry/compiled pin 拒绝；只能在其 TEST_ONLY fixture 中失败或成功，不能计最终 QA。 |
| T05 | task 缺前缀、uppercase、7/33 hex、owner 带 task、QA null task、两个角色 task 不一致。 | 逐 schema/source 拒绝，任一 sibling 错也阻断当前选择。 |
| T06 | 错 actor/source、ISSUER 与 BACKUP_SOURCE 互换、backup kind 不符、anchor ID 重复、digest 全零、window 反向、now 恰在 active_until、未来/过期、RETIRED。 | INTERNAL_ERROR/FAIL 或对应 INVALID_REQUEST，动作前零写、零 Popen、零成功摘要。 |
| T07 | raw registry 多/少字段、NaN/重复 JSON key、非 canonical bytes、错误长度/SHA/ID、弱 ACL/错 owner、ADS、hardlink、reparse、root escape、把 registry 放 state root。 | loader/compiled pin 拒绝；不得只校验被选 entry 或先返回部分 digest。 |
| T08 | 同一个 QA SID/key/registry 对第二个 root、另一 K_install、另一 epoch、另一 task/config generation。 | cross-root/installation/epoch/task 均拒；root lease 与 installation binding 不匹配在写前失败。 |
| T09 | 在旧 pin 的 config root 原子换入新 registry；新 build 配旧 registry；尝试动态加 entry 保持二进制/hash。 | 旧/新错配均拒；必须新 registry ID/raw SHA/pin/build/manifest/addendum，旧记录不可复用。 |
| T10 | 旋转/撤销后重放旧 actor、旧 anchor、旧 preflight、旧 adapter；检查旧 binary/config 保留。 | QA/新 build 拒绝旧组合；OS 禁用旧 SID/隔离旧文件。测试记录离线旧副本仍可运行，证明部署回收必需。 |
| T11 | 同一 journal/主体重试一次；换 journal、source、actor、task、root、epoch 或 rollback 后重放 consumption。 | 仅 same-journal exact replay 幂等；其余拒，ledger 永不删除/覆盖/释放。 |
| T12 | QA migration：issuer anchor 与 source anchor 不同，真实 source evidence先存在；再试 runtime 自己用同 owner/QA anchor 造 issuer+source。 | 分离正向通过；同 anchor/自证、source raw/长度/SHA/subject/time 不符拒绝。 |
| T13 | provisioning、bootstrap、native cleanup、migration、resume/rollback 分别以 owner 与 QA context 运行，普通 cleanup 错带 recovery evidence，recovery 角色/task/author换人。 | 每入口同一 resolver/schema；ordinary 不升级 recovery；recovery 只原 author，rotation 不接管旧 journal。 |
| T14 | Stage1 manifest 试图带 addendum/adapter；Stage3缺任一 check；final addendum 后改一个 source/blob、wheel metadata、archive byte 或 manifest。 | Stage1 恒 PRELIMINARY/NOT_READY/NOT_BOUND；Stage3 阻断；任何变化产生 POST_STAGE2_* 失效并要求新 build/addendum/preflight。 |
| T15 | 最终候选无 fault/cutpoint/seam/env/test config；recovery_child/fixture 不进 wheel/import closure/entry；真实外部 QA 进程终止只在允许 A74 两个 case 使用。 | 静态审查通过才可 BIND；任何注入/伪装或越界 tag 阻断，不计 B14/C5/产品。 |

## 附录 A：可直接采用的联合 addendum 文本草案

**标题：AdbFlow M7 v2.1 task-bound QA actor enrollment、compiled pin 与 final adapter binding addendum v1**

**A1. 地位和适用范围。** 本 addendum 由 ARCHITECTURE 与 QA 联合批准，在 corrected authority 6dea75f2 的已冻结 policies/schema 之上补充 QA actor enrollment 的缺失规则；不修改 6dea。它适用于从 Stage1 preliminary delivery 到 Stage3 FINAL_READY_BOUND 的 QA-only 路径、QA 专用一次性 root 及其 protected runtime/journal/evidence/consumption。owner-only compiled pin 仅表示 CURRENT_OWNER_READINESS_ONLY，不是 QA actor 入网，也不满足 Stage2。

**A2. Registry generation。** QA entries 只存在于 independent-current-user-ACL config root 下固定相对文件 trust-anchors.registry.json。每个有意义变更生成新的 immutable generation：新 UUIDv4 registry_id、canonical compact UTF-8 bytes、raw length/SHA 和 packed/signed audit。configured_by 必须在冻结枚举内取 STATE_ROOT_OWNER（Owner 的受保护 trust-admin 流程）；QA 不单方给自己加 entry。文件必须 closed-schema 验证所有 siblings；anchor_id 全局唯一、binding 非零，source、actor、kind、task、backup kind、ACTIVE 与 active_from <= now < active_until 全部匹配。撤销仅以新 generation 中 RETIRED 表示。旧 generation 永久留作 audit-only，不原地编辑、不重新激活。

**A3. QA roles。** AUTHORIZED_QA_HARNESS_OPERATOR 必须有非空 qa_harness_ref，格式严格为 ^task_[0-9a-f]{8,32}$，并等于所有相关 evidence/journal/consumption。普通 local evidence 只允许 QA_TASK_OPERATOR_AUTHORIZED_HARNESS，anchor_kind=ISSUER、backup_source_kind=null。历史 pre-r1 trusted-backup 只允许 QA_TASK_OPERATOR_AUTHORIZED_HARNESS_BACKUP 及对应 ISSUER/BACKUP_SOURCE sibling。migration_backup_evidence 只允许 QA_TASK_OPERATOR_AUTHORIZED_HARNESS_DURABLE_BACKUP 和 QA_HARNESS_AUTHORIZED_DURABLE_BACKUP_FIXTURE，issuer 与 source 使用不同 anchor/key/principal。owner/QA/backup entries 可并存，但一个部署同时只接受一个 active QA enrollment/task；具体 anchor 必须由内部真实 OS/protected context 选择，caller 不提供。

**A4. Binding algorithms。** QA actor_binding_digest 使用本报告 3.2 的 qa_actor_binding.v1 canonical tuple、域字符串 adbflow.authorization.actor_binding.v2 和 0x00 分隔符的 SHA-256。tuple 只含 enrollment_id、actor_kind、qa_harness_ref、os_principal_id、credential_key_id；不含 adapter/candidate/build/archive/source hash。QA ISSUER anchor_binding_digest 等于 actor digest。BACKUP_SOURCE 使用独立 backup-source domain、key/principal、actor digest 和 frozen backup_source_kind。source_binding_digest 与 deployment_binding_digest 使用 3.2 定义；如未采用该定义，字段不得标记为已验证。SHA 只是标识，真实授权同时要求真实 OS/protected handles、已安装 registry 和 compiled pin。

**A5. 生成和 origin proof。** enrollment_id/anchor_id 由 Owner/trust admin 的 OS CSPRNG 分配；QA 专用 principal 的 CNG P-256 公钥生成 credential_key_id；trust admin 计算 actor digest 并写 registry。QA principal 对 tuple hash+new challenge 签名，Owner/trust admin 验证后签 completion；Architecture+QA ratify 精确 record。candidate、runtime caller、adapter 和 fixture 均不能生成正式 registry binding、自报 VERIFIED 或把 TEST_ONLY v2 值带入 production。Principal/key/SID/task/enrollment 任一变化都是新 enrollment；task retired 后不复用给另一 enrollment。

**A6. Build-before-bind。** Stage1 只能产生 PRELIMINARY_ABI_ONLY / NOT_READY / NOT_ENROLLED_STAGE1_PRELIMINARY / adapter NOT_BOUND，且不含 QA adapter 源码/hash。Owner 配置固定 registry 后，可信构建必须验证 raw ID/SHA/schema 并把五字段 compiled pin 写入最终生产源码、wheel/package inventory 和最终归档；随后产生新的 exact final commit/tree/archive/manifest。Architecture+QA addendum 绑定精确 registry、pin、final build identity 和 final manifest core；manifest 再以 addendum raw SHA 绑定 addendum。QA 只在最终 exact build 后编写 QA-only real-subprocess adapter。缺任一绑定不是 ready。Stage2 后任何 source/blob/wheel/archive/manifest/pin/registry/addendum byte change 回退到新 final build/new addendum/new preflight；禁止向既有 pin 动态晚入网。需要 hash 不变时只可另立 versioned signed registry/anti-downgrade 契约。

**A7. Preflight 和记录。** Stage1 与 Stage3 记录使用 QA 当前 delivery/preflight schema 的既有阶段/status/readiness/actor/adapter 字段，不添加伪造字段。final 必须重算 all check IDs、三归档、manifest core、addendum SHA、registry raw 和实际 compiled pin；PRELIMINARY 永不升级成 READY，旧 READY_FOR_A_ONLY 名称不再使用。只有 FINAL_READY_BOUND 才 execution_ready=true、a74_execution_allowed=true；B14/C5 和产品结论永不由该 gate 获得。签名/更强 actor 内容作为可验证 companion evidence；若写入 closed QA record，须先正式修订 schema。

**A8. Protected runtime behavior。** Runtime 必须由实际 OS principal/token、受保护 config/state root handles、installation/key、epoch/revocation、enrollment/task 和 role 内部生成 context；接受业务输入，拒绝 actor/task/anchor/digest/registry/expected identity/policy/callback override。provision、bootstrap、native cleanup、migration、consumption、recovery 使用同一 resolver 和 role 规则，删除 entries[0] 与无条件 owner constants；QA recovery 仅同一原 author/task。Issuer 不能为自己生成独立 backup-source 信任。Consumption append-only，rollback/rotation 不释放；恢复只在原 actor 边界内。测试/fixture/fault seam 不进入 production wheel、闭包或 QA final entry。

**A9. Lifecycle、撤销、保留。** active window 使用 strict RFC3339/UTC microsecond，过期不续用。轮换/撤销产生新 enrollment/key/anchor/window、registry generation/pin/final build；旧 principal 被 OS 禁用，旧 build/config/credential 被隔离，旧 addendum/preflight/adapter 标记 audit-only。历史 journal/audit/consumption 原字节永久保留。离线旧二进制无法由新 build 加密撤销；如契约要求该能力，须新增 online/signed monotonic revocation，不在本 addendum 最小范围。

**A10. 生效条件。** 本 addendum 发布只建立规范。只有 QA enrollment schema/verifier（或独立 companion verifier）通过正负矩阵、Owner/QA 资源实际建立、Runtime 完成 A8、最终对象取得 QA 的 FINAL_READY_BOUND 后，才允许未来 A74；在此之前保持 0 PASS / 74 NOT_RUN。

---

取证完毕。本报告没有执行候选代码、没有运行或修改任何测试、没有写回 QA/main、runtime、6dea、v1、README 或历史报告；唯一写入是本临时报告。