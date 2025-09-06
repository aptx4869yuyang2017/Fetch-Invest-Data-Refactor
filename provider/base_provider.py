#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from abc import ABC, abstractmethod
import logging
from typing import List, Dict, Any, Optional
import pandas as pd


class BaseDataProvider(ABC):
    """数据提供者抽象基类，定义统一接口"""

    def __init__(self):
        """初始化数据提供者"""
        self.logger = logging.getLogger(__name__)

    @abstractmethod
    def get_data(self) -> pd.DataFrame:
        """获取数据的抽象方法，子类必须实现

        Returns:
            数据DataFrame
        """
        pass


class SymbolDataProvider(BaseDataProvider):
    """标识符数据提供者抽象基类，用于获取单个金融产品（股票、基金等）的信息"""

    @abstractmethod
    def get_data(self, symbol: str) -> pd.DataFrame:
        """获取单个金融产品的数据

        Args:
            symbol: 金融产品标识符（股票代码、基金代码等）

        Returns:
            数据DataFrame
        """
        pass


class NonSymbolDataProvider(BaseDataProvider):
    """非标识符数据提供者抽象基类，用于获取不需要特定标识符的宏观指标等数据"""

    @abstractmethod
    def get_data(self) -> pd.DataFrame:
        """获取不需要特定标识符的数据

        Returns:
            数据DataFrame
        """
        pass

    def get_data_with_params(self, **kwargs) -> pd.DataFrame:
        """获取数据，支持传入参数

        Args:
            **kwargs: 其他参数，如起始年份、指标类型等

        Returns:
            数据DataFrame
        """
        raise NotImplementedError("子类必须实现get_data_with_params方法")
