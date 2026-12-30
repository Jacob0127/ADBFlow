# AdbFlow runtime QA 资源就绪审计（Item183）

| 项 | 值 |
|---|---|
| 授权 | Owner Item183：ONE_TIME_ISOLATED_QA_RESOURCES |
| 对应矩阵 | D-FS-004 / F-DUR-008 / F-DUR-011 |
| 审计时间 | 2026-12-30，Asia/Shanghai |
| 审计方式 | 只读 token/registry/CIM/service/tool/volume 查询；仅一个 QA 自有 ignored 临时根的 symlink probe，随后删除 |
| 全局修改 | 无；未创建/修改账户、权限、Developer Mode、服务、Hyper-V、卷、VM、网络 |
| 资源结论 | 三项均为 `AUTHORIZED_NOT_READY`；授权成立，资源尚未准备完成 |
| 产品结论 | D-FS-004 / F-DUR-008 / F-DUR-011 仍为 `BLOCKED`；没有 runtime/产品 PASS |

机器证据：`docs/qa/m7-v21/evidence/runtime-qa-resource-readiness.json`。审计命令 `py -3.14 -B qa/m7_v21/resource_audit.py --output docs/qa/m7-v21/evidence/runtime-qa-resource-readiness.json` 实际 rc=0，probe 清理 true，sensitive marker scan 通过。

## 1. 当前 host 与 process token（sanitized）

| 项 | 实际观察 |
|---|---|
| OS | Windows 10 Pro，10.0.19045，64-bit，ProductType=1 |
| Python | 3.14.0 |
| 当前账户 | `admin38` |
| 完整性 | Medium Mandatory Level |
| Administrators | 存在于 token，但 **deny-only**；`elevated_admin_token_observed=false` |
| 当前 privileges | SeShutdown/SeUndock/SeIncreaseWorkingSet/SeTimeZone（均 Disabled）；SeChangeNotify Enabled |
| SeCreateSymbolicLinkPrivilege | **不在当前 token** |
| Developer Mode | HKCU AppModelUnlock key absent；HKLM key present 但 AllowDevelopmentWithoutDevLicense/AllowAllTrustedApps 两值 absent；最终 false |
| Symlink probe | QA 自有 `artifacts/m7qa-symlink-audit-*` 临时根创建 synthetic target/link，`os.symlink` 失败：OSError WinError **1314**、errno 22、rc=1；无 link，随后根删除 |
| 物理资源 | 8 logical processors，约 34.25 GB RAM；CPU i7-6700K 4C/8T，VMMonitorModeExtensions=true，SLAT=true，VirtualizationFirmwareEnabled=false |
| 虚拟化现状 | HypervisorPresent=false；Hyper-V optional features（All/Hypervisor/PowerShell/HypervisorPlatform/VirtualMachinePlatform/DisposableClientVM）均 InstallState=2（disabled）；HvHost Stopped Manual；vmms/vmcompute/vhdsvc 不存在 |
| VM 工具 | Get-VM/New-VM/New-VHD/Mount-VHD/VBoxManage/vmrun/qemu-img/qemu-system-x86_64/vmconnect 均不可用 |
| 可用管理工具 | dism/diskpart/fsutil/icacls/secedit/Subst 与 New-LocalUser/Add-LocalGroupMember cmdlet 存在；存在不等于当前 deny-only token 有权限执行 |
| 本地盘 | 仅普通固定 C/D NTFS；C 293.21GB/free 76.00GB，D 153.32GB/free 79.51GB；未创建或挂载 VHDX |
| quota 只读查询 | `fsutil quota query C:` rc=1；原始输出丢弃，归为未启用或 access denied，不能作为隔离 fault resource |

关键是：当前账户“属于 Administrators”不代表可提升。实际 token 仍是 Medium integrity、Administrators deny-only、无 SeCreateSymbolicLinkPrivilege，且无 SeDebug/SeBackup 等高权项。因此普通运行无法创建 local user、授予 user-right、开启 Developer Mode/Hyper-V 或挂载 VHDX；QA 没有执行 elevated 修改。

## 2. Item183 三 ID 的准确资源状态

| ID | 授权 | 当前资源 | 当前产品状态 | 原因与实际证据 |
|---|---|---|---|---|
| D-FS-004 | `AUTHORIZED_BY_ITEM183` | `AUTHORIZED_NOT_READY` | `BLOCKED` | symlink probe 真实 WinError 1314；未获可用 Developer Mode/最小 privilege |
| F-DUR-008 | `AUTHORIZED_BY_ITEM183` | `AUTHORIZED_NOT_READY` | `BLOCKED` | 无隔离 VM、管理工具、专用可丢弃 VHDX 或真实 ENOSPC controller |
| F-DUR-011 | `AUTHORIZED_BY_ITEM183` | `AUTHORIZED_NOT_READY` | `BLOCKED` | 无隔离 VM/硬断电资源；且无 Owner-approved storage delay/reorder controller attestation |

