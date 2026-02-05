"""
数据采集命令
"""
from datetime import date
from typing import Optional

import click

from ..collectors.market import MarketCollector
from ..collectors.stocks import StockCollector
from ..collectors.funds import FundCollector
from ..collectors.trades import TradeCollector
from ..storage.sqlite import SQLiteStorage
from ..utils.dates import get_last_trading_day
from ..utils.config import load_settings


@click.group()
def collect_group():
    """采集市场数据"""
    pass


@collect_group.command()
@click.option('--date', '-d', type=str, help='指定日期，格式 YYYY-MM-DD')
@click.option('--sources', '-s', type=str, default='all',
              help='数据源类型: market, stocks, funds, trades, all')
@click.option('--output', '-o', type=click.Choice(['json', 'human']), default='human',
              help='输出格式')
def collect(date: Optional[str], sources: str, output: str):
    """
    采集市场数据

    示例:
        python -m src.cli.main collect
        python -m src.cli.main collect --date 2026-02-05
        python -m src.cli.main collect --sources market,stocks
    """
    from datetime import datetime

    # 解析日期
    trading_date = date.today()
    if date:
        try:
            trading_date = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            click.echo(f"[ERROR] 无效的日期格式: {date}，使用今日日期")
            trading_date = date.today()

    # 获取最近交易日
    last_trading_day = get_last_trading_day(trading_date)

    config = load_settings()
    storage = SQLiteStorage(db_path=config.db_path)

    results = {
        'date': last_trading_day.isoformat(),
        'market': {'success': False, 'count': 0},
        'stocks': {'success': False, 'count': 0},
        'funds': {'success': False, 'count': 0},
        'trades': {'success': False, 'count': 0}
    }

    click.echo(f"[INFO] 开始采集 {last_trading_day} 的数据...")

    # 采集大盘指数
    if sources in ('all', 'market'):
        try:
            click.echo("[INFO] 采集大盘指数...")
            market_collector = MarketCollector()
            indices = market_collector.collect()

            if indices:
                storage.save_market_indices(last_trading_day, indices)
                results['market'] = {'success': True, 'count': len(indices)}
                click.echo(f"[OK] 大盘指数: {len(indices)} 条")
            else:
                click.echo("[WARN] 未获取到大盘指数数据")

        except Exception as e:
            click.echo(f"[ERROR] 大盘指数采集失败: {e}")

    # 采集个股数据
    if sources in ('all', 'stocks'):
        try:
            click.echo("采集个股数据...")
            stock_collector = StockCollector()
            stocks = stock_collector.collect()

            if stocks:
                storage.save_stock_data(last_trading_day, stocks)
                results['stocks'] = {'success': True, 'count': len(stocks)}
                click.echo(f"[OK] 个股数据: {len(stocks)} 只")
            else:
                click.echo("[WARN] 未获取到个股数据")

        except Exception as e:
            click.echo(f"[ERROR] 个股数据采集失败: {e}")

    # 采集资金流向
    if sources in ('all', 'funds'):
        try:
            click.echo("[INFO] 采集资金流向...")
            fund_collector = FundCollector()
            flow = fund_collector.collect()

            results['funds'] = {'success': True, 'count': 1}
            click.echo(f"[OK] 资金流向: 主力净流入 {flow.net_inflow_main:,.0f}")

        except Exception as e:
            click.echo(f"[ERROR] 资金流向采集失败: {e}")

    # 采集龙虎榜
    if sources in ('all', 'trades'):
        try:
            click.echo("[INFO] 采集龙虎榜...")
            trade_collector = TradeCollector()
            lhb_data = trade_collector.collect(last_trading_day.isoformat())

            results['trades'] = {'success': True, 'count': len(lhb_data)}
            click.echo(f"[OK] 龙虎榜: {len(lhb_data)} 只股票")

        except Exception as e:
            click.echo(f"[ERROR] 龙虎榜采集失败: {e}")

    # 输出结果
    click.echo("\n" + "="*50)
    click.echo(f"数据采集完成: {last_trading_day}")
    click.echo("="*50)

    if output == 'json':
        import json
        click.echo(json.dumps(results, indent=2, ensure_ascii=False, default=str))
    else:
        for source, result in results.items():
            status = "[OK]" if result['success'] else "[--]"
            click.echo(f"  {status:4} {source:10}: {result.get('count', 0)}")

    click.echo("\n[INFO] 数据已保存到本地数据库")
