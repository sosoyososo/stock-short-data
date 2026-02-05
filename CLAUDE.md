# stock_short Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-02-05

## Active Technologies
- Python 3.11+ + requests (HTTP client), existing codebase (005-investigate-eastmoney-alternate-domains)
- Local SQLite + JSON files (no change) (005-investigate-eastmoney-alternate-domains)

- Python 3.11+ (001-stock-market-analysis)

## Project Structure

```text
src/
tests/
```

## Commands

cd src && python -m src.cli.main run --help
cd src && python -m src.cli.main analyze --help
pytest
ruff check .

## New Commands (002-fix-network-connection)

# 宽松模式 - 允许部分数据源失败
python -m src.cli.main run --lenient

# 严格模式 - 任何数据源失败都停止
python -m src.cli.main run --strict

## Code Style

Python 3.11+: Follow standard conventions

## Recent Changes
- 005-investigate-eastmoney-alternate-domains: Added Python 3.11+ + requests (HTTP client), existing codebase

- 001-stock-market-analysis: Added Python 3.11+

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
