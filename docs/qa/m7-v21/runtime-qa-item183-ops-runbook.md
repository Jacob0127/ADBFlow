# Item183 runtime QA 资源 Owner/ops runbook（无凭据）

本 runbook 只给 Owner/ops 在明确授权的一次性隔离环境准备/清理资源。QA worker 不执行 elevated 修改；脚本默认 plan-only，只在显式 `-Execute -Confirm...` 时变更新建 QA 资源。任何步骤都不接受、写入、回传或索要密码、token、私钥或生产凭据。

## 1. D-FS-004：隔离 QA Windows 身份与最小 symlink 能力

### A. 仅授予最小 SeCreateSymbolicLinkPrivilege（优先）

1. Owner/ops 创建/指定一个一次性 standard local QA account，不加 Administrators。凭据由 Owner/ops 在 OS 交互中处理，不写入脚本/文件、不发给 QA；Owner/ops 在该身份启动 harness，只返回 sanitized evidence。
2. 在本地安全策略 `Local Policies → User Rights Assignment → Create symbolic links` 只加入该 QA 身份；域机使用同范围受控 GPO。不要授予 admin38 或宽泛用户组。
3. 以隔离身份重新登录/启动 clean token，只读运行 `whoami /priv` 与 `py -3.14 -B qa/m7_v21/resource_audit.py --output artifacts/resource-evidence/<run>/audit.json`。必须看到 privilege=true，symlink probe 仅在 `m7qa-symlink-audit-*` QA 临时根创建/观测 reparse/清理，返回 created=true、reparse=true、probe_cleaned=true；若仍 WinError 1314，保持 `AUTHORIZED_NOT_READY`。
4. 生成无秘密 `resource-config.json`：item=183、未来 candidate 完整 SHA/tree、已存在的 `artifacts/resource-evidence/<run>`、`SYMLINK_ISOLATED_QA.status=RESOURCE_READY`、controller=`SECREATESYMBOLICLINKPRIVILEGE_ISOLATED_QA_IDENTITY`、nonce 与上述 probe。格式以 `resource_config.schema.json` 为准。
5. 新 exact runtime 到达后，该隔离身份运行带 `--resource-config` 的 harness；只有新 adapter 实测 envelope 与 runtime 断言都通过才可 D-FS-004 PASS。现有 cfc adapter 拒绝追加 Item183 profile，保持旧 cfc FAIL 不变。

### B. 只对隔离 QA 用户开启 Developer Mode

Owner/ops 登录独立 QA 账户，在 Settings Developer Mode 开启，或由 Owner 仅在该隔离用户的 `HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\AppModelUnlock\\AllowDevelopmentWithoutDevLicense` 设 1。不要对 admin38 开启。重跑 resource_audit，必须 symlink 实际创建成功；config controller=`WINDOWS_DEVELOPER_MODE_ISOLATED_QA_ACCOUNT`。之后同 A 4–5。

### 清理

隔离身份删除 QA 临时根并确认无 `m7qa-runtime-*`/symlink leftover；Owner/ops 移除临时账户 User Right 或关闭该用户 Developer Mode，并按账户生命周期删除一次性 local account。只记录非秘密 cleanup attestation。

## 2. F-DUR-008 / F-DUR-011：隔离 VM、可丢弃 fault VHDX 与真实故障

### Owner 前置

当前 host HypervisorPresent=false、Hyper-V disabled、vmms/tools 不存在；QA 不开启。Owner 必须提供：A) 获准改造的专用离线 QA host，elevated 安装 Hyper-V/管理工具并重启；或 B) Owner/ops 已运行的外部隔离 VM。VM 内不得有生产盘、真实设备/网络、生产凭据或真实状态根。

Owner 提供 offline QA guest OS VHDX/ISO；guest 预置 Python 3.14、QA harness 与未来 exact candidate archive。Owner/ops 在 guest 控制台/受控任务运行，不向 QA 发密码，只导出非秘密 evidence。VM 无网络 adapter。fault VHDX 是唯一可写满/断电卷；OS/evidence 在另一卷。普通 C/D 目录、Subst、共享生产盘均不合格。

### Hyper-V 参数化准备（Owner/ops elevated）

`qa/m7_v21/ops/Prepare-IsolatedQAVm.ps1` 默认只输出 plan。显式示例（Owner 填专用路径和一次性 nonce）：

```powershell
./qa/m7_v21/ops/Prepare-IsolatedQAVm.ps1 -VmId m7qa-vm-<16hex> -EnvironmentId vmqa-<16hex> -VolumeNonce volqa-<16hex> -VmRoot <dedicated-QA-VM-root> -SourceQaVhdx <Owner-offline-QA-guest.vhdx> -FaultVhdxPath <dedicated-QA-root>/fault-<16hex>.vhdx -EvidenceRoot <QA-artifact-evidence-dir> -Execute -ConfirmOneTimeIsolatedQa
```

