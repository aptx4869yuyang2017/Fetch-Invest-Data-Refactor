import logging
from pathlib import Path

from datautils import FileStorage, DBStorage

from fetcher.thread_fetcher import ThreadFetcher
from fetcher.stock_a_all_code_fetcher import StockAAllCodeFetcher

fs = FileStorage()
db = DBStorage()


def save_data(data, data_name):
    """保存数据到CSV和Parquet文件

    参数:
        data: DataFrame对象
        data_name: 字符串，表示数据名称
    """
    logger = logging.getLogger(__name__)
    if not data.empty:
        fs.save_to_csv(data.head(1000), data_name)
        fs.save_to_parquet(data, data_name)
        logger.info(
            f'{data_name}数据已成功保存，共 {len(data)} 行，{len(data.columns)} 列记录')
        logger.info('-' * 50)  # 添加分隔线
    else:
        logger.warning(f'未能获取到{data_name}数据')


def setup_logging(level_str='INFO'):
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)

    # 将字符串日志级别转换为logging模块的级别常量
    level = getattr(logging, level_str.upper(), logging.INFO)

    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/app.log'),
            logging.StreamHandler()
        ]
    )


def fetch_main_business_data():
    """获取A股股票主营业务数据的函数"""
    logger = logging.getLogger(__name__)
    logger.info('开始执行fetch_main_business_data...')

    try:
        from provider.factory import ProviderFactory

        # 获取股票列表
        stock_code_fetcher = StockAAllCodeFetcher()
        stock_list = stock_code_fetcher.get_all_stock_codes()
        logger.info(f'成功获取 {len(stock_list)} 个股票代码')

        sample_stocks = stock_list[:]
        logger.info(f'将获取 {len(sample_stocks)} 个股票的主营业务数据')

        thread_fetcher = ThreadFetcher(
            max_workers=15,  # 最大线程数
            delay=2,      # 请求间隔
            merge_results=True,  # 合并结果为一个DataFrame
            use_cache=False  # 使用缓存
        )

        params = {
            'symbols': sample_stocks
        }

        # 创建主营业务数据提供者
        a_main_business_provider = ProviderFactory.create_provider(
            'fin_a_main_business')

        logger.info('开始批量获取主营业务数据...')
        main_business_data = thread_fetcher.run(
            a_main_business_provider, params)

        save_data(main_business_data, 'fin_a_main_business')

    except Exception as e:
        logger.error(f'fetch_main_business_data执行过程中出错: {str(e)}')
        raise

    logger.info('fetch_main_business_data执行完成')


def fetch_macro_data_batch(data_types=None, start_m=None, end_m=None):
    """批量获取多种宏观经济数据

    参数:
        data_types: 数据类型列表，如果为None则获取所有支持的宏观数据
        start_m: 开始月份，格式为'YYYYMM'，仅对社会融资规模数据有效
        end_m: 结束月份，格式为'YYYYMM'，None表示当前月份，仅对社会融资规模数据有效

    返回:
        字典，键为数据类型，值为对应的数据
    """
    logger = logging.getLogger(__name__)
    logger.info('开始执行fetch_macro_data_batch...')

    # 定义支持的宏观数据类型配置
    macro_data_config = {
        'money_supply': {
            'provider_type': 'macro_money_supply',
            'save_file_name': 'macro_money_supply',
            'params': None
        },
        'social_finance': {
            'provider_type': 'macro_social_finance',
            'save_file_name': 'macro_social_finance',
            'params': None
        }
        # 未来可以在这里添加更多宏观数据类型的配置
    }

    # 确定要获取的数据类型
    if data_types is None:
        data_types = list(macro_data_config.keys())
    else:
        # 验证请求的数据类型是否都支持
        for data_type in data_types:
            if data_type not in macro_data_config:
                raise ValueError(
                    f'不支持的数据类型: {data_type}，支持的类型有: {list(macro_data_config.keys())}')

    results = {}

    # 依次获取每种数据类型
    for data_type in data_types:
        try:
            config = macro_data_config[data_type]

            # 使用单线程获取宏观数据
            thread_fetcher = ThreadFetcher(
                max_workers=1,  # 宏观数据只需要单线程
                delay=2,      # 请求间隔
                merge_results=True,  # 合并结果为一个DataFrame
                use_cache=False  # 使用缓存
            )

            # 获取数据
            from provider.factory import ProviderFactory
            provider = ProviderFactory.create_provider(config['provider_type'])

            # 使用ThreadFetcher获取数据
            if config['params']:
                data = thread_fetcher.run(provider, config['params'])
            else:
                data = thread_fetcher.run(provider)

            # 保存数据
            save_data(data, config['save_file_name'])

            results[data_type] = data

        except Exception as e:
            logger.error(f'获取 {data_type} 数据时出错: {str(e)}')
            # 继续获取其他数据类型，不会因为一种失败而中断

    logger.info(f'fetch_macro_data_batch执行完成，成功获取 {len(results)} 种宏观数据')
    return results


