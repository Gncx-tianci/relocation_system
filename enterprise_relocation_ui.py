"""
搬迁方案软件系统 - 企业搬迁界面模块 - 用于配置搬迁方案生成参数和口令码下发

本模块实现了基于Tkinter的企业用户后台界面，包括参数配置和口令码生成功能。
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import logging
from logging_config import get_logger
import json
import random
import string
import os
from datetime import datetime, timedelta
from user_auth import UserAuth
from economic_model import EconomicModel

class EnterpriseRelocationUI:
    """企业用户搬迁方案管理界面"""
    
    def __init__(self, root=None, auth=None):
        self.auth = auth if auth else UserAuth()
        
        # 检查用户是否已登录且为企业用户
        user, user_type = self.auth.get_current_user()
        if not user or user_type != 'enterprise':
            raise ValueError("未授权访问企业搬迁方案管理界面")
        
        self.user = user
        
        # 如果没有提供root，创建一个新窗口
        if not root:
            self.root = tk.Toplevel()
            self.root.title("企业搬迁方案管理")
            self.root.geometry("900x700")
            self.is_toplevel = True
            
            # 绑定关闭事件
            self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        else:
            self.root = root
            self.is_toplevel = False
        
        # 获取当前设置
        self.settings = self.auth.get_enterprise_settings() or {
            "base_price": 12000,  # 基准房价（元/平方米）
            "street_facing_coefficient": 1.2,  # 临街系数
            "light_coefficient": 1.1,  # 采光系数
            "compensation_adjustment": 1.0,  # 补偿调整系数
            "passcodes": []  # 已生成的口令码列表
        }
        
        # 初始化经济模型
        self.economic_model = EconomicModel()
        
        self._create_widgets()
        
        logger = get_logger('enterprise_relocation_ui')
        logger.info("企业搬迁方案管理界面初始化完成")
    
    def _create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建选项卡控件
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建参数设置选项卡
        params_frame = ttk.Frame(notebook, padding="10")
        notebook.add(params_frame, text="搬迁方案参数设置")
        
        # 创建口令码管理选项卡
        passcode_frame = ttk.Frame(notebook, padding="10")
        notebook.add(passcode_frame, text="口令码管理")
        
        # 设置参数选项卡内容
        self._create_params_tab(params_frame)
        
        # 设置口令码选项卡内容
        self._create_passcode_tab(passcode_frame)
        
        # 创建底部按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        save_button = ttk.Button(button_frame, text="保存所有设置", command=self._save_settings)
        save_button.pack(side=tk.RIGHT, padx=5)
        
        logout_button = ttk.Button(button_frame, text="退出登录", command=self._logout)
        logout_button.pack(side=tk.LEFT, padx=5)
    
    def _create_params_tab(self, parent):
        """创建参数设置选项卡内容"""
        # 创建参数设置框架
        params_frame = ttk.LabelFrame(parent, text="经济效益计算参数", padding="10")
        params_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 基准房价
        base_price_frame = ttk.Frame(params_frame)
        base_price_frame.pack(fill=tk.X, pady=5)
        
        base_price_label = ttk.Label(base_price_frame, text="基准房价(元/平方米):", width=20)
        base_price_label.pack(side=tk.LEFT)
        
        self.base_price_var = tk.DoubleVar(value=self.settings.get("base_price", 12000))
        base_price_entry = ttk.Spinbox(
            base_price_frame, 
            from_=5000, 
            to=50000, 
            increment=100, 
            textvariable=self.base_price_var,
            width=10
        )
        base_price_entry.pack(side=tk.LEFT, padx=5)
        
        # 临街系数
        street_coef_frame = ttk.Frame(params_frame)
        street_coef_frame.pack(fill=tk.X, pady=5)
        
        street_coef_label = ttk.Label(street_coef_frame, text="临街系数:", width=20)
        street_coef_label.pack(side=tk.LEFT)
        
        self.street_coef_var = tk.DoubleVar(value=self.settings.get("street_facing_coefficient", 1.2))
        street_coef_entry = ttk.Spinbox(
            street_coef_frame, 
            from_=1.0, 
            to=2.0, 
            increment=0.05, 
            textvariable=self.street_coef_var,
            width=10
        )
        street_coef_entry.pack(side=tk.LEFT, padx=5)
        
        # 采光系数
        light_coef_frame = ttk.Frame(params_frame)
        light_coef_frame.pack(fill=tk.X, pady=5)
        
        light_coef_label = ttk.Label(light_coef_frame, text="采光系数:", width=20)
        light_coef_label.pack(side=tk.LEFT)
        
        self.light_coef_var = tk.DoubleVar(value=self.settings.get("light_coefficient", 1.1))
        light_coef_entry = ttk.Spinbox(
            light_coef_frame, 
            from_=1.0, 
            to=2.0, 
            increment=0.05, 
            textvariable=self.light_coef_var,
            width=10
        )
        light_coef_entry.pack(side=tk.LEFT, padx=5)
        
        # 补偿调整系数
        comp_adj_frame = ttk.Frame(params_frame)
        comp_adj_frame.pack(fill=tk.X, pady=5)
        
        comp_adj_label = ttk.Label(comp_adj_frame, text="补偿调整系数:", width=20)
        comp_adj_label.pack(side=tk.LEFT)
        
        self.comp_adj_var = tk.DoubleVar(value=self.settings.get("compensation_adjustment", 1.0))
        comp_adj_entry = ttk.Spinbox(
            comp_adj_frame, 
            from_=0.5, 
            to=2.0, 
            increment=0.05, 
            textvariable=self.comp_adj_var,
            width=10
        )
        comp_adj_entry.pack(side=tk.LEFT, padx=5)
        
        # 参数说明
        desc_frame = ttk.LabelFrame(parent, text="参数说明", padding="10")
        desc_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        desc_text = tk.Text(desc_frame, height=10, wrap=tk.WORD)
        desc_text.pack(fill=tk.BOTH, expand=True)
        desc_text.insert(tk.END, """
