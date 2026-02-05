# 配置说明

## settings.yaml

主配置文件，包含以下配置项：

### data_source (数据源配置)

```yaml
data_source:
  primary: akshare        # 主数据源
  fallback: tushare        # 备用数据源
  fallback_order:          # 备用数据源顺序
    - tushare
    - eastmoney
```

### analysis (分析配置)

```yaml
analysis:
  min_turnover: 5000      # 最小成交量门槛（万元）
  min_market_cap: 50       # 最小市值（亿元）
  day_trade_count: 5       # 隔日交易选股数量上限
  short_term_count: 3      # 3-5日超短线选股数量上限
  exclude_st: true         # 是否排除ST股票
  exclude_new_stocks: true # 是否排除新股
  new_stock_days: 60       # 新股排除天数
```

### storage (存储配置)

```yaml
storage:
  report_dir: data/reports           # 报告保存目录
  db_path: data/stock_analysis.db    # 数据库路径
  cache_dir: data/cache              # 数据缓存目录
  max_cache_days: 30                 # 最大缓存天数
```

### report (报告配置)

```yaml
report:
  default_format: markdown           # 输出格式
  include_review: true               # 是否包含历史点评
  include_technical_details: false   # 是否包含技术指标详情
  timezone: Asia/Shanghai            # 时区
```

### logging (日志配置)

```yaml
logging:
  level: INFO                        # 日志级别
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file: logs/stock_analysis.log      # 日志文件路径
```

## 环境变量

可以通过环境变量覆盖配置：

| 环境变量 | 配置项 | 示例 |
|----------|--------|------|
| STOCK_DATA_SOURCE_PRIMARY | data_source.primary | akshare |
| STOCK_DATA_SOURCE_FALLBACK | data_source.fallback | tushare |
| STOCK_ANALYSIS_MIN_TURNOVER | analysis.min_turnover | 5000 |
| STOCK_ANALYSIS_MIN_MARKET_CAP | analysis.min_market_cap | 50 |
| STOCK_REPORT_DIR | storage.report_dir | data/reports |
| STOCK_DB_PATH | storage.db_path | data/stock_analysis.db |
| STOCK_LOG_LEVEL | logging.level | INFO |

示例：
```bash
export STOCK_LOG_LEVEL=DEBUG
export STOCK_ANALYSIS_MIN_TURNOVER=10000
```