def fetch_macro_data(data_type='money_supply', start_m=None, end_m=None):
    """获取宏观经济数据的通用函数

    参数:
        data_type: 数据类型，'money_supply'表示货币供应量数据，'social_finance'表示社会融资规模数据
        start_m: 开始月份，格式为'YYYYMM'，仅对社会融资规模数据有效
        end_m: 结束月份，格式为'YYYYMM'，None表示当前月份，仅对社会融资规模数据有效

    返回:
        获取的宏观经济数据
    """
    # 调用批量获取函数，但只获取指定的数据类型
    results = fetch_macro_data_batch(
        data_types=[data_type], start_m=start_m, end_m=end_m)
    return results.get(data_type)


def fetch_stock_price_data():
    """获取A股股票价格数据的函数"""
    logger = logging.getLogger(__name__)
    logger.info('开始执行fetch_stock_price_data...')

    try:
        from provider.stock_a_price_provider_tushare import StockAPriceProviderTushare

        # 获取股票列表
        stock_code_fetcher = StockAAllCodeFetcher()
        stock_list = stock_code_fetcher.get_all_stock_codes()
        logger.info(f'成功获取 {len(stock_list)} 个股票代码')

        # 使用少量股票作为示例
        sample_stocks = stock_list[:]
        logger.info(f'将获取 {len(sample_stocks)} 个股票的价格数据')

        # 创建多线程获取器
        thread_fetcher = ThreadFetcher(
            max_workers=15,  # 最大线程数
            delay=2,      # 请求间隔
            merge_results=True,  # 合并结果为一个DataFrame
            use_cache=False  # 使用缓存
        )

        # 设置参数
        params = {
            'symbols': sample_stocks,
            'adjust_option': 'all',  # 获取所有复权类型数据
            # 可根据需要添加start_date和end_date参数
        }

        # 创建股票价格数据提供者
        stock_price_provider = StockAPriceProviderTushare()

        logger.info('开始批量获取股票价格数据...')
        stock_price_data = thread_fetcher.run(
            stock_price_provider, params)

        # 保存数据
        save_data(stock_price_data, 'stock_a_price_data')

    except Exception as e:
        logger.error(f'fetch_stock_price_data执行过程中出错: {str(e)}')
        raise

    logger.info('fetch_stock_price_data执行完成')


