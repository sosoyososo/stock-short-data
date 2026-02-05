# Data Model: Tencent Collector

## Overview

This document describes the data structures used for Tencent Finance API integration.

## Entities

### TencentQuote

Raw data structure parsed from Tencent API response.

```python
class TencentQuote:
    """Parsed quote from Tencent Finance API"""
    market: str           # "sh" or "sz"
    code: str             # Stock code without prefix
    name: str             # Stock name
    price: float         # Current price
    change_pct: float    # Change percentage
    volume: int          # Trading volume (shares)
    turnover: float      # Trading value (CNY)
```

### TencentIndex

Market index data from Tencent API.

```python
class TencentIndex:
    """Parsed index from Tencent Finance API"""
    code: str            # Index code (e.g., "sh000001")
    name: str            # Index name
    current: float       # Current value
    change_pct: float   # Change percentage
```

## Field Mapping

### Tencent API Response Format

```
v_sh000001="1~上证指数~000001~4075.92~...
```

| Position | Field | Type | Notes |
|----------|-------|------|-------|
| ~1 | market | str | "1"=沪A, "51"=沪A extended |
| ~2 | name | str | Stock/Index name |
| ~3 | price | float | Current price |
| ~5 | change_pct | float | Change percentage |
| ~6 | volume | int | Trading volume |
| ~7 | turnover | float | Trading value |

## Validation Rules

### TencentQuote Validation

```python
VALIDATION_RULES = {
    'market': {'type': str, 'allowed': ['sh', 'sz']},
    'code': {'type': str, 'pattern': r'^\d{6}$'},
    'name': {'type': str, 'min_length': 1, 'max_length': 20},
    'price': {'type': float, 'min': 0, 'max': 100000},
    'change_pct': {'type': float, 'min': -50, 'max': 50},
    'volume': {'type': int, 'min': 0},
    'turnover': {'type': float, 'min': 0},
}
```

### TencentIndex Validation

```python
VALIDATION_RULES = {
    'code': {'type': str, 'pattern': r'^(sh|sz)\d{6}$'},
    'name': {'type': str, 'min_length': 1, 'max_length': 20},
    'current': {'type': float, 'min': 0, 'max': 100000},
    'change_pct': {'type': float, 'min': -20, 'max': 20},
}
```

## Relationships

```
TencentCollector
    ├── get_indices() -> List[TencentIndex]
    │       └── Used by MarketAnalyzer
    │
    └── get_stocks() -> List[TencentQuote]
            └── Converted to StockData entity
            └── Used by DayTradeAnalyzer
            └── Used by ShortTermAnalyzer
```

## Conversion to Internal Entities

```python
def to_stock_data(quote: TencentQuote) -> StockData:
    """Convert TencentQuote to internal StockData entity"""
    return StockData(
        code=f"{quote.market}{quote.code}",
        name=quote.name,
        close=quote.price,
        open=calculate_open(quote.price, quote.change_pct),
        high=quote.price * 1.05,  # Tencent doesn't provide OHLC
        low=quote.price * 0.95,
        change_pct=quote.change_pct,
        volume=quote.volume,
        turnover=quote.turnover,
    )
```

## Error Handling

| Error Type | Handling |
|-----------|----------|
| Network timeout | Retry 3 times with backoff |
| Invalid response format | Log error, return empty list |
| API rate limiting | Wait and retry |
| All sources failed | Raise CollectorException |
