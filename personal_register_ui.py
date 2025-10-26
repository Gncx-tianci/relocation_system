"""
搬迁方案软件系统 - 个人注册界面模块

本文件是搬迁方案软件系统的个人注册界面模块，提供相关功能。

"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging

class PersonalRegisterUI:
    """个人用户注册界面"""
    
    def __init__(self, root=None, auth=None, on_register_complete=None):
        self.auth = auth
        self.on_register_complete = on_register_complete
        
        # 如果没有提供root，创建一个新窗口
        if not root:
            self.root = tk.Toplevel()
            self.root.title("个人用户注册")
            self.root.geometry("400x250")  # 减小窗口高度
            self.root.resizable(False, False)
            self.is_toplevel = True
        else:
            self.root = root
            self.is_toplevel = False
        
        self._create_widgets()
        
        logging.info("个人用户注册界面初始化完成")
    
    def _create_widgets(self):
        """创建注册界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="个人用户注册", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # 用户名
        username_frame = ttk.Frame(main_frame)
        username_frame.pack(fill=tk.X, pady=5)
        
        username_label = ttk.Label(username_frame, text="用户名:", width=15)
        username_label.pack(side=tk.LEFT)
        
        self.username_var = tk.StringVar()
        username_entry = ttk.Entry(username_frame, textvariable=self.username_var, width=30)
        username_entry.pack(side=tk.LEFT, padx=5)
        
        # 密码
        password_frame = ttk.Frame(main_frame)
        password_frame.pack(fill=tk.X, pady=5)
        
        password_label = ttk.Label(password_frame, text="密码:", width=15)
        password_label.pack(side=tk.LEFT)
        
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(password_frame, textvariable=self.password_var, show="*", width=30)
        password_entry.pack(side=tk.LEFT, padx=5)
        
        # 确认密码
        confirm_password_frame = ttk.Frame(main_frame)
        confirm_password_frame.pack(fill=tk.X, pady=5)
        
        confirm_password_label = ttk.Label(confirm_password_frame, text="确认密码:", width=15)
        confirm_password_label.pack(side=tk.LEFT)
        
        self.confirm_password_var = tk.StringVar()
        confirm_password_entry = ttk.Entry(confirm_password_frame, textvariable=self.confirm_password_var, show="*", width=30)
        confirm_password_entry.pack(side=tk.LEFT, padx=5)
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=20)
        
        register_button = ttk.Button(button_frame, text="注册", command=self._register)
        register_button.pack(side=tk.LEFT, padx=10)
        
        cancel_button = ttk.Button(button_frame, text="取消", command=self._cancel)
        cancel_button.pack(side=tk.LEFT, padx=10)
    
    def _register(self):
        """处理注册请求"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        confirm_password = self.confirm_password_var.get().strip()
        
        # 验证输入
        if not username or not password or not confirm_password:
            messagebox.showerror("错误", "用户名和密码不能为空")
            return
        
        if password != confirm_password:
            messagebox.showerror("错误", "两次输入的密码不一致")
            return
        
        # 构建个人信息（空字典，不再需要其他信息）
        personal_info = {}
        
        # 调用注册方法
        success = self.auth.register_personal_user(username, password, personal_info)
        
        if success:
            messagebox.showinfo("成功", "注册成功！请使用新账号登录")
            if self.on_register_complete:
                self.on_register_complete()
            if self.is_toplevel:
                self.root.destroy()
        else:
            messagebox.showerror("错误", "注册失败，用户名可能已存在")
    
    def _cancel(self):
        """取消注册"""
        if self.on_register_complete:
            self.on_register_complete()
        if self.is_toplevel:
            self.root.destroy()
    
    def show(self):
        """显示注册界面"""
        if self.is_toplevel:
            self.root.deiconify()
            self.root.mainloop()


if __name__ == "__main__":
    # 测试代码
    root = tk.Tk()
    root.withdraw()
    
    from user_auth import UserAuth
    
    auth = UserAuth()
    
    def on_register_complete():
        logger.info("注册完成")
        root.quit()
    
    register_ui = PersonalRegisterUI(auth=auth, on_register_complete=on_register_complete)
    register_ui.show()