def fetch_financial_report_data(report_types=None):
    """获取A股财务报表数据的函数

    参数:
        report_types: 字符串或列表，表示要获取的报表类型。可选值：
                     'balance_sheet'（资产负债表）、'income_statement'（利润表）、'cash_flow'（现金流量表）
                     默认为None，表示获取所有报表
    """
    logger = logging.getLogger(__name__)
    logger.info('开始执行fetch_financial_report_data...')

    try:
        from provider.fin_a_report_provider_tushare import AFinancialReportProviderTushare

        # 获取股票列表
        stock_code_fetcher = StockAAllCodeFetcher()
        stock_list = stock_code_fetcher.get_all_stock_codes()
        logger.info(f'成功获取 {len(stock_list)} 个股票代码')

        # 使用少量股票作为示例
        sample_stocks = stock_list[:]
        logger.info(f'将获取 {len(sample_stocks)} 个股票的财务报表数据')

        # 创建多线程获取器
        thread_fetcher = ThreadFetcher(
            max_workers=15,  # 最大线程数
            delay=2,      # 请求间隔
            merge_results=True,  # 合并结果为一个DataFrame
            use_cache=False  # 使用缓存
        )

        # 创建财务报表数据提供者
        financial_report_provider = AFinancialReportProviderTushare()

        # 确定要获取的报表类型
        if report_types is None or report_types == 'all':
            report_types = ['balance_sheet', 'income_statement',
                            'cash_flow', 'financial_indicator']
        elif isinstance(report_types, str):
            report_types = [report_types]

        # 确保报表类型有效
        valid_report_types = [
            'balance_sheet', 'income_statement', 'cash_flow', 'financial_indicator']
        report_types = [rt for rt in report_types if rt in valid_report_types]

        if not report_types:
            logger.warning('未指定有效的报表类型，将获取所有报表')
            report_types = valid_report_types

        logger.info(f'将获取以下类型的财务报表: {report_types}')

        # 获取资产负债表数据
        if 'balance_sheet' in report_types:
            logger.info('开始批量获取资产负债表数据...')
            params_balance_sheet = {
                'symbols': sample_stocks,
                'report_type': 'balance_sheet'
            }
            balance_sheet_data = thread_fetcher.run(
                financial_report_provider, params_balance_sheet)
            save_data(balance_sheet_data, 'fin_a_balance_sheet')

        # 获取利润表数据
        if 'income_statement' in report_types:
            logger.info('开始批量获取利润表数据...')
            params_income_statement = {
                'symbols': sample_stocks,
                'report_type': 'income_statement'
            }
            income_statement_data = thread_fetcher.run(
                financial_report_provider, params_income_statement)
            save_data(income_statement_data, 'fin_a_income_statement')

        # 获取现金流量表数据
        if 'cash_flow' in report_types:
            logger.info('开始批量获取现金流量表数据...')
            params_cash_flow = {
                'symbols': sample_stocks,
                'report_type': 'cash_flow'
            }
            cash_flow_data = thread_fetcher.run(
                financial_report_provider, params_cash_flow)
            save_data(cash_flow_data, 'fin_a_cash_flow')

        # 获取财务指标数据
        if 'financial_indicator' in report_types:
            logger.info('开始批量获取财务指标数据...')
            params_financial_indicator = {
                'symbols': sample_stocks,
                'report_type': 'financial_indicator'
            }
            financial_indicator_data = thread_fetcher.run(
                financial_report_provider, params_financial_indicator)
            save_data(financial_indicator_data, 'fin_a_financial_indicator')

    except Exception as e:
        logger.error(f'fetch_financial_report_data执行过程中出错: {str(e)}')
        raise

    logger.info('fetch_financial_report_data执行完成')


def test_tushare():
    import tushare as ts
    import os
    from dotenv import load_dotenv
    load_dotenv()
    # 从环境变量获取Tushare API Token
    tushare_token = os.environ.get('TUSHARE_TOKEN')
    # 初始化Tushare API
    pro = ts.pro_api(tushare_token)
    df = pro.fund_nav(ts_code='003765.SZ')
    fs.save_to_csv(df, 'fund_nav')


def test_akshare():
    import akshare as ak
    symbol = '003765'
    fund_open_fund_info_em_df = ak.fund_open_fund_info_em(
        symbol=symbol, indicator="单位净值走势")

    fs.save_to_csv(fund_open_fund_info_em_df, 'fund_open_fund_info_em_df')


def main():
    # 设置日志
    setup_logging('INFO')
    logger = logging.getLogger(__name__)

    try:
        logger.info('应用启动成功')

        # 可选择要运行的数据获取函数
        # fetch_stock_price_data()
        # fetch_main_business_data()  # 获取A股股票主营业务数据
        # fetch_macro_money_supply_data()  # 获取货币供应量数据
        # fetch_macro_data()
        # fetch_macro_data(data_type='money_supply')
        # fetch_macro_data(data_type='social_finance')
        fetch_macro_data_batch()  # 获取所有支持的宏观数据
        # test_akshare()

        # fetch_financial_report_data(report_types='financial_indicator')

    except Exception as e:
        logger.error(f'程序运行出错: {str(e)}')
        raise


# 如果直接运行脚本，则执行所有数据获取任务
if __name__ == '__main__':
    main()
