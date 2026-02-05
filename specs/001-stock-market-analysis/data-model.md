# Data Model: A股市场自动分析系统

## 核心实体

### TradingDay (交易日)

| 字段 | 类型 | 描述 |
|------|------|------|
| date | Date | 交易日日期 (YYYY-MM-DD) |
| is_first_after_holiday | bool | 是否节假日后首个交易日 |
| is_monday | bool | 是否周一 |
| special_event | Optional[str] | 特殊事件标记 |

---

### MarketIndex (大盘指数)

| 字段 | 类型 | 描述 |
|------|------|------|
| code | str | 指数代码 (如 000001.SH) |
| name | str | 指数名称 |
| close | float | 收盘价 |
| change_pct | float | 涨跌幅 (%) |
| volume | int | 成交量 |
| turnover | float | 成交额 |
| timestamp | datetime | 数据时间戳 |

---

### StockData (个股数据)

| 字段 | 类型 | 描述 |
|------|------|------|
| code | str | 股票代码 (如 600519.SH) |
| name | str | 股票名称 |
| close | float | 收盘价 |
| open | float | 开盘价 |
| high | float | 最高价 |
| low | float | 最低价 |
| change_pct | float | 涨跌幅 (%) |
| volume | int | 成交量 |
| turnover | float | 成交额 |
| market_cap | float | 市值 |
| is_limit_up | bool | 是否涨停 |
| is_limit_down | bool | 是否跌停 |
| consecutive_days | int | 连板天数 |

---

### StockPool (股票池)

| 字段 | 类型 | 描述 |
|------|------|------|
| id | UUID | 股票池唯一标识 |
| trading_date | Date | 交易日 |
| pool_type | str | 池类型 (day_trade / short_term) |
| stocks | List[StockSuggestion] | 股票列表 |
| total_count | int | 入选股票数量 |

---

### StockSuggestion (股票建议)

| 字段 | 类型 | 描述 |
|------|------|------|
| stock_code | str | 股票代码 |
| stock_name | str | 股票名称 |
| reason | str | 推荐理由 |
| buy_price_min | float | 建议买入价下限 |
| buy_price_max | float | 建议买入价上限 |
| stop_loss | float | 止损价 |
| take_profit | float | 止盈价 |
| position_pct | float | 建议仓位 (%) |
| holding_days | int | 预期持仓天数 |
| risk_level | str | 风险等级 (low/medium/high) |
| success_prob | float | 预估成功率 |

---

### TradeSuggestion (交易建议)

| 字段 | 类型 | 描述 |
|------|------|------|
| stock | StockSuggestion | 股票建议 |
| action | str | 操作方向 (buy/sell/hold) |
| target_date | Date | 目标日期 |
| created_at | datetime | 创建时间 |

---

### DailyReport (每日报告)

| 字段 | 类型 | 描述 |
|------|------|------|
| report_date | Date | 报告日期 |
| target_date | Date | 分析的目标交易日 |
| market_summary | MarketSummary | 大盘概况 |
| up_down_stats | UpDownStats | 涨跌统计 |
| capital_flow | CapitalFlow | 资金流向 |
| hot_sectors | List[HotSector] | 热点板块 |
| day_trade_pool | StockPool | 隔日交易池 |
| short_term_pool | StockPool | 3-5日超短线池 |
| generated_at | datetime | 报告生成时间 |
| previous_review | Optional[HistoryReview] | 历史点评 |

---

### MarketSummary (大盘概况)

| 字段 | 类型 | 描述 |
|------|------|------|
| indices | List[MarketIndex] | 主要指数列表 |
| market_sentiment | str | 市场情绪描述 |
| sentiment_score | float | 情绪评分 (0-100) |

---

### UpDownStats (涨跌统计)

| 字段 | 类型 | 描述 |
|------|------|------|
| total | int | 总股票数 |
| up | int | 上涨家数 |
| down | int | 下跌家数 |
| flat | int | 平盘家数 |
| limit_up | int | 涨停家数 |
| limit_down | int | 跌停家数 |
| up_ratio | float | 上涨比例 |

---

### CapitalFlow (资金流向)

| 字段 | 类型 | 描述 |
|------|------|------|
| net_inflow_main | float | 主力净流入 |
| net_inflow_retail | float | 散户净流入 |
| top_sectors_in | List[SectorFlow] | 流入最多的行业 |
| top_sectors_out | List[SectorFlow] | 流出最多的行业 |

---

### HotSector (热点板块)

| 字段 | 类型 | 描述 |
|------|------|------|
| name | str | 板块名称 |
| change_pct | float | 板块涨跌幅 |
| up_count | int | 上涨股票数 |
| total_count | int | 板块总股票数 |
| net_capital_flow | float | 净资金流入 |

---

### HistoryReview (历史点评)

| 字段 | 类型 | 描述 |
|------|------|------|
| review_date | Date | 点评日期 |
| reviewed_date | Date | 被点评的建议日期 |
| suggestions | List[ReviewItem] | 建议点评列表 |
| total_executed | int | 执行的建议数 |
| total_profit | float | 预估总收益 |
| hit_rate | float | 命中率 |
| summary | str | 点评总结 |

---

### ReviewItem (建议点评)

| 字段 | 类型 | 描述 |
|------|------|------|
| stock_code | str | 股票代码 |
| stock_name | str | 股票名称 |
| suggestion_type | str | 建议类型 |
| suggested_action | str | 原建议操作 |
| actual_price_change | float | 实际涨跌幅 |
| executed | bool | 是否执行 |
| executed_price | Optional[float] | 执行价格 |
| result | str | 结果 (profit/loss/flat/missed) |
| deviation | str | 偏差分析 |

---

## 数据关系

```mermaid
erDiagram
    TradingDay ||--o{ DailyReport : generates
    DailyReport ||--|| MarketSummary : contains
    DailyReport ||--|| UpDownStats : contains
    DailyReport ||--o{ CapitalFlow : contains
    DailyReport ||--o{ HotSector : contains
    DailyReport ||--|| StockPool : day_trade_pool
    DailyReport ||--|| StockPool : short_term_pool
    DailyReport ||--o| HistoryReview : previous_review
    StockPool ||--o{ StockSuggestion : contains
    StockSuggestion ||--o| TradeSuggestion : generates
```

---

## 验证规则

| 实体 | 验证规则 |
|------|----------|
| TradingDay | date 必须是有效的中国A股交易日 |
| MarketIndex | change_pct 范围 -10% 到 10% |
| StockData | change_pct 范围 -20% 到 20% (ST股票特殊处理) |
| StockSuggestion | buy_price >= stop_loss, take_profit > buy_price |
| DailyReport | 必须包含至少一个有效的分析模块结果 |

---

## 状态转换

### 报告状态

```
DRAFT → VALIDATING → COMPLETE → REVIEWED
```

- **DRAFT**: 数据采集中
- **VALIDATING**: 数据验证中
- **COMPLETE**: 分析完成，可查看
- **REVIEWED**: 已点评（下次运行时生成）
