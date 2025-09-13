#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""数据提供者包"""

# 导出基类
from provider.base_provider import BaseDataProvider

# 导出工厂类
from provider.factory import ProviderFactory

# 导出具体的提供者类
try:
    from provider.fund_open_provider_akshare import FundOpenProviderAkshare
except ImportError:
    pass

try:
    from provider.stock_a_price_provider_tushare import StockAPriceProviderTushare
except ImportError:
    pass

try:
    from provider.fin_a_main_business_provider import FinAMainBusinessProvider
except ImportError:
    pass

try:
    from provider.macro_money_supply_provider_tushare import MacroMoneySupplyProviderTushare
except ImportError:
    pass

try:
    from provider.macro_social_finance_provider_tushare import MacroSocialFinanceProviderTushare
except ImportError:
    pass

try:
    from provider.macro_gdp_provider_tushare import MacroGdpProviderTushare
except ImportError:
    pass

__all__ = [
    'BaseDataProvider',
    'ProviderFactory',
    'FundOpenProviderAkshare',
    'StockAPriceProviderTushare',
    'FinAMainBusinessProvider',
    'MacroMoneySupplyProviderTushare',
    'MacroSocialFinanceProviderTushare',
    'MacroGdpProviderTushare'
]