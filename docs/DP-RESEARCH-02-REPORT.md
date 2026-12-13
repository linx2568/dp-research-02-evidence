# DP-RESEARCH-02 — 24H 前瞻性 Shadow 验证阶段报告

**状态：** `WAITING_FOR_NEW_COHORT`  
**T0（UTC）：** `2026-12-13T07:03:07Z`  
**T1（UTC）：** `2026-12-14T07:03:07Z`（固定 24 小时）  
**报告生成：** 2026-12-13T07:05:41Z  
**性质：** 只读、离线、固定预注册的前瞻验证准备；不是 Live 准入。

## 1. 摘要

- DP-RESEARCH-01 的 571 行前缀和旧 40 条样本已核对，哈希与冻结基线一致。
- 旧 40 条永久标记为 `EXPLORATORY / NOT OUT-OF-SAMPLE`，不进入本轮验证分母。
- 预注册已落盘并记录 SHA256；24 小时窗口固定为 `[T0, T1)`。
- 本地可获得的离线账本仍为 571 行，T0 后没有新的真实 Shadow 决策。
- 当前 cohort：**0 条**；唯一有效 slug 0；Pending 0；无效 0；重复 0。
- 因此本轮不能计算 Side → Winner、市场基准、p_fair 校准、PTB 差异或配对 PnL；不得用旧 40 条填充。
- 当前结论：**WAITING_FOR_NEW_COHORT**，不是 `INSUFFICIENT SAMPLE` 的最终判定，因为 24 小时窗口尚未结束。
- Live Readiness：`INSUFFICIENT SAMPLE`，不做 GO 结论。

## 2. 第一阶段：DP-RESEARCH-01 基线冻结

已读取并核对：

- `docs/DP-RESEARCH-01-REPORT.md`
- `docs/DP-RESEARCH-01-decisions.csv`
- `docs/DP-RESEARCH-01-summary.json`
- `docs/DP-RESEARCH-01-data-dictionary.md`
- `docs/DP-RESEARCH-01-MANIFEST.json`

| 检查 | 结果 |
|---|---|
| 账本总行数 | 571 |
| 文件 SHA256 | `275ADE9727336A6F9235E00C45AAFF263764095B3E7C71F7719C9631F4F9B344` |
| Legacy 第 1–531 行前缀 SHA256 | `04F9DF0DEC9B792E2A84F47255A54BFB06A71FF7627CAAD1BB50DB4BFC53C9DC` |
| 前缀是否匹配 10C 冻结版本 | 是 |
| 旧 Post-Gate 第 532–571 行样本文本 SHA256 | `D1158E8CA92331E75093ACDD892099D203F2AA728694E65C1394D49FCFF15D9C` |
| 第 571 行后追加行数 | 0 |
| 旧 40 条标签 | `EXPLORATORY / NOT OUT-OF-SAMPLE` |

DP-RESEARCH-01 只作为对照基准：Side → Winner `35/40`；250 ms 净 PnL `+13.030844`；1000 ms 净 PnL `+11.084007`；`direction_agree=true` `28/32`；`false` `7/8`。这些数字不进入 DP-RESEARCH-02 的新 cohort。

## 3. 第二阶段：正式预注册

预注册文件：`docs/DP-RESEARCH-02-PREREGISTRATION.md`。

| 项目 | 结果 |
|---|---|
| 文件字节数 | 8,579 |
| 文件 SHA256 | `85B101CE2240358168165A0434576CFA9701475E1275550CF9744A3A7AD86FA2` |
| 落盘/哈希记录 UTC | `2026-12-13T07:03:42Z` |
| T0 | `2026-12-13T07:03:07Z` |
| T1 | `2026-12-14T07:03:07Z` |
| 观察窗口 | 固定 24 小时，`[T0, T1)` |
| 目标唯一有效窗口 | 40 |
| 预注册后的修改 | 无 |

预注册固定了 H1–H5、纳入/排除规则、Pending 保留、重复 slug 处理、Wilson 区间、日期聚类、p_fair 分箱、两种 PTB 差值、250/1000 ms 配对、缺失数据规则、停止规则与不可修改阈值。T0 设于实际哈希封存前 35 秒；期间没有读取任何 T0 后新决策，且本地没有新增行。该 35 秒差异不改变样本选择，因为本轮 cohort 为空。

## 4. 第三阶段：离线新 cohort 可用性

本地只找到两个同哈希离线副本，均为 10C 冻结副本：

| 指标 | 结果 |
|---|---|
| 行数 | 571 |
| 字节数 | 733,811 |
| SHA256 | `275ADE9727336A6F9235E00C45AAFF263764095B3E7C71F7719C9631F4F9B344` |
| mtime（CST） | 2026-12-13 04:25:42 |
| 第 571 行后新增 | 0 |
| T0 后新真实决策 | 0 |

本地检索未发现其他 `shadow_trades*.jsonl` 新副本。没有 SSH、没有访问生产 VPS、没有读取生产 Shadow 文件、没有用 fixture 冒充真实结果。

当前 cohort 状态：