第一次不带 `-GuestSetupCompleted` 只创建无网络 VM 与动态 fault VHDX。Owner/ops 在 guest 初始化/格式化专用 fault 卷，在卷根创建 `M7QA-DISPOSABLE-VOLUME-<nonce>.json`（item=183、disposable=true、nonce 匹配），仅装离线 QA 工具，关闭 guest 后，再显式带 `-GuestSetupCompleted` 制作 QA-CLEAN/QA-PRE-FAULT checkpoints。不要把凭据写进 unattend/脚本/evidence。

### 真正 ENOSPC（F-DUR-008）

1. 从 QA-PRE-FAULT 恢复一次性快照；未来 exact candidate 只在 marker 匹配的专用卷运行。`Invoke-GuestEnospc.ps1` 默认 dry-run；Owner/ops 在 guest 显式 `-Execute -ConfirmDisposableQaVolumeOnly` 才检查 marker/nonce，并向该卷写 filler 至真实 NTFS WinError 112/ERROR_DISK_FULL 或 errno 28。无 marker、普通/OS 盘或复用已有 filler 会被拒绝。
2. 未来 adapter 启动 exact candidate 后，在批准 barrier 让 guest 填满同一标记卷；结果写另一 OS/evidence 卷。envelope 必含 candidate/harness/命令/seed/rc、VM/snapshot/volume nonce、真实 fs error/code、free before/after、filler bytes、write_failed、ordinary_directory_mock_used=false、process_kill_substitute_used=false 和清理。
3. 导出证据后 detach fault VHDX、discard snapshot、删除或隔离 VHDX；填满卷不复用于另一候选证明。mock errno、普通目录、进程 kill 均不满足 F-DUR-008。

### 真正硬断电/重启与 storage reorder（F-DUR-011）

1. 从同一 QA-PRE-FAULT/VM/OS/fault VHDX 开始，guest 在 OS 卷记录非秘密 boot_before（GUID/随机启动 ID）。未来 adapter 在 fault 卷 synthetic root 启动 exact candidate，并在批准的持久化窗发出 fault-ready barrier。
2. Owner/ops 显式运行 `qa/m7_v21/ops/Invoke-HardPowerCut.ps1 -Execute -ConfirmRealPowerCutOnly`；Hyper-V 分支实际调用 `Stop-VM -TurnOff -Force`，记录 UTC、State Off，再 `Start-VM` 启动同一 VM/卷/快照并等待 Running/heartbeat。它不是 graceful shutdown/Reset/进程 kill。
3. 重启后记录不同 boot_after、启动次数/ID、文件系统 recovery/dirty 等价观察、候选 journal/实际恢复，证据写 OS/evidence 卷。不同盘/快照恢复或 boot ID 未变均不完整。
4. **存储乱序独立证明**：Stop-VM -TurnOff 是真实硬断电，不自动保证确定性写延迟/乱序。Owner/ops 必须提供获准 storage delay/reorder controller 或一手 one-time attestation（controller ID/version、注入窗、queued/ordered/reordered/acked 观察）。脚本明确不执行 reorder；无该证据 F-DUR-011 仍 BLOCKED/FAIL。
5. envelope 必含 VM/snapshot/volume、hard-power controller/attestation、真实 forced-off 时间/状态、boot_before/after、同日卷重启、文件系统 recovery、reorder controller/attestation/executed/evidence、process kill=false、detach/discard/remove 清理。

### 外部 VM 等价路径

无 Hyper-V 时，Owner 可提供外部隔离 VM/QEMU/禁网 lab，但必须交同一类真实 ENOSPC、硬断电重启同卷、独立 reorder controller attestation、无凭据回传。QA 只接受非秘密 config/envelope，不接受“VM 已准备”文字代替证据。

## 3. 未来 exact candidate 运行与清理

只有 lead 钉死新 signed v2.2/runtime 完整 SHA/tree 后，QA 才把资源绑定到该 exact candidate，使用原有 candidate-root/SHA/tree/temp-root/adapter 参数并增加：

```powershell
--resource-config artifacts/resource-evidence/<run>/resource-config.json --test D-FS-004 --test F-DUR-008 --test F-DUR-011 --output <evidence.json>
```

adapter 必须在实际环境运行后返回与 config/envelope schema 一致的证据。资源 runner 不把 dry-run、mock、普通目录、junction、进程 kill、授权文字或旧 cfc FAIL 算 PASS。临时/卷/VM 清理后确认 `remaining_artifacts_count=0`；只保存 sanitized evidence，任何必要 OS 审计由 Owner/ops 保留，不回传凭据。