参数说明：

1. 基准房价：设置每平方米的基准房价，用于计算房屋经济价值。

2. 临街系数：临街房屋的价值系数，大于1表示临街房屋价值更高。

3. 采光系数：良好采光房屋的价值系数，大于1表示采光好的房屋价值更高。

4. 补偿调整系数：用于调整补偿资金计算，大于1表示增加补偿，小于1表示减少补偿。

这些参数将直接影响搬迁方案的经济效益计算和补偿资金计算。
        """)
        desc_text.config(state=tk.DISABLED)
        
        # 测试计算框架
        test_frame = ttk.LabelFrame(parent, text="测试计算", padding="10")
        test_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        test_button = ttk.Button(test_frame, text="测试当前参数", command=self._test_calculation)
        test_button.pack(pady=10)
        
        self.test_result = tk.Text(test_frame, height=8, wrap=tk.WORD)
        self.test_result.pack(fill=tk.BOTH, expand=True)
    
    def _create_passcode_tab(self, parent):
        """创建口令码管理选项卡内容"""
        # 创建口令码生成框架
        gen_frame = ttk.LabelFrame(parent, text="生成新口令码", padding="10")
        gen_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 有效期设置
        validity_frame = ttk.Frame(gen_frame)
        validity_frame.pack(fill=tk.X, pady=5)
        
        validity_label = ttk.Label(validity_frame, text="有效期(天):", width=15)
        validity_label.pack(side=tk.LEFT)
        
        self.validity_var = tk.IntVar(value=30)
        validity_entry = ttk.Spinbox(
            validity_frame, 
            from_=1, 
            to=365, 
            increment=1, 
            textvariable=self.validity_var,
            width=10
        )
        validity_entry.pack(side=tk.LEFT, padx=5)
        
        # 使用次数设置
        usage_frame = ttk.Frame(gen_frame)
        usage_frame.pack(fill=tk.X, pady=5)
        
        usage_label = ttk.Label(usage_frame, text="最大使用次数:", width=15)
        usage_label.pack(side=tk.LEFT)
        
        self.usage_var = tk.IntVar(value=10)
        usage_entry = ttk.Spinbox(
            usage_frame, 
            from_=1, 
            to=100, 
            increment=1, 
            textvariable=self.usage_var,
            width=10
        )
        usage_entry.pack(side=tk.LEFT, padx=5)
        
        # 备注设置
        note_frame = ttk.Frame(gen_frame)
        note_frame.pack(fill=tk.X, pady=5)
        
        note_label = ttk.Label(note_frame, text="备注:", width=15)
        note_label.pack(side=tk.LEFT)
        
        self.note_var = tk.StringVar()
        note_entry = ttk.Entry(note_frame, textvariable=self.note_var, width=40)
        note_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 生成按钮
        gen_button = ttk.Button(gen_frame, text="生成口令码", command=self._generate_passcode)
        gen_button.pack(pady=10)
        
        # 创建口令码列表框架
        list_frame = ttk.LabelFrame(parent, text="已生成的口令码", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建表格
        columns = ("passcode", "created_date", "expiry_date", "max_usage", "used_count", "note", "status")
        self.passcode_tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        
        # 设置列标题
        self.passcode_tree.heading("passcode", text="口令码")
        self.passcode_tree.heading("created_date", text="创建日期")
        self.passcode_tree.heading("expiry_date", text="过期日期")
        self.passcode_tree.heading("max_usage", text="最大使用次数")
        self.passcode_tree.heading("used_count", text="已使用次数")
        self.passcode_tree.heading("note", text="备注")
        self.passcode_tree.heading("status", text="状态")
        
        # 设置列宽
        self.passcode_tree.column("passcode", width=100)
        self.passcode_tree.column("created_date", width=100)
        self.passcode_tree.column("expiry_date", width=100)
        self.passcode_tree.column("max_usage", width=100)
        self.passcode_tree.column("used_count", width=100)
        self.passcode_tree.column("note", width=150)
        self.passcode_tree.column("status", width=80)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.passcode_tree.yview)
        self.passcode_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.passcode_tree.pack(fill=tk.BOTH, expand=True)
        
        # 加载现有口令码
        self._load_passcodes()
        
        # 添加右键菜单
        self.context_menu = tk.Menu(self.passcode_tree, tearoff=0)
        self.context_menu.add_command(label="复制口令码", command=self._copy_passcode)
        self.context_menu.add_command(label="删除口令码", command=self._delete_passcode)
        self.context_menu.add_command(label="刷新列表", command=self._load_passcodes)
        
        self.passcode_tree.bind("<Button-3>", self._show_context_menu)
    
    def _generate_passcode(self):
        """生成新的口令码"""
        # 生成随机口令码
        passcode = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        # 获取当前日期和过期日期
        now = datetime.now()
        expiry_date = now + timedelta(days=self.validity_var.get())
        
        # 创建口令码记录
        passcode_record = {
            "passcode": passcode,
            "created_date": now.strftime("%Y-%m-%d"),
            "expiry_date": expiry_date.strftime("%Y-%m-%d"),
            "max_usage": self.validity_var.get(),
            "used_count": 0,
            "note": self.note_var.get(),
            "status": "有效"
        }
        
        # 添加到设置中
        if "passcodes" not in self.settings:
            self.settings["passcodes"] = []
        
        self.settings["passcodes"].append(passcode_record)
        
        # 更新列表
        self._load_passcodes()
        
        # 显示成功消息
        messagebox.showinfo("成功", f"已生成新口令码: {passcode}")
        
        # 清空备注
        self.note_var.set("")
    
    def _load_passcodes(self):
        """加载口令码列表"""
        # 清空表格
        for item in self.passcode_tree.get_children():
            self.passcode_tree.delete(item)
        
        # 加载口令码
        passcodes = self.settings.get("passcodes", [])
        for passcode in passcodes:
            # 检查是否过期
            expiry_date = datetime.strptime(passcode["expiry_date"], "%Y-%m-%d")
            now = datetime.now()
            
            status = passcode["status"]
            if now > expiry_date:
                status = "已过期"
            elif passcode["used_count"] >= passcode["max_usage"]:
                status = "已用完"
            
            self.passcode_tree.insert("", tk.END, values=(
                passcode["passcode"],
                passcode["created_date"],
                passcode["expiry_date"],
                passcode["max_usage"],
                passcode["used_count"],
                passcode["note"],
                status
            ))
    
    def _show_context_menu(self, event):
        """显示右键菜单"""
        # 获取选中项
        item = self.passcode_tree.identify_row(event.y)
        if item:
            self.passcode_tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def _copy_passcode(self):
        """复制选中的口令码"""
        selected = self.passcode_tree.selection()
        if selected:
            passcode = self.passcode_tree.item(selected[0])["values"][0]
            self.root.clipboard_clear()
            self.root.clipboard_append(passcode)
            messagebox.showinfo("复制成功", f"口令码 {passcode} 已复制到剪贴板")
    
    def _delete_passcode(self):
        """删除选中的口令码"""
        selected = self.passcode_tree.selection()
        if selected:
            passcode = self.passcode_tree.item(selected[0])["values"][0]
            
            # 确认删除
            if messagebox.askyesno("确认删除", f"确定要删除口令码 {passcode} 吗？"):
                # 从设置中删除
                self.settings["passcodes"] = [p for p in self.settings.get("passcodes", []) if p["passcode"] != passcode]
                
                # 更新列表
                self._load_passcodes()
    
    def _test_calculation(self):
        """测试当前参数计算结果"""
        # 更新经济模型参数
        self.economic_model.base_price = self.base_price_var.get()
        self.economic_model.street_facing_coefficient = self.street_coef_var.get()
        self.economic_model.light_coefficient = self.light_coef_var.get()
        
        # 测试计算
        try:
            # 清空结果
            self.test_result.delete(1.0, tk.END)
            
            # 计算示例房屋的经济价值
            original_area = 80
            original_direction = "南"
            original_street_facing = False
            
            target_area = 100
            target_direction = "南"
            target_street_facing = True
            
            # 计算经济价值
            original_value = self.economic_model.calculate_economic_value(
                original_area, original_direction, original_street_facing
            )
            
            target_value = self.economic_model.calculate_economic_value(
                target_area, target_direction, target_street_facing
            )
            
            # 计算生活指数比
            life_index_ratio = target_value / original_value if original_value > 0 else 0
            
            # 计算补偿范围
            min_comp, max_comp, comp_type = self.economic_model.calculate_compensation_range(
                original_area, target_area, original_direction, target_direction
            )
            
            # 调整补偿金额
            adjusted_min = min_comp * self.comp_adj_var.get()
            adjusted_max = max_comp * self.comp_adj_var.get()
            
            # 显示结果
            result_text = f"""测试计算结果：