| 项目 | 数量 |
|---|---|
| 新 cohort 决策 | 0 |
| 唯一有效 slug | 0 |
| 已结算 | 0 |
| Pending | 0 |
| 无效/解析失败 | 0 |
| 重复 slug | 0 |
| 旧 40 条进入本轮 | 0 |

结论：**WAITING_FOR_NEW_COHORT**。24 小时尚未结束，不能提前宣布 `INSUFFICIENT SAMPLE`；也不能用旧 40 条填充。

## 5. 数据字段覆盖审查

现有账本可提供：

`slug`、`window_start_ms`、`window_end_ms`、`signal_ts_ms`、`side`、`p_fair`、`ask_sig`、`other_ask_sig`、`cap`、`edge`、`t0_usd`、`s_last_usd`、`mu_usd`、`sigma_raw`、`sigma_eff`、`fee_rate`、`settled`、`winner`、`settled_at_ms`、`settlement_source`、`ref_source`、`local_t0`、`local_end_twap`、`official_price_to_beat`、`official_final_price`、`twap_error_usd`、`direction_agree`、`tracks`。

缺失或不可观察：

| 字段/信息 | 状态 | 影响 |
|---|---|---|
| `best_bid` / `best_ask` / `bid_sig` | 不存在 | H2 市场中间价无法计算；`ask_sig` 不能代替 mid |
| `book_age_ms` / `book_full` / `spread` / `depth` | 不存在 | 逐决策盘口质量不可观察 |
| `ws_generation` / `recovery_state` | 不存在 | 无法把连接恢复状态归因到单笔决策 |
| `disconnect_count` / `watchdog_count` | 不存在于逐决策记录 | 只能保留观察期整体描述，不能做单笔归因 |

`p_fair` 语义已由源码确认：`crates/core/src/shadow.rs:4955-4967` 对 Up 使用 `eval.p_fair_up`，对 Down 使用 `1.0 - eval.p_fair_up`；`crates/core/src/strategy_late.rs:1740,1794` 的模型函数返回 `P_fair(Up)`。因此账本 `p_fair` 是**所选 Side 的概率**，本轮 `p_side = p_fair`，不做 Down 侧二次翻转。

## 6. 分析工具与确定性测试

工具：`tools/research-02/research02.py`，测试：`tools/research-02/test_research02.py`。

通过 OPS-02 `small` profile 运行：

```text
python -m unittest discover -s tools/research-02 -v
```

结果：**16 tests, 0 failures, exit 0, peak job 14.76 MiB**。覆盖：

- 571 行前缀哈希；旧行排除；
- T0 前排除、T0 后纳入、T1 边界排除；
- 同 slug 只算一个独立样本；
- Pending 保留但不进胜率分母；
- No Match 保留在方向分母；
- 缺 bid/ask、交叉报价不计算 mid；
- p_fair 语义未知时拒绝评分；
- 两种 PTB 差值不混用；
- 两条轨道不增加独立决策数；
- UTC 日期边界；
- 样本不足与无新 cohort 状态；
- fixture 排除；
- 解析失败保留审计。

未使用 fixture 生成任何“真实研究结果”；测试中的合成记录不写入 `decisions.csv`。

## 7. 当前可交付与不可交付

**可交付：** 基线冻结、预注册、离线可用性检查、字段覆盖、确定性测试、当前状态。

**不可交付（数据不足）：**

- 新样本 Side → Winner 命中率与 Wilson 区间；
- 市场隐含概率基准与 Brier；
- p_fair 校准；
- PTB 两种差值的分布与关系；
- 250/1000 ms 配对 PnL 与差异分解；
- 按日聚类、累计 PnL、回撤图表。

图表**未生成**：当前 cohort 为 0，生成图表只能是 fixture 或旧样本重绘，均不能作为真实前瞻证据。报告中不展示伪造图表。

## 8. Live Readiness

单独文件：`docs/DP-RESEARCH-02-LIVE-READINESS.md`。当前结论为 **INSUFFICIENT SAMPLE**，不是 GO。原因包括：没有新独立样本、没有市场 mid、没有逐决策盘口健康字段、没有真实成交验证，且 24 小时窗口尚未结束。

## 9. 生产与 Git 边界

- 未 SSH 生产 VPS。
- 未读取或修改生产 Shadow 文件。
- 未重启、停止或重新部署 `dp-shadow`。
- 未启动 `dp-live`，未改变 Kill Switch，未加载 session key 或交易凭据。
- 未发送真实交易请求。
- 未修改策略、Gate、Core、Live execution 或 Desktop。
- 未执行全仓库格式化；未 add、commit、push 主项目。
- 主项目现有未提交改动保持不变。

## 10. 下一阶段

T1（`2026-12-14T07:03:07Z`）之后，使用同一预注册文件规则和本地离线新副本统一计算；如果仍无新增真实决策，继续报告 `NO_NEW_COHORT`；如果不足 40 个唯一窗口，报告 `INSUFFICIENT SAMPLE`。不通过生产访问补数据，不拼接旧 40 条，不根据中途结果提前停止。
