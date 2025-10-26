"""
搬迁方案软件系统 - 搬迁成功率评估模块的用户界面组件

本模块实现了搬迁成功率评估的用户界面组件，包括：
1. 搬迁成功率评估表单
2. 搬迁成功率结果展示
3. 补偿方案建议展示
"""

import os
import sys
import pandas as pd
from typing import Dict, List, Optional
import logging
from logging_config import get_logger
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, 
    QCheckBox, QPushButton, QGroupBox, QFormLayout, QSpinBox, 
    QDoubleSpinBox, QTabWidget, QTableWidget, QTableWidgetItem, 
    QHeaderView, QMessageBox, QFileDialog, QTextEdit, QSplitter,
    QProgressBar, QFrame
)
from PyQt5.QtCore import Qt, QSettings
from PyQt5.QtGui import QFont, QIcon, QPixmap, QImage

from success_rate_evaluator import SuccessRateEvaluator

# 统一日志
logger = get_logger('success_rate_ui')

class SuccessRateWidget(QWidget):
    """搬迁成功率评估界面组件"""
    
    def __init__(self, parent=None):
        """初始化搬迁成功率评估界面组件"""
        super().__init__(parent)
        
        # 初始化评估器
        self.evaluator = SuccessRateEvaluator()
        
        # 初始化UI
        self.init_ui()
        
        logger.info("SuccessRateWidget initialized")
    
    def init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout()
        
        # 创建表单和结果区域
        form_widget = self.create_input_form()
        result_widget = self.create_result_display()
        
        # 添加到主布局
        main_layout.addWidget(form_widget)
        main_layout.addWidget(result_widget)
        
        # 设置主布局
        self.setLayout(main_layout)
    
    def create_input_form(self) -> QWidget:
        """创建输入表单"""
        # 创建表单组
        form_group = QGroupBox("搬迁成功率评估参数")
        form_layout = QFormLayout()
        
        # 当前住房面积
        self.current_area_input = QDoubleSpinBox()
        self.current_area_input.setRange(0, 1000)
        self.current_area_input.setValue(19.0)  # 默认值
        self.current_area_input.setSuffix(" m²")
        self.current_area_input.setDecimals(2)
        form_layout.addRow("当前住房面积:", self.current_area_input)
        
        # 当前住房朝向
        self.current_direction_input = QComboBox()
        self.current_direction_input.addItems(["南", "东", "西", "北"])
        self.current_direction_input.setCurrentText("南")
        form_layout.addRow("当前住房朝向:", self.current_direction_input)
        
        # 目标住房面积
        self.target_area_input = QDoubleSpinBox()
        self.target_area_input.setRange(0, 1000)
        self.target_area_input.setValue(290.0)  # 默认值
        self.target_area_input.setSuffix(" m²")
        self.target_area_input.setDecimals(2)
        form_layout.addRow("目标住房面积:", self.target_area_input)
        
        # 目标住房朝向
        self.target_direction_input = QComboBox()
        self.target_direction_input.addItems(["南", "东", "西", "北"])
        self.target_direction_input.setCurrentText("南")
        form_layout.addRow("目标住房朝向:", self.target_direction_input)
        
        # 补偿资金
        self.renovation_cost_input = QDoubleSpinBox()
        self.renovation_cost_input.setRange(-100000000, 100000000)
        self.renovation_cost_input.setValue(150000)  # 默认值
        self.renovation_cost_input.setSuffix(" 元")
        self.renovation_cost_input.setDecimals(2)
        self.renovation_cost_input.setSingleStep(10000)
        form_layout.addRow("补偿资金:", self.renovation_cost_input)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 评估按钮
        self.evaluate_button = QPushButton("评估搬迁成功率")
        self.evaluate_button.clicked.connect(self.evaluate_success_rate)
        button_layout.addWidget(self.evaluate_button)
        
        # 重置按钮
        self.reset_button = QPushButton("重置")
        self.reset_button.clicked.connect(self.reset_form)
        button_layout.addWidget(self.reset_button)
        
        # 添加按钮布局
        form_layout.addRow("", button_layout)
        
        # 设置表单布局
        form_group.setLayout(form_layout)
        
        return form_group
    
    def create_result_display(self) -> QWidget:
        """创建结果展示区域"""
        # 创建结果组
        result_group = QGroupBox("搬迁成功率评估结果")
        result_layout = QVBoxLayout()
        
        # 创建选项卡
        self.result_tabs = QTabWidget()
        
        # 创建概览选项卡
        overview_tab = QWidget()
        overview_layout = QVBoxLayout()
        
        # 成功率展示
        self.success_rate_frame = QFrame()
        self.success_rate_frame.setFrameShape(QFrame.StyledPanel)
        self.success_rate_frame.setFrameShadow(QFrame.Raised)
        success_rate_layout = QVBoxLayout()
        
        # 成功率标签
        self.success_rate_label = QLabel("搬迁成功率: 待评估")
        self.success_rate_label.setAlignment(Qt.AlignCenter)
        self.success_rate_label.setFont(QFont("Arial", 16, QFont.Bold))
        success_rate_layout.addWidget(self.success_rate_label)
        
        # 成功率进度条
        self.success_rate_progress = QProgressBar()
        self.success_rate_progress.setRange(0, 100)
        self.success_rate_progress.setValue(0)
        self.success_rate_progress.setTextVisible(True)
        self.success_rate_progress.setFormat("%p%")
        success_rate_layout.addWidget(self.success_rate_progress)
        
        # 可行性评估结果
        self.feasibility_label = QLabel("可行性: 待评估")
        self.feasibility_label.setAlignment(Qt.AlignCenter)
        self.feasibility_label.setFont(QFont("Arial", 14))
        success_rate_layout.addWidget(self.feasibility_label)
        
        # 设置成功率布局
        self.success_rate_frame.setLayout(success_rate_layout)
        overview_layout.addWidget(self.success_rate_frame)
        
        # 面积比例评估
        self.area_ratio_frame = QFrame()
        self.area_ratio_frame.setFrameShape(QFrame.StyledPanel)
        self.area_ratio_frame.setFrameShadow(QFrame.Raised)
        area_ratio_layout = QFormLayout()
        
        self.area_ratio_label = QLabel("待评估")
        self.area_evaluation_label = QLabel("待评估")
        self.light_condition_label = QLabel("待评估")
        
        area_ratio_layout.addRow("面积比例:", self.area_ratio_label)
        area_ratio_layout.addRow("面积评估:", self.area_evaluation_label)
        area_ratio_layout.addRow("采光条件:", self.light_condition_label)
        
        self.area_ratio_frame.setLayout(area_ratio_layout)
        overview_layout.addWidget(self.area_ratio_frame)
        
        # 补偿方案
        self.compensation_frame = QFrame()
        self.compensation_frame.setFrameShape(QFrame.StyledPanel)
        self.compensation_frame.setFrameShadow(QFrame.Raised)
        compensation_layout = QFormLayout()
        
        self.compensation_level_label = QLabel("待评估")
        self.compensation_range_label = QLabel("待评估")
        
        compensation_layout.addRow("补偿等级:", self.compensation_level_label)
        compensation_layout.addRow("建议补偿区间:", self.compensation_range_label)
        
        self.compensation_frame.setLayout(compensation_layout)
        overview_layout.addWidget(self.compensation_frame)
        
        # 设置概览布局
        overview_tab.setLayout(overview_layout)
        
        # 添加选项卡
        self.result_tabs.addTab(overview_tab, "概览")
        
        # 添加选项卡到结果布局
        result_layout.addWidget(self.result_tabs)
        
        # 设置结果布局
        result_group.setLayout(result_layout)
        
        return result_group
    
    def evaluate_success_rate(self):
        """评估搬迁成功率"""
        try:
            # 获取输入参数
            current_area = self.current_area_input.value()
            target_area = self.target_area_input.value()
            renovation_cost = self.renovation_cost_input.value()
            current_direction = self.current_direction_input.currentText()
            target_direction = self.target_direction_input.currentText()
            
            # 验证输入
            if current_area <= 0:
                QMessageBox.warning(self, "输入错误", "当前住房面积必须大于0")
                return
            
            if target_area <= 0:
                QMessageBox.warning(self, "输入错误", "目标住房面积必须大于0")
                return
            
            # 评估搬迁方案
            result = self.evaluator.evaluate_relocation_plan(
                current_area, target_area, renovation_cost,
                current_direction, target_direction
            )
            
            # 更新UI
            self.update_result_display(result)
            
            logger.info(f"Success rate evaluated: {result['success_rate']:.4f}")
            
        except Exception as e:
            logger.error(f"Error evaluating success rate: {str(e)}")
            QMessageBox.critical(self, "评估错误", f"评估过程中发生错误: {str(e)}")
    
    def update_result_display(self, result):
        """更新结果显示"""
        # 更新成功率
        success_rate = result['success_rate']
        success_rate_percent = int(success_rate * 100)
        
        self.success_rate_label.setText(f"搬迁成功率: {success_rate:.1%}")
        self.success_rate_progress.setValue(success_rate_percent)
        
        # 设置进度条颜色
        if success_rate >= 0.8:
            self.success_rate_progress.setStyleSheet("QProgressBar::chunk { background-color: #00FF00; }")
        elif success_rate >= 0.6:
            self.success_rate_progress.setStyleSheet("QProgressBar::chunk { background-color: #AAFF00; }")
        elif success_rate >= 0.4:
            self.success_rate_progress.setStyleSheet("QProgressBar::chunk { background-color: #FFFF00; }")
        elif success_rate >= 0.2:
            self.success_rate_progress.setStyleSheet("QProgressBar::chunk { background-color: #FFAA00; }")
        else:
            self.success_rate_progress.setStyleSheet("QProgressBar::chunk { background-color: #FF0000; }")
        
        # 更新可行性
        feasibility = result['feasibility']
        self.feasibility_label.setText(f"可行性: {feasibility}")
        
        # 设置可行性标签颜色
        if feasibility == "可行":
            self.feasibility_label.setStyleSheet("color: #009900;")
        elif feasibility == "风险较高":
            self.feasibility_label.setStyleSheet("color: #FF9900;")
        else:  # 不可行
            self.feasibility_label.setStyleSheet("color: #FF0000;")
        
        # 更新面积比例和评估
        if 'area_ratio' in result and 'area_evaluation' in result:
            area_ratio = result['area_ratio']
            area_evaluation = result['area_evaluation']
            
            self.area_ratio_label.setText(f"{area_ratio:.2f}")
            self.area_evaluation_label.setText(area_evaluation)
        
        # 更新采光条件
        if 'light_condition_change' in result:
            light_condition = result['light_condition_change']
            self.light_condition_label.setText(light_condition)
            
            # 设置采光条件标签颜色
            if "改善" in light_condition:
                self.light_condition_label.setStyleSheet("color: #009900;")
            elif "恶化" in light_condition:
                self.light_condition_label.setStyleSheet("color: #FF0000;")
            else:
                self.light_condition_label.setStyleSheet("color: #000000;")
        
        # 更新补偿等级
        if 'compensation_level' in result:
            compensation_level = result['compensation_level']
            self.compensation_level_label.setText(compensation_level)
            
            # 设置补偿等级标签颜色
            if "住户付款" in compensation_level:
                if compensation_level == "住户付款-低":
                    self.compensation_level_label.setStyleSheet("color: #0000FF;")
                elif compensation_level == "住户付款-中":
                    self.compensation_level_label.setStyleSheet("color: #9900CC;")
                else:  # 住户付款-高
                    self.compensation_level_label.setStyleSheet("color: #FF0000;")
            else:
                if compensation_level == "低":
                    self.compensation_level_label.setStyleSheet("color: #0000FF;")
                elif compensation_level == "中":
                    self.compensation_level_label.setStyleSheet("color: #009900;")
                elif compensation_level == "高":
                    self.compensation_level_label.setStyleSheet("color: #FF9900;")
                elif compensation_level == "特高":
                    self.compensation_level_label.setStyleSheet("color: #FF0000;")
                else:
                    self.compensation_level_label.setStyleSheet("color: #000000;")
        
        # 更新补偿区间
        if 'suggested_compensation_range' in result:
            self.compensation_range_label.setText(result['suggested_compensation_range'])
    
    def reset_form(self):
        """重置表单"""
        # 重置输入
        self.current_area_input.setValue(19.0)
        self.current_direction_input.setCurrentText("南")
        self.target_area_input.setValue(290.0)
        self.target_direction_input.setCurrentText("南")
        self.renovation_cost_input.setValue(150000)
        
        # 重置结果显示
        self.success_rate_label.setText("搬迁成功率: 待评估")
        self.success_rate_progress.setValue(0)
        self.success_rate_progress.setStyleSheet("")
        
        self.feasibility_label.setText("可行性: 待评估")
        self.feasibility_label.setStyleSheet("")
        
        self.area_ratio_label.setText("待评估")
        self.area_evaluation_label.setText("待评估")
        self.light_condition_label.setText("待评估")
        
        self.compensation_level_label.setText("待评估")
        self.compensation_level_label.setStyleSheet("")
        self.compensation_range_label.setText("待评估")
        
        logger.info("Form reset")


if __name__ == "__main__":
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    window = SuccessRateWidget()
    window.show()
    sys.exit(app.exec_())