授权只改变后续运行的行政前提；没有新 exact runtime SHA、实际 symlink/ENOSPC/hard-power/reorder 运行和 envelope，任何一项都不得改 PASS。其它旧 FAIL/BLOCKED 不因 Item183 豁免。

## 3. 当前可落实与不能落实

已可落实（QA-only、不需要 elevated）：

1. 可审计脚本、schema、resource profile、负控、dry-run runbook；不把 dry-run 当资源 RUN。
2. 可在 QA 自有临时根持续重试 symlink probe；只有未来在正确隔离身份下 `created=true / reparse=true / cleaned=true` 才可形成 `RESOURCE_READY` 配置。
3. 可准备未来 exact candidate 的 `--resource-config` 验证与 resource experiment envelope；当前 cfc adapter 会拒绝 Item183 profile，避免改写旧 cfc FAIL。
4. 可准备 Hyper-V/外部 VM 的参数化 Owner/ops 脚本和 guest ENOSPC controller 脚本；脚本不保存/请求凭据，不自动改 host。

当前不能落实：

- 不能在 admin38 deny-only/medium token 下创建独立 local QA user 或授予 SeCreateSymbolicLinkPrivilege。
- 不能由 QA 对当前 host 启用 Developer Mode/Hyper-V 或安装 VM 工具；这些是 Owner/ops elevated、可能需要重启的全局变化。
- 不能把普通 C/D 目录、Subst、mock errno、进程 kill或温和 shutdown 当真实 ENOSPC/断电/乱序。
- 当前 Hyper-V 与管理工具不可用。CPU VMMonitor/SLAT 为 true，但 firmware virtualization/HypervisorPresent false；即使 Owner 选择 Hyper-V，也需 elevated 安装/启用、固件虚拟化与重启确认，不能宣称 ready。

## 4. Harness resource gate 与 selftest

- `resource_profiles.json` 定义三个 profile、允许的真实 controller、必需字段和禁止替代。
- `resource_config.schema.json` 只接受 Item183、one-time、候选完整 SHA/tree、`RESOURCE_READY`、QA evidence root、无凭据结构。
- `resource_config.py` 拒绝 secret-like key、错误 candidate、缺证据根、traversal、duplicate environment、未准备好的 probe、普通目录 ENOSPC、缺 reorder controller/相同 attestation 等。
- `resource_envelope.schema.json` 规定资源实验 envelope；`resource_selftest.py` 的实际 21/21 PASS 仅为 `HARNESS_RESOURCE_SELFTEST`，不是资源/产品 PASS。
- Harness 无 `--resource-config` 时对 D-FS-004/F8/F11 直接返回 `NEEDS_EXPLICIT_ITEM183_RESOURCE_CONFIG_PROFILE`，`runtime_process_invoked=false`；实测 rc=2，3 BLOCKED。
- 提供 wrong candidate/not-prepared-root config 时实测 rc=4，`CANDIDATE_IDENTITY_MISMATCH,EVIDENCE_ROOT_NOT_PREPARED_QA_OWNED_ROOT`，未运行产品进程。
- 未来 exact candidate adapter 必须读取 `context.resource_profile`，执行真实资源实验并返回匹配 envelope；不得在 host ordinary root 伪造。

实际 selftest/dry-run 记录见 `docs/qa/m7-v21/evidence/runtime-qa-resource-prep-checks.json`。PowerShell owner scripts 已只读 AST parse，三份 0 syntax error；仅运行无 `-Execute` 的 plan-only 分支 rc=0，未创建 VM/卷、未填充磁盘、未断电。

## 5. Owner/ops 精确最小清单

完整无凭据步骤见 `docs/qa/m7-v21/runtime-qa-item183-ops-runbook.md`。最小需求为：

- D-FS-004：Owner/ops 创建/指定一个仅用于本次 QA 的独立 standard Windows local account，不授予管理员；仅在该身份启用 Developer Mode **或**仅授予 `SeCreateSymbolicLinkPrivilege`。Owner/ops 在隔离身份中登录运行 harness，不向 QA 发送密码。把非秘密 symlink probe/identity evidence 返回；清理时禁用 Developer Mode/移除 right 并按 Owner 流程删除账户。
- F-DUR-008/011：Owner/ops 提供独立隔离 QA VM，含离线 guest OS/Python 3.14/exact candidate/harness，无生产盘/网络/凭据；附唯一标记的可丢弃 fault VHDX。ENOSPC 在该卷上真实写满并观察 filesystem error；断电用 `Stop-VM -TurnOff` 或获准外部硬断电、重启同一快照/卷并验证 boot ID/恢复状态。另需 Owner-approved storage delay/reorder controller 的独立 one-time attestation；Hyper-V 硬断电本身不等于确定性存储乱序证据。
- 只返回非秘密 environment/vm/snapshot/volume/controller IDs、证据根 label 与 attestation；绝不返回密码/token/私钥/凭据。
