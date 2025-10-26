"""
搬迁方案软件系统 - 成功率评估模块 - 负责评估搬迁方案的成功率和补偿方案

本模块实现了搬迁成功率的评估功能，包括：
1. 计算当前住房面积与目标住房面积的合理比例范围
2. 基于修缮费用建立补偿金额计算模型
3. 设置不同等级的补偿方案阈值
4. 提供搬迁成功率的可视化数据
"""

import os
import pandas as pd
import numpy as np
import logging
from logging_config import get_logger
from typing import Dict, List, Tuple, Optional, Union
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import seaborn as sns
from io import BytesIO
import base64

# 统一日志
logger = get_logger('success_rate_evaluator')

class SuccessRateEvaluator:
    """搬迁成功率评估类，负责评估搬迁方案的成功率和生成补偿方案"""
    
    def __init__(self):
        """初始化搬迁成功率评估器"""
        # 面积比例参数
        self.min_area_ratio = 0.05  # 最小面积比例（当前/目标）
        self.max_area_ratio = 1.2   # 最大面积比例（当前/目标）
        self.ideal_area_ratio = 0.8  # 理想面积比例
        
        # 补偿资金参数
        self.base_compensation_per_sqm = 5000  # 基础每平米补偿金额（元）
        self.max_compensation_factor = 2.0     # 最大补偿系数
        
        # 成功率参数
        self.min_success_rate = 0.0   # 最小成功率
        self.max_success_rate = 1.0   # 最大成功率，允许超过100%
        
        # 补偿等级阈值
        self.compensation_levels = {
            "低": 50000,    # 低补偿阈值
            "中": 150000,   # 中补偿阈值
            "高": 300000    # 高补偿阈值
        }
        
        # 采光条件评分
        self.light_conditions = {
            "南": 1.0,   # 南向采光最佳
            "东": 0.8,   # 东向采光良好
            "西": 0.7,   # 西向采光一般
            "北": 0.5    # 北向采光较差
        }
        
        # 基准成功率参数
        self.base_success_rate = 0.9  # 基础成功率（相同条件下）
        
        logger.info("SuccessRateEvaluator initialized")
    
    def calculate_area_ratio(self, current_area: float, target_area: float) -> float:
        """
        计算当前面积与目标面积的比例
        
        Args:
            current_area: 当前住房面积（平方米）
            target_area: 目标住房面积（平方米）
            
        Returns:
            float: 面积比例
        """
        if target_area <= 0:
            logger.warning("Target area must be positive")
            return 0.0
        
        ratio = current_area / target_area
        logger.info(f"Area ratio calculated: {ratio:.4f} (current: {current_area} m², target: {target_area} m²)")
        return ratio
    
    def evaluate_area_ratio_reasonability(self, area_ratio: float) -> Tuple[bool, str]:
        """
        评估面积比例的合理性
        
        Args:
            area_ratio: 面积比例
            
        Returns:
            Tuple[bool, str]: (是否合理, 评估说明)
        """
        if area_ratio < self.min_area_ratio:
            return False, f"面积比例过小 ({area_ratio:.2f}), 低于最小比例 {self.min_area_ratio}"
        elif area_ratio > self.max_area_ratio:
            return False, f"面积比例过大 ({area_ratio:.2f}), 超过最大比例 {self.max_area_ratio}"
        else:
            deviation = abs(area_ratio - self.ideal_area_ratio) / self.ideal_area_ratio
            if deviation <= 0.1:
                return True, f"面积比例理想 ({area_ratio:.2f}), 接近理想比例 {self.ideal_area_ratio}"
            else:
                return True, f"面积比例可接受 ({area_ratio:.2f}), 但与理想比例 {self.ideal_area_ratio} 有偏差"
    
    def calculate_compensation_amount(self, current_area: float, target_area: float, 
                                 renovation_cost: float) -> float:
        """
        计算补偿资金
        
        Args:
            current_area: 当前住房面积（平方米）
            target_area: 目标住房面积（平方米）
            renovation_cost: 补偿资金（元）
            
        Returns:
            float: 补偿资金（元），正值表示企业向住户支付，负值表示住户向企业支付
        """
        # 计算面积差异
        area_difference = target_area - current_area
        
        # 基础补偿资金计算
        # 如果目标面积小于当前面积，企业需要向住户支付补偿（正值）
        # 如果目标面积大于当前面积，住户需要向企业支付差额（负值）
        base_compensation_per_sqm = self.base_compensation_per_sqm
        
        # 计算基础补偿资金
        if area_difference < 0:  # 搬迁至较小地块，企业补偿住户
            # 面积减少，企业支付补偿，金额为正
            base_compensation = abs(area_difference) * base_compensation_per_sqm
        else:  # 搬迁至较大地块，住户支付差额
            # 面积增加，住户支付差额，金额为负
            base_compensation = -area_difference * base_compensation_per_sqm * 0.8  # 80%的基础价格
        
        # 面积差异调整系数
        area_ratio = self.calculate_area_ratio(current_area, target_area)
        
        # 调整系数根据面积比例变化
        if area_ratio < self.min_area_ratio:  # 面积严重不足
            area_adjustment = 1.5  # 提高补偿
        elif area_ratio < self.ideal_area_ratio:  # 面积小于理想比例
            # 线性插值计算调整系数
            area_adjustment = 1.0 + (self.ideal_area_ratio - area_ratio) / (self.ideal_area_ratio - self.min_area_ratio) * 0.5
        elif area_ratio > self.max_area_ratio:  # 面积明显增大
            # 面积增大时，增加住户需支付的金额
            area_adjustment = 1.2
        else:
            area_adjustment = 1.0
        
        # 采光条件调整
        # 这里可以根据地块方位等因素进行调整
        
        # 最终补偿资金
        compensation = base_compensation * area_adjustment
        
        logger.info(f"Compensation calculated: {compensation:.2f} yuan (base: {base_compensation:.2f}, "
                   f"area_adj: {area_adjustment:.2f}, area_diff: {area_difference:.2f})")
        
        return compensation
    
    def get_compensation_level(self, compensation_amount: float) -> str:
        """
        获取补偿等级
        
        Args:
            compensation_amount: 补偿资金（元）
            
        Returns:
            str: 补偿等级（"低", "中", "高", "特高", "住户付款-低", "住户付款-中", "住户付款-高"）
        """
        # 处理正值（企业向住户支付）
        if compensation_amount >= 0:
            if compensation_amount < self.compensation_levels["低"]:
                return "低"
            elif compensation_amount < self.compensation_levels["中"]:
                return "中"
            elif compensation_amount < self.compensation_levels["高"]:
                return "高"
            else:
                return "特高"
        # 处理负值（住户向企业支付）
        else:
            abs_amount = abs(compensation_amount)
            if abs_amount < self.compensation_levels["低"]:
                return "住户付款-低"
            elif abs_amount < self.compensation_levels["中"]:
                return "住户付款-中"
            else:
                return "住户付款-高"
    
    def calculate_success_rate(self, current_area: float, target_area: float, 
                              renovation_cost: float, compensation_amount: float,
                              current_direction: str = "南", target_direction: str = "南") -> float:
        """
        计算搬迁成功率
        
        Args:
            current_area: 当前住房面积（平方米）
            target_area: 目标住房面积（平方米）
            renovation_cost: 补偿资金（元）
            compensation_amount: 补偿资金（元）
            current_direction: 当前住房朝向
            target_direction: 目标住房朝向
            
        Returns:
            float: 搬迁成功率（0.0-1.0）
        """
        # 获取采光条件评分
        current_light = self.light_conditions.get(current_direction, 0.7)
        target_light = self.light_conditions.get(target_direction, 0.7)
        
        # 检查极端情况
        
        # 1. 目标面积明显大于当前面积（如19平→290平），成功率应该为0
        if target_area > current_area * 10:
            return 0.0
            
        # 2. 目标面积明显小于当前面积且无补偿，成功率为100%
        if target_area < current_area * 0.8 and compensation_amount <= 0:
            return 1.0
            
        # 3. 目标面积小于当前面积且朝向变差（如南→北），成功率为100%
        if target_area < current_area * 0.9 and target_light < current_light * 0.7:
            return 1.0
            
        # 4. 补偿资金为负且金额较大（住户需支付大量资金），成功率应该提高
        # 已在下方补偿因子中处理，此处不再特殊处理
        
        # 计算面积因子
        area_ratio = self.calculate_area_ratio(current_area, target_area)
        
        if target_area < current_area:  # 目标面积小于当前面积（住户吃亏）
            # 面积减小越多，成功率越高（对企业有利）
            area_decrease_ratio = (current_area - target_area) / current_area
            
            # 面积减少比例越大，因子越高
            # 当面积减少20%时，因子为1.5
            # 当面积减少50%时，因子为2.5
            # 当面积减少80%时，因子为4.0
            area_factor = 1.0 + area_decrease_ratio * 5.0
        elif target_area > current_area * 1.5:  # 目标面积明显大于当前面积（企业吃亏）
            # 面积增加越多，成功率越低
            area_increase_ratio = (target_area - current_area) / current_area
            
            # 面积增加比例越大，因子越低
            # 当面积增加50%时，因子为0.7
            # 当面积增加100%时，因子为0.5
            # 当面积增加200%时，因子为0.3
            area_factor = max(1.0 - area_increase_ratio * 0.6, 0.2)
        else:
            # 在合理范围内，面积增加略微降低成功率
            area_increase_ratio = (target_area - current_area) / current_area
            if area_increase_ratio > 0:
                area_factor = max(1.0 - area_increase_ratio * 0.4, 0.7)
            else:
                # 面积略微减少，成功率略微提高
                area_decrease_ratio = -area_increase_ratio
                area_factor = 1.0 + area_decrease_ratio * 1.0
        
        # 补偿资金因子
        # 正值（企业向住户支付）时，金额越高成功率越低
        # 负值（住户向企业支付）时，金额越高成功率越高
        if compensation_amount >= 0:
            # 企业支付补偿，金额越高，成功率越低（对企业不利）
            # 基准补偿金额为当前面积的价值
            expected_compensation = current_area * self.base_compensation_per_sqm
            
            # 计算补偿因子：补偿金额为0时因子为1.2，随着补偿金额增加而降低
            if expected_compensation <= 0:
                compensation_factor = 1.2 if compensation_amount == 0 else 1.0
            else:
                # 补偿金额与成功率呈负相关关系
                compensation_ratio = compensation_amount / expected_compensation
                compensation_factor = max(1.2 - compensation_ratio * 0.5, 0.5)
        else:
            # 住户支付资金给企业，金额越高（绝对值），成功率越高（对企业有利）
            abs_amount = abs(compensation_amount)
            expected_payment = target_area * self.base_compensation_per_sqm * 0.5
            
            if expected_payment <= 0:
                compensation_factor = 1.8  # 住户需要支付但目标面积为0，成功率高
            else:
                # 住户支付金额越高，成功率越高，最高可达2.5
                payment_ratio = abs_amount / expected_payment
                compensation_factor = min(1.2 + payment_ratio * 0.8, 2.5)
        
        # 采光条件因子
        current_light = self.light_conditions.get(current_direction, 0.7)  # 默认值0.7
        target_light = self.light_conditions.get(target_direction, 0.7)  # 默认值0.7
        
        # 采光条件变差（如南→东、东→北）时提高成功率（对企业有利）
        # 采光条件改善时降低成功率（对企业不利）
        if target_light < current_light:
            # 采光变差，成功率提高
            light_decrease_ratio = (current_light - target_light) / current_light
            
            # 采光条件变差程度越大，因子越高
            # 当采光降低20%时，因子为1.4
            # 当采光降低50%时，因子为2.5
            light_factor = 1.0 + light_decrease_ratio * 3.0
        else:
            # 采光改善或不变
            if target_light == current_light:
                # 采光不变，因子为1.0
                light_factor = 1.0
            else:
                # 采光改善，成功率降低
                light_improvement_ratio = (target_light - current_light) / (1.0 - current_light) if current_light < 1.0 else 0.0
                
                # 采光改善程度越大，因子越低
                # 当采光从0.5提升到0.8时，改善比例为0.6，因子为0.4
                # 当采光从0.7提升到1.0时，改善比例为1.0，因子为0.2
                light_factor = max(1.0 - light_improvement_ratio * 0.8, 0.2)
        
        # 计算基础成功率 - 相同条件下的基准值
        # 使用类属性中定义的基准成功率
        base_success_rate = self.base_success_rate  # 0.9，即90%
        
        # 综合计算成功率
        success_rate = base_success_rate * (0.4 * area_factor + 0.3 * compensation_factor + 0.3 * light_factor)
        
        # 特殊情况处理：当目标面积小于当前面积且无补偿时，成功率应接近100%
        if target_area < current_area and compensation_amount <= 0:
            area_decrease_ratio = (current_area - target_area) / current_area
            # 面积减少越多，成功率越接近或超过100%
            success_rate = min(success_rate * (1 + area_decrease_ratio), 1.0)
        
        # 限制在有效范围内
        success_rate = min(max(success_rate, self.min_success_rate), self.max_success_rate)
        
        logger.info(f"Success rate calculated: {success_rate:.4f} (area_factor: {area_factor:.2f}, "
                   f"compensation_factor: {compensation_factor:.2f}, light_factor: {light_factor:.2f})")
        
        return success_rate
    
    def generate_success_rate_chart(self, success_rate: float) -> str:
        """
        生成成功率图表
        
        Args:
            success_rate: 搬迁成功率（0.0-1.0）
            
        Returns:
            str: 图表的Base64编码
        """
        try:
            # 创建图表
            plt.figure(figsize=(8, 4))
            
            # 创建仪表盘样式的成功率显示
            ax = plt.subplot(111)
            
            # 绘制仪表盘背景
            theta = np.linspace(0, np.pi, 100)
            r = 1.0
            x = r * np.cos(theta)
            y = r * np.sin(theta)
            
            # 绘制仪表盘刻度
            ax.plot(x, y, 'k-', lw=2)
            
            # 绘制成功率指针
            success_theta = np.pi * (1 - success_rate)
            ax.arrow(0, 0, 0.8 * np.cos(success_theta), 0.8 * np.sin(success_theta),
                    head_width=0.05, head_length=0.1, fc='red', ec='red')
            
            # 添加成功率文本
            ax.text(0, -0.2, f"搬迁成功率: {success_rate:.1%}", ha='center', va='center', fontsize=15)
            
            # 添加刻度标签
            ax.text(-1.1, 0, '0%', ha='center', va='center')
            ax.text(0, 1.1, '50%', ha='center', va='center')
            ax.text(1.1, 0, '100%', ha='center', va='center')
            
            # 设置图表样式
            ax.set_xlim(-1.2, 1.2)
            ax.set_ylim(-0.5, 1.2)
            ax.axis('off')
            
            # 根据成功率设置背景颜色
            if success_rate < 0.3:
                plt.axhspan(-0.5, 1.2, facecolor='#ffcccc', alpha=0.3)  # 红色背景
            elif success_rate < 0.7:
                plt.axhspan(-0.5, 1.2, facecolor='#ffffcc', alpha=0.3)  # 黄色背景
            else:
                plt.axhspan(-0.5, 1.2, facecolor='#ccffcc', alpha=0.3)  # 绿色背景
            
            # 保存为Base64编码的图像
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            plt.close()
            
            return image_base64
        
        except Exception as e:
            logger.error(f"Error generating success rate chart: {str(e)}")
            return ""
    
    def evaluate_relocation_plan(self, current_area: float, target_area: float, 
                                 compensation_amount: float,
                                 current_direction: str = "南", target_direction: str = "南") -> Dict:
        """
        评估搬迁方案
        
        Args:
            current_area: 当前住房面积（平方米）
            target_area: 目标住房面积（平方米）
            compensation_amount: 补偿资金（元）- 正值表示住户支付，负值表示开发商支付
            current_direction: 当前住房朝向
            target_direction: 目标住房朝向
            
        Returns:
            Dict: 评估结果
        """
        try:
            # 计算面积比例
            area_ratio = self.calculate_area_ratio(current_area, target_area)
            
            # 评估面积比例合理性
            is_reasonable, reason = self.evaluate_area_ratio_reasonability(area_ratio)
            
            # 使用经济模型计算补偿资金范围
            try:
                from economic_model import EconomicModel
                economic_model = EconomicModel()
                min_comp, max_comp, comp_type = economic_model.calculate_compensation_range(
                    current_area, target_area, current_direction, target_direction
                )
            except ImportError:
                # 如果无法导入经济模型，则使用原有方法计算
                min_comp, max_comp = self.calculate_compensation_range(current_area, target_area)
                comp_type = "住户补偿" if min_comp > 0 else "开发商补偿"
            
            # 获取补偿等级
            compensation_level = self.get_compensation_level(compensation_amount)
            
            # 计算搬迁成功率
            success_rate = self.calculate_success_rate(
                current_area, target_area, compensation_amount, compensation_amount,
                current_direction, target_direction
            )
            
            # 计算建议补偿区间 - 使用基于面积的计算而非用户输入
            calculated_compensation = self.calculate_compensation_amount(current_area, target_area, 0)
            if calculated_compensation >= 0:
                suggested_min = calculated_compensation * 0.9
                suggested_max = calculated_compensation * 1.1
                suggested_compensation_range = f"{suggested_min:.2f} - {suggested_max:.2f} 元 (企业支付)"
            else:
                suggested_min = abs(calculated_compensation * 1.1)  # 取绝对值并调整范围
                suggested_max = abs(calculated_compensation * 0.9)  # 取绝对值并调整范围
                suggested_compensation_range = f"{suggested_min:.2f} - {suggested_max:.2f} 元 (住户支付)"
            
            # 评估采光条件变化
            light_change = self._evaluate_light_condition_change(current_direction, target_direction)
            
            # 返回评估结果
            return {
                "area_ratio": area_ratio,
                "is_area_reasonable": is_reasonable,
                "area_evaluation": reason,
                "compensation_amount": compensation_amount,
                "compensation_level": compensation_level,
                "success_rate": success_rate,
                "suggested_compensation_range": suggested_compensation_range,
                "light_condition_change": light_change,
                "feasibility": "可行" if success_rate >= 0.6 else "风险较高" if success_rate >= 0.3 else "不可行"
            }
            
        except Exception as e:
            logger.error(f"Error evaluating relocation plan: {str(e)}")
            return {
                "error": str(e),
                "success_rate": 0.0,
                "feasibility": "评估失败"
            }
    
    def _evaluate_light_condition_change(self, current_direction: str, target_direction: str) -> str:
        """
        评估采光条件变化
        
        Args:
            current_direction: 当前住房朝向
            target_direction: 目标住房朝向
            
        Returns:
            str: 采光条件变化评估
        """
        current_light = self.light_conditions.get(current_direction, 0.7)
        target_light = self.light_conditions.get(target_direction, 0.7)
        
        if target_light > current_light:
            return f"采光条件改善 ({current_direction} → {target_direction})"
        elif target_light < current_light:
            return f"采光条件恶化 ({current_direction} → {target_direction})"
        else:
            return f"采光条件相当 ({current_direction} → {target_direction})"


