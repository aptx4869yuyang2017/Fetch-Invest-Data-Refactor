import logging
from pathlib import Path

from datautils import FileStorage, DBStorage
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


def factory_run():
    logger = logging.getLogger(__name__)
    logger.info('开始执行factory_run...')

    try:
        # 从ProviderFactory创建AMainBusinessProvider实例
        from provider.factory import ProviderFactory
        from fetcher.thread_fetcher import ThreadFetcher
        from fetcher.stock_a_all_code_fetcher import StockAAllCodeFetcher

        # 获取股票列表
        stock_code_fetcher = StockAAllCodeFetcher()
        stock_list = stock_code_fetcher.get_all_stock_codes()
        logger.info(f'成功获取 {len(stock_list)} 个股票代码')

        sample_stocks = stock_list[:5]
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
            'a_main_business')

        logger.info('开始批量获取主营业务数据...')
        main_business_data = thread_fetcher.run(
            a_main_business_provider, params)

        save_data(main_business_data, 'a_main_business_data')

        # 获取货币供应量数据

        money_supply_provider = ProviderFactory.create_provider(
            'macro_money_supply')

        # 使用ThreadFetcher获取数据
        money_supply_data = thread_fetcher.run(
            money_supply_provider)

        # 保存数据
        save_data(money_supply_data, 'macro_money_supply_data')

    except Exception as e:
        logger.error(f'factory_run执行过程中出错: {str(e)}')
        raise

    logger.info('factory_run执行完成')


def main():
    # 设置日志
    setup_logging('INFO')
    logger = logging.getLogger(__name__)

    try:
        logger.info('应用启动成功')

        factory_run()

    except Exception as e:
        logger.error(f'程序运行出错: {str(e)}')
        raise


if __name__ == '__main__':
    main()
