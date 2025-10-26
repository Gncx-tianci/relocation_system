"""
搬迁方案软件系统 - 住房建议模块 - 为个人用户提供住房购买分析和建议

本模块实现了住房购买建议功能，包括用户预算输入、房屋信息管理、智能分析和结果展示。
"""

import os
import sys
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging
from logging_config import get_logger
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QComboBox, QCheckBox, QPushButton, QGroupBox, QFormLayout, 
    QSpinBox, QDoubleSpinBox, QTableWidget, QTableWidgetItem, 
    QHeaderView, QMessageBox, QFileDialog, QTabWidget,
    QRadioButton, QButtonGroup, QSlider, QFrame
)
from PyQt5.QtCore import Qt, QSettings, pyqtSignal
from PyQt5.QtGui import QFont, QIcon, QPalette, QColor, QPixmap

# 统一日志
logger = get_logger('housing_advice')

class HousingProperty:
    """房屋属性类，用于存储单个房屋的信息"""
    
    def __init__(self, price=0, area=0, orientation="南", location="", floor=1, total_floors=1, age=0):
        """
        初始化房屋属性
        
        Args:
            price (float): 房屋价格（万元）
            area (float): 房屋面积（平方米）
            orientation (str): 房屋朝向
            location (str): 地理位置
            floor (int): 所在楼层
            total_floors (int): 总楼层
            age (int): 房龄（年）
        """
        self.price = price
        self.area = area
        self.orientation = orientation
        self.location = location
        self.floor = floor
        self.total_floors = total_floors
        self.age = age
        
    def to_dict(self):
        """转换为字典格式"""
        return {
            'price': self.price,
            'area': self.area,
            'orientation': self.orientation,
            'location': self.location,
            'floor': self.floor,
            'total_floors': self.total_floors,
            'age': self.age
        }

class HousingAdviceAnalyzer:
    """住房购买建议分析器，提供智能分析功能"""
    
    def __init__(self):
        """初始化分析器"""
        self.budget = 0
        self.desired_area_min = 0
        self.desired_area_max = 0
        self.preferred_location = ""
        self.preferred_orientation = ""
        
    def set_user_preferences(self, budget, desired_area_min, desired_area_max, 
                            preferred_location="", preferred_orientation=""):
        """
        设置用户偏好
        
        Args:
            budget (float): 预算（万元）
            desired_area_min (float): 最小期望面积（平方米）
            desired_area_max (float): 最大期望面积（平方米）
            preferred_location (str): 偏好地理位置
            preferred_orientation (str): 偏好朝向
        """
        self.budget = budget
        self.desired_area_min = desired_area_min
        self.desired_area_max = desired_area_max
        self.preferred_location = preferred_location
        self.preferred_orientation = preferred_orientation
    
    def calculate_budget_requirement(self, property: HousingProperty):
        """
        计算预算需求范围
        
        Args:
            property (HousingProperty): 房屋属性
            
        Returns:
            tuple: (最低预算, 最高预算)
        """
        # 基础价格
        base_price = property.price
        
        # 考虑装修、税费等因素，通常额外需要10-20%的预算
        min_budget = base_price * 1.1
        max_budget = base_price * 1.2
        
        return (min_budget, max_budget)
    
    def calculate_recommendation_index(self, property: HousingProperty):
        """
        计算购买推荐指数（1-5星）
        
        Args:
            property (HousingProperty): 房屋属性
            
        Returns:
            float: 推荐指数（1-5）
        """
        score = 0
        
        # 价格评分（预算内得高分）
        if property.price <= self.budget:
            price_score = 5 - (property.price / self.budget) * 2
        else:
            price_score = 3 - min(3, (property.price - self.budget) / self.budget * 3)
        
        # 面积评分
        if self.desired_area_min <= property.area <= self.desired_area_max:
            area_score = 5
        elif property.area < self.desired_area_min:
            area_score = 3 - min(3, (self.desired_area_min - property.area) / self.desired_area_min * 3)
        else:
            area_score = 4 - min(3, (property.area - self.desired_area_max) / self.desired_area_max * 3)
        
        # 朝向评分
        orientation_score = 5 if property.orientation == self.preferred_orientation else 3
        
        # 位置评分
        location_score = 5 if property.location == self.preferred_location else 3
        
        # 楼层评分（中间楼层较好）
        floor_ratio = property.floor / property.total_floors
        if 0.3 <= floor_ratio <= 0.7:
            floor_score = 5
        else:
            floor_score = 3
        
        # 房龄评分（新房得高分）
        if property.age <= 5:
            age_score = 5
        elif property.age <= 10:
            age_score = 4
        elif property.age <= 20:
            age_score = 3
        else:
            age_score = 2
        
        # 综合评分，权重可调整
        score = (price_score * 0.3 + 
                area_score * 0.25 + 
                orientation_score * 0.15 + 
                location_score * 0.15 + 
                floor_score * 0.1 + 
                age_score * 0.05)
        
        return min(5, max(1, score))
    
    def calculate_success_rate(self, property: HousingProperty):
        """
        评估购买成功率
        
        Args:
            property (HousingProperty): 房屋属性
            
        Returns:
            float: 成功率（0-100%）
        """
        # 基础成功率
        base_rate = 70
        
        # 预算因素
        if property.price <= self.budget * 0.8:
            budget_factor = 20
        elif property.price <= self.budget:
            budget_factor = 15
        elif property.price <= self.budget * 1.1:
            budget_factor = 0
        else:
            budget_factor = -20
        
        # 面积因素
        if self.desired_area_min <= property.area <= self.desired_area_max:
            area_factor = 10
        else:
            area_factor = -5
        
        # 综合成功率
        success_rate = base_rate + budget_factor + area_factor
        
        # 限制在0-100%范围内
        return min(100, max(0, success_rate))

