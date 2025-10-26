"""
搬迁方案软件系统 - 主程序入口

本文件是搬迁方案软件系统的主程序入口，集成了所有模块并提供启动功能。
"""

import os
import sys
import logging
import tkinter as tk
from PyQt5.QtWidgets import QApplication
from path_config import root_path

# 添加当前目录到系统路径
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

# 导入自定义模块
from data_processing import DataProcessor
from score_calculator import ScoreCalculator
from user_interface import RelocationSystemUI
from data_security import DataSecurity, UserConsent
from explainable_ai import ExplainableAI
from exception_handler import ExceptionHandler, exception_handler
from performance_optimizer import PerformanceOptimizer
from success_rate_evaluator import SuccessRateEvaluator
from success_rate_interface import SuccessRateInterface
from logging_config import get_logger

# 导入用户认证和登录界面模块
from user_auth import UserAuth
from enterprise_login_ui import EnterpriseLoginUI
from personal_login_ui import PersonalLoginUI

# 配置统一日志
logger = get_logger('main')

@exception_handler
def initialize_system():
    """
    初始化系统组件
    
    Returns:
        dict: 包含系统组件的字典
    """
    logger.info("Initializing system components...")
    
    # 创建数据处理器
    data_processor = DataProcessor()
    
    # 创建评分计算器
    score_calculator = ScoreCalculator(data_processor)
    
    # 创建数据安全模块
    data_security = DataSecurity()
    user_consent = UserConsent(data_security)
    
    # 创建可解释性模块
    explainable_ai = ExplainableAI()
    
    # 创建异常处理器
    exception_handler = ExceptionHandler()
    
    # 创建性能优化器
    performance_optimizer = PerformanceOptimizer()
    
    # 创建用户认证模块
    user_auth = UserAuth()
    
    logger.info("System components initialized successfully")
    
    return {
        'data_processor': data_processor,
        'score_calculator': score_calculator,
        'data_security': data_security,
        'user_consent': user_consent,
        'explainable_ai': explainable_ai,
        'exception_handler': exception_handler,
        'performance_optimizer': performance_optimizer,
        'user_auth': user_auth
    }

@exception_handler
def show_login_selection():
    """显示登录选择界面"""
    root = tk.Tk()
    root.withdraw()  # 隐藏主tk窗口
    
    # 创建选择窗口
    selection_window = tk.Toplevel(root)
    selection_window.title("搬迁方案系统 - 登录选择")
    selection_window.geometry("300x200")
    selection_window.resizable(False, False)
    
    # 居中窗口
    screen_width = selection_window.winfo_screenwidth()
    screen_height = selection_window.winfo_screenheight()
    x = (screen_width - 300) // 2
    y = (screen_height - 200) // 2
    selection_window.geometry(f"300x200+{x}+{y}")
    
    # 创建标签
    tk.Label(selection_window, text="请选择登录类型", font=("Arial", 14)).pack(pady=20)
    
    # 创建按钮
    tk.Button(selection_window, text="企业用户登录", width=20, 
              command=lambda: [selection_window.destroy(), root.destroy(), show_enterprise_login()]).pack(pady=10)
    tk.Button(selection_window, text="个人用户登录", width=20, 
              command=lambda: [selection_window.destroy(), root.destroy(), show_personal_login()]).pack(pady=10)
    
    # 绑定关闭事件
    selection_window.protocol("WM_DELETE_WINDOW", lambda: [selection_window.destroy(), root.destroy(), sys.exit()])
    
    selection_window.mainloop()

@exception_handler
def show_enterprise_login():
    """显示企业用户登录界面"""
    components = initialize_system()
    user_auth = components['user_auth']
    login_ui = EnterpriseLoginUI(auth=user_auth, on_login_success=lambda user: start_main_application(components, "enterprise"))
    login_ui.show()

@exception_handler
def show_personal_login():
    """显示个人用户登录界面"""
    components = initialize_system()
    user_auth = components['user_auth']
    login_ui = PersonalLoginUI(auth=user_auth, on_login_success=lambda user: start_main_application(components, "personal", user))
    login_ui.show()

@exception_handler
def start_main_application(components, user_type, user=None):
    """启动主应用程序"""
    logger.info(f"Starting main application for {user_type} user...")
    
    # 如果是企业用户，显示企业搬迁方案管理界面
    if user_type == 'enterprise':
        # 导入企业搬迁方案管理界面
        from enterprise_relocation_ui import EnterpriseRelocationUI
        
        # 创建企业搬迁方案管理界面
        admin_ui = EnterpriseRelocationUI(auth=components['user_auth'])
        admin_ui.show()
        return
    
    # 创建QApplication实例
    app = QApplication(sys.argv)
    
    # 设置应用程序样式
    app.setStyle('Fusion')
    
    # 创建并显示主窗口，传入用户类型和组件
    window = RelocationSystemUI(user=user, user_type=user_type, components=components)
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())

@exception_handler
def start_application():
    """启动应用程序"""
    logger.info("Starting application...")
    
    # 显示登录选择界面
    show_login_selection()

def main():
    """主函数"""
    try:
        # 创建必要的目录
        os.makedirs(os.path.join(os.path.dirname(current_dir), 'output'), exist_ok=True)
        os.makedirs(os.path.join(os.path.dirname(current_dir), 'cache'), exist_ok=True)
        os.makedirs(os.path.join(os.path.dirname(current_dir), 'secure_data'), exist_ok=True)
        os.makedirs(os.path.join(os.path.dirname(current_dir), 'error_logs'), exist_ok=True)
        os.makedirs(os.path.join(os.path.dirname(current_dir), 'explanations'), exist_ok=True)
        
        # 启动应用程序
        start_application()
    except Exception as e:
        logger.error(f"Error starting application: {str(e)}")
        
        # 创建异常处理器
        handler = ExceptionHandler()
        
        # 处理异常
        error_info = handler.handle_exception(e)
        
        # 打印错误信息
        logger.error(f"Error: {error_info['message']}")
        logger.error(f"Suggestion: {error_info['suggestion']}")
        
        # 退出程序
        sys.exit(1)

if __name__ == "__main__":
    main()