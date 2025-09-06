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
    def get_data(self, params) -> pd.DataFrame:
        """获取数据的抽象方法，子类必须实现

        Returns:
            数据DataFrame
        """
        pass
