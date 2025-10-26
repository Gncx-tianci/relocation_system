"""
搬迁方案软件系统 - 经济模型模块

该模块负责计算房屋的经济效益、生活指数比和补偿资金。
"""

import logging
from logging_config import get_logger
import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional, List, Any
import os

# 统一日志
logger = get_logger('economic_model')

class EconomicModel:
    """经济效益计算模型，用于计算房屋经济效益和补偿资金"""
    
    def __init__(self, base_price: float = 12000):
        """
        初始化经济效益计算模型
        
        Args:
            base_price: 基准房价（元/平方米），默认为12000元/平方米
        """
        self.base_price = base_price
        
        # 临街系数 - 临街房屋价值更高
        self.street_facing_coefficient = 1.15  # 临街房屋价值提升15%
        
        # 采光系数 - 不同朝向的采光系数
        self.light_coefficients = {
            "南": 1.10,    # 南向采光最好，价值提升10%
            "东南": 1.08,  # 东南向采光较好，价值提升8%
            "东": 1.05,    # 东向采光好，价值提升5%
            "西南": 1.03,  # 西南向采光较好，价值提升3%
            "北": 0.95,    # 北向采光较差，价值降低5%
            "东北": 0.97,  # 东北向采光一般，价值降低3%
            "西": 1.00,    # 西向采光一般，价值不变
            "西北": 0.98   # 西北向采光较差，价值降低2%
        }
        
        # 其他经济价值影响因素
        self.area_coefficient = 0.0001  # 面积对价值的影响系数（每平方米）
        
        # 补偿调整系数
        self.compensation_adjustment = 1.0  # 默认不调整
        
        # 尝试从企业设置中加载参数
        self._load_enterprise_settings()
        
        logger.info("经济效益计算模型初始化完成")
        
    def _load_enterprise_settings(self):
        """从企业设置中加载参数"""
        try:
            # 导入用户认证模块
            from user_auth import UserAuth
            
            # 创建用户认证实例
            auth = UserAuth()
            
            # 获取企业设置
            settings = auth.get_enterprise_settings()
            
            if settings:
                # 更新基准房价
                if 'base_price' in settings:
                    self.base_price = settings['base_price']
                    logger.info(f"从企业设置加载基准房价: {self.base_price}")
                
                # 更新临街系数
                if 'street_facing_coefficient' in settings:
                    self.street_facing_coefficient = settings['street_facing_coefficient']
                    logger.info(f"从企业设置加载临街系数: {self.street_facing_coefficient}")
                
                # 更新采光系数
                if 'light_coefficient' in settings:
                    light_coef = settings['light_coefficient']
                    # 更新所有朝向的采光系数，保持相对关系
                    base_light = self.light_coefficients["南"]
                    ratio = light_coef / base_light
                    
                    for direction in self.light_coefficients:
                        self.light_coefficients[direction] = self.light_coefficients[direction] * ratio
                    
                    logger.info(f"从企业设置加载并调整采光系数，基准系数: {light_coef}")
                
                # 更新补偿调整系数
                if 'compensation_adjustment' in settings:
                    self.compensation_adjustment = settings['compensation_adjustment']
                    logger.info(f"从企业设置加载补偿调整系数: {self.compensation_adjustment}")
        
        except Exception as e:
            logger.warning(f"加载企业设置参数失败: {str(e)}，使用默认参数")
    
    def set_base_price(self, base_price: float):
        """
        设置基准房价
        
        Args:
            base_price: 基准房价（元/平方米）
        """
        self.base_price = base_price
        logger.info(f"基准房价已更新为 {base_price} 元/平方米")
    
    def calculate_economic_value(self, plot_or_area, direction=None, is_street_facing=None) -> float:
        """
        计算房屋的经济效益
        
        Args:
            plot_or_area: 房屋数据或面积
            direction: 朝向，当第一个参数为面积时使用
            is_street_facing: 是否临街，当第一个参数为面积时使用
            
        Returns:
            float: 房屋经济效益（元）
        """
        try:
            # 判断输入类型
            if isinstance(plot_or_area, (pd.Series, dict)):
                # 如果是Series或字典，从中获取数据
                area = plot_or_area.get('地块面积', 0)
                direction = plot_or_area.get('地块方位', '南')
                is_street_facing = plot_or_area.get('是否临街', 0)
            else:
                # 否则假设第一个参数是面积，其他参数直接使用
                area = float(plot_or_area)
                direction = direction or '南'
                is_street_facing = 1 if is_street_facing else 0
            
            # 验证数据有效性
            if area <= 0:
                logger.warning(f"地块面积无效: {area}")
                return 0.0
                
            # 基础价值 = 面积 * 基准房价
            base_value = area * self.base_price
            
            # 应用临街系数
            street_factor = self.street_facing_coefficient if is_street_facing == 1 else 1.0
            
            # 应用采光系数（朝向）
            light_factor = self.light_coefficients.get(direction, 1.0)
            
            # 应用面积系数（面积越大，单位面积价值略有下降）
            area_factor = 1.0 - (area * self.area_coefficient)
            area_factor = max(0.9, area_factor)  # 确保面积因素不会降低超过10%
            
            # 计算最终经济效益
            economic_value = base_value * street_factor * light_factor * area_factor
            
            return round(economic_value, 2)
        except Exception as e:
            logger.error(f"计算经济效益时出错: {str(e)}")
            return 0.0
    
    def calculate_life_index_ratio(self, current_plot: pd.Series, plan_plot: pd.Series) -> float:
        """
        计算生活指数比
        
        Args:
            current_plot: 当前房屋数据
            plan_plot: 方案房屋数据
            
        Returns:
            float: 生活指数比
        """
        try:
            # 计算方案房屋和当前房屋的经济效益
            plan_economic_value = self.calculate_economic_value(plan_plot)
            current_economic_value = self.calculate_economic_value(current_plot)
            
            # 避免除以零
            if current_economic_value <= 0:
                return 0.0
            
            # 计算生活指数比
            life_index_ratio = plan_economic_value / current_economic_value
            
            return round(life_index_ratio, 4)
        except Exception as e:
            logger.error(f"计算生活指数比时出错: {str(e)}")
            return 0.0
    
    def calculate_compensation_range(self, current_area: float, target_area: float, 
                                    current_direction: str = "南", 
                                    target_direction: str = "南") -> Tuple[float, float, str]:
        """
        计算补偿资金范围
        
        Args:
            current_area: 当前住房面积（平方米）
            target_area: 目标住房面积（平方米）
            current_direction: 当前住房朝向
            target_direction: 目标住房朝向
            
        Returns:
            Tuple[float, float, str]: (最小补偿金额, 最大补偿金额, 补偿类型)
        """
        try:
            # 计算面积差异
            area_difference = target_area - current_area
            
            # 计算基于面积的补偿基准
            area_compensation = area_difference * self.base_price
            
            # 考虑朝向因素
            current_light_factor = self.light_coefficients.get(current_direction, 1.0)
            target_light_factor = self.light_coefficients.get(target_direction, 1.0)
            direction_factor = target_light_factor / current_light_factor
            
            # 调整补偿金额
            adjusted_compensation = area_compensation * direction_factor
            
            # 确定补偿类型和范围
            if adjusted_compensation > 0:
                # 住户需要补偿给开发商
                compensation_type = "住户补偿"
                min_compensation = adjusted_compensation * 0.9  # 最小补偿为基准的90%
                max_compensation = adjusted_compensation * 1.1  # 最大补偿为基准的110%
            else:
                # 开发商需要补偿给住户
                compensation_type = "开发商补偿"
                adjusted_compensation = abs(adjusted_compensation)
                min_compensation = adjusted_compensation * 0.9  # 最小补偿为基准的90%
                max_compensation = adjusted_compensation * 1.1  # 最大补偿为基准的110%
            
            # 应用企业设置的补偿调整系数
            min_compensation *= self.compensation_adjustment
            max_compensation *= self.compensation_adjustment
            
            return round(min_compensation, 2), round(max_compensation, 2), compensation_type
        except Exception as e:
            logger.error(f"计算补偿资金范围时出错: {str(e)}")
            return 0.0, 0.0, "未知"
    
    def calculate_compensation_amount(self, current_plot: pd.Series, plan_plot: pd.Series) -> float:
        """
        计算具体补偿资金金额
        
        Args:
            current_plot: 当前房屋数据
            plan_plot: 方案房屋数据
            
        Returns:
            float: 补偿资金金额（正值表示住户补偿，负值表示开发商补偿）
        """
        try:
            # 获取房屋基本信息
            current_area = current_plot.get('地块面积', 0)
            plan_area = plan_plot.get('地块面积', 0)
            current_direction = current_plot.get('地块方位', '南')
            plan_direction = plan_plot.get('地块方位', '南')
            
            # 计算补偿范围
            min_comp, max_comp, comp_type = self.calculate_compensation_range(
                current_area, plan_area, current_direction, plan_direction
            )
            
            # 计算补偿金额（取中间值）
            compensation_amount = (min_comp + max_comp) / 2
            
            # 根据补偿类型设置正负号
            if comp_type == "住户补偿":
                return round(compensation_amount, 2)
            else:
                return round(-compensation_amount, 2)
        except Exception as e:
            logger.error(f"计算补偿资金金额时出错: {str(e)}")
            return 0.0
    
    def adjust_economic_value_with_compensation(self, economic_value: float, compensation_amount: float) -> float:
        """
        将补偿资金纳入经济效益计算
        
        Args:
            economic_value: 原始经济效益
            compensation_amount: 补偿资金金额（正值表示住户补偿，负值表示开发商补偿）
            
        Returns:
            float: 调整后的经济效益
        """
        try:
            # 补偿资金为正，表示住户需要支付，经济效益降低
            # 补偿资金为负，表示住户获得补偿，经济效益提高
            adjusted_value = economic_value - compensation_amount
            
            return round(adjusted_value, 2)
        except Exception as e:
            logger.error(f"调整经济效益时出错: {str(e)}")
            return economic_value