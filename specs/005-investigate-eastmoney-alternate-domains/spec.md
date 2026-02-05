# Feature Specification: Replace Eastmoney API with Tencent Finance API

**Feature Branch**: `005-investigate-eastmoney-alternate-domains`
**Created**: 2026-02-05
**Status**: Draft
**Input**: User description: "Investigate if alternative Eastmoney API domains can bypass network restrictions"

## Investigation Summary

### Key Finding

**Eastmoney APIs cannot be accessed from local network**, regardless of subdomain. However, **Tencent Finance API** (qt.gtimg.cn) works perfectly without proxy.

### Test Results

| API Domain | Direct Connection | Notes |
|------------|-------------------|-------|
| push2.eastmoney.com | ❌ FAIL | Connection aborted |
| 25.push2.eastmoney.com | ❌ FAIL | Connection aborted |
| 22.push2.eastmoney.com | ❌ FAIL | Connection aborted |
| dcfm.eastmoney.com | ❌ FAIL | Timeout |
| datacenter.eastmoney.com | ❌ FAIL | Empty response |
| **qt.gtimg.cn (腾讯)** | ✅ **SUCCESS** | Works without proxy |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Tencent API Migration (Priority: P1)

As a user, I want to use the Tencent Finance API as the primary data source instead of Eastmoney, so that the stock analysis tool works without proxy configuration.

**Why this priority**: This solves the core connectivity problem that blocks current usage.

**Independent Test**: Can be verified by running `stock-analysis run` and confirming all data is collected via Tencent API.

**Acceptance Scenarios**:

1. **Given** the user runs `stock-analysis run` without proxy, **When** the system uses Tencent API, **Then** all market indices should be successfully collected.

2. **Given** the user runs `stock-analysis run` without proxy, **When** the system uses Tencent API, **Then** all A-share stock data should be successfully collected.

3. **Given** the user runs `stock-analysis run` without proxy, **When** the system uses Tencent API, **Then** market sentiment should be correctly calculated based on up/down stock counts.

---

### User Story 2 - Data Field Mapping (Priority: P1)

As a developer, I want to map Tencent API response fields to the existing data model, so that the application continues to function correctly with the new data source.

**Why this priority**: Ensures data consistency and correct analysis results.

**Acceptance Scenarios**:

1. **Given** the Tencent API returns stock data, **When** parsed, **Then** price, change percentage, volume, and turnover fields must be correctly extracted.

2. **Given** the Tencent API returns market indices, **When** parsed, **Then** index code and current value must be correctly mapped.

---

### User Story 3 - Fallback Strategy (Priority: P2)

As a user, I want the system to have a fallback data source if Tencent API fails, so that I can still get analysis results during temporary API outages.

**Why this priority**: Improves reliability for production use.

**Acceptance Scenarios**:

1. **Given** the Tencent API is unavailable, **When** the system attempts to fetch data, **Then** it should attempt Eastmoney API as fallback.

2. **Given** both Tencent and Eastmoney APIs fail, **When** all data sources fail, **Then** the system should report clear error messages.

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST use Tencent Finance API (qt.gtimg.cn) as the primary data source for market indices and stock data.
- **FR-002**: The system MUST correctly parse Tencent API response format (`v_shxxxxxx="..."`).
- **FR-003**: The system MUST extract price, change percentage, volume, and turnover from Tencent responses.
- **FR-004**: The system MUST provide fallback to Eastmoney API if Tencent API fails.
- **FR-005**: The system MUST maintain data field compatibility with existing analysis modules.

### Key Entities

- **TencentQuote**: Parsed data from Tencent API response
- **QuoteFieldMapping**: Mapping between Tencent fields and internal model

### Tencent API Reference

| Data Type | URL | Format |
|-----------|-----|--------|
| Market Indices | `https://qt.gtimg.cn/q=sh000001,sz399001,...` | `v_sh000001="1~上证指数~000001~4075.92~...` |
| A-Share Stocks | `https://qt.gtimg.cn/q=sh600000,sz000001,...` | `v_sh600000="51~股票名~600000~155.00~...` |
| Batch Query | Up to 800 codes per request | Comma-separated |

### Data Field Mapping (Tencent → Internal)

| Tencent Index | Internal Field | Notes |
|--------------|----------------|-------|
| ~2 | name | Stock/Index name |
| ~3 | price | Current price |
| ~5 | change_pct | Change percentage |
| ~6 | volume | Trading volume (shares) |
| ~7 | turnover | Trading value |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `stock-analysis run` completes successfully without proxy configuration.
- **SC-002**: All market indices (上证指数, 深证成指, 创业板, 科创50) are collected via Tencent API.
- **SC-003**: All A-share stock data (price, change, volume) are correctly parsed from Tencent responses.
- **SC-004**: Up/down stock counts match expected market conditions.
- **SC-005**: Eastmoney API is used only as fallback when Tencent fails.

## Technical Notes

### Tencent API Characteristics

1. **Batch Limitation**: Maximum 800 codes per request
2. **Response Format**: Custom text protocol (`~` delimited)
3. **Encoding**: UTF-8 with escape sequences
4. **Rate Limits**: Not publicly documented, assume conservative limits

### Migration Steps

1. Create `TencentCollector` class in `src/collectors/tencent.py`
2. Implement `parse_tencent_response()` function
3. Update `StockCollector` and `MarketCollector` to use Tencent API
4. Add Eastmoney fallback logic
5. Update configuration to select primary data source
