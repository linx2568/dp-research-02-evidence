# DP-RESEARCH-02 — Live Readiness 审查

**结论：INSUFFICIENT SAMPLE**  
**不是 GO FOR SEPARATE LIVE CANARY REVIEW。** 本文件不构成任何真实交易授权。

## 1. 独立样本支持

当前 T0 后新 cohort 为 **0 条**，唯一有效窗口 0。DP-RESEARCH-01 的旧 40 条是 `EXPLORATORY / NOT OUT-OF-SAMPLE`，不能充当独立支持。没有 Side → Winner 命中率、市场基准、p_fair 校准、PTB 关系或双轨配对结果可用于 Live 判断。

## 2. 模拟成交与真实执行差距

当前没有任何新模拟成交。按既有口径，模拟 PnL 只覆盖：

- 平台 taker fee（通过净份额扣除）；
- 模拟成交价相对信号 ask 的滑点；
- 固定 1 USDC 模拟注额与 Gamma 结算支付。

未覆盖：真实订单簿冲击、部分成交、排队失败、fill-or-kill 拒绝、链上结算费、gas、builder fee、真实网络重试和账户余额变化。模拟成交不能解释为真实成交。

## 3. 数据质量与连接风险

现有逐决策账本没有：

- signal-time `best_bid` / `best_ask`；
- `book_age_ms` / `book_full` / `spread` / `depth`；
- `ws_generation` / `recovery_state`；
- 单笔对应的 `disconnect_count` / `watchdog_count`。

因此市场 mid、盘口质量和连接恢复状态不能在决策层面验证。DP-LIVE-10C 观察期整体的 84 次 watchdog、142 次 disconnect 等统计不能归因到单笔决策。当前账本也不足以证明普通 closure 后目标帧已逐次恢复。

## 4. 风险参数定义

本地代码定义了硬上限（`crates/core/src/execution/risk.rs:55-69`）：

| 参数 | 代码硬上限 |
|---|---:|
| 单笔最大 stake | 500 USDC |
| 每日最大亏损 | 5,000 USDC |
| 最大 open positions | 25 |
| 每小时最大订单 | 120 |
| 最大滑点 | 40 ticks |
| 最大 book stale | 30,000 ms |
| 最大 signal age | 5,000 ms |
| 最大总敞口 | 5,000 USDC |

这些是代码级上限，不是生产环境当前实际配置；本轮没有读取生产 env，也没有验证部署值。不能据此声称生产风险参数已经生效。

## 5. Kill Switch 与异常停止

`crates/core/src/execution/kill_switch.rs` 的代码级设计包括：engaged 状态重启后保留；损坏或截断的 kill 文件按 engaged 处理，不按 disengaged；engage/disengage 写入 actor、reason、时间审计日志。  
但本轮没有在真实生产环境执行 engage/disengage 验证，也没有读取生产 kill 状态。**Kill Switch 的代码级机制可见，生产状态未验证。**

## 6. 回滚与部署

仓库文档描述了服务器二进制保留 `.prev` 回滚副本和 unit 重启流程；本轮没有登录生产、没有部署、没有验证实际回滚。**回滚方案存在文档级描述，未在真实环境执行验证。**

## 7. 结论

| 审查项 | 结果 |
|---|---|
| 独立新样本 | 无（0 条） |
| 模拟/真实执行差距 | 未验证 |
| 市场 mid / 盘口质量 | 不可观察 |
| 连接恢复逐笔证据 | 不可观察 |
| 风险上限定义 | 代码级存在，生产值未验证 |
| Kill Switch | 代码级机制存在，生产状态未验证 |
| 回滚 | 文档级存在，未执行验证 |

最终结论：**INSUFFICIENT SAMPLE**。在 T1 结束并取得至少 40 个唯一有效窗口前，不具备进入 Live Canary 审查的独立证据。即使未来样本达标，也必须由主控另行明确批准，且 `dp-live` 保持 disabled、Kill Switch 保持 engaged。
