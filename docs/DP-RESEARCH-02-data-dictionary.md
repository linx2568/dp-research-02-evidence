# DP-RESEARCH-02 数据字典

本文件说明 `DP-RESEARCH-02-decisions.csv` 与 `DP-RESEARCH-02-summary.json` 的字段、单位、计算规则及不可用边界。当前 cohort 为空（真实新样本尚未产生），CSV 只有表头；不得把空表解释为 40 条样本已经出现。

## 1. 研究状态

| 字段 | 说明 |
|---|---|
| `study` | 固定 `DP-RESEARCH-02`。 |
| `status` | 当前为 `WAITING_FOR_NEW_COHORT`；T1 后无新数据仍为 `NO_NEW_COHORT`，不足 40 个为 `INSUFFICIENT SAMPLE`，足够为 `READY_FOR_ANALYSIS`。 |
| `baseline_frozen` | DP-RESEARCH-01 的 571 行前缀与 40 条样本哈希已核对，未改变。 |
| `exploratory_label` | 旧 40 条永久标记 `EXPLORATORY / NOT OUT-OF-SAMPLE`。 |
| `live_readiness` | 当前 `INSUFFICIENT SAMPLE`；不是 Live 许可。 |

## 2. Cohort 与时间字段

| 字段 | 单位 | 说明 |
|---|---|---|
| `ledger_row` | 行号 | 原始 JSONL 行号，必须 ≥ 572；不重新编号。 |
| `window_start_utc` / `window_end_utc` | UTC | 由毫秒边界转换。 |
| `signal_ts_utc` | UTC | 策略信号时间。 |
| `time_to_close_ms` | 毫秒 | `window_end_ms - signal_ts_ms`。 |
| `settlement_status` | 字符串 | `settled` / `pending` / `invalid`；当前空 cohort 无值。 |
| `side` | 字符串 | `Up` / `Down`。 |
| `winner` | 字符串 | Gamma 官方赢家；Pending 为 `null`。 |
| `side_correct` | 布尔 | `side == winner`；Pending 不可计算。 |

Cohort 纳入：原始行号 ≥ 572，`T0 <= signal_ts_ms < T1`，slug 与 side 有效；同一 slug 第一条有效记录为主观察，后续列入重复审计，不增加独立样本。Pending、No Match、Unhealthy、Stale 都保留。

## 3. 概率与市场基准字段

| 字段 | 说明 |
|---|---|
| `p_fair` | 账本原始模型概率。源码确认它是**所选 Side**的概率：Up 用 `eval.p_fair_up`，Down 用 `1 - eval.p_fair_up`。 |
| `p_side` | 用于评分的所选 Side 概率；本数据字典固定 `p_side = p_fair`，不对 Down 二次翻转。 |
| `p_fair_bin` | 固定分箱 `[0.50,0.60)`、`[0.60,0.70)`、`[0.70,0.80)`、`[0.80,0.90)`、`[0.90,1.00]`。 |
| `market_bid` / `market_ask` | 信号时刻所选 Side 的真实 bid / ask；当前账本只有 `ask_sig` / `other_ask_sig`，没有 bid，因此空值。 |
| `market_mid` | `(market_bid + market_ask) / 2`，仅 bid/ask 同时有效、0–1、且 bid ≤ ask 时计算；否则 `null`，不以 ask 代替 mid。 |
| `market_residual` | `side_correct - market_mid`；缺 mid 不可计算。 |

**当前限制：** 现有账本没有真实 bid，市场中间价覆盖率按 0 处理；H2 市场基准不可完整评估，需要未来账本新增 `best_bid` / `best_ask` 或等价的 signal-time 双边报价。

## 4. PTB 与门槛字段

| 字段 | 单位 | 说明 |
|---|---|---|
| `official_ptb` | USD | Gamma 官方 `price_to_beat`。 |
| `local_t0` | USD | 本地窗口边界 spot 审计值。 |
| `t0_usd` | USD | 模型实际使用的 causal TWAP baseline。 |
| `ptb_basis_usd` | USD | `official_ptb - local_t0`。 |
| `official_ptb_minus_t0_usd` | USD | `official_ptb - t0_usd`；本轮 H4 重点。 |

两个字段必须分别保留，不能互相替代。当前空 cohort 不产生差值；旧 40 条的差值仅作基线参考，不进入新验证。

## 5. 配对执行字段

| 字段 | 说明 |
|---|---|
| `t250_status` / `t1000_status` | 两条配对轨道的 `filled` / `no_match` / `unhealthy` / `stale`。 |
| `t250_entry_price` / `t1000_entry_price` | 模拟成交价；未成交为空。 |
| `t250_fee_usdc` / `t1000_fee_usdc` | 模拟 taker fee；已通过净份额内嵌，不能二次扣减。 |
| `t250_net_pnl` / `t1000_net_pnl` | 模拟净 PnL；未成交为 0 但状态不是 filled。 |
| `delta_pnl` | `t250_net_pnl - t1000_net_pnl`，仅两条均成交时计算。 |

两条轨道使用同一决策，不是两个独立样本。模拟成交不等于真实成交；未计入 gas、链上结算、builder fee、订单簿冲击、部分成交、排队和真实网络重试。

## 6. 数据质量字段

| 字段 | 当前状态 |
|---|---|
| `book_quality` | 账本没有逐决策 signal-time `book age` / `book_full` / 双边 bid-ask / 深度字段，填 `not_observable`。 |
| `best_bid` / `best_ask` / `bid_sig` | 不存在，市场 mid 不可计算。 |
| `book_age_ms` / `book_full` / `spread` / `depth` | 不存在。 |
| `ws_generation` / `recovery_state` / `disconnect_count` / `watchdog_count` | 不存在于逐决策记录；观察期整体统计不能归因到单笔决策。 |

## 7. 计算口径

- 金额使用 `Decimal`，不使用 `f64` 作为价格或 PnL 真值。
- Wilson 95% 使用标准分数区间；样本量不足时只作描述，不宣称独立同分布。
- 24 小时窗口通常只覆盖 2 个 UTC 日期，独立日期数 < 10，不执行日期块 Bootstrap。
- Pending 不进入已结算胜率分母；No Match 不因未成交从方向分母删除。
- 少于 10 条的概率分箱标记 `small_n`。
- 不根据验证样本搜索阈值、时间区间或过滤规则。
- 所有图表在无新 cohort 时不生成；fixture 生成的图表不得作为真实证据。
