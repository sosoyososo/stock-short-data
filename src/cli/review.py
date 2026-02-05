"""
历史点评命令
"""
from datetime import date, datetime, timedelta
from typing import Optional

import click

from ..storage.file_io import JSONFileStorage
from ..analysis.review import ReviewAnalyzer
from ..utils.dates import get_last_trading_day
from ..utils.config import load_settings


@click.group()
def review_group():
    """查看历史点评"""
    pass


@review_group.command()
@click.option('--date', '-d', type=str, help='指定被点评的日期，格式 YYYY-MM-DD')
@click.option('--output', '-o', type=click.Choice(['markdown', 'json']), default='markdown',
              help='输出格式')
def review(date: Optional[str], output: str):
    """
    查看历史点评

    示例:
        python -m src.cli.main review
        python -m src.cli.main review --date 2026-02-04
    """
    from datetime import datetime as dt

    config = load_settings()
    file_storage = JSONFileStorage()

    # 解析日期
    target_date = date.today()
    if date:
        try:
            target_date = dt.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            click.echo(f"[ERROR] 无效的日期格式: {date}")
            return

    # 获取该日期的报告
    report = file_storage.load_report(target_date)

    if not report:
        click.echo(f"[ERROR] 未找到 {target_date} 的报告")
        return

    if not report.previous_review:
        click.echo(f"[INFO] {target_date} 无历史点评")
        return

    review = report.previous_review

    if output == 'markdown':
        click.echo(f"# 历史点评 - {review.reviewed_date}")
        click.echo("")
        click.echo(f"**点评日期**: {review.review_date}")
        click.echo(f"**点评日期**: {review.review_date}")
        click.echo("")
        click.echo(f"## 统计")
        click.echo(f"- 执行建议: {review.total_executed} 条")
        click.echo(f"- 预估收益: {review.total_profit:+.1f}%")
        click.echo(f"- 命中率: {review.hit_rate:.0f}%")
        click.echo("")
        click.echo(f"## 总结")
        click.echo(review.summary)
        click.echo("")

        if review.suggestions:
            click.echo("## 建议详情")
            for item in review.suggestions:
                status = "执行" if item.executed else "未执行"
                sign = '+' if item.actual_price_change > 0 else ''
                click.echo(f"- {item.stock_code} {item.stock_name}")
                click.echo(f"  - 建议类型: {item.suggestion_type}")
                click.echo(f"  - 执行状态: {status}")
                click.echo(f"  - 实际走势: {sign}{item.actual_price_change:.2f}%")
                if item.deviation:
                    click.echo(f"  - 偏差分析: {item.deviation}")
                click.echo("")

    else:  # json
        import json
        click.echo(json.dumps({
            'review_date': str(review.review_date),
            'reviewed_date': str(review.reviewed_date),
            'total_executed': review.total_executed,
            'total_profit': review.total_profit,
            'hit_rate': review.hit_rate,
            'summary': review.summary,
            'suggestions': [
                {
                    'stock_code': s.stock_code,
                    'stock_name': s.stock_name,
                    'suggestion_type': s.suggestion_type,
                    'executed': s.executed,
                    'actual_price_change': s.actual_price_change,
                    'deviation': s.deviation
                }
                for s in review.suggestions
            ]
        }, indent=2, ensure_ascii=False))


@review_group.command(name='list')
@click.option('--limit', '-l', type=int, default=10, help='显示数量')
def list_reviews(limit: int):
    """
    列出历史点评
    """
    config = load_settings()
    file_storage = JSONFileStorage()

    # 获取最近的报告
    end_date = date.today()
    start_date = end_date - timedelta(days=30)

    reports = file_storage.list_reports(start_date, end_date)

    if not reports:
        click.echo("[INFO] 暂无历史报告")
        return

    click.echo("# 历史点评列表")
    click.echo("")
    click.echo("| 日期 | 点评 | 命中率 | 收益 |")
    click.echo("|------|------|--------|------|")

    for report_date, target_date, generated_at in reports[:limit]:
        report = file_storage.load_report(report_date)

        if report and report.previous_review:
            review = report.previous_review
            hit_rate = f"{review.hit_rate:.0f}%" if review.hit_rate > 0 else "N/A"
            profit = f"{review.total_profit:+.1f}%" if review.total_profit != 0 else "0%"
            click.echo(f"| {report_date} | 有 | {hit_rate} | {profit} |")
        else:
            click.echo(f"| {report_date} | 无 | N/A | N/A |")
