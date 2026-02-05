"""
报告生成命令
"""
from datetime import date, datetime
from typing import Optional

import click

from ..storage.file_io import JSONFileStorage
from ..utils.dates import get_last_trading_day
from ..utils.config import load_settings


@click.group()
def report_group():
    """生成分析报告"""
    pass


@report_group.command()
@click.option('--date', '-d', type=str, help='指定日期，格式 YYYY-MM-DD')
@click.option('--format', '-f', type=click.Choice(['markdown', 'json', 'all']),
              default='markdown', help='输出格式')
@click.option('--include-review', '-r', is_flag=True, default=True,
              help='包含历史点评')
def report(date: Optional[str], format: str, include_review: bool):
    """
    生成分析报告

    示例:
        python -m src.cli.main report
        python -m src.cli.main report --date 2026-02-05 --format markdown
    """
    from datetime import datetime as dt

    # 解析日期
    report_date = date.today()
    if date:
        try:
            report_date = dt.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            click.echo(f"[ERROR] 无效的日期格式: {date}")
            return

    target_date = get_last_trading_day(report_date)

    config = load_settings()
    file_storage = JSONFileStorage()

    # 加载报告数据
    report_data = file_storage.load_report(target_date)

    if not report_data:
        click.echo(f"[ERROR] 未找到 {target_date} 的分析数据")
        click.echo("请先运行 'collect' 和 'analyze' 命令")
        return

    # 生成报告
    if format in ('markdown', 'all'):
        click.echo(generate_markdown_report(report_data, include_review))

    if format in ('json', 'all'):
        import json
        click.echo("\n" + "="*50)
        click.echo("JSON 输出:")
        click.echo("="*50)
        click.echo(json.dumps({
            'report_date': str(report_data.report_date),
            'target_date': str(report_data.target_date),
            'market_summary': None if report_data.market_summary else None,
            'day_trade_pool': report_data.day_trade_pool.stocks if report_data.day_trade_pool else [],
            'short_term_pool': report_data.short_term_pool.stocks if report_data.short_term_pool else []
        }, indent=2, ensure_ascii=False, default=str))


def generate_markdown_report(report, include_review: bool = True) -> str:
    """生成Markdown格式报告"""
    lines = []

    # 标题
    lines.append(f"# A股市场日报 - {report.target_date}")
    lines.append("")
    lines.append(f"*报告生成时间: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}*")
    lines.append("")

    # 大盘概况
    if report.market_summary:
        lines.append("## 大盘概况")
        lines.append("")

        for idx in report.market_summary.indices:
            sign = '+' if idx.change_pct > 0 else ''
            lines.append(f"- {idx.name}: {idx.close:,.2f} ({sign}{idx.change_pct:.2f}%)")

        lines.append("")
        lines.append(f"**市场情绪**: {report.market_summary.market_sentiment} ({report.market_summary.sentiment_score}/100)")
        lines.append("")

    # 涨跌统计
    if report.up_down_stats:
        lines.append("## 涨跌统计")
        lines.append("")
        stats = report.up_down_stats
        lines.append(f"- 上涨: **{stats.up}** 只")
        lines.append(f"- 下跌: **{stats.down}** 只")
        lines.append(f"- 涨停: **{stats.limit_up}** 只")
        lines.append(f"- 跌停: **{stats.limit_down}** 只")
        lines.append(f"- 上涨比例: **{stats.up_ratio:.1f}%**")
        lines.append("")

    # 隔日交易推荐
    if report.day_trade_pool and report.day_trade_pool.stocks:
        lines.append("## 隔日交易推荐")
        lines.append("")
        lines.append("| 代码 | 名称 | 理由 | 买入区间 | 止损 | 止盈 | 仓位 | 风险 | 胜率 |")
        lines.append("|------|------|------|----------|------|------|------|------|-----|")

        for s in report.day_trade_pool.stocks:
            lines.append(
                f"| {s.stock_code} | {s.stock_name} | {s.reason} | "
                f"{s.buy_price_min:.2f}-{s.buy_price_max:.2f} | {s.stop_loss:.2f} | "
                f"{s.take_profit:.2f} | {s.position_pct:.0f}% | {s.risk_level.value} | {s.success_prob:.0f}% |"
            )
        lines.append("")
    else:
        lines.append("## 隔日交易推荐")
        lines.append("")
        lines.append("*未找到符合条件的股票*")
        lines.append("")

    # 3-5日超短推荐
    if report.short_term_pool and report.short_term_pool.stocks:
        lines.append("## 3-5日超短线推荐")
        lines.append("")
        lines.append("| 代码 | 名称 | 理由 | 买入区间 | 止损 | 止盈 | 持仓天数 | 风险 |")
        lines.append("|------|------|------|----------|------|------|---------|------|")

        for s in report.short_term_pool.stocks:
            lines.append(
                f"| {s.stock_code} | {s.stock_name} | {s.reason} | "
                f"{s.buy_price_min:.2f}-{s.buy_price_max:.2f} | {s.stop_loss:.2f} | "
                f"{s.take_profit:.2f} | {s.holding_days}天 | {s.risk_level.value} |"
            )
        lines.append("")
    else:
        lines.append("## 3-5日超短线推荐")
        lines.append("")
        lines.append("*未找到符合条件的股票*")
        lines.append("")

    # 历史点评
    if include_review and report.previous_review:
        lines.append("## 历史点评")
        lines.append("")
        lines.append(f"**点评日期**: {report.previous_review.review_date}")
        lines.append(f"**被点评日期**: {report.previous_review.reviewed_date}")
        lines.append("")

        if report.previous_review.summary:
            lines.append(report.previous_review.summary)
            lines.append("")

        if report.previous_review.suggestions:
            lines.append("### 建议详情")
            lines.append("")
            for item in report.previous_review.suggestions[:10]:
                status = "执行" if item.executed else "未执行"
                sign = '+' if item.actual_price_change > 0 else ''
                lines.append(f"- {item.stock_code} {item.stock_name}: {status}, 实际 {sign}{item.actual_price_change:.2f}%")
            lines.append("")

    # 风险提示
    lines.append("---")
    lines.append("**风险提示**: 本报告仅供参考，不构成投资建议。投资者据此操作，风险自担。")

    return "\n".join(lines)
