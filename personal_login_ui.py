"""
搬迁方案软件系统 - 个人登录界面模块

本文件是搬迁方案软件系统的个人登录界面模块，提供相关功能。

"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
import sys
from user_auth import UserAuth

class PersonalLoginUI:
    """个人用户登录界面"""
    
    def __init__(self, root=None, auth=None, on_login_success=None):
        self.auth = auth if auth else UserAuth()
        self.on_login_success = on_login_success
        
        # 创建隐藏的根窗口
        if not root:
            self.master = tk.Tk()
            self.master.withdraw()  # 隐藏主tk窗口
            self.root = tk.Toplevel(self.master)
            self.root.title("个人用户登录")
            self.root.geometry("400x300")
            self.root.resizable(False, False)
            self.is_toplevel = True
            
            # 绑定关闭事件
            self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        else:
            self.master = root
            self.root = tk.Toplevel(root)
            self.root.title("个人用户登录")
            self.root.geometry("400x300")
            self.root.resizable(False, False)
            self.is_toplevel = False
            
            # 绑定关闭事件
            self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        
        self._create_widgets()
        
        logging.info("个人用户登录界面初始化完成")
    
    def _create_widgets(self):
        """创建登录界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="个人用户登录", font=("Arial", 16, "bold"))
        title_label.pack(pady=20)
        
        # 用户名
        username_frame = ttk.Frame(main_frame)
        username_frame.pack(fill=tk.X, pady=5)
        
        username_label = ttk.Label(username_frame, text="用户名:", width=10)
        username_label.pack(side=tk.LEFT)
        
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=self.username_var, width=30)
        username_entry.pack(side=tk.LEFT, padx=5)
        
        # 密码
        password_frame = ttk.Frame(main_frame)
        password_frame.pack(fill=tk.X, pady=5)
        
        password_label = ttk.Label(password_frame, text="密码:", width=10)
        password_label.pack(side=tk.LEFT)
        
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="*", width=30)
        password_entry.pack(side=tk.LEFT, padx=5)
        
        # 企业口令码（可选）
        enterprise_code_frame = ttk.Frame(main_frame)
        enterprise_code_frame.pack(fill=tk.X, pady=5)
        
        enterprise_code_label = ttk.Label(enterprise_code_frame, text="企业口令码:", width=10)
        enterprise_code_label.pack(side=tk.LEFT)
        
        self.enterprise_code_var = tk.StringVar()
        enterprise_code_entry = ttk.Entry(enterprise_code_frame, textvariable=self.enterprise_code_var, width=30)
        enterprise_code_entry.pack(side=tk.LEFT, padx=5)
        
        # 登录按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=20)
        
        login_button = ttk.Button(button_frame, text="登录", command=self._login)
        login_button.pack(side=tk.LEFT, padx=10)
        
        register_button = ttk.Button(button_frame, text="注册", command=self._register)
        register_button.pack(side=tk.LEFT, padx=10)
        
        return_button = ttk.Button(button_frame, text="返回", command=self._cancel)
        return_button.pack(side=tk.LEFT, padx=10)
    
    def _login(self):
        """处理登录请求"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        enterprise_code = self.enterprise_code_var.get().strip()
        
        if not username or not password:
            messagebox.showerror("错误", "用户名和密码不能为空")
            return
        
        # 使用口令码进行登录验证
        success, user = self.auth.login(username, password, 'personal', enterprise_code)
        
        if success:
            messagebox.showinfo("成功", f"欢迎回来，{username}！")
            if self.on_login_success:
                # 隐藏登录窗口而不是销毁它
                if self.is_toplevel:
                    self.root.withdraw()
                # 将企业口令码传递给回调函数
                user['enterprise_code'] = enterprise_code
                self.on_login_success(user)
            else:
                # 如果没有回调函数，则隐藏窗口
                if self.is_toplevel:
                    self.root.withdraw()
        else:
            messagebox.showerror("错误", "用户名或密码错误")
    
    def _cancel(self):
        """返回到登录选择界面"""
        self.root.destroy()
        from main import show_login_selection
        show_login_selection()
    
    def _on_close(self):
        """窗口关闭事件处理"""
        if self.is_toplevel:
            self.root.destroy()
            self.master.destroy()
            sys.exit()
        else:
            self.root.destroy()
    
    def _register(self):
        """打开注册界面"""
        from personal_register_ui import PersonalRegisterUI
        
        # 隐藏当前登录窗口
        if self.is_toplevel:
            self.root.withdraw()
        
        # 创建注册界面
        def on_register_complete():
            # 注册完成后重新显示登录窗口
            if self.is_toplevel:
                self.root.deiconify()
        
        register_ui = PersonalRegisterUI(auth=self.auth, on_register_complete=on_register_complete)
        register_ui.show()
    
    def show(self):
        """显示登录界面"""
        if self.is_toplevel:
            self.root.deiconify()
            self.root.mainloop()


if __name__ == "__main__":
    # 测试代码
    root = tk.Tk()
    root.withdraw()
    
    def on_login_success(user):
        logger.info(f"登录成功: {user}")
    
    login_ui = PersonalLoginUI(on_login_success=on_login_success)
    login_ui.show()