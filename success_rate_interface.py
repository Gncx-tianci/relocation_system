"""
搬迁方案软件系统 - 成功率评估接口模块

本模块实现了搬迁成功率评估模块与现有系统的接口，包括：
1. 数据转换接口
2. 评估结果集成接口
3. 系统调用接口
"""

import os
import pandas as pd
import numpy as np
import logging
from logging_config import get_logger
from typing import Dict, List, Tuple, Optional, Union

from success_rate_evaluator import SuccessRateEvaluator
from data_processing import DataProcessor
from score_calculator import ScoreCalculator

# 统一日志
logger = get_logger('success_rate_interface')

class SuccessRateInterface:
    """搬迁成功率评估模块与现有系统的接口类"""
    
    def __init__(self, data_processor: DataProcessor = None, score_calculator: ScoreCalculator = None):
        """
        初始化接口
        
        Args:
            data_processor: 数据处理器实例，如果为None则创建新实例
            score_calculator: 评分计算器实例，如果为None则创建新实例
        """
        self.data_processor = data_processor or DataProcessor()
        self.score_calculator = score_calculator or ScoreCalculator(self.data_processor)
        self.evaluator = SuccessRateEvaluator()
        
        logger.info("SuccessRateInterface initialized")
    
    def convert_plot_data_for_evaluation(self, plot_data: pd.Series) -> Dict:
        """
        将地块数据转换为评估所需的格式
        
        Args:
            plot_data: 地块数据
            
        Returns:
            Dict: 转换后的数据
        """
        try:
            # 提取当前面积
            current_area = plot_data.get('地块面积', 0.0)
            
            # 获取修缮费用
            renovation_cost = 0.0
            if '修缮费用' in plot_data:
                renovation_cost = plot_data['修缮费用']
            
            # 返回转换后的数据
            return {
                'current_area': current_area,
                'renovation_cost': renovation_cost
            }
        except Exception as e:
            logger.error(f"Error converting plot data: {str(e)}")
            return {
                'current_area': 0.0,
                'renovation_cost': 0.0
            }
    
    def evaluate_from_relocation_plan(self, original_plot: pd.Series, target_plot: pd.Series) -> Dict:
        """
        从搬迁方案评估成功率
        
        Args:
            original_plot: 原地块数据
            target_plot: 目标地块数据
            
        Returns:
            Dict: 评估结果
        """
        try:
            # 提取面积数据
            current_area = original_plot.get('地块面积', 0.0)
            target_area = target_plot.get('地块面积', 0.0)
            
            # 提取修缮费用
            renovation_cost = target_plot.get('修缮费用', 0.0)
            
            # 评估搬迁方案
            result = self.evaluator.evaluate_relocation_plan(
                current_area, target_area, renovation_cost
            )
            
            logger.info(f"Evaluated from relocation plan: success rate = {result['success_rate']:.4f}")
            
            return result
        except Exception as e:
            logger.error(f"Error evaluating from relocation plan: {str(e)}")
            return {
                'error': str(e),
                'success_rate': 0.0,
                'feasibility': "评估失败"
            }
    
    def evaluate_from_user_input(self, user_input: Dict) -> Dict:
        """
        从用户输入评估成功率
        
        Args:
            user_input: 用户输入数据
            
        Returns:
            Dict: 评估结果
        """
        try:
            # 提取面积数据
            current_area = user_input.get('current_area', 0.0)
            target_area = user_input.get('expected_min_area', 0.0)
            
            # 提取修缮费用
            renovation_cost = user_input.get('max_renovation_cost', 0.0)
            
            # 评估搬迁方案
            result = self.evaluator.evaluate_relocation_plan(
                current_area, target_area, renovation_cost
            )
            
            logger.info(f"Evaluated from user input: success rate = {result['success_rate']:.4f}")
            
            return result
        except Exception as e:
            logger.error(f"Error evaluating from user input: {str(e)}")
            return {
                'error': str(e),
                'success_rate': 0.0,
                'feasibility': "评估失败"
            }
    
    def integrate_evaluation_with_relocation_plan(self, relocation_plan: pd.DataFrame, 
                                                original_plot: pd.Series) -> pd.DataFrame:
        """
        将评估结果集成到搬迁方案中
        
        Args:
            relocation_plan: 搬迁方案数据
            original_plot: 原地块数据
            
        Returns:
            pd.DataFrame: 集成后的搬迁方案
        """
        try:
            # 复制搬迁方案
            integrated_plan = relocation_plan.copy()
            
            # 获取原地块面积
            current_area = original_plot.get('地块面积', 0.0)
            
            # 为每个方案添加成功率评估
            integrated_plan['搬迁成功率'] = integrated_plan.apply(
                lambda row: self.evaluator.calculate_success_rate(
                    current_area, 
                    row['地块面积'], 
                    row['修缮费用'],
                    self.evaluator.calculate_compensation_amount(
                        current_area, row['地块面积'], row['修缮费用']
                    )
                ),
                axis=1
            )
            
            # 添加可行性评估
            integrated_plan['可行性评估'] = integrated_plan['搬迁成功率'].apply(
                lambda rate: "可行" if rate >= 0.6 else "风险较高" if rate >= 0.3 else "不可行"
            )
            
            # 添加补偿金额
            integrated_plan['建议补偿金额'] = integrated_plan.apply(
                lambda row: self.evaluator.calculate_compensation_amount(
                    current_area, row['地块面积'], row['修缮费用']
                ),
                axis=1
            )
            
            # 添加补偿等级
            integrated_plan['补偿等级'] = integrated_plan['建议补偿金额'].apply(
                lambda amount: self.evaluator.get_compensation_level(amount)
            )
            
            logger.info(f"Integrated evaluation with relocation plan: {len(integrated_plan)} rows")
            
            return integrated_plan
        except Exception as e:
            logger.error(f"Error integrating evaluation: {str(e)}")
            return relocation_plan
    
    def get_data_interface_schema(self) -> Dict:
        """
        获取数据接口模式
        
        Returns:
            Dict: 数据接口模式
        """
        return {
            'input': {
                'current_area': 'float',  # 当前住房面积（平方米）
                'target_area': 'float',   # 目标住房面积（平方米）
                'renovation_cost': 'float'  # 修缮费用（元）
            },
            'output': {
                'area_ratio': 'float',  # 面积比例
                'is_area_reasonable': 'bool',  # 面积比例是否合理
                'area_evaluation': 'str',  # 面积评估说明
                'compensation_amount': 'float',  # 补偿金额（元）
                'compensation_level': 'str',  # 补偿等级
                'success_rate': 'float',  # 搬迁成功率（0.0-1.0）
                'success_rate_chart': 'str',  # 成功率图表的Base64编码
                'suggested_compensation_range': 'tuple',  # 建议补偿区间（最小值, 最大值）
                'feasibility': 'str'  # 可行性评估结果
            }
        }


