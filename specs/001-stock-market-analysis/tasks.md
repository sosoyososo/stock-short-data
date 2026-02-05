# Tasks: A股市场自动分析系统

**Input**: Design documents from `/specs/001-stock-market-analysis/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Not requested in spec - focusing on implementation first

**Organization**: Tasks grouped by user story for independent implementation

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1-US5)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create project directory structure per plan.md: src/cli/, src/collectors/, src/analysis/, src/models/, src/storage/, src/templates/, src/utils/, tests/, data/, config/, logs/
- [x] T002 Create requirements.txt with dependencies: akshare>=1.11.0, pandas>=2.0.0, pandas-ta>=0.3.14b, click>=8.1.0, jinja2>=3.1.0, pyyaml>=6.0, pytest>=7.0.0
- [x] T003 [P] Create pyproject.toml with Python 3.11+, src package structure, and pytest configuration
- [x] T004 [P] Create .gitignore for Python (venv, __pycache__, .pytest_cache, data/, logs/)
- [x] T005 [P] Create config/settings.yaml with data_source, analysis, storage, report sections per quickstart.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

### Data Models Foundation

- [x] T006 Create src/models/__init__.py
- [x] T007 [P] Define TradingDay entity in src/models/entities.py (date, is_first_after_holiday, is_monday, special_event)
- [x] T008 [P] Define MarketIndex entity in src/models/entities.py (code, name, close, change_pct, volume, turnover, timestamp)
- [x] T009 [P] Define StockData entity in src/models/entities.py (code, name, close, open, high, low, change_pct, volume, turnover, market_cap, is_limit_up, is_limit_down, consecutive_days)

### Storage Foundation

- [x] T010 Create src/storage/__init__.py
- [x] T011 [P] Implement SQLite storage class in src/storage/sqlite.py (init_db, save_market_index, save_stock_data, save_daily_report)
- [x] T012 [P] Implement JSON file storage in src/storage/file_io.py (save_report, load_report, list_reports)
- [x] T013 [P] Create storage factory in src/storage/__init__.py to return appropriate storage based on config

### Utilities Foundation

- [x] T014 Create src/utils/__init__.py
- [x] T015 [P] Implement trading day utilities in src/utils/dates.py (is_trading_day, get_last_trading_day, is_monday, is_holiday_after)
- [x] T016 [P] Implement data validators in src/utils/validators.py (validate_market_index, validate_stock_data, validate_price_range)
- [x] T017 [P] Create config loader in src/utils/config.py (load_settings, get_data_source_config)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 5 - 数据采集与验证 (Priority: P1)

**Goal**: 实现数据采集模块，能够从 akshare 获取大盘指数、个股数据、资金流向、龙虎榜数据

**Independent Test**: `python -m src.cli.main collect` 成功执行，输出采集完成状态

### Collectors Implementation

- [x] T018 Create src/collectors/__init__.py
- [x] T019 [P] [US5] Implement market index collector in src/collectors/market.py using akshare.stock_zh_index_spot()
- [x] T020 [P] [US5] Implement stock data collector in src/collectors/stocks.py using akshare.stock_zh_a_spot_em()
- [x] T021 [P] [US5] Implement funds collector in src/collectors/funds.py using akshare.fund_flow_statistics()
- [x] T022 [P] [US5] Implement trades collector in src/collectors/trades.py using akshare.stock_lhb_data_detail()

### CLI Collect Command

- [x] T023 Create src/cli/__init__.py
- [x] T024 [US5] Implement Click collect command in src/cli/collect.py (--date, --sources options)
- [x] T025 [US5] Integrate collect command into src/cli/main.py

### Data Validation

- [x] T026 [US5] Implement data validation in collectors after fetch (FR-001 to FR-004)
- [x] T027 [US5] Add graceful error handling with fallback messages per constitution

**Checkpoint**: Data collection works - can proceed to analysis stories

---

## Phase 4: User Story 1 - 获取每日市场分析报告 (Priority: P1)

**Goal**: 实现市场概况分析模块和大盘分析报告生成

**Independent Test**: `python -m src.cli.main analyze --strategies all` 输出市场概况、涨跌统计、资金流向、热点板块

### Market Analysis

- [x] T028 Create src/analysis/__init__.py
- [x] T029 [P] [US1] Implement market summary analyzer in src/analysis/market.py (FR-001)
- [x] T030 [P] [US1] Implement up/down stats calculator in src/analysis/market.py (FR-002)
- [x] T031 [P] [US1] Implement capital flow analyzer in src/analysis/market.py (FR-003)
- [x] T032 [P] [US1] Implement hot sector analyzer in src/analysis/market.py

### Report Templates

- [x] T033 Create src/templates/__init__.py
- [x] T034 [P] [US1] Create daily report template in src/templates/daily.j2 (markdown format with大盘概况, 涨跌统计, 资金流向, 热点板块, 操作建议)
- [x] T035 [P] [US1] Implement template renderer in src/templates/renderer.py using Jinja2

### CLI Analyze Command

- [x] T036 [US1] Implement Click analyze command in src/cli/analyze.py (--strategies, --output options)
- [x] T037 [US1] Integrate analyze command into src/cli/main.py

**Checkpoint**: Market analysis report generation works

---

## Phase 5: User Story 2 - 获取隔日交易操作建议 (Priority: P1)

**Goal**: 实现隔日交易选股策略，生成带操作参数的股票推荐

**Independent Test**: `python -m src.cli.main analyze --strategies day_trade` 输出隔日交易股票池，每只股票包含买入/卖出/止损/止盈建议

### Day Trade Analysis

- [x] T038 Create src/analysis/day_trade.py
- [x] T039 [P] [US2] Implement day trade stock filter in src/analysis/day_trade.py (FR-005):
  - 成交量放大筛选
  - 技术形态筛选（突破、放量上涨）
  - 市值/成交量门槛筛选
- [x] T040 [P] [US2] Implement trade parameter calculator in src/analysis/day_trade.py (FR-006):
  - 买入价区间计算
  - 止损位计算
  - 止盈位计算
  - 仓位建议计算
  - 风险等级评估

### Stock Suggestion Models

- [x] T041 Create src/models/suggestions.py with StockSuggestion, TradeSuggestion classes

**Checkpoint**: Day trade recommendations work

---

## Phase 6: User Story 3 - 获取3-5日超短线操作建议 (Priority: P1)

**Goal**: 实现3-5日超短线选股策略，生成中期持仓推荐

**Independent Test**: `python -m src.cli.main analyze --strategies short_term` 输出3-5日超短线股票池，包含建仓策略和目标价位

### Short Term Analysis

- [x] T042 Create src/analysis/short_term.py
- [x] T043 [P] [US3] Implement short term stock filter in src/analysis/short_term.py (FR-007):
  - 中期技术形态筛选
  - 趋势强度筛选
  - 支撑/压力位计算
- [x] T044 [P] [US3] Implement intermediate trade parameters in src/analysis/short_term.py (FR-008):
  - 建仓策略建议
  - 目标价位计算
  - 预期持仓天数计算

**Checkpoint**: Short-term recommendations work

---

## Phase 7: User Story 4 - 历史建议点评功能 (Priority: P2)

**Goal**: 实现历史建议点评，对比昨日建议与今日实际走势

**Independent Test**: `python -m src.cli.main report --include_review true` 在第二次运行时包含"历史点评"章节

### Review Implementation

- [x] T045 Create src/analysis/review.py
- [x] T046 [P] [US4] Implement history suggestion storage for DailyReport
- [x] T047 [P] [US4] Implement review analyzer in src/analysis/review.py (FR-011):
  - 建议执行情况对比
  - 实际走势对比
  - 偏差分析
  - 命中率统计
- [x] T048 [P] [US4] Create review template in src/templates/review.j2

### CLI Review Command

- [x] T049 [US4] Implement Click review command in src/cli/review.py (--date option)
- [x] T050 [US4] Integrate review command into src/cli/main.py

**Checkpoint**: Historical review works

---

## Phase 8: User Story 1 Enhancement - 完整日报集成 (Priority: P1)

**Goal**: 将所有分析模块集成，生成完整的日报

**Independent Test**: `python -m src.cli.main run` 生成完整日报，包含所有章节

### Report Integration

- [x] T051 Create src/analysis/report_builder.py to assemble complete DailyReport
- [x] T052 [P] [US1] Create report storage with previous review reference (FR-010)

### Run Command

- [x] T053 [US1] Implement Click run command in src/cli/run.py (--date, --output-format options)
- [x] T054 [US1] Integrate run command into src/cli/main.py
- [x] T055 [US1] Add all subcommands (collect, analyze, report, run, review) to main CLI

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T056 [P] Add comprehensive logging to src/utils/logging.py
- [x] T057 [P] Create src/__main__.py for `python -m src` execution
- [x] T058 [P] Update pyproject.toml with entry points for CLI
- [x] T059 [P] Add edge case handling for Monday/holiday special cases
- [x] T060 [P] Validate quickstart.md commands work end-to-end
- [x] T061 [P] Create sample config documentation in config/README.md

---

## Dependencies & Execution Order

### Phase Dependencies

| Phase | Depends On | Blocks |
|-------|------------|--------|
| Phase 1: Setup | None | Phase 2 |
| Phase 2: Foundational | Phase 1 | All User Stories |
| Phase 3: US5 (Data Collection) | Phase 2 | US1, US2, US3 |
| Phase 4: US1 (Market Report) | Phase 3 | US4, US8 |
| Phase 5: US2 (Day Trade) | Phase 3 | - |
| Phase 6: US3 (Short Term) | Phase 3 | - |
| Phase 7: US4 (Review) | Phase 4, US2, US3 | - |
| Phase 8: US1 Enhancement | Phase 4, US2, US3, US7 | - |
| Phase 9: Polish | All user stories | - |

### User Story Dependencies

| Story | Depends On | Description |
|-------|------------|-------------|
| US5 (Data) | Phase 2 | Foundation - must go first |
| US1 (Report) | US5 | Needs data before analysis |
| US2 (Day Trade) | US5 | Needs data before filtering |
| US3 (Short Term) | US5 | Needs data before filtering |
| US4 (Review) | US1, US2, US3 | Needs previous reports |

### Parallel Opportunities

- **Within Phase 2**: T007-T009 (entity models), T011-T012 (storage), T015-T016 (utilities) can run in parallel
- **Within Phase 3**: T019-T022 (all collectors) can run in parallel
- **Within Phase 4**: T029-T032 (market analysis modules) can run in parallel
- **Within Phase 5**: T039-T040 can run in parallel
- **Within Phase 6**: T043-T044 can run in parallel
- **Within Phase 7**: T046-T048 can run in parallel
- **Different user stories (5, 2, 3)**: Can proceed in parallel after Phase 2 (T003 must complete first)

---

## Parallel Example: After Phase 2

```bash
# Three parallel workstreams after Foundation is ready:

