# Tasks: Replace Eastmoney API with Tencent Finance API

**Feature**: Replace Eastmoney API with Tencent Finance API
**Branch**: `005-investigate-eastmoney-alternate-domains`
**Generated**: 2026-02-05

## Task Summary

| Metric | Count |
|--------|-------|
| Total Tasks | 12 |
| Phase 1: Setup | 2 |
| Phase 2: Foundational | 2 |
| Phase 3: User Story 1 | 4 |
| Phase 4: User Story 2 | 2 |
| Phase 5: User Story 3 | 1 |
| Phase 6: Polish | 1 |

## Dependency Graph

```
Phase 1 (Setup)
     │
     ▼
Phase 2 (Foundational)
     │
     ├──────────────────────────────────────┐
     ▼                                      ▼
Phase 3 (US1)                          Phase 4 (US2)
     │                                      │
     ▼                                      ▼
Phase 5 (US3) ───────────────────────► Phase 6 (Polish)
```

## MVP Scope

**Minimum Viable Product**: User Story 1 + Foundational
- `stock-analysis run` works with Tencent API
- Market indices and stock data collected successfully
- No proxy required

---

## Phase 1: Setup

**Goal**: Project initialization and dependency updates

### Independent Test Criteria
- Project installs successfully with pip
- All dependencies available

### Tasks

- [x] T001 Create TencentCollector class file `src/collectors/tencent.py` with empty class structure
- [x] T002 Update `config/settings.yaml` to add `data_source.primary: tencent` option

---

## Phase 2: Foundational

**Goal**: Core data structures and response parsing

### Independent Test Criteria
- `parse_tencent_response()` correctly parses sample API response
- TencentQuote dataclass creates valid instances
- Field mapping correctly extracts all fields

### Tasks

- [x] T003 Create `TencentQuote` dataclass in `src/collectors/tencent.py` with fields: market, code, name, price, change_pct, volume, turnover
- [x] T004 [P] [US1] Implement `parse_tencent_response()` function in `src/collectors/tencent.py` to parse `v_sh000001="1~上证指数~000001~4075.92~...` format

---

## Phase 3: User Story 1 - Tencent API Migration

**Goal**: Collect market indices and stock data via Tencent API without proxy

**Acceptance Criteria**:
1. `stock-analysis run` completes without proxy configuration
2. All market indices collected (上证指数, 深证成指, 创业板, 科创50)
3. All A-share stock data collected
4. Market sentiment calculated correctly

### Implementation Strategy
1. Implement TencentCollector methods
2. Update existing collectors to use Tencent
3. Integration test

### Tasks

- [x] T005 [P] [US1] Implement `TencentCollector.get_indices()` method in `src/collectors/tencent.py` to fetch market indices from `https://qt.gtimg.cn/q=sh000001,sz399001,sz399006,sh000688`
- [x] T006 [P] [US1] Implement `TencentCollector.get_stocks()` method in `src/collectors/tencent.py` with batch fetching (max 800 per request)
- [x] T007 [US1] Update `src/collectors/market.py` to use `TencentCollector.get_indices()` instead of Eastmoney API
- [x] T008 [US1] Update `src/collectors/stocks.py` to use `TencentCollector.get_stocks()` instead of Eastmoney API

---

## Phase 4: User Story 2 - Data Field Mapping

**Goal**: Ensure data compatibility with existing analysis modules

**Acceptance Criteria**:
1. Price, change_pct, volume, turnover correctly extracted
2. Internal StockData entities created correctly
3. Analysis modules work without modification

### Tasks

- [x] T009 [US2] Create converter function `tencent_to_stock_data()` in `src/collectors/tencent.py` to map TencentQuote to internal StockData entity
- [x] T010 [US2] Create converter function `tencent_to_market_index()` in `src/collectors/tencent.py` to map TencentIndex to internal MarketIndex entity

---

## Phase 5: User Story 3 - Fallback Strategy

**Goal**: Provide Eastmoney fallback when Tencent fails

**Acceptance Criteria**:
1. If Tencent fails, system attempts Eastmoney API
2. Clear error messages if all sources fail
3. User can configure primary/secondary sources

### Tasks

- [ ] T011 [US3] Implement fallback logic in `src/collectors/market.py` and `src/collectors/stocks.py` to try Eastmoney API if Tencent fails

---

## Phase 6: Polish

**Goal**: Testing and documentation

### Tasks

- [x] T012 Run integration test: `python -m src.cli.main run` without proxy and verify all data collected

---

## Parallel Execution Opportunities

| Tasks | Can Run In Parallel Because |
|-------|----------------------------|
| T003, T004 | Independent data structure and parsing |
| T005, T006 | Independent collector methods |
| T009, T010 | Independent converter functions |

---

## Test Scenarios

### Integration Test

```bash
# Run without proxy
unset http_proxy https_proxy
python -m src.cli.main run

# Verify output contains:
# - Market indices collected
# - Stock data collected (count > 0)
# - Up/down stats calculated
```

### Manual Tests

| Test | Expected Result |
|------|----------------|
| Run with Tencent primary | All data collected via Tencent |
| Tencent fails, Eastmoney available | Falls back to Eastmoney |
| Both fail | Clear error message |
