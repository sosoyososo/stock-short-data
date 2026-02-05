# Stock Analysis Constitution

## Core Principles

### I. CLI-First Interface

系统通过命令行界面运行，采用 stdin/args → stdout 的文本输入输出协议。输出支持人类可读格式和JSON格式，便于后续自动化处理。错误信息输出到 stderr。

### II. Data Reliability

数据采集是分析系统的基础。系统必须验证数据完整性，对关键数据实施多源校验。数据采集失败时，系统应优雅降级并明确提示用户哪些数据不可用。

### III. Analysis Transparency

每项分析结论必须附带判断依据。推荐股票时，必须说明筛选理由、风险提示和概率评估。用户应能理解系统为何推荐某只股票。

### IV. Single-Purpose Tools

每个功能模块独立可运行。数据采集、分析引擎、报告生成可以作为独立步骤执行，也支持一键完成全部流程。

### V. Local-First Storage

历史数据和配置默认存储在本地文件系统。不强制依赖外部数据库或云服务。

## Additional Constraints

- 系统运行在 macOS/Linux 环境
- 支持中国A股交易日运行（周一至周五，节假日除外）
- 分析结果仅供参考，不构成投资建议
- 系统需要识别并处理周一/节假日后首个交易日的特殊市场情况

## Development Workflow

- 每个功能独立测试验证
- 数据采集模块需要完整的错误处理
- 报告生成支持增量更新

## Governance

本 Constitution 是项目开发的最高准则。所有实现决策必须符合上述原则。

**Version**: 1.0.0 | **Ratified**: 2026-02-05 | **Last Amended**: 2026-02-05