class HousingAdviceWidget(QWidget):
    """住房购买建议界面组件"""
    
    # 定义信号
    analysis_completed = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        """
        初始化住房购买建议界面
        
        Args:
            parent: 父组件
        """
        super().__init__(parent)
        
        # 初始化分析器
        self.analyzer = HousingAdviceAnalyzer()
        
        # 房屋列表
        self.properties = []
        
        # 创建界面
        self.init_ui()
        
        logger.info("Housing advice widget initialized")
    
    def init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout()
        
        # 创建用户输入区域
        self.create_user_input_section(main_layout)
        
        # 创建房屋信息输入区域
        self.create_property_input_section(main_layout)
        
        # 创建分析结果区域
        self.create_analysis_result_section(main_layout)
        
        # 创建操作按钮区域
        self.create_action_buttons(main_layout)
        
        # 设置主布局
        self.setLayout(main_layout)
    
    def create_user_input_section(self, parent_layout):
        """
        创建用户输入区域
        
        Args:
            parent_layout: 父布局
        """
        # 创建分组框
        group_box = QGroupBox("用户偏好设置")
        form_layout = QFormLayout()
        
        # 预算输入
        self.budget_input = QDoubleSpinBox()
        self.budget_input.setRange(0, 10000)
        self.budget_input.setSingleStep(10)
        self.budget_input.setSuffix(" 万元")
        self.budget_input.setFixedWidth(150)
        form_layout.addRow("当前资金预算:", self.budget_input)
        
        # 期望面积范围
        area_layout = QHBoxLayout()
        self.min_area_input = QDoubleSpinBox()
        self.min_area_input.setRange(0, 1000)
        self.min_area_input.setSingleStep(5)
        self.min_area_input.setSuffix(" m²")
        self.min_area_input.setFixedWidth(100)
        
        self.max_area_input = QDoubleSpinBox()
        self.max_area_input.setRange(0, 1000)
        self.max_area_input.setSingleStep(5)
        self.max_area_input.setSuffix(" m²")
        self.max_area_input.setFixedWidth(100)
        self.max_area_input.setValue(100)
        
        area_layout.addWidget(self.min_area_input)
        area_layout.addWidget(QLabel("至"))
        area_layout.addWidget(self.max_area_input)
        area_layout.addStretch()
        form_layout.addRow("期望面积范围:", area_layout)
        
        # 偏好地理位置
        self.location_input = QLineEdit()
        self.location_input.setFixedWidth(200)
        form_layout.addRow("地理位置偏好:", self.location_input)
        
        # 偏好朝向
        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems(["南", "东南", "东", "西南", "北", "东北", "西", "西北"])
        self.orientation_combo.setFixedWidth(100)
        form_layout.addRow("房屋朝向要求:", self.orientation_combo)
        
        group_box.setLayout(form_layout)
        parent_layout.addWidget(group_box)
    
    def create_property_input_section(self, parent_layout):
        """
        创建房屋信息输入区域
        
        Args:
            parent_layout: 父布局
        """
        # 创建分组框
        group_box = QGroupBox("房屋信息管理")
        layout = QVBoxLayout()
        
        # 创建表格
        self.property_table = QTableWidget(0, 7)
        self.property_table.setHorizontalHeaderLabels([
            "价格(万元)", "面积(m²)", "朝向", "地理位置", "楼层", "总楼层", "房龄(年)"
        ])
        self.property_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.property_table)
        
        # 创建按钮区域
        button_layout = QHBoxLayout()
        
        self.add_property_btn = QPushButton("添加房屋")
        self.add_property_btn.clicked.connect(self.add_property)
        button_layout.addWidget(self.add_property_btn)
        
        self.delete_property_btn = QPushButton("删除选中")
        self.delete_property_btn.clicked.connect(self.delete_property)
        button_layout.addWidget(self.delete_property_btn)
        
        layout.addLayout(button_layout)
        
        group_box.setLayout(layout)
        parent_layout.addWidget(group_box)
    
    def create_analysis_result_section(self, parent_layout):
        """
        创建分析结果区域
        
        Args:
            parent_layout: 父布局
        """
        # 创建分组框
        group_box = QGroupBox("分析结果")
        layout = QVBoxLayout()
        
        # 创建结果表格
        self.result_table = QTableWidget(0, 5)
        self.result_table.setHorizontalHeaderLabels([
            "房屋信息", "预算需求", "推荐指数", "购买成功率", "备注"
        ])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.result_table)
        
        group_box.setLayout(layout)
        parent_layout.addWidget(group_box)
    
    def create_action_buttons(self, parent_layout):
        """
        创建操作按钮区域
        
        Args:
            parent_layout: 父布局
        """
        button_layout = QHBoxLayout()
        
        self.analyze_btn = QPushButton("开始分析")
        self.analyze_btn.clicked.connect(self.analyze_properties)
        button_layout.addWidget(self.analyze_btn)
        
        self.export_btn = QPushButton("导出结果")
        self.export_btn.clicked.connect(self.export_results)
        button_layout.addWidget(self.export_btn)
        
        self.print_btn = QPushButton("打印结果")
        self.print_btn.clicked.connect(self.print_results)
        button_layout.addWidget(self.print_btn)
        
        parent_layout.addLayout(button_layout)
    
    def add_property(self):
        """添加房屋信息到表格"""
        row_count = self.property_table.rowCount()
        self.property_table.insertRow(row_count)
        
        # 添加默认值
        self.property_table.setItem(row_count, 0, QTableWidgetItem("0"))  # 价格
        self.property_table.setItem(row_count, 1, QTableWidgetItem("0"))  # 面积
        
        # 朝向下拉框
        orientation_combo = QComboBox()
        orientation_combo.addItems(["南", "东南", "东", "西南", "北", "东北", "西", "西北"])
        self.property_table.setCellWidget(row_count, 2, orientation_combo)
        
        self.property_table.setItem(row_count, 3, QTableWidgetItem(""))  # 地理位置
        self.property_table.setItem(row_count, 4, QTableWidgetItem("1"))  # 楼层
        self.property_table.setItem(row_count, 5, QTableWidgetItem("1"))  # 总楼层
        self.property_table.setItem(row_count, 6, QTableWidgetItem("0"))  # 房龄
        
        logger.info(f"Added new property row at index {row_count}")
    
    def delete_property(self):
        """删除选中的房屋信息"""
        selected_rows = set()
        for item in self.property_table.selectedItems():
            selected_rows.add(item.row())
        
        # 从后向前删除，避免索引变化
        for row in sorted(selected_rows, reverse=True):
            self.property_table.removeRow(row)
            logger.info(f"Deleted property row at index {row}")
    
    def get_property_from_row(self, row):
        """
        从表格行获取房屋属性
        
        Args:
            row (int): 行索引
            
        Returns:
            HousingProperty: 房屋属性对象
        """
        try:
            price = float(self.property_table.item(row, 0).text())
            area = float(self.property_table.item(row, 1).text())
            orientation = self.property_table.cellWidget(row, 2).currentText()
            location = self.property_table.item(row, 3).text()
            floor = int(self.property_table.item(row, 4).text())
            total_floors = int(self.property_table.item(row, 5).text())
            age = int(self.property_table.item(row, 6).text())
            
            return HousingProperty(price, area, orientation, location, floor, total_floors, age)
        except (ValueError, AttributeError) as e:
            logger.error(f"Error getting property from row {row}: {e}")
            return None
    
    def analyze_properties(self):
        """分析所有房屋信息"""
        # 获取用户偏好
        try:
            budget = self.budget_input.value()
            min_area = self.min_area_input.value()
            max_area = self.max_area_input.value()
            location = self.location_input.text()
            orientation = self.orientation_combo.currentText()
            
            # 设置分析器参数
            self.analyzer.set_user_preferences(budget, min_area, max_area, location, orientation)
            
            # 清空结果表格
            self.result_table.setRowCount(0)
            
            # 分析每个房屋
            results = []
            for row in range(self.property_table.rowCount()):
                property = self.get_property_from_row(row)
                if property:
                    # 计算分析结果
                    budget_range = self.analyzer.calculate_budget_requirement(property)
                    recommendation = self.analyzer.calculate_recommendation_index(property)
                    success_rate = self.analyzer.calculate_success_rate(property)
                    
                    # 添加到结果表格
                    result_row = self.result_table.rowCount()
                    self.result_table.insertRow(result_row)
                    
                    # 房屋信息
                    info = f"{property.area}m², {property.orientation}向, {property.location}"
                    self.result_table.setItem(result_row, 0, QTableWidgetItem(info))
                    
                    # 预算需求
                    budget_text = f"{budget_range[0]:.1f}-{budget_range[1]:.1f}万元"
                    self.result_table.setItem(result_row, 1, QTableWidgetItem(budget_text))
                    
                    # 推荐指数
                    stars = "★" * int(recommendation) + "☆" * (5 - int(recommendation))
                    self.result_table.setItem(result_row, 2, QTableWidgetItem(stars))
                    
                    # 购买成功率
                    self.result_table.setItem(result_row, 3, QTableWidgetItem(f"{success_rate:.1f}%"))
                    
                    # 备注
                    remark = self.get_property_remark(property, budget, recommendation, success_rate)
                    self.result_table.setItem(result_row, 4, QTableWidgetItem(remark))
                    
                    # 保存结果
                    results.append({
                        'property': property.to_dict(),
                        'budget_range': budget_range,
                        'recommendation': recommendation,
                        'success_rate': success_rate,
                        'remark': remark
                    })
            
            # 发送分析完成信号
            self.analysis_completed.emit({'results': results})
            
            logger.info(f"Analyzed {len(results)} properties")
            
            # 显示消息
            if results:
                QMessageBox.information(self, "分析完成", f"已完成{len(results)}套房屋的分析")
            else:
                QMessageBox.warning(self, "无数据", "没有可分析的房屋信息，请先添加房屋")
                
        except Exception as e:
            logger.error(f"Error analyzing properties: {e}")
            QMessageBox.critical(self, "分析错误", f"分析过程中发生错误: {e}")
    
    def get_property_remark(self, property, budget, recommendation, success_rate):
        """
        生成房屋备注
        
        Args:
            property (HousingProperty): 房屋属性
            budget (float): 用户预算
            recommendation (float): 推荐指数
            success_rate (float): 成功率
            
        Returns:
            str: 备注文本
        """
        if recommendation >= 4.5:
            return "非常推荐！性价比极高"
        elif recommendation >= 4:
            return "推荐购买，符合需求"
        elif recommendation >= 3:
            return "可以考虑，但有改进空间"
        elif recommendation >= 2:
            return "不太推荐，与需求差距较大"
        else:
            return "不推荐购买，请考虑其他选择"
    
    def export_results(self):
        """导出分析结果"""
        if self.result_table.rowCount() == 0:
            QMessageBox.warning(self, "无数据", "没有可导出的分析结果")
            return
        
        try:
            # 选择保存路径
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出分析结果", "", "Excel文件 (*.xlsx);;CSV文件 (*.csv)"
            )
            
            if not file_path:
                return
            
            # 准备数据
            data = []
            for row in range(self.result_table.rowCount()):
                row_data = []
                for col in range(self.result_table.columnCount()):
                    item = self.result_table.item(row, col)
                    row_data.append(item.text() if item else "")
                data.append(row_data)
            
            # 创建DataFrame
            columns = ["房屋信息", "预算需求", "推荐指数", "购买成功率", "备注"]
            df = pd.DataFrame(data, columns=columns)
            
            # 导出
            if file_path.endswith('.xlsx'):
                df.to_excel(file_path, index=False)
            else:
                df.to_csv(file_path, index=False)
            
            logger.info(f"Exported results to {file_path}")
            QMessageBox.information(self, "导出成功", f"分析结果已导出至\n{file_path}")
            
        except Exception as e:
            logger.error(f"Error exporting results: {e}")
            QMessageBox.critical(self, "导出错误", f"导出过程中发生错误: {e}")
    
    def print_results(self):
        """打印分析结果"""
        if self.result_table.rowCount() == 0:
            QMessageBox.warning(self, "无数据", "没有可打印的分析结果")
            return
        
        try:
            # 这里可以实现打印功能，或者生成PDF后打开
            QMessageBox.information(self, "打印", "打印功能将在后续版本中实现")
        except Exception as e:
            logger.error(f"Error printing results: {e}")
            QMessageBox.critical(self, "打印错误", f"打印过程中发生错误: {e}")