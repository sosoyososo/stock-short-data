"""
SQLite存储层
"""
import sqlite3
import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional, List, Any, Dict

from ..models.entities import (
    TradingDay, MarketIndex, StockData, DailyReport, StockPool
)


class SQLiteStorage:
    """SQLite存储类"""

    def __init__(self, db_path: str = "data/stock_analysis.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 创建交易日表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trading_days (
                date TEXT PRIMARY KEY,
                is_first_after_holiday INTEGER DEFAULT 0,
                is_monday INTEGER DEFAULT 0,
                special_event TEXT
            )
        ''')

        # 创建大盘指数表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_indices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                code TEXT,
                name TEXT,
                close REAL,
                change_pct REAL,
                volume INTEGER,
                turnover REAL,
                timestamp TEXT,
                UNIQUE(date, code)
            )
        ''')

        # 创建个股数据表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stock_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                code TEXT,
                name TEXT,
                close REAL,
                open REAL,
                high REAL,
                low REAL,
                change_pct REAL,
                volume INTEGER,
                turnover REAL,
                market_cap REAL,
                is_limit_up INTEGER,
                is_limit_down INTEGER,
                consecutive_days INTEGER,
                UNIQUE(date, code)
            )
        ''')

        # 创建报告表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_date TEXT,
                target_date TEXT,
                report_data TEXT,
                generated_at TEXT,
                UNIQUE(report_date, target_date)
            )
        ''')

        conn.commit()
        conn.close()

    def _connect(self) -> sqlite3.Connection:
        """获取数据库连接"""
        return sqlite3.connect(self.db_path)

    def save_trading_day(self, trading_day: TradingDay):
        """保存交易日信息"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO trading_days
            (date, is_first_after_holiday, is_monday, special_event)
            VALUES (?, ?, ?, ?)
        ''', (
            trading_day.date.isoformat(),
            int(trading_day.is_first_after_holiday),
            int(trading_day.is_monday),
            trading_day.special_event
        ))
        conn.commit()
        conn.close()

    def get_trading_day(self, date: date) -> Optional[TradingDay]:
        """获取交易日信息"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM trading_days WHERE date = ?', (date.isoformat(),))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        return TradingDay(
            date=datetime.strptime(row[0], "%Y-%m-%d").date(),
            is_first_after_holiday=bool(row[1]),
            is_monday=bool(row[2]),
            special_event=row[3]
        )

    def save_market_index(self, trading_date: date, index: MarketIndex):
        """保存大盘指数"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO market_indices
            (date, code, name, close, change_pct, volume, turnover, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            trading_date.isoformat(),
            index.code,
            index.name,
            index.close,
            index.change_pct,
            index.volume,
            index.turnover,
            index.timestamp.isoformat()
        ))
        conn.commit()
        conn.close()

    def save_market_indices(self, trading_date: date, indices: List[MarketIndex]):
        """保存多个大盘指数"""
        conn = self._connect()
        cursor = conn.cursor()
        for index in indices:
            cursor.execute('''
                INSERT OR REPLACE INTO market_indices
                (date, code, name, close, change_pct, volume, turnover, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trading_date.isoformat(),
                index.code,
                index.name,
                index.close,
                index.change_pct,
                index.volume,
                index.turnover,
                index.timestamp.isoformat()
            ))
        conn.commit()
        conn.close()

    def get_market_indices(self, trading_date: date) -> List[MarketIndex]:
        """获取某日的大盘指数"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM market_indices WHERE date = ?', (trading_date.isoformat(),))
        rows = cursor.fetchall()
        conn.close()

        indices = []
        for row in rows:
            indices.append(MarketIndex(
                code=row[2],
                name=row[3],
                close=row[4],
                change_pct=row[5],
                volume=row[6],
                turnover=row[7],
                timestamp=datetime.fromisoformat(row[8])
            ))
        return indices

    def save_stock_data(self, trading_date: date, stocks: List[StockData]):
        """保存个股数据"""
        conn = self._connect()
        cursor = conn.cursor()
        for stock in stocks:
            cursor.execute('''
                INSERT OR REPLACE INTO stock_data
                (date, code, name, close, open, high, low, change_pct,
                 volume, turnover, market_cap, is_limit_up, is_limit_down, consecutive_days)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trading_date.isoformat(),
                stock.code,
                stock.name,
                stock.close,
                stock.open,
                stock.high,
                stock.low,
                stock.change_pct,
                stock.volume,
                stock.turnover,
                stock.market_cap,
                int(stock.is_limit_up),
                int(stock.is_limit_down),
                stock.consecutive_days
            ))
        conn.commit()
        conn.close()

    def get_stock_data(self, trading_date: date) -> List[StockData]:
        """获取某日的个股数据"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM stock_data WHERE date = ?', (trading_date.isoformat(),))
        rows = cursor.fetchall()
        conn.close()

        stocks = []
        for row in rows:
            stocks.append(StockData(
                code=row[2],
                name=row[3],
                close=row[4],
                open=row[5],
                high=row[6],
                low=row[7],
                change_pct=row[8],
                volume=row[9],
                turnover=row[10],
                market_cap=row[11],
                is_limit_up=bool(row[12]),
                is_limit_down=bool(row[13]),
                consecutive_days=row[14]
            ))
        return stocks

    def save_daily_report(self, report: DailyReport):
        """保存每日报告"""
        conn = self._connect()
        cursor = conn.cursor()

        # 将报告转为JSON存储
        report_data = self._report_to_dict(report)

        cursor.execute('''
            INSERT OR REPLACE INTO daily_reports
            (report_date, target_date, report_data, generated_at)
            VALUES (?, ?, ?, ?)
        ''', (
            report.report_date.isoformat(),
            report.target_date.isoformat(),
            json.dumps(report_data, ensure_ascii=False, default=str),
            report.generated_at.isoformat()
        ))
        conn.commit()
        conn.close()

    def get_daily_report(self, report_date: date, target_date: date) -> Optional[DailyReport]:
        """获取每日报告"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM daily_reports
            WHERE report_date = ? AND target_date = ?
        ''', (report_date.isoformat(), target_date.isoformat()))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        report_data = json.loads(row[3])
        return self._dict_to_report(report_data)

    def list_reports(self, start_date: Optional[date] = None,
                     end_date: Optional[date] = None) -> List[tuple]:
        """列出报告"""
        conn = self._connect()
        cursor = conn.cursor()

        query = 'SELECT report_date, target_date, generated_at FROM daily_reports'
        params = []

        if start_date and end_date:
            query += ' WHERE report_date BETWEEN ? AND ?'
            params = [start_date.isoformat(), end_date.isoformat()]
        elif start_date:
            query += ' WHERE report_date >= ?'
            params = [start_date.isoformat()]
        elif end_date:
            query += ' WHERE report_date <= ?'
            params = [end_date.isoformat()]

        query += ' ORDER BY report_date DESC'

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [(datetime.fromisoformat(r[0]), datetime.fromisoformat(r[1]),
                 datetime.fromisoformat(r[2])) for r in rows]

    def _report_to_dict(self, report: DailyReport) -> Dict[str, Any]:
        """将报告转为字典"""
        return {
            'report_date': report.report_date.isoformat(),
            'target_date': report.target_date.isoformat(),
            'generated_at': report.generated_at.isoformat(),
            'market_summary': None if report.market_summary is None else {
                'market_sentiment': report.market_summary.market_sentiment,
                'sentiment_score': report.market_summary.sentiment_score,
                'indices': [
                    {
                        'code': idx.code,
                        'name': idx.name,
                        'close': idx.close,
                        'change_pct': idx.change_pct,
                        'volume': idx.volume,
                        'turnover': idx.turnover
                    }
                    for idx in report.market_summary.indices
                ]
            },
            'up_down_stats': None if report.up_down_stats is None else {
                'total': report.up_down_stats.total,
                'up': report.up_down_stats.up,
                'down': report.up_down_stats.down,
                'flat': report.up_down_stats.flat,
                'limit_up': report.up_down_stats.limit_up,
                'limit_down': report.up_down_stats.limit_down
            },
            'hot_sectors': [
                {'name': s.name, 'change_pct': s.change_pct,
                 'up_count': s.up_count, 'total_count': s.total_count}
                for s in report.hot_sectors
            ]
        }

    def _dict_to_report(self, data: Dict[str, Any]) -> DailyReport:
        """将字典转为报告"""
        from ..models.entities import MarketSummary, MarketIndex, UpDownStats, HotSector

        report = DailyReport(
            report_date=datetime.fromisoformat(data['report_date']).date(),
            target_date=datetime.fromisoformat(data['target_date']).date(),
            generated_at=datetime.fromisoformat(data['generated_at'])
        )

        if data.get('market_summary'):
            ms_data = data['market_summary']
            indices = [MarketIndex(**idx) for idx in ms_data['indices']]
            report.market_summary = MarketSummary(
                indices=indices,
                market_sentiment=ms_data['market_sentiment'],
                sentiment_score=ms_data['sentiment_score']
            )

        if data.get('up_down_stats'):
            uds_data = data['up_down_stats']
            report.up_down_stats = UpDownStats(**uds_data)

        report.hot_sectors = [HotSector(**s) for s in data.get('hot_sectors', [])]

        return report
