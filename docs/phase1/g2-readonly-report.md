# AdbFlow 阶段 1 G2 首轮只读窗口：BLOCKED 记录

> 本文是 17:00 +08:00 外部设备窗口暂失时的历史记录；17:53 +08:00 后当前设备重新可见的实际 G2 只读结果见 [`g2-readonly-reopened-report.md`](g2-readonly-reopened-report.md)。历史窗口中的旧标识已失效，本文与后续探针均未把它作为目标 serial。

日期：2026-12-28（Asia/Shanghai，UTC+08:00）。冻结候选仍为 `e0adbd6cc47f0650a6bd7e1f2d66eeaaf2f4a2ff`；本轮没有修改生产源码、唯一契约、认证矩阵或 G1 证据。结果不是具体设备/API/OEM 的 G2 PASS 或 FAIL，而是授权设备在外部窗口不可见导致的门禁 `BLOCKED`。

## 实际主机事实

| UTC 时间 | 执行者/入口 | 命令摘要 | rc/结果 | 脱敏观察 |
|---|---|---|---|---|
| 08:59:54Z | 冻结生产 CLI `inventory` | 固定 pin ADB `version` + 主机级 `devices -l`，无 `-s` | rc=0，`PASS/0 INVENTORY_OBSERVED` | `data.items=[]`，本次可见设备 0；`write_dispatched=false` |
| 09:00:23Z | 固定受信传输 + 仅主机白名单解析 | `version` / `devices -l`，无 `-s` | 两项 `exited`、rc=0，解析成功 | 可见设备 count=0，items=[] |
| 09:01:04Z | 协调者独立复核 | 固定 ADB `devices -l` | rc=0 | 清单为空，无其他可见设备 |
| 09:01:16Z | 保存的受限主机复核 | pin 验证后 `version` / `devices -l`，无 `-s` | 两项 `exited`、rc=0，解析成功 | 可见设备 count=0，items=[] |

固定 ADB pin 仍为 ADB 1.0.41 / 37.0.3-16887417，文件 SHA-256 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee`。命令退出 0 只证明主机 ADB 客户端/列举调用完成；`devices -l` 清单为空说明当前没有可连接的 ADB transport，不能解释设备为何离线，也没有把通信失败伪造成目标 PASS。

本地只读门禁核对：09:01:07Z `auth list` rc=0、`AUTHORIZATION_LISTED`、`authorizations=[]`；09:01:08Z `intent list` rc=0、`INTENT_LISTED`、`intents=[]`。默认状态目录在本轮开始时仅有空子目录、文件数 0，没有已有 pending intent 或授权记录需要清理。

## 门禁决定与未运行项

任务规定只有在本次 `devices -l` 明确显示目标 `state=device` 后才允许授权登记和目标探针。本次没有看到任何设备，因此按门禁在首个目标操作前停止：

- 未执行 `auth register` 或 `auth approve-open`；无真实授权元数据生成，也无原始 serial 写入仓内文档、证据或 stdout。
- 未运行任何带 `-s`、`ADB_SERIAL` 或自动选机的目标命令；没有 `get-state`、getprop、wifi、GMS 或 account 探针，没有其他设备替代。
- 未重启/杀死/重连 ADB server，未轮询猜设备，未 root、安装、授权变更、解锁、唤醒、修改设置、点击、截图或录音。
- 产品 `auth list`/`intent list` 仅是本地元数据读取；不构成设备能力或真机支持 PASS。

| G2 项目 | 实际结果 | 原因/证据 |
|---|---|---|
| 固定主机 ADB/生产 inventory | **PASS（仅主机事实）** | pin 与主机调用实际成功，但可见设备 0；不是设备支持声明 |
| 真实授权登记 | **BLOCKED / 未登记** | 本次 inventory 没有 `state=device` 目标；零元数据写入 |
| 冻结产品 `check`、`wifi status`、`google guide` | **NOT_RUN** | 授权登记门禁未过，零目标调用；另仓内认证矩阵为空 |
| 原始只读 get-state/getprop/id/权限/Wi-Fi help/status/GMS/account checkin | **NOT_RUN** | 无可见 transport；不能以 raw probe 替代不存在的设备事实 |
| 真实开放 Wi-Fi apply | **NOT_RUN / BLOCKED 资源缺口** | 无可见授权设备、无明确批准隔离无门户开放 AP、无 G2 写入批准、认证矩阵为空 |
| 真实 WPA2/WPA3 人工只读验证 | **NOT_RUN / MANUAL_REQUIRED 资源缺口** | 无设备、无隔离受保护 AP、无本人在场输入窗口；工具不收集口令 |
| Google 真机静态 guide/verify 观测 | **NOT_RUN / VERIFY_UNAVAILABLE 前置缺口** | 无设备、无 GMS 样机现场证据/专用测试账号窗口；不自动登录 |
| API/OEM/认证组合 | **BLOCKED / UNVERIFIED_COMBO（仓内矩阵为空）** | 本轮没有任何真机字段，不能新增或外推组合 |

## 解除阻塞所需资源

1. 项目经理恢复指定的已授权 USB 目标，使其重新出现在固定 ADB `devices -l` 的 `state=device` 状态，并由协调者再次通知开启只读窗口。恢复后仍先走冻结生产 inventory，而不是直接使用历史 serial 记录。
2. 之后若进入真机只读现场探针，保持本人解锁/USB 稳定与一次本人许可/系统提示窗口；无需向聊天或报告发送 serial、账号或任何秘密。
3. 后续若另行批准真实正例：需明确属于隔离测试、无强制门户的开放 AP；WPA2/WPA3 各自独立的批准隔离 AP 与本人在手机系统 UI 输入窗口；专用 GMS 样机、合规专用测试账号及本人在场登录窗口。当前均未提供，不执行也不扫描公共热点。
4. 仓内认证组合仍为空；真实只读字段先作 G2 适配证据，若产品状态机支持声明有限真机支持或后续开放写入，须由协调者安排独立 QA/认证矩阵流程并形成新候选，不能由本阻塞窗口修改 e0adbd6 放宽。

留给项目经理的最少人工窗口提示（仅设备恢复并获另行通知后适用）：请本人在场解锁手机并保持 USB；需要受保护 Wi-Fi 时，在手机系统设置选择指定隔离测试网络并由本人输入一次，遇验证按正常流程处理，最后只告知工具 completed、cancelled 或异常枚举。Google 情形则在手机系统添加账号入口由本人用专用测试账号完成本人验证/风控处理，明确报告 completed、cancelled、risk_control 或 wrong_account。任何口令、OTP、恢复码、账号地址、页面文本都不发送给机器人、聊天、报告或文件。当前这些人工步骤没有执行。

## 证据与边界

- 冻结生产 inventory 脱敏 envelope：[`evidence/g2-inventory.json`](evidence/g2-inventory.json)。
- 受限主机复核脱敏结果：[`evidence/g2-host-recheck.json`](evidence/g2-host-recheck.json)。
- 本地授权/意图只读输出：[`evidence/g2-auth-list.json`](evidence/g2-auth-list.json)、[`evidence/g2-intent-list.json`](evidence/g2-intent-list.json)。
- 仓内证据只含工具已脱敏 envelope、状态/rc/计数和空列表；没有原始 serial、SSID、BSSID、MAC、IP、账号、口令、OTP、token、Cookie、完整 getprop、Wi-Fi dump 或包全表。
- 本轮未新增、修改或删除授权、锁、意图文件；无真机写入。外部设备窗口恢复后，由协调者另行通知继续 G2 只读登记。
