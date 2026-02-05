"""
Tencent Finance API 数据采集器
使用腾讯财经接口获取大盘指数和A股数据，无需代理即可访问
"""
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

import requests

from ..models.entities import MarketIndex, StockData
from ..utils.config import load_settings
from ..utils.validators import validate_market_index, validate_stock_data

logger = logging.getLogger(__name__)

# Tencent API 配置
TENCENT_API_BASE = "https://qt.gtimg.cn/q"
BATCH_SIZE_LIMIT = 800  # Tencent API 每批最多800只


@dataclass
class TencentQuote:
    """从腾讯API解析的股票行情数据"""
    market: str          # "sh" 或 "sz"
    code: str           # 股票代码 (不含前缀)
    name: str           # 股票名称
    price: float        # 当前价格
    change_pct: float   # 涨跌幅
    volume: int         # 成交量 (股)
    turnover: float     # 成交额 (元)

    def __post_init__(self):
        # 确保 code 是纯数字
        self.code = self.code.strip()


@dataclass
class TencentIndex:
    """从腾讯API解析的指数数据"""
    code: str          # 指数代码 (含前缀, 如 sh000001)
    name: str          # 指数名称
    current: float      # 当前点位
    change_pct: float  # 涨跌幅


def parse_tencent_response(text: str) -> List[TencentQuote]:
    """
    解析腾讯API响应数据

    腾讯API返回格式:
    v_sh000001="1~上证指数~000001~4075.92~4082.20~4075.03~596722236~0.56~0.01~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~2025/02/05 14:30:00~NA~NA~NA~NA~NA~NA~NA~NA~NA~NA"

    字段说明 (~分隔):
    ~1  市场代码  "1"=沪A, "51"=沪A extended
    ~2  名称
    ~3  代码
    ~4  当前价
    ~5  昨收价
    ~6  涨跌幅
    ~7  涨跌额
    ~8  成交量(股)
    ~9  成交额(元)
    ...
    """
    quotes: List[TencentQuote] = []

    for line in text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue

        # 解析格式: v_sh000001="1~上证指数~000001~..."
        # 或: v_sz000001="51~平安银行~000001~11.09~...
        match = re.match(r'v_(sh|sz)(\d+)="(.+)"', line)
        if not match:
            continue

        market = match.group(1)  # "sh" 或 "sz"
        code = match.group(2)     # 纯数字代码
        data_str = match.group(3)  # ~分隔的数据

        parts = data_str.split('~')

        try:
            # 提取字段
            name = parts[1].strip() if len(parts) > 1 else ''

            # 价格
            price_str = parts[3].strip() if len(parts) > 3 else '0'
            price = float(price_str) if price_str else 0.0

            # 涨跌幅 (位置32, 在时间戳之后)
            change_pct = 0.0
            if len(parts) > 32:
                change_str = parts[32].strip()
                change_pct = float(change_str) if change_str and change_str != '-' else 0.0

            # 成交量
            volume_str = parts[6].strip() if len(parts) > 6 else '0'
            volume = int(volume_str) if volume_str else 0

            # 成交额
            turnover_str = parts[7].strip() if len(parts) > 7 else '0'
            turnover = float(turnover_str) if turnover_str else 0.0

            # 跳过无效数据
            if price <= 0 or price > 100000:
                continue

            quote = TencentQuote(
                market=market,
                code=code,
                name=name,
                price=price,
                change_pct=change_pct,
                volume=volume,
                turnover=turnover,
            )
            quotes.append(quote)

        except (ValueError, IndexError) as e:
            logger.warning(f"[WARN] Failed to parse Tencent response line: {e}")
            continue

    return quotes


def parse_tencent_index_response(text: str) -> List[TencentIndex]:
    """
    解析腾讯API的指数响应

    腾讯API指数返回格式:
    v_sh000001="1~上证指数~000001~4075.92~4102.20~4075.03~596722236~0~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~0.00~0~~20260205161414~-26.28~-0.64~..."

    字段说明 (~分隔):
    ~0  市场代码  "1"=沪A, "51"=深A
    ~1  名称
    ~2  代码
    ~3  当前点位
    ~4  昨收价
    ~5  涨跌额
    ...
    ~30 时间戳
    ~31 涨跌额
    ~32 涨跌幅
    """
    indices: List[TencentIndex] = []

    for line in text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue

        match = re.match(r'v_(sh|sz)(\d+)="(.+)"', line)
        if not match:
            continue

        market = match.group(1)
        code = match.group(2)
        full_code = f"{market}{code}"
        data_str = match.group(3)
        parts = data_str.split('~')

        try:
            name = parts[1].strip() if len(parts) > 1 else ''
            current_str = parts[3].strip() if len(parts) > 3 else '0'
            current = float(current_str) if current_str else 0.0

            # 涨跌幅在位置32 (索引32)
            change_pct = 0.0
            if len(parts) > 32:
                change_str = parts[32].strip()
                change_pct = float(change_str) if change_str and change_str != '-' else 0.0

            if current > 0:
                indices.append(TencentIndex(
                    code=full_code,
                    name=name,
                    current=current,
                    change_pct=change_pct,
                ))

        except (ValueError, IndexError):
            continue

    return indices