if __name__ == "__main__":
    # 示例用法
    evaluator = SuccessRateEvaluator()
    
    # 示例数据
    original_plot = {
        '地块面积': 80,
        '地块方位': '南',
        '是否临街': 0
    }
    
    target_plot = {
        '地块面积': 100,
        '地块方位': '南',
        '是否临街': 1
    }
    
    # 评估搬迁成功率
    result = evaluator.evaluate_relocation_success_rate(original_plot, target_plot)
    
    logger.info(f"面积比例: {result['area_ratio']:.4f}")
    logger.info(f"面积评估: {result['area_evaluation']}")
    logger.info(f"补偿资金: {result['compensation_amount']:.2f} 元")
    logger.info(f"补偿等级: {result['compensation_level']}")
    logger.info(f"成功率: {result['success_rate']:.2%}")
    logger.info(f"可行性: {result['feasibility']}")
    logger.info(f"建议补偿区间: {result['suggested_compensation_range'][0]:.2f} - {result['suggested_compensation_range'][1]:.2f} 元")
    current_area = 19.0  # 当前住房面积（平方米）
    target_area = 290.0  # 目标住房面积（平方米）
    renovation_cost = 150000  # 补偿资金（元）
    
    # 评估搬迁方案
    result = evaluator.evaluate_relocation_plan(current_area, target_area, renovation_cost)
    
    # 使用日志记录评估结果
    logger.info(f"面积比例: {result['area_ratio']:.4f}")
    logger.info(f"面积评估: {result['area_evaluation']}")
    logger.info(f"补偿资金: {result['compensation_amount']:.2f} 元")
    logger.info(f"补偿等级: {result['compensation_level']}")
    logger.info(f"成功率: {result['success_rate']:.2%}")
    logger.info(f"可行性: {result['feasibility']}")
    logger.info(f"建议补偿区间: {result['suggested_compensation_range'][0]:.2f} - {result['suggested_compensation_range'][1]:.2f} 元")