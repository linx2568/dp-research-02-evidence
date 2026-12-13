# DP-RESEARCH-02 — 24H Accelerated Validation 预注册

**状态：** SEALED — 本文件在读取任何 T0 后新决策结果之前写定。  
**研究性质：** 前瞻性、固定窗口、独立样本探索性验证；不是参数寻优，不是 Live 准入授权。  
**主控调整：** 原 14 天观察窗口已被主控明确改为固定 24 小时；本文件以 24 小时为准。

## 1. 标识与隔离

- 旧 DP-RESEARCH-01 的账本第 532–571 行（40 条）永久标记为 **EXPLORATORY / NOT OUT-OF-SAMPLE**。
- 旧 40 条不进入 DP-RESEARCH-02 的任何验证分母、胜率、校准或 PnL 统计。
- DP-RESEARCH-02 只评估 T0 之后新产生、且位于冻结前缀之后的 Post-Gate 决策。
- 旧 40 条的原始记录仅用于基线核对和字段语义核对，不重新计为验证样本。

## 2. 时间基准

- **T0（UTC）：** `2026-12-13T07:03:07Z`
- **T1（UTC）：** `2026-12-14T07:03:07Z`
- 前瞻窗口：**`[T0, T1)`**，固定 24 小时，使用 UTC epoch 毫秒。
- T1 之前不因中途结果提前结束，T1 之后不因结果不理想延长窗口。
- 预注册文件的实际 SHA256 与落盘时间见 `DP-RESEARCH-02-PREREGISTRATION.json`。

## 3. 研究假设

- **H1 方向延续：** 晚窗口顺着信号时刻即期方向产生的 Shadow 决策，在独立新样本中仍有可解释的 Side → Winner 命中率。
- **H2 市场基准：** 模型方向表现在有完整 signal-time bid/ask 时，能否超过同一时刻市场中间价隐含概率；不能只与 50% 随机基线比较。
- **H3 p_fair 校准：** 模型输出概率能否合理反映最终结果。账本中的 `p_fair` 语义已由源码确认为 **所选 Side 的预测概率**，不是固定 P(UP)；因此 `p_side = p_fair`，不做 Down 侧的二次翻转。
- **H4 门槛差异：** `official_ptb - t0_usd` 的连续大小和方向是否与结果存在可重复的描述性关系；只研究连续值，不寻找最佳过滤阈值。
- **H5 成交模拟：** 250 ms 与 1000 ms 两条配对轨道的成交资格、模拟价格、费用和净 PnL 差异能否在新样本中重复；不把模拟成交当作真实成交。

## 4. Cohort 纳入与排除

### 4.1 纳入

原始账本行号 **≥ 572**，且同时满足：

1. `signal_ts_ms >= T0` 且 `signal_ts_ms < T1`；
2. slug 有效，格式为 `btc-updown-5m-<epoch>`；
3. `side` 为 `Up` 或 `Down`；
4. 属于真实 Post-Gate Shadow 决策，不是 fixture、不是 DP-RESEARCH-01 旧样本；
5. 记录可解析，且不是同一 slug 的后续重复决策。

### 4.2 保留但标记

- Pending 决策保留在 cohort 分母，但不进入已结算胜率分母。
- No Match、Unhealthy、Stale 保留在方向分母和成交分母。
- 解析失败、无效 slug、重复 slug 全部保留审计记录，不静默删除。
- 同一 slug 多条记录：按 JSONL 原始追加顺序，第一条有效决策为主观察；后续为 `duplicate_slug` 辅助明细，不计独立样本。不得按 Winner、PnL 或成交状态挑选主记录。

### 4.3 明确排除

- 账本第 1–571 行。
- `signal_ts_ms < T0` 或 `>= T1` 的记录。
- T0 前产生的历史追加样本：可另列为 `UNREGISTERED_HISTORICAL_APPEND`，不进入本轮 cohort。
- 任何 fixture、合成记录或人工补造记录。

## 5. 样本与停止规则

- 固定窗口 24 小时，目标为至少 **40 个唯一有效 5m 窗口**。
- 24 小时结束时不足 40 个：标记 **INSUFFICIENT SAMPLE / UNDERPOWERED**，不拼接旧样本、不延长窗口。
- 24 小时结束时若仍有 Pending：单独报告 Pending 数量，主要已结算分母使用已结算样本数。
- 不作 interim efficacy stop；只允许安全/数据完整性停止：前缀哈希改变、数据源不可验证、解析大面积失败。此类停止必须报告原因。

## 6. 主要评价指标

**Primary endpoint：** `side == winner` 的已结算 Side → Winner 命中率。

必须报告：

- 总 cohort 决策数；
- 唯一有效 slug 数；
- 已结算样本数；
- Pending 数；
- Wins / Losses；
- 命中率；
- 95% Wilson 区间；
- 按 UTC 日期的样本数与命中率；
- 独立 UTC 日期数；
- 日期聚类说明。

