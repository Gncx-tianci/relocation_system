"""
搬迁方案软件系统 - 算法可解释性模块 - 负责评分和方案生成过程的可视化和解释

本模块实现了算法可解释性功能，包括评分过程解释、方案生成过程可视化和决策依据说明。
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import seaborn as sns
from typing import Dict, List, Tuple, Optional, Union
import logging
from logging_config import get_logger
from io import BytesIO
import base64

# 统一日志
logger = get_logger('explainable_ai')

class ExplainableAI:
    """算法可解释性类，负责评分和方案生成过程的可视化和解释"""
    
    def __init__(self):
        """初始化算法可解释性模块"""
        self.output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'explanations')
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 设置中文字体支持
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
        plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号
        
        logger.info("ExplainableAI initialized")
    
    def explain_comfort_score(self, plot_data: pd.Series, weights: Dict[str, float]) -> Dict[str, Union[str, Dict]]:
        """
        解释舒适度评分计算过程
        
        Args:
            plot_data: 地块数据
            weights: 权重字典
            
        Returns:
            Dict: 包含解释文本和数据的字典
        """
        try:
            # 提取评分相关数据
            score_components = {}
            total_score = 0
            
            # 计算各指标的得分贡献
            for indicator, weight in weights.items():
                if indicator in plot_data:
                    component_score = plot_data[indicator] * weight
                    score_components[indicator] = {
                        'raw_value': plot_data[indicator],
                        'weight': weight,
                        'component_score': component_score,
                        'percentage': 0  # 先初始化为0，后面再计算
                    }
                    total_score += component_score
            
            # 计算各指标的贡献百分比
            for indicator in score_components:
                if total_score > 0:
                    score_components[indicator]['percentage'] = (
                        score_components[indicator]['component_score'] / total_score * 100
                    )
            
            # 生成解释文本
            explanation_text = f"舒适度评分计算过程解释（总分：{total_score:.4f}）：\n\n"
            
            for indicator, data in score_components.items():
                indicator_name = self._get_indicator_display_name(indicator)
                explanation_text += (
                    f"- {indicator_name}：原始值 {data['raw_value']:.4f} × 权重 {data['weight']:.4f} "
                    f"= {data['component_score']:.4f} 分（占比 {data['percentage']:.2f}%）\n"
                )
            
            return {
                'explanation_text': explanation_text,
                'score_components': score_components,
                'total_score': total_score
            }
        except Exception as e:
            logger.error(f"Error explaining comfort score: {str(e)}")
            return {
                'explanation_text': f"无法解释舒适度评分计算过程：{str(e)}",
                'score_components': {},
                'total_score': 0
            }
    
    def _get_indicator_display_name(self, indicator: str) -> str:
        """
        获取指标的显示名称
        
        Args:
            indicator: 指标名称
            
        Returns:
            str: 显示名称
        """
        # 指标名称映射
        name_mapping = {
            '地块面积_标准化': '地块面积',
            '容积率_标准化': '容积率',
            '地块方向评分_标准化': '地块方位',
            '是否临街': '临街情况'
        }
        
        return name_mapping.get(indicator, indicator)
    
    def generate_score_components_chart(self, score_components: Dict[str, Dict]) -> str:
        """
        生成评分组成饼图
        
        Args:
            score_components: 评分组成数据
            
        Returns:
            str: Base64编码的图像数据
        """
        try:
            # 提取数据
            labels = [self._get_indicator_display_name(indicator) for indicator in score_components.keys()]
            values = [data['component_score'] for data in score_components.values()]
            
            # 创建饼图
            plt.figure(figsize=(8, 6))
            plt.pie(
                values,
                labels=labels,
                autopct='%1.1f%%',
                startangle=90,
                shadow=True,
                explode=[0.05] * len(values)
            )
            plt.title('舒适度评分组成')
            plt.axis('equal')  # 保证饼图是圆形的
            
            # 保存图像到内存
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            plt.close()
            
            # 转换为Base64编码
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Error generating score components chart: {str(e)}")
            return ""
    
    def generate_weight_comparison_chart(self, weights: Dict[str, float]) -> str:
        """
        生成权重比较条形图
        
        Args:
            weights: 权重字典
            
        Returns:
            str: Base64编码的图像数据
        """
        try:
            # 提取数据
            indicators = [self._get_indicator_display_name(indicator) for indicator in weights.keys()]
            weight_values = list(weights.values())
            
            # 创建条形图
            plt.figure(figsize=(10, 6))
            bars = plt.bar(indicators, weight_values, color=sns.color_palette("husl", len(indicators)))
            
            # 添加数值标签
            for bar in bars:
                height = bar.get_height()
                plt.text(
                    bar.get_x() + bar.get_width() / 2.,
                    height,
                    f'{height:.4f}',
                    ha='center',
                    va='bottom',
                    rotation=0
                )
            
            plt.title('评分指标权重比较')
            plt.xlabel('评分指标')
            plt.ylabel('权重值')
            plt.ylim(0, max(weight_values) * 1.2)  # 设置y轴范围，留出空间显示数值
            plt.grid(axis='y', linestyle='--', alpha=0.7)
            
            # 保存图像到内存
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            plt.close()
            
            # 转换为Base64编码
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Error generating weight comparison chart: {str(e)}")
            return ""
    
    def explain_relocation_plan(self, original_plot: pd.Series, relocation_plan: pd.DataFrame) -> Dict:
        """
        解释搬迁方案生成过程
        
        Args:
            original_plot: 原地块数据
            relocation_plan: 搬迁方案数据
            
        Returns:
            Dict: 包含解释文本和图表的字典
        """
        try:
            # 筛选推荐的方案
            recommended_plans = relocation_plan[relocation_plan['是否选择'] == 1].copy()
            
            if recommended_plans.empty:
                return {
                    'explanation_text': "未找到推荐的搬迁方案。",
                    'charts': {}
                }
            
            # 按修缮费用升序、调整后舒适度评分降序排序
            recommended_plans = recommended_plans.sort_values(
                by=['修缮费用', '调整后舒适度评分'],
                ascending=[True, False]
            )
            
            # 生成解释文本
            explanation_text = "搬迁方案生成过程解释：\n\n"
            explanation_text += f"1. 原地块舒适度评分为 {original_plot['舒适度评分']:.4f}\n"
            explanation_text += f"2. 搜索所有可用的无住户地块作为候选\n"
            explanation_text += f"3. 计算每个候选地块的舒适度评分和基本修缮费用\n"
            explanation_text += f"4. 共找到 {len(relocation_plan)} 个可用地块\n"
            explanation_text += f"5. 其中 {len(recommended_plans)} 个地块被推荐为搬迁方案\n"
            
            if not recommended_plans.empty:
                best_plan = recommended_plans.iloc[0]
                explanation_text += f"\n最优推荐方案（地块ID: {best_plan['地块ID'] if '地块ID' in best_plan else '未知'}）：\n"
                explanation_text += f"- 地块面积: {best_plan['地块面积']:.2f} m²\n"
                explanation_text += f"- 地块方位: {best_plan['地块方位']}\n"
                explanation_text += f"- 是否临街: {'是' if best_plan['是否临街'] == 1 else '否'}\n"
                explanation_text += f"- 原始舒适度评分: {best_plan['舒适度评分']:.4f}\n"
                explanation_text += f"- 调整后舒适度评分: {best_plan['调整后舒适度评分']:.4f}\n"
                explanation_text += f"- 修缮费用: {best_plan['修缮费用']:.2f} 元\n"
                explanation_text += f"- 舒适度提升: {best_plan['舒适度提升百分比'] if '舒适度提升百分比' in best_plan else 0:.2f}%\n"
            
            # 生成图表
            charts = self._generate_relocation_plan_charts(original_plot, relocation_plan, recommended_plans)
            
            return {
                'explanation_text': explanation_text,
                'charts': charts
            }
        except Exception as e:
            logger.error(f"Error explaining relocation plan: {str(e)}")
            return {
                'explanation_text': f"无法解释搬迁方案生成过程：{str(e)}",
                'charts': {}
            }
    
    def _generate_relocation_plan_charts(
        self, 
        original_plot: pd.Series, 
        relocation_plan: pd.DataFrame,
        recommended_plans: pd.DataFrame
    ) -> Dict[str, str]:
        """
        生成搬迁方案相关图表
        
        Args:
            original_plot: 原地块数据
            relocation_plan: 搬迁方案数据
            recommended_plans: 推荐的搬迁方案数据
            
        Returns:
            Dict[str, str]: 图表名称和Base64编码的图像数据的字典
        """
        charts = {}
        
        try:
            # 1. 舒适度评分对比图
            charts['comfort_score_comparison'] = self._generate_comfort_score_comparison_chart(
                original_plot, recommended_plans
            )
            
            # 2. 修缮费用与舒适度提升散点图
            charts['cost_vs_improvement'] = self._generate_cost_vs_improvement_chart(relocation_plan)
            
            # 3. 地块面积与舒适度评分散点图
            charts['area_vs_score'] = self._generate_area_vs_score_chart(relocation_plan)
            
            # 4. 方位分布饼图
            charts['direction_distribution'] = self._generate_direction_distribution_chart(recommended_plans)
            
            return charts
        except Exception as e:
            logger.error(f"Error generating relocation plan charts: {str(e)}")
            return {}
    
    def _generate_comfort_score_comparison_chart(
        self, 
        original_plot: pd.Series, 
        recommended_plans: pd.DataFrame
    ) -> str:
        """
        生成舒适度评分对比图
        
        Args:
            original_plot: 原地块数据
            recommended_plans: 推荐的搬迁方案数据
            
        Returns:
            str: Base64编码的图像数据
        """
        try:
            if recommended_plans.empty:
                return ""
            
            # 选择最多5个推荐方案
            top_plans = recommended_plans.head(5)
            
            # 准备数据
            labels = ['原地块']
            scores = [original_plot['舒适度评分']]
            
            for i, (_, plan) in enumerate(top_plans.iterrows()):
                plot_id = plan['地块ID'] if '地块ID' in plan else f'方案{i+1}'
                labels.append(f'地块{plot_id}')
                scores.append(plan['调整后舒适度评分'])
            
            # 创建条形图
            plt.figure(figsize=(10, 6))
            bars = plt.bar(labels, scores, color=['lightcoral'] + ['lightgreen'] * len(top_plans))
            
            # 添加数值标签
            for bar in bars:
                height = bar.get_height()
                plt.text(
                    bar.get_x() + bar.get_width() / 2.,
                    height,
                    f'{height:.4f}',
                    ha='center',
                    va='bottom',
                    rotation=0
                )
            
            # 添加目标评分线
            target_score = original_plot['舒适度评分'] * 1.2
            plt.axhline(y=target_score, color='red', linestyle='--', label=f'目标评分 ({target_score:.4f})')
            
            plt.title('舒适度评分对比')
            plt.xlabel('地块')
            plt.ylabel('舒适度评分')
            plt.ylim(0, max(scores) * 1.2)  # 设置y轴范围，留出空间显示数值
            plt.grid(axis='y', linestyle='--', alpha=0.7)
            plt.legend()
            
            # 保存图像到内存
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            plt.close()
            
            # 转换为Base64编码
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Error generating comfort score comparison chart: {str(e)}")
            return ""
    
    def _generate_cost_vs_improvement_chart(self, relocation_plan: pd.DataFrame) -> str:
        """
        生成修缮费用与舒适度提升散点图
        
        Args:
            relocation_plan: 搬迁方案数据
            
        Returns:
            str: Base64编码的图像数据
        """
        try:
            if relocation_plan.empty or '舒适度提升百分比' not in relocation_plan.columns:
                return ""
            
            # 准备数据
            costs = relocation_plan['修缮费用']
            improvements = relocation_plan['舒适度提升百分比']
            is_recommended = relocation_plan['是否选择'] == 1
            
            # 创建散点图
            plt.figure(figsize=(10, 6))
            
            # 绘制非推荐方案
            plt.scatter(
                costs[~is_recommended],
                improvements[~is_recommended],
                color='lightgray',
                alpha=0.7,
                label='非推荐方案'
            )
            
            # 绘制推荐方案
            plt.scatter(
                costs[is_recommended],
                improvements[is_recommended],
                color='green',
                alpha=0.7,
                label='推荐方案'
            )
            
            plt.title('修缮费用与舒适度提升关系')
            plt.xlabel('修缮费用（元）')
            plt.ylabel('舒适度提升（%）')
            plt.grid(linestyle='--', alpha=0.7)
            plt.legend()
            
            # 保存图像到内存
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            plt.close()
            
            # 转换为Base64编码
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Error generating cost vs improvement chart: {str(e)}")
            return ""
    
    def _generate_area_vs_score_chart(self, relocation_plan: pd.DataFrame) -> str:
        """
        生成地块面积与舒适度评分散点图
        
        Args:
            relocation_plan: 搬迁方案数据
            
        Returns:
            str: Base64编码的图像数据
        """
        try:
            if relocation_plan.empty:
                return ""
            
            # 准备数据
            areas = relocation_plan['地块面积']
            scores = relocation_plan['舒适度评分']
            is_recommended = relocation_plan['是否选择'] == 1
            
            # 创建散点图
            plt.figure(figsize=(10, 6))
            
            # 绘制非推荐方案
            plt.scatter(
                areas[~is_recommended],
                scores[~is_recommended],
                color='lightgray',
                alpha=0.7,
                label='非推荐方案'
            )
            
            # 绘制推荐方案
            plt.scatter(
                areas[is_recommended],
                scores[is_recommended],
                color='green',
                alpha=0.7,
                label='推荐方案'
            )
            
            plt.title('地块面积与舒适度评分关系')
            plt.xlabel('地块面积（m²）')
            plt.ylabel('舒适度评分')
            plt.grid(linestyle='--', alpha=0.7)
            plt.legend()
            
            # 保存图像到内存
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            plt.close()
            
            # 转换为Base64编码
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Error generating area vs score chart: {str(e)}")
            return ""
    
    def _generate_direction_distribution_chart(self, recommended_plans: pd.DataFrame) -> str:
        """
        生成方位分布饼图
        
        Args:
            recommended_plans: 推荐的搬迁方案数据
            
        Returns:
            str: Base64编码的图像数据
        """
        try:
            if recommended_plans.empty:
                return ""
            
            # 统计方位分布
            direction_counts = recommended_plans['地块方位'].value_counts()
            
            # 创建饼图
            plt.figure(figsize=(8, 6))
            plt.pie(
                direction_counts,
                labels=direction_counts.index,
                autopct='%1.1f%%',
                startangle=90,
                shadow=True,
                explode=[0.05] * len(direction_counts)
            )
            plt.title('推荐方案地块方位分布')
            plt.axis('equal')  # 保证饼图是圆形的
            
            # 保存图像到内存
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            plt.close()
            
            # 转换为Base64编码
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{image_base64}"
        except Exception as e:
            logger.error(f"Error generating direction distribution chart: {str(e)}")
            return ""
    
    def generate_explanation_report(
        self, 
        original_plot: pd.Series, 
        relocation_plan: pd.DataFrame,
        weights: Dict[str, float]
    ) -> str:
        """
        生成完整的解释报告
        
        Args:
            original_plot: 原地块数据
            relocation_plan: 搬迁方案数据
            weights: 权重字典
            
        Returns:
            str: HTML格式的解释报告
        """
        try:
            # 解释舒适度评分
            score_explanation = self.explain_comfort_score(original_plot, weights)
            score_components_chart = self.generate_score_components_chart(score_explanation['score_components'])
            weight_comparison_chart = self.generate_weight_comparison_chart(weights)
            
            # 解释搬迁方案
            plan_explanation = self.explain_relocation_plan(original_plot, relocation_plan)
            
            # 生成HTML报告
            html_report = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>搬迁方案解释报告</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1, h2, h3 {{ color: #333; }}
                    .section {{ margin-bottom: 30px; }}
                    .chart {{ margin: 20px 0; text-align: center; }}
                    .chart img {{ max-width: 100%; height: auto; }}
                    pre {{ background-color: #f5f5f5; padding: 10px; border-radius: 5px; white-space: pre-wrap; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                    th {{ background-color: #f2f2f2; }}
                    tr:nth-child(even) {{ background-color: #f9f9f9; }}
                </style>
            </head>
            <body>
                <h1>搬迁方案解释报告</h1>
                
                <div class="section">
                    <h2>1. 舒适度评分解释</h2>
                    <pre>{score_explanation['explanation_text']}</pre>
                    
                    <div class="chart">
                        <h3>评分组成</h3>
                        <img src="{score_components_chart}" alt="评分组成饼图">
                    </div>
                    
                    <div class="chart">
                        <h3>权重比较</h3>
                        <img src="{weight_comparison_chart}" alt="权重比较条形图">
                    </div>
                </div>
                
                <div class="section">
                    <h2>2. 搬迁方案生成过程解释</h2>
                    <pre>{plan_explanation['explanation_text']}</pre>
                    
            """
            
            # 添加搬迁方案图表
            for chart_name, chart_data in plan_explanation['charts'].items():
                if chart_data:
                    chart_title = {
                        'comfort_score_comparison': '舒适度评分对比',
                        'cost_vs_improvement': '修缮费用与舒适度提升关系',
                        'area_vs_score': '地块面积与舒适度评分关系',
                        'direction_distribution': '推荐方案地块方位分布'
                    }.get(chart_name, chart_name)
                    
                    html_report += f"""
                    <div class="chart">
                        <h3>{chart_title}</h3>
                        <img src="{chart_data}" alt="{chart_title}">
                    </div>
                    """
            
            # 添加推荐方案表格
            recommended_plans = relocation_plan[relocation_plan['是否选择'] == 1].copy()
            if not recommended_plans.empty:
                html_report += """
                <h3>推荐方案列表</h3>
                <table>
                    <tr>
                        <th>地块ID</th>
                        <th>地块面积</th>
                        <th>地块方位</th>
                        <th>是否临街</th>
                        <th>舒适度评分</th>
                        <th>调整后评分</th>
                        <th>修缮费用</th>
                        <th>舒适度提升</th>
                    </tr>
                """
                
                # 获取地块ID列名
                plot_id_column = [col for col in recommended_plans.columns if '地块' in col and 'ID' in col]
                plot_id_column = plot_id_column[0] if plot_id_column else None
                
                for _, plan in recommended_plans.iterrows():
                    plot_id = plan[plot_id_column] if plot_id_column else "未知"
                    html_report += f"""
                    <tr>
                        <td>{plot_id}</td>
                        <td>{plan['地块面积']:.2f} m²</td>
                        <td>{plan['地块方位']}</td>
                        <td>{"是" if plan['是否临街'] == 1 else "否"}</td>
                        <td>{plan['舒适度评分']:.4f}</td>
                        <td>{plan['调整后舒适度评分']:.4f}</td>
                        <td>{plan['修缮费用']:.2f} 元</td>
                        <td>{plan['舒适度提升百分比'] if '舒适度提升百分比' in plan else 0:.2f}%</td>
                    </tr>
                    """
                
                html_report += """
                </table>
                """
            
            html_report += """
                </div>
                
                <div class="section">
                    <h2>3. 决策依据说明</h2>
                    <p>本搬迁方案系统基于以下决策依据生成推荐方案：</p>
                    <ol>
                        <li><strong>刚性约束条件</strong>：确保新地块面积不小于原地块，且不超过原地块的1.3倍；确保新地块的采光等级不低于原地块。</li>
                        <li><strong>舒适度评分</strong>：使用熵权法计算各指标权重，综合考虑地块面积、容积率、地块方位和是否临街等因素。</li>
                        <li><strong>修缮费用</strong>：基于地块面积计算基本修缮费用，每平方米500元。</li>
                        <li><strong>推荐标准</strong>：所有无住户地块都被考虑为可能的搬迁方案，优先推荐修缮费用低、舒适度评分高的方案。</li>
                    </ol>
                </div>
                
                <div class="section">
                    <h2>4. 算法透明度说明</h2>
                    <p>本系统采用的算法和评分机制完全透明，主要包括以下几个部分：</p>
                    <ol>
                        <li><strong>数据标准化</strong>：对原始数据进行最大最小标准化，使不同量纲的指标可比。</li>
                        <li><strong>熵权法</strong>：基于信息熵理论，根据指标的变异程度自动确定权重，避免主观赋权的偏差。</li>
                        <li><strong>舒适度评分</strong>：各指标标准化值与对应权重的加权和，反映地块的综合舒适度。</li>
                        <li><strong>修缮费用计算</strong>：线性关系模型，每提升0.01分舒适度需要10000元修缮费用。</li>
                    </ol>
                </div>
            </body>
            </html>
            """
            
            # 保存HTML报告
            report_path = os.path.join(self.output_dir, 'explanation_report.html')
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(html_report)
            
            logger.info(f"Explanation report generated and saved to {report_path}")
            
            return html_report
        except Exception as e:
            logger.error(f"Error generating explanation report: {str(e)}")
            return f"<html><body><h1>生成解释报告时出错</h1><p>{str(e)}</p></body></html>"