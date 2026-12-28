# API37 独立脱敏只读诊断 profile

本目录是从冻结基点 `c48299c58f474eff25f66b1bd66ec9d958b2f40b` 派生的独立研究 profile。它不导入或改写产品状态，不创建生产功能，也不把 Android 17 / API 37 加入阶段 1 生产或认证矩阵。

脚本、固定白名单、内存解析器与合成夹具测试已离线就绪。收到协调者显式 GO 后，本 profile 在 UTC `2026-12-28T10:36:22Z` 至 `10:36:29Z` 完成唯一的真实只读窗口，证据为 `evidence/api37-readonly-20261228T103622Z.json`（终态 `COMPLETED_READ_ONLY_DIAGNOSTIC`）。准备阶段没有执行真实 ADB；GO 后没有自动重试或第二个窗口。

## 文件

- `diagnostic_parser.py`：固定字节上限、控制字符/ANSI/NUL/异常编码丢弃、诊断枚举和只返回安全值或布尔量的解析器。
- `probe.py`：固定 Windows ADB 路径/pin、当前进程独占的 inventory 身份、现有 ACL 只读核验、授权与 pending 核验、canonical OS 独占锁、23 条设备命令以及证据安全扫描。
- `test_offline.py`：只对合成字节运行的自测；不调用 ADB、不写产品状态。
- `FROZEN_REFERENCES.json`：冻结基点、只读参考文件散列和 ADB pin。
- `evidence/`：只有真实 GO 后由 `probe.py` 新建的脱敏 JSON 证据。

## 冻结边界

ADB 路径固定为 `C:/Program Files/Adb/platform-tools/adb.exe`，大小为 8,659,608 字节，SHA-256 为 `bae5ce98846b19caa74a34900850caa8b21d01976932b2ad83baeb5de5651aee`。脚本不接受 `--adb`、serial、状态目录或证据目录覆盖，不查 PATH 选择 ADB，子进程不接收 `PATH`、`ADB_VENDOR_KEYS`、trace 或 server selector 环境变量，并使用固定系统工作目录。

ADB 前先核验本质文件大小与散列。产品 `SecureStateRoot` 初始化会调用 ACL 授权函数，所以研究脚本不实例化它；脚本通过 Win32 只读取得五个既有目录的 DACL，确认生产形态后才继续。授权和 intent 文件采用有大小上限的只读加载，绝不把原始授权记录或待处理 intent 的原始字段写入证据。

canonical 设备 key 仍为 `sha256('adbflow.lock.v1:usb:' + raw serial UTF-8)`；锁仍是该 key 对应 `locks/<key>.lock` 的 Windows `CreateFileW`、零共享、`OPEN_ALWAYS`、`FILE_FLAG_OPEN_REPARSE_POINT` 独占句柄。锁忙立即停止；不等待、不删除、不按 PID/TTL 处理锁。脚本只在授权、pending 和 ACL 核验通过后取得锁，并在活动窗口结束或固定异常路径关闭句柄。

## 固定设备命令

每条命令从新进程顺序执行，显式 `-s` 只用本次 `HOST_DEVICES_INITIAL` 进程在内存中取得的 serial；不信任旧证据、历史 shell 或输入参数。固定超时为 3 秒，stdout/stderr 各 64 KiB 上限；超时只终止本次 ADB 客户端，不终止或重启 ADB server。每条最多一次，不自动重试。

1. `get-state`
2. `shell getprop ro.build.version.sdk`
3. `shell getprop ro.build.version.release`
4. `shell id -u`
5. `shell getenforce`
6. 对固定 basename `cmd`、`wifi`、`pm`、`settings`、`dumpsys`、`getprop`、`id`、`getenforce` 分别执行 `shell command -v BASENAME`
7. `shell cmd wifi help`
8. `shell cmd wifi status`
9. `shell settings get global airplane_mode_on`
10. `shell settings get global http_proxy`
11. `shell settings get global global_http_proxy_host`
12. 分别对 `com.google.android.gms`、`com.google.android.gsf`、`com.android.vending` 执行 `shell pm list packages PACKAGE`
13. `shell dumpsys connectivity`
14. `shell dumpsys account --checkin`

加末尾同形 `devices -l`，一次干净完成窗口通常记录 25 次 ADB 调用：2 次 host inventory 和 23 次设备命令。

## 脱敏规则

输出只在内存中观察。证据只含固定 argv 标签、UTC 时间、pin 确认、masked/opaque 身份、传输状态、rc/固定异常类、stdout/stderr 字节数、耗时桶、输出上限与控制字符标志、固定诊断枚举、解析器版本和安全布尔量/最小枚举。

`cmd wifi status`、connectivity、account checkin 和 proxy 一律不保留 SSID、BSSID、MAC、IP、主机名、账号或地址。empty rc0 的固定包查询只说明没有观察到匹配行，不推断包缺失。固定 basename 仅在 `/system/bin` 或 `/system/xbin` 下归一化；其他非空路径记为 `UNEXPECTED_PATH_DISCARDED` 并停窗口。

真实执行前，最终 JSON 还会扫描 raw serial、MAC/IP/email 和敏感字段赋值；任一命中拒绝写证据。固定异常包括超时、上限、启动失败、采集器错误、底层编码/控制异常、pin/ACL/授权/pending/锁失败及身份改变。

## 离线自测

使用 Python 3.14（满足要求的 Python >= 3.11）和标准库运行：

```powershell
py -3.14 -m unittest discover -s research/api37-readonly -p 'test_offline.py' -v
```

这些测试只证明分类器、解析器、上限和证据防线处理合成字节的行为，不是真实 API37 诊断。

获 GO 后只执行固定入口（没有可调路径、serial 或其他覆盖参数）：

```powershell
py -3.14 research/api37-readonly/probe.py --execute
```

脚本拒绝无 `--execute` 的普通运行。任何异常停止都以固定终态代码写入脱敏证据，随后由研究者逐项更新中文报告；脚本从不输出原始 stdout/stderr。