24 小时窗口通常只覆盖 2 个 UTC 日期，日期块 Bootstrap 在独立日期数 < 10 时不执行，只报告日期分层描述。不得把普通二项区间解释为完全独立样本。

**市场基准（若完整 bid/ask 存在）：**

- `market_mid = (best_bid + best_ask) / 2`，仅所选 Side 的真实 bid/ask 均存在时计算；
- `realized_outcome = 1 if side == winner else 0`；
- `market_residual = realized_outcome - market_mid`；
- 报告市场 Brier、平均残差、报价覆盖率、缺失报价数。
- 缺 bid 或缺 ask 时 `market_mid = null`，不补造、不以 ask 代替 mid。

## 7. 次要评价指标

### 7.1 p_fair 校准

- 账本 `p_fair` 是所选 Side 的概率，直接作为 `p_side`。
- 计算 Brier Score、Log Loss（概率裁剪到 `[1e-6, 1-1e-6]`）、校准残差和概率分布。
- 概率分箱固定为：`[0.50,0.60)`、`[0.60,0.70)`、`[0.70,0.80)`、`[0.80,0.90)`、`[0.90,1.00]`。
- 少于 10 条的分箱标记 `small_n`，不作强结论。
- 不利用验证样本选择 p_fair 门槛。

### 7.2 门槛与时间

同时保留并分别报告：

- `ptb_basis_usd = official_ptb - local_t0`；
- `official_ptb_minus_t0_usd = official_ptb - t0_usd`（重点）；
- 两者的正负、分布、极端值、与 Side/Winner/p_fair/模拟 PnL 的描述关系；
- `time_to_close_ms = window_end_ms - signal_ts_ms` 的连续分布及结果关系。

### 7.3 配对执行

- 250 ms 与 1000 ms 使用同一决策，不是独立样本。
- 仅计算 `delta_pnl = pnl_250 - pnl_1000` 的配对差。
- 差异拆分为：成交资格不同、共同成交的价格/份额不同、费用不同、其他可确认因素。
- 未成交决策保留在总决策分母；模拟成交不解释为真实成交，不产生实盘延迟推荐。

### 7.4 数据质量与盘口可观察性

逐字段检查并报告是否存在、覆盖率、缺失率、单位和时间口径：

- signal-time book age、book_full、UP/DOWN bid/ask、spread、深度；
- 目标数据帧 freshness、WebSocket generation、recovery、disconnect、watchdog。

逐决策字段缺失时标记 `not_observable`。观察期整体 watchdog/disconnect 计数不得归因到某一笔决策。不得为补字段而修改或重部署生产 Shadow；只允许在报告中提出后续独立变更建议。

## 8. 统计计算与缺失处理

- Wilson 95% 区间使用标准公式；不把区间下限解释为保证收益。
- 日期分层按 `signal_ts_ms` 的 UTC 日期。
- 日期块 Bootstrap 仅在独立 UTC 日期数 ≥ 10 时执行；本轮 24 小时通常不满足，故不执行。
- 缺失值不插补。市场 mid、p_fair 校准、PTB 差值、配对 PnL 分别报告可用覆盖率。
- Pending 不进入已结算胜率分母；No Match 不因未成交而从方向分母删除。
- 无效 bid/ask 不参与市场 mid；语义不明的 p_fair 不得评分。

## 9. 固定参数与禁止修改

- T0、T1、24 小时窗口、40 个唯一窗口目标、Wilson 方法、校准分箱、UTC 日期口径、两条轨道 250/1000 ms 均固定。
- 不修改策略参数、Gate、Core、Live 执行逻辑或生产 Shadow。
- 不搜索 PTB 阈值、p_fair 阈值、time-to-close 最优区间或策略组合。
- 不因亏损样本删除、重排或改变主记录。
- 不将两条模拟轨道相加当独立决策数。
- 不把旧 40 条重算为前瞻验证。

## 10. 工具与产物

- 分析工具：`tools/research-02/research02.py`；所有样本选择、去重、Pending 保留、市场 mid 缺失、p_fair 语义、两种 PTB 差值、双轨配对的确定性测试在 `tools/research-02/test_research02.py`。
- 若使用 Python，统一通过 `tools/safe-python/Invoke-SafePython.ps1` 的 `small` profile 执行。
- 当前状态如无 T0 后真实新样本：`WAITING_FOR_NEW_COHORT`；不生成伪造 PnL、胜率或图表。
- 正式结果在 T1 之后基于本文件规则统一计算；不得提前宣称盈利或 Live 准入。

## 11. 生产与 Git 边界

- 不 SSH 生产 VPS。
- 不读取或修改生产 Shadow 文件。
- 不重启、停止或重部署 `dp-shadow`。
- 不启动 `dp-live`，不改变 Kill Switch，不加载 session key 或交易凭据。
- 不发送真实交易请求。
- 不修改策略、Gate、Core、Live execution 或 Desktop。
- 不执行全仓库格式化；不 add、commit、push 主项目。
