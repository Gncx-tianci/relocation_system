"""
搬迁方案软件系统 - 用户界面模块 - 负责用户输入和结果展示

本模块实现了基于PyQt5的图形用户界面，包括用户输入表单和结果展示界面。
"""

import os
import sys
import pandas as pd
from typing import Dict, List, Optional
import logging
from logging_config import get_logger
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton, 
    QGroupBox, QFormLayout, QSpinBox, QDoubleSpinBox, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFileDialog, QTextEdit, QSplitter
)
from PyQt5.QtCore import Qt, QSettings, QEvent
from PyQt5.QtGui import QFont, QIcon, QPixmap

from data_processing import DataProcessor
from score_calculator import ScoreCalculator
from success_rate_ui import SuccessRateWidget
from success_rate_interface import SuccessRateInterface
from housing_advice import HousingAdviceWidget

# 统一日志
logger = get_logger('user_interface')

class RelocationSystemUI(QMainWindow):
    """搬迁方案系统用户界面"""
    
    def __init__(self, user=None, user_type="personal", components=None):
        """
        初始化用户界面
        
        Args:
            user: 用户对象
            user_type (str): 用户类型，"enterprise"或"personal"
            components (dict): 系统组件字典
        """
        super().__init__()
        
        # 保存用户信息和组件
        self.user = user
        self.user_type = user_type
        self.components = components or {}
        
        # 绑定窗口关闭事件
        self.setAttribute(Qt.WA_DeleteOnClose)
        
        # 初始化数据处理器和评分计算器
        self.data_processor = components.get('data_processor', DataProcessor())
        self.score_calculator = components.get('score_calculator', ScoreCalculator(self.data_processor))
        
        # 获取用户认证模块
        self.user_auth = components.get('user_auth', None)
        
        # 初始化搬迁成功率评估接口
        self.success_rate_interface = SuccessRateInterface(self.data_processor, self.score_calculator)
        
        # 加载数据
        self.load_data()
        
        # 设置窗口属性
        self.setWindowTitle("搬迁方案生成系统")
        self.setGeometry(100, 100, 1200, 800)
        
        # 创建用户界面
        self.init_ui()
        
        # 设置应用程序设置
        self.settings = QSettings("RelocationSystem", "UserPreferences")
        self.load_settings()
        
        # 绑定窗口关闭事件处理
        self.closeEvent = self.handle_close_event
        
        logger.info(f"User interface initialized for {user_type} user")
    
    def handle_close_event(self, event):
        """
        处理窗口关闭事件
        
        Args:
            event: 关闭事件
        """
        logger.info("RelocationSystemUI closing")
        # 保存当前设置
        self.save_settings()
        # 接受关闭事件
        event.accept()
        # 确保只有一个窗口显示
        QApplication.quit()
    
    def load_data(self):
        """加载数据"""
        try:
            success = self.score_calculator.load_data()
            if not success:
                logger.error("Failed to load data for UI")
                QMessageBox.critical(self, "数据加载错误", "无法加载数据，请检查数据文件是否存在。")
        except Exception as e:
            logger.error(f"Error loading data for UI: {str(e)}")
            QMessageBox.critical(self, "数据加载错误", f"加载数据时出错：{str(e)}")
    
    def init_ui(self):
        """初始化UI组件"""
        # 创建中央窗口部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建标题标签
        title_label = QLabel("搬迁方案生成系统")
        title_font = QFont("Arial", 16, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        # 创建选项卡
        self.tabs = QTabWidget()
        
        # 初始化所有选项卡
        self.initialize_tabs()
        
        # 添加选项卡到主布局
        main_layout.addWidget(self.tabs)
        
        # 根据企业口令码控制选项卡显示
        self.manage_tabs_visibility()
        
        # 创建状态栏
        self.statusBar().showMessage("就绪")
        
        logger.info("UI components created")
    
    def initialize_tabs(self):
        """初始化所有选项卡"""
        # 创建住房购买建议选项卡
        self.housing_advice_tab = HousingAdviceWidget()
        
        # 创建搬迁方案选项卡
        self.relocation_tab = QWidget()
        relocation_layout = QVBoxLayout(self.relocation_tab)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 创建输入表单
        input_widget = self.create_input_form()
        splitter.addWidget(input_widget)
        
        # 创建结果展示区域
        result_widget = self.create_result_display()
        splitter.addWidget(result_widget)
        
        # 设置分割器的初始大小
        splitter.setSizes([400, 800])
        
        relocation_layout.addWidget(splitter)
        
        # 创建搬迁成功率评估选项卡
        self.success_rate_tab = SuccessRateWidget()
        
        # 注意：此时不添加任何选项卡，由manage_tabs_visibility负责添加
    
    def manage_tabs_visibility(self):
        """根据企业口令码控制选项卡的可见性"""
        # 检查用户信息中是否有企业口令码
        if not hasattr(self, 'user') or not self.user:
            # 默认情况下只显示住房购买建议选项卡
            self.show_basic_tabs()
            return
        
        enterprise_code = self.user.get('enterprise_code', '')
        passcode_info = self.user.get('passcode_info', None)
        
        # 清空所有选项卡
        while self.tabs.count() > 0:
            self.tabs.removeTab(0)
        
        # 根据企业口令码显示不同的选项卡
        if passcode_info and passcode_info.get('status') == '有效':
            # 如果输入了有效的企业口令码，显示企业功能选项卡
            self.show_enterprise_tabs()
            logger.info(f"显示企业功能选项卡，使用口令码: {enterprise_code}")
        else:
            # 如果未输入企业口令码或输入了无效的企业口令码，只显示基本选项卡
            self.show_basic_tabs()
            logger.info("显示基本选项卡")
    
    def show_basic_tabs(self):
        """显示基本选项卡（住房购买建议）"""
        # 确保选项卡已清空
        while self.tabs.count() > 0:
            self.tabs.removeTab(0)
        
        # 添加住房购买建议选项卡
        self.tabs.addTab(self.housing_advice_tab, "住房购买建议")
    
    def show_enterprise_tabs(self):
        """显示企业功能选项卡（搬迁方案生成和搬迁成功率评估）"""
        # 确保选项卡已清空
        while self.tabs.count() > 0:
            self.tabs.removeTab(0)
        
        # 添加企业功能选项卡
        self.tabs.addTab(self.relocation_tab, "搬迁方案生成")
        self.tabs.addTab(self.success_rate_tab, "搬迁成功率评估")
    
    def create_input_form(self) -> QWidget:
        """
        创建输入表单
        
        Returns:
            QWidget: 输入表单部件
        """
        # 创建输入表单部件
        input_widget = QWidget()
        input_layout = QVBoxLayout(input_widget)
        
        # 创建当前住房信息组
        current_group = QGroupBox("当前住房信息")
        current_layout = QFormLayout()
        
        # 地块ID
        self.current_id_input = QLineEdit()
        current_layout.addRow("地块ID:", self.current_id_input)
        
        # 地块面积
        self.current_area_input = QDoubleSpinBox()
        self.current_area_input.setRange(0, 1000)
        self.current_area_input.setSuffix(" m²")
        self.current_area_input.setDecimals(2)
        current_layout.addRow("地块面积:", self.current_area_input)
        
        # 院落面积
        self.current_yard_area_input = QDoubleSpinBox()
        self.current_yard_area_input.setRange(0, 1000)
        self.current_yard_area_input.setSuffix(" m²")
        self.current_yard_area_input.setDecimals(2)
        current_layout.addRow("院落面积:", self.current_yard_area_input)
        
        # 地块方位
        self.current_direction_input = QComboBox()
        self.current_direction_input.addItems(["南", "北", "东", "西"])
        current_layout.addRow("地块方位:", self.current_direction_input)
        
        # 是否临街
        self.current_street_facing_input = QCheckBox("是")
        current_layout.addRow("是否临街:", self.current_street_facing_input)
        
        current_group.setLayout(current_layout)
        input_layout.addWidget(current_group)
        
        # 创建期望住房信息组
        expected_group = QGroupBox("期望住房信息")
        expected_layout = QFormLayout()
        
        # 最小地块面积
        self.expected_min_area_input = QDoubleSpinBox()
        self.expected_min_area_input.setRange(0, 1000)
        self.expected_min_area_input.setSuffix(" m²")
        self.expected_min_area_input.setDecimals(2)
        expected_layout.addRow("最小地块面积:", self.expected_min_area_input)
        
        # 期望地块方位
        self.expected_direction_input = QComboBox()
        self.expected_direction_input.addItems(["不限", "南", "北", "东", "西"])
        expected_layout.addRow("期望地块方位:", self.expected_direction_input)
        
        # 是否要求临街
        self.expected_street_facing_input = QCheckBox("是")
        expected_layout.addRow("是否要求临街:", self.expected_street_facing_input)
        
        # 最大修缮费用
        self.max_renovation_cost_input = QSpinBox()
        self.max_renovation_cost_input.setRange(0, 1000000)
        self.max_renovation_cost_input.setSingleStep(10000)
        self.max_renovation_cost_input.setSuffix(" 元")
        self.max_renovation_cost_input.setValue(200000)
        expected_layout.addRow("最大修缮费用:", self.max_renovation_cost_input)
        
        expected_group.setLayout(expected_layout)
        input_layout.addWidget(expected_group)
        
        # 创建按钮组
        button_layout = QHBoxLayout()
        
        # 生成方案按钮
        generate_button = QPushButton("生成搬迁方案")
        generate_button.clicked.connect(self.generate_relocation_plan)
        button_layout.addWidget(generate_button)
        
        # 重置按钮
        reset_button = QPushButton("重置")
        reset_button.clicked.connect(self.reset_form)
        button_layout.addWidget(reset_button)
        
        input_layout.addLayout(button_layout)
        
        # 添加弹性空间
        input_layout.addStretch()
        
        return input_widget
    
    def create_result_display(self) -> QWidget:
        """
        创建结果展示区域
        
        Returns:
            QWidget: 结果展示部件
        """
        # 创建结果展示部件
        result_widget = QWidget()
        result_layout = QVBoxLayout(result_widget)
        
        # 创建标签
        result_label = QLabel("搬迁方案结果")
        result_font = QFont("Arial", 12, QFont.Bold)
        result_label.setFont(result_font)
        result_layout.addWidget(result_label)
        
        # 创建选项卡部件
        self.result_tabs = QTabWidget()
        
        # 创建方案列表选项卡
        self.plan_list_tab = QWidget()
        plan_list_layout = QVBoxLayout(self.plan_list_tab)
        
        # 创建方案表格
        self.plan_table = QTableWidget()
        self.plan_table.setColumnCount(9)
        self.plan_table.setHorizontalHeaderLabels([
            "地块ID", "地块面积", "地块方位", "是否临街", 
            "房屋经济效益", "生活指数比", "补偿资金", "搬迁成功率", "是否推荐"
        ])
        self.plan_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        plan_list_layout.addWidget(self.plan_table)
        
        # 创建操作按钮
        plan_buttons_layout = QHBoxLayout()
        
        # 查看详情按钮
        view_detail_button = QPushButton("查看详情")
        view_detail_button.clicked.connect(self.view_plan_detail)
        plan_buttons_layout.addWidget(view_detail_button)
        
        # 导出方案按钮
        export_button = QPushButton("导出方案")
        export_button.clicked.connect(self.export_plan)
        plan_buttons_layout.addWidget(export_button)
        
        plan_list_layout.addLayout(plan_buttons_layout)
        
        # 创建方案详情选项卡
        self.plan_detail_tab = QWidget()
        plan_detail_layout = QVBoxLayout(self.plan_detail_tab)
        
        # 创建详情文本框
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        plan_detail_layout.addWidget(self.detail_text)
        
        # 添加选项卡
        self.result_tabs.addTab(self.plan_list_tab, "方案列表")
        self.result_tabs.addTab(self.plan_detail_tab, "方案详情")
        
        result_layout.addWidget(self.result_tabs)
        
        return result_widget
    
    def generate_relocation_plan(self):
        """生成搬迁方案"""
        try:
            # 获取用户输入
            user_input = self.get_user_input()
            
            # 验证输入
            if not self.validate_input(user_input):
                return
            
            # 显示状态
            self.statusBar().showMessage("正在生成搬迁方案...")
            
            # 生成搬迁方案
            relocation_plan = self.score_calculator.generate_plan_for_user_input(user_input)
            
            if relocation_plan.empty:
                QMessageBox.information(self, "提示", "未找到符合条件的搬迁方案。")
                self.statusBar().showMessage("未找到符合条件的搬迁方案")
                return
            
            # 显示搬迁方案
            self.display_relocation_plan(relocation_plan)
            
            # 保存用户设置
            self.save_settings()
            
            self.statusBar().showMessage(f"已生成 {len(relocation_plan)} 个搬迁方案")
            logger.info(f"Generated {len(relocation_plan)} relocation plans")
        except Exception as e:
            logger.error(f"Error generating relocation plan: {str(e)}")
            QMessageBox.critical(self, "错误", f"生成搬迁方案时出错：{str(e)}")
            self.statusBar().showMessage("生成搬迁方案失败")
    
    def get_user_input(self) -> Dict:
        """
        获取用户输入
        
        Returns:
            Dict: 用户输入数据
        """
        user_input = {
            'current_id': self.current_id_input.text().strip(),
            'current_area': self.current_area_input.value(),
            'current_yard_area': self.current_yard_area_input.value(),
            'current_direction': self.current_direction_input.currentText(),
            'current_is_street_facing': 1 if self.current_street_facing_input.isChecked() else 0,
            'expected_min_area': self.expected_min_area_input.value(),
            'expected_direction': self.expected_direction_input.currentText() if self.expected_direction_input.currentText() != "不限" else None,
            'expected_is_street_facing': 1 if self.expected_street_facing_input.isChecked() else 0,
            'max_renovation_cost': self.max_renovation_cost_input.value()
        }
        return user_input
    
    def validate_input(self, user_input: Dict) -> bool:
        """
        验证用户输入
        
        Args:
            user_input: 用户输入数据
            
        Returns:
            bool: 输入是否有效
        """
        # 验证地块面积
        if user_input['current_area'] <= 0:
            QMessageBox.warning(self, "输入错误", "当前地块面积必须大于0。")
            return False
        
        # 验证院落面积
        if user_input['current_yard_area'] <= 0:
            QMessageBox.warning(self, "输入错误", "当前院落面积必须大于0。")
            return False
        
        # 验证期望最小面积
        if user_input['expected_min_area'] > 0 and user_input['expected_min_area'] > user_input['current_area'] * 1.3:
            QMessageBox.warning(self, "输入错误", "期望最小面积不能超过当前面积的1.3倍。")
            return False
        
        return True
    
    def display_relocation_plan(self, relocation_plan: pd.DataFrame):
        """
        显示搬迁方案
        
        Args:
            relocation_plan: 搬迁方案数据
        """
        try:
            # 清空表格
            self.plan_table.setRowCount(0)
            
            # 设置行数
            self.plan_table.setRowCount(len(relocation_plan))
            
            # 填充表格
            for row_idx, (_, row) in enumerate(relocation_plan.iterrows()):
                # 获取地块ID列名
                plot_id_column = [col for col in row.index if '地块' in col and 'ID' in col]
                plot_id = row[plot_id_column[0]] if plot_id_column else row_idx + 1
                
                # 地块ID
                self.plan_table.setItem(row_idx, 0, QTableWidgetItem(str(plot_id)))
                
                # 地块面积
                self.plan_table.setItem(row_idx, 1, QTableWidgetItem(f"{row['地块面积']:.2f} m²"))
                
                # 地块方位
                self.plan_table.setItem(row_idx, 2, QTableWidgetItem(row['地块方位']))
                
                # 是否临街
                self.plan_table.setItem(row_idx, 3, QTableWidgetItem("是" if row['是否临街'] == 1 else "否"))
                
                # 房屋经济效益 - 添加安全检查
                economic_benefit = row.get('房屋经济效益', 0.0)
                self.plan_table.setItem(row_idx, 4, QTableWidgetItem(f"{economic_benefit:.2f}"))
                
                # 生活指数比 - 添加安全检查
                life_index_ratio = row.get('生活指数比', 1.0)
                self.plan_table.setItem(row_idx, 5, QTableWidgetItem(f"{life_index_ratio:.4f}"))
                
                # 补偿资金 - 添加安全检查
                compensation = row.get('补偿资金', 0.0)
                compensation_text = f"{abs(compensation):.2f} 元"
                if compensation > 0:
                    compensation_text += " (住户支付)"
                else:
                    compensation_text += " (开发商支付)"
                self.plan_table.setItem(row_idx, 6, QTableWidgetItem(compensation_text))
                
                # 搬迁成功率
                if '搬迁成功率' in row:
                    self.plan_table.setItem(row_idx, 7, QTableWidgetItem(f"{row['搬迁成功率']:.2f}%"))
                else:
                    self.plan_table.setItem(row_idx, 7, QTableWidgetItem("未计算"))
                
                # 是否推荐
                is_recommended = "推荐" if row['是否选择'] == 1 else "不推荐"
                self.plan_table.setItem(row_idx, 8, QTableWidgetItem(is_recommended))
                
                # 设置行背景色
                if row['是否选择'] == 1:
                    for col in range(self.plan_table.columnCount()):
                        item = self.plan_table.item(row_idx, col)
                        if item:
                            item.setBackground(Qt.green)
            
            # 切换到方案列表选项卡
            self.result_tabs.setCurrentIndex(0)
            
            # 保存方案数据
            self.relocation_plan = relocation_plan
            
        except Exception as e:
            logger.error(f"显示搬迁方案时出错: {str(e)}")
            QMessageBox.critical(self, "错误", f"显示搬迁方案时出错: {str(e)}")
    
    def view_plan_detail(self):
        """查看方案详情"""
        # 获取选中的行
        selected_rows = self.plan_table.selectedItems()
        if not selected_rows:
            QMessageBox.information(self, "提示", "请先选择一个方案。")
            return
        
        # 获取选中行的索引
        row_idx = selected_rows[0].row()
        
        # 获取方案数据
        plan_data = self.relocation_plan.iloc[row_idx]
        
        # 生成详情文本
        detail_text = self.generate_plan_detail_text(plan_data)
        
        # 显示详情
        self.detail_text.setHtml(detail_text)
        
        # 切换到详情选项卡
        self.result_tabs.setCurrentIndex(1)
    
    def generate_plan_detail_text(self, plan_data: pd.Series) -> str:
        """
        生成方案详情文本
        
        Args:
            plan_data: 方案数据
            
        Returns:
            str: HTML格式的详情文本
        """
        try:
            # 获取地块ID列名
            plot_id_column = [col for col in plan_data.index if '地块' in col and 'ID' in col]
            plot_id = plan_data[plot_id_column[0]] if plot_id_column else "未知"
            
            # 安全获取数据的辅助函数
            def safe_get(key, default="未知"):
                return plan_data.get(key, default)
            
            # 生成HTML文本
            html = f"""
            <h2>搬迁方案详情</h2>
            <h3>地块基本信息</h3>
            <table border="1" cellspacing="0" cellpadding="5" width="100%">
                <tr>
                    <th>属性</th>
                    <th>值</th>
                </tr>
                <tr>
                    <td>地块ID</td>
                    <td>{plot_id}</td>
                </tr>
                <tr>
                    <td>地块面积</td>
                    <td>{safe_get('地块面积', 0):.2f} m²</td>
                </tr>
                <tr>
                    <td>院落面积</td>
                    <td>{safe_get('院落面积', 0):.2f} m²</td>
                </tr>
                <tr>
                    <td>容积率</td>
                    <td>{safe_get('容积率', 0):.4f}</td>
                </tr>
                <tr>
                    <td>地块方位</td>
                    <td>{safe_get('地块方位', '未知')}</td>
                </tr>
                <tr>
                    <td>是否临街</td>
                    <td>{"是" if safe_get('是否临街', 0) == 1 else "否"}</td>
                </tr>
            </table>
            
            <h3>经济效益评估</h3>
            <table border="1" cellspacing="0" cellpadding="5" width="100%">
                <tr>
                    <th>指标</th>
                    <th>值</th>
                </tr>
                <tr>
                    <td>房屋经济效益</td>
                    <td>{safe_get('房屋的经济效益', 0):.2f}</td>
                </tr>
                <tr>
                    <td>生活指数比</td>
                    <td>{safe_get('生活指数比', 0):.4f}</td>
                </tr>
                <tr>
                    <td>补偿资金</td>
                    <td>{abs(safe_get('补偿资金', 0)):.2f} 元 ({("住户支付" if safe_get('补偿资金', 0) > 0 else "开发商支付")})</td>
                </tr>
            </table>
            
            <h3>搬迁成功率评估</h3>
            <table border="1" cellspacing="0" cellpadding="5" width="100%">
                <tr>
                    <th>指标</th>
                    <th>值</th>
                </tr>
                <tr>
                    <td>搬迁成功率</td>
                    <td>{safe_get('搬迁成功率', '未计算')}{'%' if isinstance(safe_get('搬迁成功率'), (int, float)) else ''}</td>
                </tr>
                <tr>
                    <td>是否推荐</td>
                    <td>{"推荐" if safe_get('是否选择', 0) == 1 else "不推荐"}</td>
                </tr>
            </table>
            
            <h3>评估依据</h3>
            <p>该方案基于经济效益和生活指数比进行排序，综合考虑了以下因素：</p>
            <ul>
                <li>房屋经济效益：考虑了基础房价、临街系数、采光系数等因素</li>
                <li>生活指数比：方案房屋经济效益与当前房屋经济效益的比值</li>
                <li>补偿资金：基于面积差异和方位差异计算的补偿金额</li>
                <li>搬迁成功率：基于历史数据和用户特征预测的接受概率</li>
            </ul>
            """
            
            return html
        except Exception as e:
            logger.error(f"生成方案详情时出错: {str(e)}")
            return f"<h2>方案详情</h2><p>生成详情时出错: {str(e)}</p>"
    
    def export_plan(self):
        """导出搬迁方案"""
        try:
            if not hasattr(self, 'relocation_plan') or self.relocation_plan.empty:
                QMessageBox.information(self, "提示", "没有可导出的搬迁方案。")
                return
            
            # 获取保存文件路径
            file_path, _ = QFileDialog.getSaveFileName(
                self, "导出搬迁方案", "", "Excel文件 (*.xlsx);;CSV文件 (*.csv)"
            )
            
            if not file_path:
                return
            
            # 导出文件
            if file_path.endswith('.xlsx'):
                self.relocation_plan.to_excel(file_path, index=False)
            elif file_path.endswith('.csv'):
                self.relocation_plan.to_csv(file_path, index=False)
            else:
                # 默认导出为Excel
                if not file_path.endswith('.xlsx'):
                    file_path += '.xlsx'
                self.relocation_plan.to_excel(file_path, index=False)
            
            QMessageBox.information(self, "导出成功", f"搬迁方案已成功导出到：\n{file_path}")
            self.statusBar().showMessage(f"搬迁方案已导出到 {file_path}")
            logger.info(f"Exported relocation plan to {file_path}")
        except Exception as e:
            logger.error(f"Error exporting relocation plan: {str(e)}")
            QMessageBox.critical(self, "导出错误", f"导出搬迁方案时出错：{str(e)}")
            self.statusBar().showMessage("导出搬迁方案失败")
    
    def reset_form(self):
        """重置表单"""
        # 重置当前住房信息
        self.current_id_input.clear()
        self.current_area_input.setValue(0)
        self.current_yard_area_input.setValue(0)
        self.current_direction_input.setCurrentIndex(0)
        self.current_street_facing_input.setChecked(False)
        
        # 重置期望住房信息
        self.expected_min_area_input.setValue(0)
        self.expected_direction_input.setCurrentIndex(0)
        self.expected_street_facing_input.setChecked(False)
        self.max_renovation_cost_input.setValue(200000)
        
        self.statusBar().showMessage("表单已重置")
    
    def save_settings(self):
        """保存用户设置"""
        # 保存当前住房信息
        self.settings.setValue("current_id", self.current_id_input.text())
        self.settings.setValue("current_area", self.current_area_input.value())
        self.settings.setValue("current_yard_area", self.current_yard_area_input.value())
        self.settings.setValue("current_direction", self.current_direction_input.currentIndex())
        self.settings.setValue("current_street_facing", self.current_street_facing_input.isChecked())
        
        # 保存期望住房信息
        self.settings.setValue("expected_min_area", self.expected_min_area_input.value())
        self.settings.setValue("expected_direction", self.expected_direction_input.currentIndex())
        self.settings.setValue("expected_street_facing", self.expected_street_facing_input.isChecked())
        self.settings.setValue("max_renovation_cost", self.max_renovation_cost_input.value())
    
    def load_settings(self):
        """加载用户设置"""
        # 加载当前住房信息
        self.current_id_input.setText(self.settings.value("current_id", ""))
        self.current_area_input.setValue(float(self.settings.value("current_area", 0)))
        self.current_yard_area_input.setValue(float(self.settings.value("current_yard_area", 0)))
        self.current_direction_input.setCurrentIndex(int(self.settings.value("current_direction", 0)))
        self.current_street_facing_input.setChecked(self.settings.value("current_street_facing", False) == "true")
        
        # 加载期望住房信息
        self.expected_min_area_input.setValue(float(self.settings.value("expected_min_area", 0)))
        self.expected_direction_input.setCurrentIndex(int(self.settings.value("expected_direction", 0)))
        self.expected_street_facing_input.setChecked(self.settings.value("expected_street_facing", False) == "true")
        self.max_renovation_cost_input.setValue(int(self.settings.value("max_renovation_cost", 200000)))


def run_app():
    """运行应用程序"""
    app = QApplication(sys.argv)
    window = RelocationSystemUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    run_app()