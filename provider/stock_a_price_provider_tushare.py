#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tushare as ts
import pandas as pd
import logging
import os
from typing import Dict, Any
from dotenv import load_dotenv

from utils.stock_utils import get_full_symbol
from utils.http_utils import retry_on_http_error
from provider.base_provider import SymbolDataProvider


class StockAPriceProviderTushare(SymbolDataProvider):
    """Tushare A股行情数据提供者（支持多种复权类型）"""

    def __init__(self):
        super().__init__()
        load_dotenv()
        tushare_token = os.environ.get('TUSHARE_TOKEN')
        if not tushare_token:
            raise ValueError("TUSHARE_TOKEN环境变量未设置")
        self.pro = ts.pro_api(tushare_token)

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_api(self, symbol: str, adj: str, start_date: str, end_date: str) -> pd.DataFrame:
        """获取指定复权类型的行情数据"""
        full_symbol = get_full_symbol(symbol, type='suffix')
        df = self.pro.daily(
            ts_code=full_symbol,
            start_date=start_date,
            end_date=end_date,
            adj=adj
        )
        return self._process_data(df, symbol)

    def _process_data(self, df: pd.DataFrame, symbol: str) -> pd.DataFrame:
        """数据处理通用方法"""
        if not df.empty:
            df['trade_date'] = pd.to_datetime(
                df['trade_date'], format='%Y%m%d')
            df = df.sort_values('trade_date').reset_index(drop=True)
            df['symbol'] = symbol
            df.rename(columns={'ts_code': 'symbol_full'}, inplace=True)
        return df

    def get_data(self, symbol: str) -> pd.DataFrame:
        """获取指定股票的价格数据（使用默认参数）
        
        Args:
            symbol: 股票代码
        
        Returns:
            股票价格数据DataFrame
        """
        self.logger.debug(f"开始获取默认股票价格数据: symbol={symbol}")
        try:
            # 使用默认参数调用带参数的方法
            return self.get_data_with_params(params={'symbol': symbol})
        except Exception as e:
            # 异常处理
            self.logger.error(f"获取默认股票价格数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()
    
    def get_data_with_params(self, params: dict) -> pd.DataFrame:
        """获取指定股票的价格数据，支持传入参数
        
        Args:
            params: 参数字典，支持的参数包括：
                symbol: 股票代码（必需）
                adjust_option: 复权选项，可选值：'all'(返回所有复权类型)、'qfq'(前复权)、'hfq'(后复权)、'none'(不复权)，默认为'all'
                start_date: 开始日期，格式为'YYYYMMDD'，默认为当前日期的前一年
                end_date: 结束日期，格式为'YYYYMMDD'，默认为当前日期
        
        Returns:
            股票价格数据DataFrame，当adjust_option='all'时包含adjust_type列标识不同的复权类型
        """
        from datetime import datetime, timedelta
        
        # 从参数字典中获取参数
        symbol = params.get('symbol')
        if not symbol:
            self.logger.error("参数中缺少股票代码symbol")
            return pd.DataFrame()
            
        adjust_option = params.get('adjust_option', 'all')
        start_date = params.get('start_date')
        end_date = params.get('end_date')
        
        # 设置默认日期范围
        if end_date is None:
            end_date = datetime.now().strftime('%Y%m%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
        
        # 验证adjust_option参数
        valid_options = ['all', 'qfq', 'hfq', 'none']
        if adjust_option not in valid_options:
            self.logger.warning(f"无效的复权选项 '{adjust_option}'，默认使用'all'")
            adjust_option = 'all'
        
        self.logger.debug(f"开始获取股票价格数据: symbol={symbol}, adjust_option={adjust_option}, start_date={start_date}, end_date={end_date}")
        
        # 获取所有复权类型的数据并合并
        if adjust_option == 'all':
            self.logger.debug(f"获取{symbol}三种复权类型数据 {start_date}-{end_date}")
            
            # 获取前复权数据
            df_qfq = self._fetch_api(symbol, 'qfq', start_date, end_date)
            if not df_qfq.empty:
                df_qfq['adjust_type'] = 'qfq'  # 添加复权类型标识
            
            # 获取后复权数据
            df_hfq = self._fetch_api(symbol, 'hfq', start_date, end_date)
            if not df_hfq.empty:
                df_hfq['adjust_type'] = 'hfq'  # 添加复权类型标识
            
            # 获取不复权数据
            df_none = self._fetch_api(symbol, None, start_date, end_date)
            if not df_none.empty:
                df_none['adjust_type'] = 'none'  # 添加复权类型标识
            
            # 合并所有复权类型的数据
            all_dfs = [df for df in [df_qfq, df_hfq, df_none] if not df.empty]
            if all_dfs:
                result_df = pd.concat(all_dfs, ignore_index=True)
                self.logger.debug(f"成功合并{symbol}三种复权类型数据，共{len(result_df)}条记录")
                return result_df
            else:
                self.logger.warning(f"未获取到{symbol}的任何复权类型数据")
                return pd.DataFrame()
        else:
            # 只返回指定复权类型的数据
            adj_desc = {'qfq': '前复权', 'hfq': '后复权', 'none': '不复权'}.get(adjust_option, '前复权')
            adj_type = None if adjust_option == 'none' else adjust_option
            self.logger.debug(f"获取{symbol}{adj_desc}数据 {start_date}-{end_date}")
            return self._fetch_api(symbol, adj_type, start_date, end_date)
