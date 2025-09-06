#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
from typing import List, Dict, Any, Optional, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import pandas as pd
import time
from datetime import datetime
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class ThreadFetcher:
    """通用的多线程数据获取器，支持各种类型的数据提供者"""

    def __init__(self, max_workers: int = 5, delay: float = 0.5,
                 merge_results: bool = True, use_cache: bool = False,
                 cache_dir: str = "cache"):
        """初始化多线程数据获取器

        Args:
            max_workers: 最大线程数，默认为5
            delay: 每个请求之间的延迟时间(秒)，默认为0.5秒
            merge_results: 是否合并结果为一个DataFrame，默认为True
            use_cache: 是否使用缓存，默认为False
            cache_dir: 缓存目录，默认为"cache"
        """
        self.logger = logging.getLogger(__name__)
        self.max_workers = max_workers
        self.delay = delay
        self.merge_results = merge_results
        self.use_cache = use_cache
        self.cache_dir = cache_dir

        # 初始化缓存（如果需要）
        if self.use_cache:
            try:
                from utils.cache_utils import FileCache
                self.cache = FileCache(cache_dir)
                self.logger.info(f"已启用缓存，缓存目录: {cache_dir}")
            except ImportError:
                self.logger.warning("无法导入缓存模块，将禁用缓存功能")
                self.use_cache = False

    def run(self, provider: Any, params: Dict[str, Any] = None) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """运行数据获取任务

        Args:
            provider: 数据提供者实例
            params: 参数字典，包含获取数据所需的参数
            storage: 存储实例，用于保存获取的数据

        Returns:
            获取的数据，格式取决于merge_results参数
        """
        # 如果params为None，设置为空字典
        if params is None:
            params = {}

        # 检查提供者是否有效
        if not hasattr(provider, 'get_data'):
            raise ValueError("提供者必须具有get_data方法")

        # 解析参数
        symbols = params.get('symbols', None)
        symbol = params.get('symbol', None)

        # 确定是单股票还是多股票获取
        if symbol is not None:
            # 单股票获取
            self.logger.info(f"开始获取单个股票数据: {symbol}")
            data = self._fetch_single(provider, params)

            return data
        elif symbols is not None:
            # 多股票批量获取
            self.logger.info(f"开始批量获取 {len(symbols)} 只股票的数据")

            # 更新参数，去掉symbols，添加单个symbol参数
            base_params = params.copy()
            base_params.pop('symbols', None)

            data = self._fetch_multiple(provider, symbols, base_params)

            return data
        else:
            # 无标识符数据获取
            self.logger.info("开始获取 no symbol 数据")
            data = self._fetch_non_symbol(provider, params)

            return data

    def _fetch_single(self, provider: Any, params: Dict[str, Any]) -> pd.DataFrame:
        """获取单个股票的数据

        Args:
            provider: 数据提供者实例
            params: 参数字典

        Returns:
            数据DataFrame
        """
        symbol = params.get('symbol')
        cache_key = f"{provider.__class__.__name__}_{symbol}_{str(params)}"

        # 尝试从缓存获取数据
        if self.use_cache:
            cached_data = self.cache.get(cache_key)
            if cached_data is not None:
                self.logger.debug(f"从缓存获取股票 {symbol} 的数据")
                return pd.DataFrame(cached_data)

        try:
            time.sleep(self.delay)  # 添加延迟
            df = provider.get_data(**params)

            if df.empty:
                self.logger.warning(f"未获取到股票 {symbol} 的数据")
            else:
                self.logger.debug(f"成功获取股票 {symbol} 的数据，共 {len(df)} 条记录")

                # 缓存数据
                if self.use_cache:
                    # 将DataFrame转换为字典，同时处理日期类型
                    records = df.to_dict(orient='records')
                    # 遍历所有记录，将date和datetime类型转换为字符串
                    for record in records:
                        for key, value in record.items():
                            if isinstance(value, (pd.Timestamp, datetime)):
                                record[key] = value.strftime('%Y-%m-%d')
                            elif hasattr(value, 'isoformat'):
                                record[key] = str(value)
                    self.cache.set(cache_key, records)

            return df
        except Exception as e:
            self.logger.error(f"获取股票 {symbol} 的数据失败: {str(e)}", exc_info=True)
            return pd.DataFrame()

    def _fetch_multiple(self, provider: Any, symbols: List[str], base_params: Dict[str, Any]) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """批量获取多个股票的数据

        Args:
            provider: 数据提供者实例
            symbols: 股票代码列表
            base_params: 基础参数字典

        Returns:
            合并后的DataFrame或数据字典
        """
        results = {}

        def fetch_single(symbol):
            params = base_params.copy()
            params['symbol'] = symbol
            return symbol, self._fetch_single(provider, params)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_symbol = {executor.submit(
                fetch_single, symbol): symbol for symbol in symbols}

            # 使用tqdm创建进度条
            with tqdm(total=len(symbols), desc=f"获取 {provider.__class__.__name__} 数据") as pbar:
                # 获取完成的任务结果
                for future in as_completed(future_to_symbol):
                    symbol, df = future.result()
                    results[symbol] = df
                    pbar.update(1)

        # 统计成功获取的数量
        success_count = sum(1 for df in results.values() if not df.empty)
        self.logger.info(f"批量获取完成，成功率: {success_count}/{len(symbols)}")

        # 如果需要合并结果
        if self.merge_results:
            # 先收集所有非空的DataFrame到列表中，然后一次性合并
            dfs_to_merge = []
            for symbol, df in results.items():
                if not df.empty:
                    # 确保添加股票代码列（如果不存在）
                    df_copy = df.copy()
                    if 'symbol' not in df_copy.columns:
                        df_copy['symbol'] = symbol
                    dfs_to_merge.append(df_copy)

            # 一次性合并所有DataFrame
            merged_df = pd.concat(
                dfs_to_merge, ignore_index=True) if dfs_to_merge else pd.DataFrame()

            self.logger.info(f"已将 {success_count} 只股票的数据合并为一个DataFrame")
            return merged_df

        return results

    def _fetch_non_symbol(self, provider: Any, params: Dict[str, Any]) -> pd.DataFrame:
        """获取无标识符的数据

        Args:
            provider: 数据提供者实例
            params: 参数字典

        Returns:
            数据DataFrame
        """
        cache_key = f"{provider.__class__.__name__}_non_symbol_{str(params)}"

        # 尝试从缓存获取数据
        if self.use_cache:
            cached_data = self.cache.get(cache_key)
            if cached_data is not None:
                self.logger.debug("从缓存获取无标识符数据")
                return pd.DataFrame(cached_data)

        try:
            time.sleep(self.delay)  # 添加延迟

            # 尝试调用带参数的方法
            if hasattr(provider, 'get_data_with_params'):
                df = provider.get_data_with_params(**params)
            else:
                df = provider.get_data()

            if df.empty:
                self.logger.warning("未获取到无标识符数据")
            else:
                self.logger.debug(f"成功获取无标识符数据，共 {len(df)} 条记录")

                # 缓存数据
                if self.use_cache:
                    self.cache.set(cache_key, df.to_dict(orient='records'))

            return df
        except Exception as e:
            self.logger.error(f"获取无标识符数据失败: {str(e)}", exc_info=True)
            return pd.DataFrame()
