"""
配置加载工具
"""
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


class Config:
    """配置类"""

    _instance: Optional['Config'] = None
    _config: Dict[str, Any] = {}

    def __new__(cls, config_path: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config(config_path)
        return cls._instance

    def _load_config(self, config_path: Optional[str] = None):
        """加载配置文件"""
        if config_path is None:
            # 默认查找 config/settings.yaml
            config_path = Path(__file__).parent.parent.parent / "config" / "settings.yaml"

        if isinstance(config_path, str):
            config_path = Path(config_path)

        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}

        # 允许环境变量覆盖
        self._apply_env_overrides()

    def _apply_env_overrides(self):
        """应用环境变量覆盖"""
        env_mappings = {
            'STOCK_DATA_SOURCE_PRIMARY': ('data_source', 'primary'),
            'STOCK_DATA_SOURCE_FALLBACK': ('data_source', 'fallback'),
            'STOCK_ANALYSIS_MIN_TURNOVER': ('analysis', 'min_turnover'),
            'STOCK_ANALYSIS_MIN_MARKET_CAP': ('analysis', 'min_market_cap'),
            'STOCK_REPORT_DIR': ('storage', 'report_dir'),
            'STOCK_DB_PATH': ('storage', 'db_path'),
            'STOCK_LOG_LEVEL': ('logging', 'level'),
        }

        for env_key, path in env_mappings.items():
            env_value = os.environ.get(env_key)
            if env_value:
                self._set_nested(path, env_value)

    def _set_nested(self, path: tuple, value: Any):
        """设置嵌套配置值"""
        current = self._config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]

        # 尝试转换为正确类型
        if isinstance(value, str):
            if value.isdigit():
                value = int(value)
            elif value.replace('.', '').isdigit():
                value = float(value)
            elif value.lower() in ('true', 'false'):
                value = value.lower() == 'true'

        current[path[-1]] = value

    def get(self, *keys: str, default: Any = None) -> Any:
        """
        获取配置值
        例如: config.get('data_source', 'primary')
        """
        current = self._config
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def get_data_source_config(self) -> Dict[str, Any]:
        """获取数据源配置"""
        return self._config.get('data_source', {})

    def get_analysis_config(self) -> Dict[str, Any]:
        """获取分析配置"""
        return self._config.get('analysis', {})

    def get_storage_config(self) -> Dict[str, Any]:
        """获取存储配置"""
        return self._config.get('storage', {})

    def get_report_config(self) -> Dict[str, Any]:
        """获取报告配置"""
        return self._config.get('report', {})

    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self._config.get('logging', {})

    def reload(self, config_path: Optional[str] = None):
        """重新加载配置"""
        self._load_config(config_path)

    @property
    def primary_data_source(self) -> str:
        """获取主数据源"""
        return self.get('data_source', 'primary', default='akshare')

    @property
    def min_turnover(self) -> float:
        """获取最小成交量门槛"""
        return self.get('analysis', 'min_turnover', default=5000)

    @property
    def min_market_cap(self) -> float:
        """获取最小市值门槛"""
        return self.get('analysis', 'min_market_cap', default=50)

    @property
    def report_dir(self) -> str:
        """获取报告目录"""
        return self.get('storage', 'report_dir', default='data/reports')

    @property
    def db_path(self) -> str:
        """获取数据库路径"""
        return self.get('storage', 'db_path', default='data/stock_analysis.db')

    @property
    def log_level(self) -> str:
        """获取日志级别"""
        return self.get('logging', 'level', default='INFO')

    @property
    def proxy(self) -> Optional[str]:
        """获取代理地址"""
        return self.get('network', 'proxy', default=None)

    @property
    def connect_timeout(self) -> int:
        """获取连接超时"""
        return self.get('network', 'connect_timeout', default=10)

    @property
    def read_timeout(self) -> int:
        """获取读取超时"""
        return self.get('network', 'read_timeout', default=30)


def load_settings(config_path: Optional[str] = None) -> Config:
    """加载配置"""
    return Config(config_path)