class TencentCollector:
    """腾讯财经数据采集器"""

    def __init__(self):
        self.config = load_settings()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': '*/*',
            'Referer': 'https://www.qq.com/',
        })

    def _fetch(self, url: str) -> str:
        """
        获取腾讯API数据
        """
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"[ERROR] Failed to fetch from Tencent API: {e}")
            raise

    def get_indices(self, codes: Optional[List[str]] = None) -> List[TencentIndex]:
        """
        获取大盘指数数据

        Args:
            codes: 指数代码列表，默认为主要指数

        Returns:
            TencentIndex列表
        """
        if codes is None:
            codes = [
                'sh000001',  # 上证指数
                'sz399001',  # 深证成指
                'sz399006',  # 创业板指
                'sh000688',  # 科创50
            ]

        url = f"{TENCENT_API_BASE}={','.join(codes)}"
        try:
            text = self._fetch(url)
            indices = parse_tencent_index_response(text)
            logger.info(f"[OK] Fetched {len(indices)} indices from Tencent API")
            return indices
        except requests.RequestException as e:
            logger.error(f"[ERROR] Failed to fetch indices: {e}")
            return []

    def get_stocks(self, batch_size: int = BATCH_SIZE_LIMIT) -> List[TencentQuote]:
        """
        获取全部A股数据

        Args:
            batch_size: 每批获取的数量，最大800

        Returns:
            TencentQuote列表
        """
        all_quotes: List[TencentQuote] = []

        # 生成A股代码列表
        # 沪市: sh000001 - sh000900 (900只)
        # 深市: sz000001 - sz003000 (3000+只)

        # 分批获取
        all_codes: List[str] = []

        # 沪市
        for i in range(1, 1000):
            all_codes.append(f"sh{str(i).zfill(6)}")

        # 深市
        for i in range(1, 5000):
            all_codes.append(f"sz{str(i).zfill(6)}")

        # 分批请求
        for i in range(0, len(all_codes), batch_size):
            batch = all_codes[i:i + batch_size]
            url = f"{TENCENT_API_BASE}={','.join(batch)}"

            try:
                text = self._fetch(url)
                quotes = parse_tencent_response(text)
                all_quotes.extend(quotes)
                logger.info(f"[OK] Fetched batch {i // batch_size + 1}: {len(quotes)} stocks")
            except requests.RequestException as e:
                logger.error(f"[ERROR] Failed to fetch batch {i // batch_size + 1}: {e}")
                continue

        logger.info(f"[OK] Total stocks fetched from Tencent API: {len(all_quotes)}")
        return all_quotes

    def get_stock_batch(self, codes: List[str]) -> List[TencentQuote]:
        """
        批量获取指定股票数据

        Args:
            codes: 股票代码列表 (含前缀，如 sh600519)

        Returns:
            TencentQuote列表
        """
        if not codes:
            return []

        # 限制每批数量
        codes = codes[:BATCH_SIZE_LIMIT]
        url = f"{TENCENT_API_BASE}={','.join(codes)}"

        try:
            text = self._fetch(url)
            quotes = parse_tencent_response(text)
            return quotes
        except requests.RequestException as e:
            logger.error(f"[ERROR] Failed to fetch stock batch: {e}")
            return []


def tencent_to_stock_data(quote: TencentQuote) -> StockData:
    """
    将 TencentQuote 转换为内部 StockData 实体

    注意: 腾讯API只提供收盘价，OHLC数据需要估算或从其他来源获取
    """
    return StockData(
        code=f"{quote.market}{quote.code}",
        name=quote.name,
        close=quote.price,
        open=quote.price / (1 + quote.change_pct / 100) if quote.change_pct != 0 else quote.price,
        high=quote.price * 1.02,  # 估算
        low=quote.price * 0.98,    # 估算
        change_pct=quote.change_pct,
        volume=quote.volume,
        turnover=quote.turnover,
    )


def tencent_to_market_index(tencent_index: TencentIndex) -> MarketIndex:
    """将 TencentIndex 转换为内部 MarketIndex 实体"""
    return MarketIndex(
        code=tencent_index.code,
        name=tencent_index.name,
        close=tencent_index.current,
        change_pct=tencent_index.change_pct,
        volume=0,  # 腾讯指数API不提供成交量
        turnover=0.0,
        timestamp=datetime.now(),
    )


# 便捷函数：测试腾讯API连接
def test_tencent_connectivity() -> bool:
    """测试腾讯API是否可访问"""
    collector = TencentCollector()
    try:
        indices = collector.get_indices()
        return len(indices) > 0
    except Exception:
        return False
