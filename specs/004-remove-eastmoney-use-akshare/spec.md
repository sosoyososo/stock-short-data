# Feature Specification: Remove Eastmoney Direct API and Use Akshare as Primary Data Source

**Feature Branch**: `004-remove-eastmoney-use-akshare`
**Created**: 2026-02-05
**Status**: Draft
**Input**: User description: "Remove push2.eastmoney.com data source and test akshare connectivity without proxy"

## Problem Statement

The push2.eastmoney.com API cannot be accessed directly from the local environment due to network restrictions. The current implementation directly calls Eastmoney HTTP APIs, which fail without a proxy. This feature will:

1. Remove direct Eastmoney API calls
2. Use akshare as the exclusive data source
3. Verify akshare works without proxy from local network

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Akshare Connectivity Test (Priority: P1)

As a user, I want to run the stock analysis tool from my local network without any proxy configuration, so that I can get daily market analysis simply and reliably.

**Why this priority**: This is the core usability requirement - users should not need proxy configuration for basic usage.

**Independent Test**: Can be tested by running `stock-analysis run` on a machine without proxy and verifying all data collection succeeds.

**Acceptance Scenarios**:

1. **Given** the user runs `stock-analysis run` without proxy environment variables, **When** akshare is configured as the data source, **Then** all market data (indices, stocks, funds) should be successfully collected.

2. **Given** the user runs `stock-analysis run` from a local network (not China mainland), **When** akshare endpoints are accessed, **Then** the connection should succeed without requiring a VPN or proxy.

3. **Given** the user runs `stock-analysis run` and akshare is unavailable, **When** the network times out, **Then** the error message should clearly indicate akshare connectivity failure.

---

### User Story 2 - Remove Eastmoney Direct Calls (Priority: P1)

As a developer, I want to remove all direct Eastmoney HTTP API calls from the codebase, so that the codebase uses only the akshare library for data collection.

**Why this priority**: The current implementation has dual data source paths (akshare + direct Eastmoney), causing confusion and maintenance burden.

**Independent Test**: Can be verified by searching codebase for 'eastmoney' and confirming only akshare imports remain.

**Acceptance Scenarios**:

1. **Given** the codebase after refactoring, **When** searching for 'push2.eastmoney.com', **Then** no results should be found.

2. **Given** the codebase after refactoring, **When** importing collectors, **Then** only akshare should be used for data acquisition.

3. **Given** the codebase after refactoring, **When** running the application, **Then** all functionality should work using akshare alone.

---

### User Story 3 - Data Source Unification (Priority: P2)

As a user, I want the application to use a single, well-maintained data source library, so that data format and API behavior are consistent.

**Why this priority**: Reduces complexity and improves maintainability by eliminating redundant data source implementations.

**Acceptance Scenarios**:

1. **Given** the application collects market indices, **When** checking the collector implementation, **Then** only akshare methods should be called.

2. **Given** the application collects stock data, **When** checking the collector implementation, **Then** only akshare methods should be called.

3. **Given** the application collects fund flow data, **When** checking the collector implementation, **Then** only akshare methods should be called.

---

### Edge Cases

- What happens when akshare API changes or returns unexpected format?
- What happens when network connectivity is intermittent?
- What happens when akshare requires authentication in the future?
- How to handle missing data fields that akshare might not provide?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST remove all direct HTTP calls to push2.eastmoney.com from the codebase.
- **FR-002**: The system MUST use akshare as the sole data source for market indices, stock data, and fund flow data.
- **FR-003**: The system MUST function correctly without proxy configuration on networks that allow outbound HTTPS connections.
- **FR-004**: The system MUST provide clear error messages when akshare connectivity fails.
- **FR-005**: The system MUST document which akshare API methods are used for each data type.

### Key Entities *(include if feature involves data)*

- **MarketIndex**: Data structure for market indices (上证指数, 深证成指, etc.)
- **StockData**: Data structure for individual stock quotes
- **CapitalFlow**: Data structure for fund flow information

### Constraints

- Network: Must work on standard outbound HTTPS (port 443)
- Dependencies: akshare as the only external data library
- No proxy required for China mainland users

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of data collection calls use akshare library (verified by code inspection).
- **SC-002**: `stock-analysis run` completes successfully on networks without proxy.
- **SC-003**: All market data types (indices, stocks, funds) are collected successfully.
- **SC-004**: Error messages for akshare failures are actionable and include connectivity status.
- **SC-005**: No HTTP requests to eastmoney.com domains are made during normal operation.

## Testing Plan

1. **Connectivity Test**: Run akshare APIs from local network without proxy
2. **Code Audit**: Search codebase for 'eastmoney' occurrences
3. **Functional Test**: Execute `stock-analysis run` and verify all data collected
4. **Error Test**: Disconnect network and verify graceful error handling
