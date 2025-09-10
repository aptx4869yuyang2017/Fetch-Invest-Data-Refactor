#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tushare as ts
import pandas as pd
import logging
import os
import requests
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from provider.base_provider import BaseDataProvider
from utils.stock_utils import get_full_symbol
from utils.http_utils import retry_on_http_error

from utils.df_utils import safe_concat


class AFinancialReportProviderTushare(BaseDataProvider):
    """基于Tushare的财务报表数据提供者实现"""

    def __init__(self):
        """初始化Tushare财务报表数据提供者"""
        super().__init__()
        # 加载环境变量
        load_dotenv()
        # 从环境变量获取Tushare API Token
        tushare_token = os.environ.get('TUSHARE_TOKEN')
        if not tushare_token:
            self.logger.error("未找到TUSHARE_TOKEN环境变量")
            raise ValueError("TUSHARE_TOKEN环境变量未设置")
        # 初始化Tushare API
        self.pro = ts.pro_api(tushare_token)

    def get_data(self, params: dict) -> pd.DataFrame:
        """获取财务报表数据

        Args:
            params: 参数字典，包含以下键：
                - symbol: 股票代码，格式为 "600000"（不带市场前缀）
                - report_type: 报表类型，可选值为 'balance_sheet'（资产负债表）、'income_statement'（利润表）、'cash_flow'（现金流量表）、'financial_indicator'（财务指标）
                              默认为 'balance_sheet'

        Returns:
            财务报表数据DataFrame
        """
        # 从参数字典中获取参数
        symbol = params.get('symbol')
        if not symbol:
            self.logger.error("参数中缺少股票代码symbol")
            return pd.DataFrame()

        report_type = params.get('report_type', 'balance_sheet')

        self.logger.debug(f"开始获取股票 {symbol} 的{report_type}数据")
        try:
            # 根据报表类型调用对应的方法
            if report_type == 'balance_sheet':
                return self.get_balance_sheet(symbol)
            elif report_type == 'income_statement':
                return self.get_income_statement(symbol)
            elif report_type == 'cash_flow':
                return self.get_cash_flow_statement(symbol)
            elif report_type == 'financial_indicator':
                return self.get_fina_indicator(symbol)
            else:
                self.logger.error(f"不支持的报表类型: {report_type}")
                return pd.DataFrame()
        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的{report_type}数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_fina_indicator_data(self, full_symbol, start_date, end_date):
        """内部方法，用于获取财务指标数据并支持重试"""
        fields = 'ts_code,ann_date,end_date,eps,dt_eps,total_revenue_ps,revenue_ps,capital_rese_ps,surplus_rese_ps,undist_profit_ps,extra_item,profit_dedt,gross_margin,current_ratio,quick_ratio,cash_ratio,invturn_days,arturn_days,inv_turn,ar_turn,ca_turn,fa_turn,assets_turn,op_income,valuechange_income,interst_income,daa,ebit,ebitda,fcff,fcfe,current_exint,noncurrent_exint,interestdebt,netdebt,tangible_asset,working_capital,networking_capital,invest_capital,retained_earnings,diluted2_eps,bps,ocfps,retainedps,cfps,ebit_ps,fcff_ps,fcfe_ps,netprofit_margin,grossprofit_margin,cogs_of_sales,expense_of_sales,profit_to_gr,saleexp_to_gr,adminexp_of_gr,finaexp_of_gr,impai_ttm,gc_of_gr,op_of_gr,ebit_of_gr,roe,roe_waa,roe_dt,roa,npta,roic,roe_yearly,roa2_yearly,roe_avg,opincome_of_ebt,investincome_of_ebt,n_op_profit_of_ebt,tax_to_ebt,dtprofit_to_profit,salescash_to_or,ocf_to_or,ocf_to_opincome,capitalized_to_da,debt_to_assets,assets_to_eqt,dp_assets_to_eqt,ca_to_assets,nca_to_assets,tbassets_to_totalassets,int_to_talcap,eqt_to_talcapital,currentdebt_to_debt,longdeb_to_debt,ocf_to_shortdebt,debt_to_eqt,eqt_to_debt,eqt_to_interestdebt,tangibleasset_to_debt,tangasset_to_intdebt,tangibleasset_to_netdebt,ocf_to_debt,ocf_to_interestdebt,ocf_to_netdebt,ebit_to_interest,longdebt_to_workingcapital,ebitda_to_debt,turn_days,roa_yearly,roa_dp,fixed_assets,profit_prefin_exp,non_op_profit,op_to_ebt,nop_to_ebt,ocf_to_profit,cash_to_liqdebt,cash_to_liqdebt_withinterest,op_to_liqdebt,op_to_debt,roic_yearly,total_fa_trun,profit_to_op,q_opincome,q_investincome,q_dtprofit,q_eps,q_netprofit_margin,q_gsprofit_margin,q_exp_to_sales,q_profit_to_gr,q_saleexp_to_gr,q_adminexp_to_gr,q_finaexp_to_gr,q_impair_to_gr_ttm,q_gc_to_gr,q_op_to_gr,q_roe,q_dt_roe,q_npta,q_opincome_to_ebt,q_investincome_to_ebt,q_dtprofit_to_profit,q_salescash_to_or,q_ocf_to_sales,q_ocf_to_or,basic_eps_yoy,dt_eps_yoy,cfps_yoy,op_yoy,ebt_yoy,netprofit_yoy,dt_netprofit_yoy,ocf_yoy,roe_yoy,bps_yoy,assets_yoy,eqt_yoy,tr_yoy,or_yoy,q_gr_yoy,q_gr_qoq,q_sales_yoy,q_sales_qoq,q_op_yoy,q_op_qoq,q_profit_yoy,q_profit_qoq,q_netprofit_yoy,q_netprofit_qoq,equity_yoy,rd_exp,update_flag'

        # 只获取一种类型的财务指标数据
        df = self.pro.query('fina_indicator', ts_code=full_symbol,
                            start_date=start_date,
                            end_date=end_date,
                            fields=fields)

        return df

    def get_fina_indicator(self, symbol: str) -> pd.DataFrame:
        """获取财务指标数据

        Args:
            symbol: 股票代码，格式为 "600000"（不带市场前缀）

        Returns:
            财务指标数据DataFrame，包含报告期和各项财务指标
        """
        self.logger.debug(f"开始获取股票 {symbol} 的财务指标数据")
        try:
            # 使用固定的开始日期和当前日期作为结束日期
            start_date = '20000101'
            end_date = pd.Timestamp.now().strftime('%Y%m%d')

            # 获取完整股票代码（后缀格式）
            full_symbol = get_full_symbol(symbol, type='suffix')

            # 调用带重试机制的内部方法获取数据
            df_merged = self._fetch_fina_indicator_data(
                full_symbol, start_date, end_date)

            # 处理日期列
            if 'ann_date' in df_merged.columns:
                df_merged['ann_date'] = pd.to_datetime(
                    df_merged['ann_date'], errors='coerce').dt.date

            if 'f_ann_date' in df_merged.columns:
                df_merged['f_ann_date'] = pd.to_datetime(
                    df_merged['f_ann_date'], errors='coerce').dt.date

            if 'end_date' in df_merged.columns:
                df_merged['end_date'] = pd.to_datetime(
                    df_merged['end_date'], errors='coerce').dt.date

            # 处理可能的NaN值
            df_merged = df_merged.fillna("")

            # 重命名ts_code字段为symbol_full
            if 'ts_code' in df_merged.columns:
                df_merged = df_merged.rename(
                    columns={'ts_code': 'symbol_full'})

            # 添加原始symbol信息
            df_merged['symbol'] = symbol

            self.logger.debug(
                f"成功处理股票 {symbol} 的财务指标数据，最终数据包含 {len(df_merged)} 行")
            return df_merged

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的财务指标数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_balance_sheet_data(self, full_symbol, start_date, end_date):
        """内部方法，用于获取资产负债表数据并支持重试"""

        fields = 'ts_code,ann_date,f_ann_date,end_date,report_type,comp_type,end_type,total_share,cap_rese,undistr_porfit,surplus_rese,special_rese,money_cap,trad_asset,notes_receiv,accounts_receiv,oth_receiv,prepayment,div_receiv,int_receiv,inventories,amor_exp,nca_within_1y,sett_rsrv,loanto_oth_bank_fi,premium_receiv,reinsur_receiv,reinsur_res_receiv,pur_resale_fa,oth_cur_assets,total_cur_assets,fa_avail_for_sale,htm_invest,lt_eqt_invest,invest_real_estate,time_deposits,oth_assets,lt_rec,fix_assets,cip,const_materials,fixed_assets_disp,produc_bio_assets,oil_and_gas_assets,intan_assets,r_and_d,goodwill,lt_amor_exp,defer_tax_assets,decr_in_disbur,oth_nca,total_nca,cash_reser_cb,depos_in_oth_bfi,prec_metals,deriv_assets,rr_reins_une_prem,rr_reins_outstd_cla,rr_reins_lins_liab,rr_reins_lthins_liab,refund_depos,ph_pledge_loans,refund_cap_depos,indep_acct_assets,client_depos,client_prov,transac_seat_fee,invest_as_receiv,total_assets,lt_borr,st_borr,cb_borr,depos_ib_deposits,loan_oth_bank,trading_fl,notes_payable,acct_payable,adv_receipts,sold_for_repur_fa,comm_payable,payroll_payable,taxes_payable,int_payable,div_payable,oth_payable,acc_exp,deferred_inc,st_bonds_payable,payable_to_reinsurer,rsrv_insur_cont,acting_trading_sec,acting_uw_sec,non_cur_liab_due_1y,oth_cur_liab,total_cur_liab,bond_payable,lt_payable,specific_payables,estimated_liab,defer_tax_liab,defer_inc_non_cur_liab,oth_ncl,total_ncl,depos_oth_bfi,deriv_liab,depos,agency_bus_liab,oth_liab,prem_receiv_adva,depos_received,ph_invest,reser_une_prem,reser_outstd_claims,reser_lins_liab,reser_lthins_liab,indept_acc_liab,pledge_borr,indem_payable,policy_div_payable,total_liab,treasury_share,ordin_risk_reser,forex_differ,invest_loss_unconf,minority_int,total_hldr_eqy_exc_min_int,total_hldr_eqy_inc_min_int,total_liab_hldr_eqy,lt_payroll_payable,oth_comp_income,oth_eqt_tools,oth_eqt_tools_p_shr,lending_funds,acc_receivable,st_fin_payable,payables,hfs_assets,hfs_sales,cost_fin_assets,fair_value_fin_assets,cip_total,oth_pay_total,long_pay_total,debt_invest,oth_debt_invest,oth_eq_invest,oth_illiq_fin_assets,oth_eq_ppbond,receiv_financing,use_right_assets,lease_liab,contract_assets,contract_liab,accounts_receiv_bill,accounts_pay,oth_rcv_total,fix_assets_total,update_flag'
        # 获取合并报表数据（report_type='1'）
        df_consolidated = self.pro.balancesheet(ts_code=full_symbol,
                                                start_date=start_date,
                                                end_date=end_date,
                                                report_type='1',
                                                fields=fields)

        # 获取母公司报表数据（report_type='6'）
        df_parent_company = self.pro.balancesheet(ts_code=full_symbol,
                                                  start_date=start_date,
                                                  end_date=end_date,
                                                  report_type='6',
                                                  fields=fields)

        return df_consolidated, df_parent_company

    def get_balance_sheet(self, symbol: str) -> pd.DataFrame:
        """获取资产负债表数据

        Args:
            symbol: 股票代码，格式为 "600000"（不带市场前缀）

        Returns:
            资产负债表数据DataFrame，包含报告期和各项资产负债表指标
        """
        self.logger.debug(f"开始获取股票 {symbol} 的资产负债表数据")
        try:
            # 使用固定的开始日期和当前日期作为结束日期
            start_date = '20000101'
            end_date = pd.Timestamp.now().strftime('%Y%m%d')

            # 获取完整股票代码（后缀格式）
            full_symbol = get_full_symbol(symbol, type='suffix')

            # 调用带重试机制的内部方法获取数据

            df_consolidated,  df_parent_company = self._fetch_balance_sheet_data(

                full_symbol, start_date, end_date)

            # 添加报表类型标识列
            df_consolidated['report_type'] = '合并报表'
            df_parent_company['report_type'] = '母公司报表'

            # 合并所有DataFrame前检查是否为空，避免未来版本的pandas警告
            all_dfs = [df_consolidated, df_parent_company]

            df_merged = safe_concat(all_dfs)

            # 处理日期列
            if 'ann_date' in df_merged.columns:
                df_merged['ann_date'] = pd.to_datetime(
                    df_merged['ann_date'], errors='coerce').dt.date

            if 'f_ann_date' in df_merged.columns:
                df_merged['f_ann_date'] = pd.to_datetime(
                    df_merged['f_ann_date'], errors='coerce').dt.date

            if 'end_date' in df_merged.columns:
                df_merged['end_date'] = pd.to_datetime(
                    df_merged['end_date'], errors='coerce').dt.date

            # 处理可能的NaN值
            df_merged = df_merged.fillna("")

            # 重命名ts_code字段为symbol_full
            if 'ts_code' in df_merged.columns:
                df_merged = df_merged.rename(
                    columns={'ts_code': 'symbol_full'})

            # 添加原始symbol信息
            df_merged['symbol'] = symbol

            self.logger.debug(
                f"成功处理股票 {symbol} 的资产负债表数据，最终数据包含 {len(df_merged)} 行")
            return df_merged

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的资产负债表数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_income_statement_data(self, full_symbol, start_date, end_date):
        """内部方法，用于获取利润表数据并支持重试"""
        fields = 'ts_code,ann_date,f_ann_date,end_date,report_type,comp_type,end_type,basic_eps,diluted_eps,total_revenue,revenue,int_income,prem_earned,comm_income,n_commis_income,n_oth_income,n_oth_b_income,prem_income,out_prem,une_prem_reser,reins_income,n_sec_tb_income,n_sec_uw_income,n_asset_mg_income,oth_b_income,fv_value_chg_gain,invest_income,ass_invest_income,forex_gain,total_cogs,oper_cost,int_exp,comm_exp,biz_tax_surchg,sell_exp,admin_exp,fin_exp,assets_impair_loss,prem_refund,compens_payout,reser_insur_liab,div_payt,reins_exp,oper_exp,compens_payout_refu,insur_reser_refu,reins_cost_refund,other_bus_cost,operate_profit,non_oper_income,non_oper_exp,nca_disploss,total_profit,income_tax,n_income,n_income_attr_p,minority_gain,oth_compr_income,t_compr_income,compr_inc_attr_p,compr_inc_attr_m_s,ebit,ebitda,insurance_exp,undist_profit,distable_profit,rd_exp,fin_exp_int_exp,fin_exp_int_inc,transfer_surplus_rese,transfer_housing_imprest,transfer_oth,adj_lossgain,withdra_legal_surplus,withdra_legal_pubfund,withdra_biz_devfund,withdra_rese_fund,withdra_oth_ersu,workers_welfare,distr_profit_shrhder,prfshare_payable_dvd,comshare_payable_dvd,capit_comstock_div,net_after_nr_lp_correct,credit_impa_loss,net_expo_hedging_benefits,oth_impair_loss_assets,total_opcost,amodcost_fin_assets,oth_income,asset_disp_income,continued_net_profit,end_net_profit,update_flag'

        # 获取合并报表数据（report_type='1'）
        df_consolidated = self.pro.income(ts_code=full_symbol,
                                          start_date=start_date,
                                          end_date=end_date,
                                          report_type='1',
                                          fields=fields)

        # 获取单季合并数据（report_type='2'）
        df_quarterly_consolidated = self.pro.income(ts_code=full_symbol,
                                                    start_date=start_date,
                                                    end_date=end_date,
                                                    report_type='2',
                                                    fields=fields)

        # 获取母公司报表数据（report_type='6'）
        df_parent_company = self.pro.income(ts_code=full_symbol,
                                            start_date=start_date,
                                            end_date=end_date,
                                            report_type='6',
                                            fields=fields)

        # 获取母公司单季表数据（report_type='7'）
        df_quarterly_parent_company = self.pro.income(ts_code=full_symbol,
                                                      start_date=start_date,
                                                      end_date=end_date,
                                                      report_type='7',
                                                      fields=fields)

        return df_consolidated, df_quarterly_consolidated, df_parent_company, df_quarterly_parent_company

    def get_income_statement(self, symbol: str) -> pd.DataFrame:
        """获取利润表数据

        Args:
            symbol: 股票代码，格式为 "600000"（不带市场前缀）

        Returns:
            利润表数据DataFrame，包含报告期和各项利润表指标
        """
        self.logger.debug(f"开始获取股票 {symbol} 的利润表数据")
        try:
            # 使用固定的开始日期和当前日期作为结束日期
            start_date = '20000101'
            end_date = pd.Timestamp.now().strftime('%Y%m%d')

            # 获取完整股票代码（后缀格式）
            full_symbol = get_full_symbol(symbol, type='suffix')

            # 调用带重试机制的内部方法获取数据

            df_consolidated, df_quarterly_consolidated, df_parent_company, df_quarterly_parent_company = self._fetch_income_statement_data(
                full_symbol, start_date, end_date)

            # 添加报表类型标识列
            df_consolidated['report_type'] = '合并报表'
            df_quarterly_consolidated['report_type'] = '单季合并'
            df_parent_company['report_type'] = '母公司报表'
            df_quarterly_parent_company['report_type'] = '母公司单季表'

            # 合并所有DataFrame前检查是否为空，避免未来版本的pandas警告
            all_dfs = [df_consolidated, df_quarterly_consolidated,
                       df_parent_company, df_quarterly_parent_company]

            df_merged = safe_concat(all_dfs)

            # 处理日期列
            if 'ann_date' in df_merged.columns:
                df_merged['ann_date'] = pd.to_datetime(
                    df_merged['ann_date'], errors='coerce').dt.date

            if 'f_ann_date' in df_merged.columns:
                df_merged['f_ann_date'] = pd.to_datetime(
                    df_merged['f_ann_date'], errors='coerce').dt.date

            if 'end_date' in df_merged.columns:
                df_merged['end_date'] = pd.to_datetime(
                    df_merged['end_date'], errors='coerce').dt.date

            # 处理可能的NaN值
            df_merged = df_merged.fillna("")

            # 重命名ts_code字段为symbol_full
            if 'ts_code' in df_merged.columns:
                df_merged = df_merged.rename(
                    columns={'ts_code': 'symbol_full'})

            # 添加原始symbol信息
            df_merged['symbol'] = symbol

            self.logger.debug(
                f"成功处理股票 {symbol} 的利润表数据，最终数据包含 {len(df_merged)} 行")
            return df_merged

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的利润表数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_cash_flow_statement_data(self, full_symbol, start_date, end_date):
        """内部方法，用于获取现金流量表数据并支持重试"""
        # tushare 字段不写全，返回就会漏
        fields = 'ts_code,ann_date,f_ann_date,end_date,comp_type,report_type,end_type,net_profit,finan_exp,c_fr_sale_sg,recp_tax_rends,n_depos_incr_fi,n_incr_loans_cb,n_inc_borr_oth_fi,prem_fr_orig_contr,n_incr_insured_dep,n_reinsur_prem,n_incr_disp_tfa,ifc_cash_incr,n_incr_disp_faas,n_incr_loans_oth_bank,n_cap_incr_repur,c_fr_oth_operate_a,c_inf_fr_operate_a,c_paid_goods_s,c_paid_to_for_empl,c_paid_for_taxes,n_incr_clt_loan_adv,n_incr_dep_cbob,c_pay_claims_orig_inco,pay_handling_chrg,pay_comm_insur_plcy,oth_cash_pay_oper_act,st_cash_out_act,n_cashflow_act,oth_recp_ral_inv_act,c_disp_withdrwl_invest,c_recp_return_invest,n_recp_disp_fiolta,n_recp_disp_sobu,stot_inflows_inv_act,c_pay_acq_const_fiolta,c_paid_invest,n_disp_subs_oth_biz,oth_pay_ral_inv_act,n_incr_pledge_loan,stot_out_inv_act,n_cashflow_inv_act,c_recp_borrow,proc_issue_bonds,oth_cash_recp_ral_fnc_act,stot_cash_in_fnc_act,free_cashflow,c_prepay_amt_borr,c_pay_dist_dpcp_int_exp,incl_dvd_profit_paid_sc_ms,oth_cashpay_ral_fnc_act,stot_cashout_fnc_act,n_cash_flows_fnc_act,eff_fx_flu_cash,n_incr_cash_cash_equ,c_cash_equ_beg_period,c_cash_equ_end_period,c_recp_cap_contrib,incl_cash_rec_saims,uncon_invest_loss,prov_depr_assets,depr_fa_coga_dpba,amort_intang_assets,lt_amort_deferred_exp,decr_deferred_exp,incr_acc_exp,loss_disp_fiolta,loss_scr_fa,loss_fv_chg,invest_loss,decr_def_inc_tax_assets,incr_def_inc_tax_liab,decr_inventories,decr_oper_payable,incr_oper_payable,others,im_net_cashflow_oper_act,conv_debt_into_cap,conv_copbonds_due_within_1y,fa_fnc_leases,im_n_incr_cash_equ,net_dism_capital_add,net_cash_rece_sec,credit_impa_loss,use_right_asset_dep,oth_loss_asset,end_bal_cash,beg_bal_cash,end_bal_cash_equ,beg_bal_cash_equ,update_flag'

        # 获取合并报表数据（report_type='1'）
        df_consolidated = self.pro.cashflow(ts_code=full_symbol,
                                            start_date=start_date,
                                            end_date=end_date,
                                            report_type='1',
                                            fields=fields)

        # 获取单季合并数据（report_type='2'）
        df_quarterly_consolidated = self.pro.cashflow(ts_code=full_symbol,
                                                      start_date=start_date,
                                                      end_date=end_date,
                                                      report_type='2',
                                                      fields=fields)

        # 获取母公司报表数据（report_type='6'）
        df_parent_company = self.pro.cashflow(ts_code=full_symbol,
                                              start_date=start_date,
                                              end_date=end_date,
                                              report_type='6',
                                              fields=fields)

        # 获取母公司单季表数据（report_type='7'）
        df_quarterly_parent_company = self.pro.cashflow(ts_code=full_symbol,
                                                        start_date=start_date,
                                                        end_date=end_date,
                                                        report_type='7',
                                                        fields=fields)

        return df_consolidated, df_quarterly_consolidated, df_parent_company, df_quarterly_parent_company

    def get_cash_flow_statement(self, symbol: str) -> pd.DataFrame:
        """获取现金流量表数据

        Args:
            symbol: 股票代码，格式为 "600000"（不带市场前缀）

        Returns:
            现金流量表数据DataFrame，包含报告期和各项现金流量表指标
        """
        self.logger.debug(f"开始获取股票 {symbol} 的现金流量表数据")
        try:
            # 使用固定的开始日期和当前日期作为结束日期
            start_date = '20000101'
            end_date = pd.Timestamp.now().strftime('%Y%m%d')

            # 获取完整股票代码（后缀格式）
            full_symbol = get_full_symbol(symbol, type='suffix')

            # 调用带重试机制的内部方法获取数据

            df_consolidated, df_quarterly_consolidated, df_parent_company, df_quarterly_parent_company = self._fetch_cash_flow_statement_data(
                full_symbol, start_date, end_date)

            # 添加报表类型标识列
            df_consolidated['report_type'] = '合并报表'

            df_quarterly_consolidated['report_type'] = '单季合并'
            df_parent_company['report_type'] = '母公司报表'
            df_quarterly_parent_company['report_type'] = '母公司单季表'

            # 合并所有DataFrame前检查是否为空，避免未来版本的pandas警告
            all_dfs = [df_consolidated, df_quarterly_consolidated,
                       df_parent_company, df_quarterly_parent_company]

            df_merged = safe_concat(all_dfs)

            # 处理日期列
            if 'ann_date' in df_merged.columns:
                df_merged['ann_date'] = pd.to_datetime(
                    df_merged['ann_date'], errors='coerce').dt.date

            if 'f_ann_date' in df_merged.columns:
                df_merged['f_ann_date'] = pd.to_datetime(
                    df_merged['f_ann_date'], errors='coerce').dt.date

            if 'end_date' in df_merged.columns:
                df_merged['end_date'] = pd.to_datetime(
                    df_merged['end_date'], errors='coerce').dt.date

            # 处理可能的NaN值
            df_merged = df_merged.fillna("")

            # 重命名ts_code字段为symbol_full
            if 'ts_code' in df_merged.columns:
                df_merged = df_merged.rename(
                    columns={'ts_code': 'symbol_full'})

            # 添加原始symbol信息
            df_merged['symbol'] = symbol

            self.logger.debug(
                f"成功处理股票 {symbol} 的现金流量表数据，最终数据包含 {len(df_merged)} 行")
            return df_merged

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的现金流量表数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()
