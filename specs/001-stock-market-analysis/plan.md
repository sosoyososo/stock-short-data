# Implementation Plan: A股市场自动分析系统

**Branch**: `001-stock-market-analysis` | **Date**: 2026-02-05 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-stock-market-analysis/spec.md`

## Summary

构建一个自动分析中国A股市场情况的命令行工具，主要服务于隔日交易和3-5日超短线交易策略。系统每日自动采集市场数据，生成包含大盘分析、资金流向、热点板块、操作建议的日报，并支持历史建议点评功能。

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**:
- akshare (A股数据采集)
- pandas / pandas-ta (数据处理与技术分析)
- click (CLI框架)
- jinja2 (报告模板渲染)

**Storage**: SQLite (历史数据) + JSON (分析报告)
**Testing**: pytest
**Target Platform**: macOS/Linux (命令行工具)
**Project Type**: CLI单应用
**Performance Goals**: 数据采集<60秒, 分析<30秒, 报告生成<10秒
**Constraints**: 需处理周一/节假日特殊行情、数据缺失时优雅降级
**Scale/Scope**: 单用户本地运行，支持每日定时执行

## Constitution Check

| 原则 | 检查 | 状态 |
|------|------|------|
| CLI-First Interface | 采用Click CLI框架，stdout输出 | ✅ |
| Data Reliability | 多源校验，缺失时降级提示 | ✅ |
| Analysis Transparency | 推荐附带理由和风险提示 | ✅ |
| Single-Purpose Tools | 模块独立可运行 | ✅ |
| Local-First Storage | SQLite + JSON本地存储 | ✅ |

**状态**: 所有原则符合，通过

## Project Structure

### Documentation (this feature)

```text
specs/001-stock-market-analysis/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── openapi.yaml     # API/CLI接口定义
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── cli/                  # 命令行入口
│   ├── __init__.py
│   ├── main.py          # Click主命令
│   ├── collect.py       # 数据采集子命令
│   ├── analyze.py       # 分析引擎子命令
│   └── report.py        # 报告生成子命令
├── collectors/           # 数据采集模块
│   ├── __init__.py
│   ├── market.py        # 大盘指数采集
│   ├── stocks.py        # 个股数据采集
│   ├── funds.py         # 资金流向采集
│   └── trades.py        # 龙虎榜数据采集
├── analysis/             # 分析引擎
│   ├── __init__.py
│   ├── market.py        # 市场概况分析
│   ├── day_trade.py     # 隔日交易筛选
│   ├── short_term.py    # 3-5日超短线筛选
│   └── review.py        # 历史建议点评
├── models/              # 数据模型
│   ├── __init__.py
│   ├── entities.py      # 实体定义
│   └── schemas.py       # 数据模式
├── storage/             # 存储层
│   ├── __init__.py
│   ├── sqlite.py        # SQLite操作
│   └── file_io.py       # JSON文件操作
├── templates/           # 报告模板
│   ├── daily.j2         # 日报模板
│   └── review.j2        # 点评模板
└── utils/               # 工具函数
    ├── __init__.py
    ├── dates.py         # 交易日计算
    └── validators.py     # 数据验证

tests/
├── unit/                # 单元测试
├── integration/         # 集成测试
└── fixtures/            # 测试数据

data/
├── reports/             # 日报存储 (JSON)
└── cache/               # 数据缓存

config/
└── settings.yaml        # 配置文件
```

**Structure Decision**: 采用分层架构，CLI层 → 采集层 → 分析层 → 存储层。各层通过明确定义的接口通信，便于独立测试和维护。

## Complexity Tracking

> 本项目无需违反 Constitution 原则的复杂性，所有设计符合核心原则。

## Phase 1 Deliverables (Complete)

| 文件 | 描述 | 状态 |
|------|------|------|
| data-model.md | 数据模型详细定义 | ✅ |
| contracts/openapi.yaml | CLI接口规范 | ✅ |
| quickstart.md | 快速开始指南 | ✅ |

## Phase 2: Tasks

执行 `/speckit.tasks` 生成 tasks.md，包含所有实现任务的依赖顺序。