原始住房：{original_area}平方米，{original_direction}向，{'临街' if original_street_facing else '不临街'}
经济价值：{original_value:.2f}元

目标住房：{target_area}平方米，{target_direction}向，{'临街' if target_street_facing else '不临街'}
经济价值：{target_value:.2f}元

生活指数比：{life_index_ratio:.4f}

补偿范围：{min_comp:.2f}元 ~ {max_comp:.2f}元 ({comp_type})
调整后补偿范围：{adjusted_min:.2f}元 ~ {adjusted_max:.2f}元
"""
            self.test_result.insert(tk.END, result_text)
            
        except Exception as e:
            logger.error(f"登录失败: {str(e)}")
            messagebox.showerror("错误", "登录失败，请检查用户名和密码")
            self.test_result.insert(tk.END, f"计算出错：{str(e)}")
    
    def _save_settings(self):
        """保存所有设置"""
        try:
            # 更新设置
            self.settings["base_price"] = self.base_price_var.get()
            self.settings["street_facing_coefficient"] = self.street_coef_var.get()
            self.settings["light_coefficient"] = self.light_coef_var.get()
            self.settings["compensation_adjustment"] = self.comp_adj_var.get()
            
            # 保存到用户认证模块
            success = self.auth.update_enterprise_settings(self.settings)
            
            if success:
                messagebox.showinfo("成功", "设置已保存")
            else:
                messagebox.showerror("错误", "保存设置失败")
        except Exception as e:
            messagebox.showerror("错误", f"保存设置时出错：{str(e)}")
    
    def _logout(self):
        """退出登录"""
        if messagebox.askyesno("确认", "确定要退出登录吗？"):
            self.auth.logout()
            self.root.destroy()
            
            # 返回到登录界面
            from main import show_login_selection
            show_login_selection()
    
    def _on_close(self):
        """窗口关闭事件处理"""
        if messagebox.askyesno("确认", "确定要关闭窗口吗？未保存的设置将丢失。"):
            if self.is_toplevel:
                self.root.destroy()
    
    def show(self):
        """显示界面"""
        if self.is_toplevel:
            self.root.deiconify()
            self.root.mainloop()


if __name__ == "__main__":
    # 测试代码
    root = tk.Tk()
    root.withdraw()
    
    from user_auth import UserAuth
    
    auth = UserAuth()
    success, _ = auth.login("admin", "admin123", "enterprise")
    
    if success:
        admin_ui = EnterpriseRelocationUI(auth=auth)
        admin_ui.show()
    else:
        logger.error("登录失败")