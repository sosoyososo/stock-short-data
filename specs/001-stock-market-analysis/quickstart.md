# Quickstart: A股市场自动分析系统

## 环境要求

- Python 3.11+
- pip 或 uv 包管理器
- 网络连接（访问 akshare 数据源）

## 安装

```bash
# 克隆仓库
git clone <repo-url>
cd stock_short

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
.\venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

## 依赖包

```
akshare>=1.11.0
pandas>=2.0.0
pandas-ta>=0.3.14b
click>=8.1.0
jinja2>=3.1.0
pyyaml>=6.0
pytest>=7.0.0
```

## 使用方法

### 1. 一键执行全部流程（推荐）

```bash
# 执行完整流程：采集 -> 分析 -> 生成报告
python -m src.cli.main run

# 指定日期执行
python -m src.cli.main run --date 2026-02-05

# 输出JSON格式
python -m src.cli.main run --output-format json
```

### 2. 分步执行

```bash
# Step 1: 采集数据
python -m src.cli.main collect

# Step 2: 分析数据
python -m src.cli.main analyze

# Step 3: 生成报告
python -m src.cli.main report
```

### 3. 查看帮助

```bash
python -m src.cli.main --help
```

输出:
```
Usage: stock-analysis [OPTIONS] COMMAND [ARGS]...

Options:
  --help  Show this message and exit.

Commands:
  collect   采集市场数据
  analyze   执行市场分析
  report    生成分析报告
  run       一键执行全部流程
  review    查看历史点评
```

## 配置文件

编辑 `config/settings.yaml`:

```yaml
# 数据源配置
data_source:
  primary: akshare
  fallback: tushare

# 分析配置
analysis:
  # 最小成交量门槛（万元）
  min_turnover: 5000
  # 最小市值（亿元）
  min_market_cap: 50
  # 隔日交易选股数量
  day_trade_count: 5
  # 3-5日超短线选股数量
  short_term_count: 3

# 存储配置
storage:
  # 报告保存目录
  report_dir: data/reports
  # 数据库路径
  db_path: data/stock_analysis.db

# 报告配置
report:
  # 输出格式: markdown, json, all
  default_format: markdown
  # 是否包含历史点评
  include_review: true
```

## 输出示例

### 日报输出 (Markdown)

```markdown
# A股市场日报 - 2026-02-05

## 大盘概况
上证指数: 3,245.67 (+0.52%)
深证成指: 11,234.56 (-0.15%)
创业板指: 2,345.67 (+1.23%)

市场情绪: 偏多 (65/100)

## 涨跌统计
上涨: 2,456 只
下跌: 1,876 只
涨停: 45 只
跌停: 12 只

## 隔日交易推荐
| 代码 | 名称 | 理由 | 买入区间 | 止损 | 止盈 | 仓位 |
|------|------|------|----------|------|------|------|
| 600519 | 贵州茅台 | 放量突破 | 1650-1680 | 1600 | 1800 | 30% |

## 3-5日超短线推荐
...

## 历史点评
...
```

## 数据缓存

采集的数据缓存在 `data/cache/` 目录，次日运行时会自动检查更新。

## 故障排除

### akshare 连接失败

```bash
# 检查网络连接
curl -I https://akshare.xyz

# 使用备用数据源
python -m src.cli.main collect --sources funds,trades
```

### 数据不完整

```bash
# 重新采集当天数据
python -m src.cli.main collect --date <date>
```

### 报告生成失败

```bash
# 检查日志
cat logs/stock_analysis.log

# 重新生成
python -m src.cli.main report --format markdown
```
