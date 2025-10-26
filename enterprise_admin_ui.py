"""
搬迁方案软件系统 - 企业管理员界面模块

本文件是搬迁方案软件系统的企业管理员界面模块，提供相关功能。

"""

import tkinter as tk
from tkinter import ttk, messagebox
import logging
from user_auth import UserAuth

class EnterpriseAdminUI:
    """企业用户管理界面，用于配置搬迁规则和限制"""
    
    def __init__(self, root=None, auth=None):
        self.auth = auth if auth else UserAuth()
        
        # 检查用户是否已登录且为企业用户
        user, user_type = self.auth.get_current_user()
        if not user or user_type != 'enterprise':
            raise ValueError("未授权访问企业管理界面")
        
        self.user = user
        
        # 如果没有提供root，创建一个新窗口
        if not root:
            self.root = tk.Toplevel()
            self.root.title("企业管理后台")
            self.root.geometry("800x600")
            self.is_toplevel = True
        else:
            self.root = root
            self.is_toplevel = False
        
        # 获取当前设置
        self.settings = self.auth.get_enterprise_settings() or {
            "area_limit_percentage": 120,
            "max_compensation": 500000,
            "min_light_condition": 0.7,
            "available_housing_ids": ["B01", "B02", "B03", "C01", "C02", "D01"]
        }
        
        self._create_widgets()
        
        logging.info("企业管理界面初始化完成")
    
    def _create_widgets(self):
        """创建管理界面组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.root, padding="20")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标题
        title_label = ttk.Label(self.main_frame, text="搬迁规则配置", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # 创建选项卡
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 基本规则选项卡
        self.basic_rules_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.basic_rules_frame, text="基本规则")
        
        # 可用住房选项卡
        self.available_housing_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.available_housing_frame, text="可用住房")
        
        # 创建基本规则选项卡内容
        self._create_basic_rules_tab()
        
        # 创建可用住房选项卡内容
        self._create_available_housing_tab()
        
        # 创建底部按钮
        button_frame = ttk.Frame(self.main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        save_button = ttk.Button(button_frame, text="保存设置", command=self._save_settings)
        save_button.pack(side=tk.RIGHT, padx=5)
        
        logout_button = ttk.Button(button_frame, text="退出登录", command=self._logout)
        logout_button.pack(side=tk.RIGHT, padx=5)
    
    def _create_basic_rules_tab(self):
        """创建基本规则选项卡内容"""
        # 面积限制
        area_frame = ttk.LabelFrame(self.basic_rules_frame, text="住房面积限制", padding="10")
        area_frame.pack(fill=tk.X, pady=5)
        
        area_label = ttk.Label(area_frame, text="新住房面积不得超过原住房的百分比:")
        area_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.area_limit_var = tk.IntVar(value=self.settings.get("area_limit_percentage", 120))
        area_spinbox = ttk.Spinbox(area_frame, from_=100, to=200, textvariable=self.area_limit_var, width=5)
        area_spinbox.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(area_frame, text="%").grid(row=0, column=2, sticky=tk.W)
        
        # 补偿金上限
        compensation_frame = ttk.LabelFrame(self.basic_rules_frame, text="补偿金设置", padding="10")
        compensation_frame.pack(fill=tk.X, pady=5)
        
        compensation_label = ttk.Label(compensation_frame, text="最大补偿金额(元):")
        compensation_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.max_compensation_var = tk.IntVar(value=self.settings.get("max_compensation", 500000))
        compensation_entry = ttk.Entry(compensation_frame, textvariable=self.max_compensation_var, width=10)
        compensation_entry.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        # 采光条件
        light_frame = ttk.LabelFrame(self.basic_rules_frame, text="采光条件设置", padding="10")
        light_frame.pack(fill=tk.X, pady=5)
        
        light_label = ttk.Label(light_frame, text="最低采光条件(0-1):")
        light_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.min_light_var = tk.DoubleVar(value=self.settings.get("min_light_condition", 0.7))
        light_spinbox = ttk.Spinbox(light_frame, from_=0.1, to=1.0, increment=0.1, textvariable=self.min_light_var, width=5)
        light_spinbox.grid(row=0, column=1, sticky=tk.W, padx=5)
    
    def _create_available_housing_tab(self):
        """创建可用住房选项卡内容"""
        # 可用住房列表
        housing_frame = ttk.Frame(self.available_housing_frame)
        housing_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建列表框和滚动条
        scrollbar = ttk.Scrollbar(housing_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.housing_listbox = tk.Listbox(housing_frame, selectmode=tk.MULTIPLE, height=15)
        self.housing_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.housing_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.housing_listbox.yview)
        
        # 添加示例住房ID
        all_housing_ids = ["A01", "A02", "A03", "B01", "B02", "B03", "C01", "C02", "C03", "D01", "D02", "D03"]
        for housing_id in all_housing_ids:
            self.housing_listbox.insert(tk.END, housing_id)
            if housing_id in self.settings.get("available_housing_ids", []):
                idx = all_housing_ids.index(housing_id)
                self.housing_listbox.selection_set(idx)
        
        # 添加/删除按钮
        button_frame = ttk.Frame(self.available_housing_frame)
        button_frame.pack(fill=tk.X, pady=5)
        
        add_button = ttk.Button(button_frame, text="添加住房", command=self._add_housing)
        add_button.pack(side=tk.LEFT, padx=5)
        
        remove_button = ttk.Button(button_frame, text="移除住房", command=self._remove_housing)
        remove_button.pack(side=tk.LEFT, padx=5)
    
    def _add_housing(self):
        """添加新的可用住房"""
        # 简单实现，实际应用中可能需要从数据库或文件中选择
        new_housing = tk.simpledialog.askstring("添加住房", "请输入住房ID:")
        if new_housing:
            if new_housing not in self.housing_listbox.get(0, tk.END):
                self.housing_listbox.insert(tk.END, new_housing)
                idx = self.housing_listbox.get(0, tk.END).index(new_housing)
                self.housing_listbox.selection_set(idx)
            else:
                idx = self.housing_listbox.get(0, tk.END).index(new_housing)
                self.housing_listbox.selection_set(idx)
    
    def _remove_housing(self):
        """移除选中的可用住房"""
        selected = self.housing_listbox.curselection()
        for idx in reversed(selected):
            self.housing_listbox.selection_clear(idx)
    
    def _save_settings(self):
        """保存设置"""
        try:
            # 获取基本规则设置
            area_limit = self.area_limit_var.get()
            max_compensation = self.max_compensation_var.get()
            min_light = self.min_light_var.get()
            
            # 获取选中的可用住房
            selected_indices = self.housing_listbox.curselection()
            available_housing_ids = [self.housing_listbox.get(idx) for idx in selected_indices]
            
            # 更新设置
            settings = {
                "area_limit_percentage": area_limit,
                "max_compensation": max_compensation,
                "min_light_condition": min_light,
                "available_housing_ids": available_housing_ids
            }
            
            # 保存到用户认证模块
            success = self.auth.update_enterprise_settings(settings)
            
            if success:
                messagebox.showinfo("成功", "设置已保存")
            else:
                messagebox.showerror("错误", "保存设置失败")
        except Exception as e:
            messagebox.showerror("错误", f"保存设置时发生错误: {str(e)}")
            logging.error(f"保存设置时发生错误: {str(e)}")
    
    def _logout(self):
        """退出登录"""
        self.auth.logout()
        if self.is_toplevel:
            self.root.destroy()
    
    def show(self):
        """显示管理界面"""
        if self.is_toplevel:
            self.root.deiconify()
            self.root.mainloop()


if __name__ == "__main__":
    # 测试代码
    root = tk.Tk()
    root.withdraw()
    
    auth = UserAuth()
    success, _ = auth.login("admin", "admin123", "enterprise")
    
    if success:
        admin_ui = EnterpriseAdminUI(auth=auth)
        admin_ui.show()
    else:
        logger.error("登录失败")