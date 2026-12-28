# 主机固定 ADB 只读事实

日期：2026-12-28（Asia/Shanghai）。本证据只含主机工具版本、固定路径与 pin，不含任何设备原始 serial。

- 命令：`C:\Program Files\Adb\platform-tools\adb.exe version`（结构化主机只读）。
- 退出码：0。
- 工具自报：`Android Debug Bridge version 1.0.41`；`Version 37.0.3-16887417`；运行宿主 `Windows 10.0.19045`。
- 文件大小：8,659,608 bytes。
- SHA-256：`bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee`。
- 生产 inventory 时间：UTC `2026-12-28T08:42:17Z` / Asia/Shanghai `2026-12-28T16:42:17+08:00`；命令通过产品固定 pin 根执行 `version` 与 `devices -l`，rc=0、PASS/0、`HOST_INVENTORY`。
- 该次 inventory 当前可见设备数：0；结果见 `production-inventory.json`。

没有显式 `start-server`、`kill-server`、`restart`、`reconnect`、root、install、pm grant/revoke 或目标 serial 命令。