# Workstream 1: Data Collection (US5)
Task: "Implement market index collector in src/collectors/market.py"
Task: "Implement stock data collector in src/collectors/stocks.py"

# Workstream 2: Day Trade Strategy (US2)
Task: "Implement day trade stock filter in src/analysis/day_trade.py"
Task: "Implement trade parameter calculator in src/analysis/day_trade.py"

# Workstream 3: Short Term Strategy (US3)
Task: "Implement short term stock filter in src/analysis/short_term.py"
Task: "Implement intermediate trade parameters in src/analysis/short_term.py"
```

---

## Implementation Strategy

### MVP First (US5 + US1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: US5 (Data Collection)
4. Complete Phase 4: US1 (Market Report - core functionality)
5. **STOP and VALIDATE**: `python -m src.cli.main run` generates market report
6. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US5 (Data) → Test collection → Ready for analysis
3. Add US1 (Report) → Test report → MVP complete!
4. Add US2 (Day Trade) → Test day trade → Value add
5. Add US3 (Short Term) → Test short term → Value add
6. Add US4 (Review) → Test review → Value add
7. Each adds value without breaking previous

### Suggested Order (Single Developer)

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US5 (Data) - Must have data first
4. Phase 4: US1 (Report) - Core value, needs data
5. Phase 5: US2 (Day Trade) - Adds trading value
6. Phase 6: US3 (Short Term) - Adds more trading value
7. Phase 7: US4 (Review) - P2, add after core is stable
8. Phase 8: Integration - Tie everything together
9. Phase 9: Polish

---

## Task Summary

| Phase | User Story | Tasks | Parallelizable |
|-------|------------|-------|----------------|
| Phase 1 | Setup | 5 | 3 |
| Phase 2 | Foundational | 12 | 9 |
| Phase 3 | US5: Data Collection | 10 | 5 |
| Phase 4 | US1: Market Report | 10 | 5 |
| Phase 5 | US2: Day Trade | 4 | 2 |
| Phase 6 | US3: Short Term | 3 | 2 |
| Phase 7 | US4: Review | 6 | 4 |
| Phase 8 | US1 Enhancement | 5 | 2 |
| Phase 9 | Polish | 6 | 6 |
| **Total** | | **61** | **38 (62%)** |

---

## Notes

- **[P]** tasks = different files, no dependencies, can run in parallel
- **[US#]** label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- User Story 5 (Data) must complete before User Stories 1, 2, 3
- User Story 4 depends on User Stories 1, 2, 3 having data
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
