"""
评分计算模块（Relocation System）

作用：
- 根据标准化后的指标与权重，计算地块舒适度评分。
- 在给定用户约束与企业规则下，生成可行的搬迁方案集合。
- 提供可配置的评分与筛选逻辑，对外暴露清晰函数接口。
- 内置异常与日志记录，确保可追踪与可审计。

"""

import os
import pandas as pd
import numpy as np
import logging
from logging_config import get_logger
from typing import Dict, List, Tuple, Optional, Union
from data_processing import DataProcessor

# 统一日志
logger = get_logger('score_calculator')

class ScoreCalculator:
    """评分计算类，负责计算舒适度评分和生成搬迁方案"""
    
    def __init__(self, data_processor: DataProcessor = None):
        """
        初始化评分计算器
        
        Args:
            data_processor: 数据处理器实例，如果为None则创建新实例
        """
        self.data_processor = data_processor or DataProcessor()
        self.df_occupied = None
        self.df_unoccupied = None
        self.occupied_weights = None
        self.unoccupied_weights = None
        self.comfort_score_improvement_factor = 1.2  # 舒适度提升因子
        self.renovation_cost_per_score = 10000 / 0.01  # 每0.01分的修缮费用（元）
        self.max_renovation_cost = 200000  # 最大修缮费用（元）
        
        logger.info("ScoreCalculator initialized")
    
    def load_data(self) -> bool:
        """
        加载数据
        
        Returns:
            bool: 是否成功加载数据
        """
        try:
            # 处理数据
            results = self.data_processor.process_data(save_results=False)
            if not results:
                logger.error("Failed to load data: data processing failed")
                return False
            
            # 获取处理后的数据
            self.df_occupied = results['has_residents_data']
            self.df_unoccupied = results['no_residents_data']
            self.occupied_weights = results['has_residents_weights_dict']
            self.unoccupied_weights = results['no_residents_weights_dict']
            
            logger.info("Data loaded successfully for score calculation")
            return True
        except Exception as e:
            logger.error(f"Error loading data for score calculation: {str(e)}")
            return False
    
    def calculate_comfort_score(self, plot_data: pd.Series, is_occupied: bool = True) -> float:
        """
        计算地块的舒适度评分
        
        Args:
            plot_data: 地块数据
            is_occupied: 是否为有住户地块
            
        Returns:
            float: 舒适度评分
        """
        try:
            weights = self.occupied_weights if is_occupied else self.unoccupied_weights
            
            # 检查必要的列是否存在
            required_cols = ['地块面积_标准化', '容积率_标准化', '地块方向评分_标准化', '是否临街']
            for col in required_cols:
                if col not in plot_data:
                    logger.warning(f"Column {col} not found in plot data")
                    return 0.0
            
            # 计算舒适度评分
            score = (
                plot_data['地块面积_标准化'] * weights['地块面积_标准化'] +
                plot_data['容积率_标准化'] * weights['容积率_标准化'] +
                plot_data['地块方向评分_标准化'] * weights['地块方向评分_标准化'] +
                plot_data['是否临街'] * weights['是否临街']
            )
            
            return float(score)
        except Exception as e:
            logger.error(f"Error calculating comfort score: {str(e)}")
            return 0.0
    
    def calculate_renovation_cost(self, current_score: float, target_score: float) -> Tuple[float, float]:
        """
        计算达到目标评分所需的修缮费用
        
        Args:
            current_score: 当前评分
            target_score: 目标评分
            
        Returns:
            Tuple[float, float]: (修缮费用, 调整后评分)
        """
        try:
            if current_score >= target_score:
                return 0.0, current_score
            
            # 计算所需提升的分数
            score_increase_needed = target_score - current_score
            
            # 计算修缮费用
            renovation_cost = score_increase_needed * self.renovation_cost_per_score
            
            # 检查是否超过最大修缮费用
            if renovation_cost > self.max_renovation_cost:
                # 计算最大修缮费用能提升的分数
                max_score_increase = self.max_renovation_cost / self.renovation_cost_per_score
                adjusted_score = current_score + max_score_increase
                return self.max_renovation_cost, adjusted_score
            
            return renovation_cost, target_score
        except Exception as e:
            logger.error(f"Error calculating renovation cost: {str(e)}")
            return 0.0, current_score
            
    def calculate_basic_renovation_cost(self, plot: pd.Series) -> float:
        """
        计算地块的基本修缮费用，不考虑舒适度提升目标
        
        Args:
            plot: 地块数据
            
        Returns:
            float: 基本修缮费用
        """
        try:
            # 基于地块面积计算基本修缮费用
            # 假设每平方米有一个基本修缮成本
            base_cost_per_sqm = 500  # 每平方米500元的基本修缮成本
            area = plot.get('地块面积', 0)
            
            # 根据地块状况调整修缮费用
            # 这里可以根据实际情况调整计算逻辑
            basic_cost = area * base_cost_per_sqm
            
            # 返回基本修缮费用，确保不超过最大修缮费用
            return min(basic_cost, self.max_renovation_cost)
        except Exception as e:
            logger.error(f"Error calculating basic renovation cost: {str(e)}")
            return 0.0
    
    def find_eligible_plots(self, original_plot: pd.Series) -> pd.DataFrame:
        """
        查找满足刚性约束的可搬迁地块
        
        Args:
            original_plot: 原地块数据
            
        Returns:
            pd.DataFrame: 满足条件的地块数据
        """
        try:
            # 确保数据已加载
            if self.df_unoccupied is None:
                success = self.load_data()
                if not success:
                    logger.error("Failed to find eligible plots: data not loaded")
                    return pd.DataFrame()
            
            # 筛选满足刚性约束的新地块
            eligible_plots = self.df_unoccupied[
                (self.df_unoccupied['地块面积'] >= original_plot['地块面积']) &
                (self.df_unoccupied['地块面积'] <= original_plot['地块面积'] * 1.3) &
                (self.df_unoccupied['采光等级'] >= original_plot['采光等级'])
            ].copy()
            
            logger.info(f"Found {len(eligible_plots)} eligible plots for relocation")
            return eligible_plots
        except Exception as e:
            logger.error(f"Error finding eligible plots: {str(e)}")
            return pd.DataFrame()
    
    def generate_relocation_plan(self, original_plot: pd.Series) -> pd.DataFrame:
        """
        为指定地块生成搬迁方案
        
        Args:
            original_plot: 原地块数据
            
        Returns:
            pd.DataFrame: 搬迁方案
        """
        try:
            logger.info(f"Generating relocation plan for plot")
            
            if self.df_unoccupied is None:
                success = self.load_data()
                if not success:
                    logger.error("Failed to generate plan: data not loaded")
                    return pd.DataFrame()
            
            # 导入的经济效益计算模型
            from economic_model import EconomicModel
            economic_model = EconomicModel()
            
            # 获取所有无住户地块作为候选
            relocation_plan = self.df_unoccupied.copy()
            
            # 计算原地块的经济效益
            original_economic_value = economic_model.calculate_economic_value(original_plot)
            relocation_plan['原地块的经济效益'] = original_economic_value
            
            # 为每个候选地块计算的经济效益
            def calculate_economic_value_safe(row):
                try:
                    return economic_model.calculate_economic_value(row)
                except Exception as e:
                    logger.error(f"计算的经济效益时出错: {str(e)}")
                    return 0.0
                    
            relocation_plan['房屋的经济效益'] = relocation_plan.apply(
                calculate_economic_value_safe, axis=1
            )
            
            # 计算的生活指数比
            def calculate_life_index_ratio_safe(row):
                try:
                    return economic_model.calculate_life_index_ratio(original_plot, row)
                except Exception as e:
                    logger.error(f"计算的生活指数比时出错: {str(e)}")
                    return 0.0
                    
            relocation_plan['生活指数比'] = relocation_plan.apply(
                calculate_life_index_ratio_safe, axis=1
            )
            
            # 计算补偿资金
            def calculate_compensation_amount_safe(row):
                try:
                    return economic_model.calculate_compensation_amount(original_plot, row)
                except Exception as e:
                    logger.error(f"计算补偿资金时出错: {str(e)}")
                    return 0.0
                    
            relocation_plan['补偿资金'] = relocation_plan.apply(
                calculate_compensation_amount_safe, axis=1
            )
            
            # 将补偿资金纳入的经济效益计算
            relocation_plan['调整后的经济效益'] = relocation_plan.apply(
                lambda row: economic_model.adjust_economic_value_with_compensation(
                    row['房屋的经济效益'], row['补偿资金']
                ), axis=1
            )
            
            # 所有地块都是可选的
            relocation_plan['是否选择'] = 1
            
            # 保留搬迁成功率评估所需的舒适度评分（但不作为排序标准）
            relocation_plan['舒适度评分'] = relocation_plan.apply(
                lambda row: self.calculate_comfort_score(row, is_occupied=False), axis=1
            )
            
            # 计算原地块的舒适度评分（用于搬迁成功率评估）
            original_score = self.calculate_comfort_score(original_plot, is_occupied=True)
            relocation_plan['原地块舒适度评分'] = original_score
            
            # 计算基本修缮费用（用于显示）
            relocation_plan['修缮费用'] = relocation_plan.apply(
                lambda row: self.calculate_basic_renovation_cost(row),
                axis=1
            )
            
            # 排序：按调整后的经济效益降序，生活指数比降序
            relocation_plan = relocation_plan.sort_values(
                by=['调整后的经济效益', '生活指数比'],
                ascending=[False, False]
            )
            
            logger.info(f"Generated relocation plan with {len(relocation_plan)} options")
            return relocation_plan
        except Exception as e:
            logger.error(f"生成搬迁方案失败: {str(e)}")
            return None
    
    def _generate_score_improvement_description(self, row: pd.Series, original_score: float) -> str:
        """
        生成评分提升说明
        
        Args:
            row: 地块数据行
            original_score: 原地块评分
            
        Returns:
            str: 评分提升说明
        """
        try:
            if row['是否选择'] == 0:
                return "该地块无法达到目标舒适度要求"
            
            if row['修缮费用'] == 0:
                return "该地块原始舒适度已满足要求，无需修缮"
            
            improvement = row['调整后舒适度评分'] - original_score
            percentage = (improvement / original_score) * 100
            
            return f"通过投入{row['修缮费用']:.2f}元修缮费用，舒适度提升{improvement:.4f}分（{percentage:.2f}%）"
        except Exception as e:
            logger.error(f"Error generating score improvement description: {str(e)}")
            return "无法生成评分提升说明"
    
    def save_relocation_plan(self, plot_id: int, relocation_plan: pd.DataFrame) -> bool:
        """
        保存搬迁方案到Excel文件
        
        Args:
            plot_id: 地块ID
            relocation_plan: 搬迁方案数据
            
        Returns:
            bool: 是否成功保存
        """
        try:
            if relocation_plan.empty:
                logger.warning(f"No relocation plan to save for plot ID {plot_id}")
                return False
            
            # 创建输出目录
            output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output')
            os.makedirs(output_dir, exist_ok=True)
            
            # 保存到Excel文件
            output_file = os.path.join(output_dir, f'地块{plot_id}搬迁方案.xlsx')
            relocation_plan.to_excel(output_file, index=False)
            
            logger.info(f"Relocation plan saved to {output_file}")
            return True
        except Exception as e:
            logger.error(f"Error saving relocation plan: {str(e)}")
            return False
    
    def generate_plan_for_user_input(self, user_input: dict) -> pd.DataFrame:
        """
        根据用户输入生成搬迁方案
        
        Args:
            user_input: 用户输入的参数
            
        Returns:
            pd.DataFrame: 搬迁方案数据
        """
        try:
            logger.info(f"Generating plan for user input: {user_input}")
            
            if self.df_occupied is None or self.df_unoccupied is None:
                success = self.load_data()
                if not success:
                    logger.error("Failed to generate plan: data not loaded")
                    return pd.DataFrame()
            
            # 创建一个模拟的原地块数据用于计算原始舒适度评分
            original_plot = pd.Series({
                '地块面积': user_input.get('current_area', 0),
                '院落面积': user_input.get('current_yard_area', 0),
                '地块方位': user_input.get('current_direction', '南'),
                '是否临街': user_input.get('current_is_street_facing', 0),
                '采光等级': self.data_processor.get_light_level(user_input.get('current_direction', '南'))
            })
            
            # 计算容积率
            if original_plot['院落面积'] > 0:
                original_plot['容积率'] = original_plot['地块面积'] / original_plot['院落面积']
            else:
                original_plot['容积率'] = 0
            
            # 标准化数据
            # 使用已有数据的最大最小值进行标准化
            for col in ['地块面积', '容积率']:
                min_val = self.df_occupied[col].min()
                max_val = self.df_occupied[col].max()
                if max_val > min_val:
                    original_plot[col + '_标准化'] = (original_plot[col] - min_val) / (max_val - min_val)
                else:
                    original_plot[col + '_标准化'] = 0
            
            # 添加地块方向评分标准化
            direction_score = self.data_processor.get_light_level(original_plot['地块方位'])
            min_score = min(self.data_processor.light_level.values())
            max_score = max(self.data_processor.light_level.values())
            if max_score > min_score:
                original_plot['地块方向评分_标准化'] = (direction_score - min_score) / (max_score - min_score)
            else:
                original_plot['地块方向评分_标准化'] = 0
            
            # 使用generate_relocation_plan方法生成完整的搬迁方案
            relocation_plan = self.generate_relocation_plan(original_plot)
            
            # 添加用户期望的筛选条件，只有当用户明确设置了值时才应用筛选
            if not relocation_plan.empty:
                if 'expected_min_area' in user_input and user_input['expected_min_area'] > 0:
                    relocation_plan = relocation_plan[relocation_plan['地块面积'] >= user_input['expected_min_area']]
                
                if 'expected_direction' in user_input and user_input['expected_direction'] and user_input['expected_direction'] != '不限':
                    relocation_plan = relocation_plan[relocation_plan['地块方位'] == user_input['expected_direction']]
                
                if 'expected_is_street_facing' in user_input and user_input['expected_is_street_facing'] == 1:
                    relocation_plan = relocation_plan[relocation_plan['是否临街'] == 1]
                
                if 'max_renovation_cost' in user_input and user_input['max_renovation_cost'] > 0:
                    relocation_plan = relocation_plan[relocation_plan['修缮费用'] <= user_input['max_renovation_cost']]
            
            logger.info(f"Generated plan for user input with {len(relocation_plan)} options")
            return relocation_plan
        except Exception as e:
            logger.error(f"Error generating plan for user input: {str(e)}")
            return pd.DataFrame()