if __name__ == "__main__":
    # 示例用法
    interface = SuccessRateInterface()
    
    # 创建示例数据
    original_plot = pd.Series({
        '地块ID': 123,
        '地块面积': 19.0,
        '院落面积': 25.0,
        '容积率': 0.76,
        '地块方位': '南',
        '是否临街': 1
    })
    
    target_plot = pd.Series({
        '地块ID': 456,
        '地块面积': 290.0,
        '院落面积': 350.0,
        '容积率': 0.83,
        '地块方位': '南',
        '是否临街': 1,
        '修缮费用': 150000
    })
    
    # 评估搬迁方案
    result = interface.evaluate_from_relocation_plan(original_plot, target_plot)
    
    # 使用日志记录评估结果
    logger.info(f"面积比例: {result['area_ratio']:.4f}")
    logger.info(f"面积评估: {result['area_evaluation']}")
    logger.info(f"补偿金额: {result['compensation_amount']:.2f} 元")
    logger.info(f"补偿等级: {result['compensation_level']}")
    logger.info(f"成功率: {result['success_rate']:.2%}")
    logger.info(f"可行性: {result['feasibility']}")
    logger.info(f"建议补偿区间: {result['suggested_compensation_range'][0]:.2f} - {result['suggested_compensation_range'][1]:.2f} 元")