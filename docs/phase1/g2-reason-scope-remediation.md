# G2 只读原因边界修复（QA No-Go）

日期：2026-12-28。独立 QA 对真实 G2 只读结果发现：`wifi.status` 与 `google.guide` 在 API37 身份预检越界时输出了 `BLOCKED/UNSUPPORTED_OS`，但 e0 的 `operations_reasons.google.guide` 与 `wifi.status` 都不允许该 reason。冻结契约不可放宽，因此修复在 operation 边界选择已允许原因，不修改 `contract_v1.json`、README、认证矩阵或测试 seam。

## 核对与最窄映射

| 到达同一 `_identity` 越界终点的 operation | e0 允许 `UNSUPPORTED_OS` | e0 允许 `UNVERIFIED_COMBO` | 新输出 |
|---|---|---|---|
| `check` | 是 | 是 | 保持 `BLOCKED/20 UNSUPPORTED_OS` |
| `wifi.status` | 否 | 是 | `BLOCKED/20 UNVERIFIED_COMBO` |
| `google.guide` | 否 | 是 | `BLOCKED/20 UNVERIFIED_COMBO` |
| `wifi.connect` apply（含既有 pending 分支） | 否 | 是 | `BLOCKED/20 UNVERIFIED_COMBO`，不 arm/派发 |
| `wifi.manual` completed | 否 | 是 | `BLOCKED/20 UNVERIFIED_COMBO`，无目标 Wi-Fi 验证 |
| `wifi.recover` 有 pending | 否 | 是 | `BLOCKED/20 UNVERIFIED_COMBO`，pending 保留 |
| `google.verify` completed | 否 | 是 | `BLOCKED/20 UNVERIFIED_COMBO`，无包/账号探测 |

`wifi.manual waiting/cancelled/abnormal`、`google.verify waiting/cancelled/risk_control/wrong_account` 与 `wifi.connect dry-run` 不进入身份预检，语义未变。`_preflight_identity` 只对 `check` 选择 `UNSUPPORTED_OS`，其余进入身份预检的 operation 选择其白名单内的 `UNVERIFIED_COMBO`；每次都调用 `reason_allowed` 守卫。没有在顶层捕获或全局吞掉 `UNSUPPORTED_OS`，没有修改契约原因表。

`UNVERIFIED_COMBO` 在这里表达“该冻结 operation 不能把当前未获认证的 API/OEM 组合视为已验证”，不表示 API37 落入候选池，也不产生认证或支持声明。两个只读 operation 与其余映射路径均保持 `write_dispatched=false`、`observed_transition=false`、`verified=false`、`data={}`、无新增意图/真实秘密。

## 离线回归与结果

新增 `test_state_machines.OutOfRangeIdentityScopeTests.test_api37_out_of_range_identity_reason_is_operation_bounded`：FakeTransport 返回 SDK=37，分别运行 `check`、`wifi.status`、`google.guide`，并审查同一根因的 connect apply、manual completed、recover pending、google verify completed。断言 exit=20、BLOCKED、operation 白名单 reason、零写入/零转移、guide/status data 封闭为空、输出无合成原 SSID/serial、recover pending 未清除、connect 无 mutation。`assert_outcome` 通过契约 validator 再次核对 reason 必须属于每 operation。

最终实跑见 [`evidence/g1-reason-scope-results.md`](evidence/g1-reason-scope-results.md)：unittest 85/85 rc=0、skip=0，compileall rc=0，三个变异体 KILLED。没有再次运行真机产品 operation 或 raw 探针；先前 G2 真机观测证据保留为旧候选历史，等待新 SHA 后由 QA 作 G1 全量和窗口内 G2 只读复验。
