# Quickstart: Tencent API Migration

## Overview

This feature replaces Eastmoney API with Tencent Finance API for stock data collection.

## Requirements

- Python 3.11+
- requests library
- No VPN/proxy required for China networks

## Installation

```bash
# Already installed with the project
pip install -e ".[dev]"
```

## Configuration

Update `config/settings.yaml`:

```yaml
data_source:
  primary: tencent      # NEW: Use Tencent as primary
  fallback: eastmoney  # Fallback if Tencent fails
```

Or use environment variables:

```bash
export STOCK_DATA_SOURCE_PRIMARY=tencent
export STOCK_DATA_SOURCE_FALLBACK=eastmoney
```

## Usage

### Basic Usage (No Proxy Required)

```bash
# Run complete analysis with Tencent API
python -m src.cli.main run

# Collect data only
python -m src.cli.main collect --source tencent

# Analyze only
python -m src.cli.main analyze
```

### Test Connectivity

```bash
# Test Tencent API connectivity
python -c "from src.collectors.tencent import test_tencent_connectivity; test_tencent_connectivity()"
```

## Supported Data Types

| Data Type | Status | Notes |
|-----------|--------|-------|
| Market Indices | ✅ Available | 上证指数, 深证成指, 创业板, 科创50 |
| A-Share Quotes | ✅ Available | All A-shares (~5000 stocks) |
| Volume | ✅ Available | Trading volume (shares) |
| Turnover | ✅ Available | Trading value (CNY) |
| OHLC | ⚠️ Partial | Only close price available |

## Fallback Behavior

If Tencent API fails, the system will:
1. Retry 3 times with exponential backoff
2. Fall back to Eastmoney API if configured
3. Report clear error if all sources fail

## Troubleshooting

### Connection Issues

```bash
# Check if Tencent API is accessible
curl -s "https://qt.gtimg.cn/q=sh000001"
```

Expected response:
```
v_sh000001="1~上证指数~000001~4075.92~...
```

### Empty Results

If stocks return empty:
1. Check market is trading (weekday, not holiday)
2. Check network connectivity
3. Review logs in `logs/stock_analysis.log`

### API Changes

If Tencent API format changes:
1. Update `parse_tencent_response()` in `src/collectors/tencent.py`
2. Update field mapping in `data-model.md`
3. Run tests: `pytest tests/`

## Performance

- **Batch Size**: 800 stocks per request
- **Estimated Time**: ~30-60 seconds for all A-shares
- **Rate Limits**: Not documented, conservative batching recommended
