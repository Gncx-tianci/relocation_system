"""
搬迁方案软件系统 - 用户认证模块

本文件是搬迁方案软件系统的用户认证模块，提供相关功能。

"""

import os
import json
import hashlib
import logging
from datetime import datetime, timedelta
from data_security import DataSecurity
from path_config import root_path

class UserAuth:
    """用户认证模块，负责用户登录、注册、权限验证等功能"""
    
    def __init__(self, data_security=None):
        self.users_dir = root_path('secure_data', 'users')
        self.enterprise_file = os.path.join(self.users_dir, 'enterprise_admin.json')
        self.personal_file = os.path.join(self.users_dir, 'personal_user.json')
        self.current_user = None
        self.user_type = None
        self.session_expiry = None
        
        # 数据安全模块
        self.data_security = data_security if data_security else DataSecurity()
        
        # 确保用户目录存在
        os.makedirs(self.users_dir, exist_ok=True)
        
        # 初始化用户文件
        self._initialize_user_files()
        
        logging.info("用户认证模块初始化完成")
    
    def _initialize_user_files(self):
        """初始化用户文件，如果不存在则创建默认用户"""
        # 企业管理员用户
        if not os.path.exists(self.enterprise_file):
            default_enterprise = {
                "users": [
                    {
                        "username": "admin",
                        "password_hash": self._hash_password("admin123"),
                        "role": "admin",
                        "settings": {
                            "area_limit_percentage": 120,  # 新住房面积不得超过原住房的120%
                            "max_compensation": 500000,    # 最大补偿金额
                            "min_light_condition": 0.7,    # 最低采光条件
                            "base_price": 12000,           # 基准房价（元/平方米）
                            "street_facing_coefficient": 1.2, # 临街系数
                            "light_coefficient": 1.1,      # 采光系数
                            "compensation_adjustment": 1.0, # 补偿调整系数
                            "passcodes": []                # 已生成的口令码列表
                        }
                    }
                ]
            }
            # 加密保存企业用户数据
            encrypted_data = self.data_security.encrypt_data(default_enterprise)
            with open(self.enterprise_file, 'w', encoding='utf-8') as f:
                f.write(encrypted_data)
            logging.info("创建并加密企业用户文件")
        
        # 个人用户
        if not os.path.exists(self.personal_file):
            default_personal = {
                "users": [
                    {
                        "username": "user",
                        "password_hash": self._hash_password("user123"),
                        "role": "user",
                        "personal_info": {
                            "name": "张三",
                            "current_housing": "A区12号",
                            "housing_area": 80,
                            "light_condition": 0.8
                        }
                    }
                ]
            }
            # 加密保存个人用户数据
            encrypted_data = self.data_security.encrypt_data(default_personal)
            with open(self.personal_file, 'w', encoding='utf-8') as f:
                f.write(encrypted_data)
            logging.info("创建并加密个人用户文件")
    
    def _hash_password(self, password):
        """对密码进行哈希处理"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def login(self, username, password, user_type, passcode=None):
        """用户登录
        
        Args:
            username: 用户名
            password: 密码
            user_type: 用户类型，'enterprise' 或 'personal'
            passcode: 企业口令码（仅个人用户登录时需要）
            
        Returns:
            bool: 登录是否成功
            dict: 用户信息（如果登录成功）
        """
        file_path = self.enterprise_file if user_type == 'enterprise' else self.personal_file
        
        try:
            # 尝试读取文件，如果是加密文件则先解密
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 尝试解析为JSON，如果失败则可能是加密文件
                    try:
                        user_data = json.loads(content)
                    except json.JSONDecodeError:
                        # 尝试解密
                        try:
                            user_data = self.data_security.decrypt_data(content)
                        except Exception:
                            # 如果解密失败，可能文件格式不正确
                            logging.error(f"无法解析用户文件: {file_path}")
                            return False, None
            except Exception as e:
                logging.error(f"读取用户文件时出错: {str(e)}")
                return False, None
            
            for user in user_data.get('users', []):
                if user['username'] == username and user['password_hash'] == self._hash_password(password):
                    self.current_user = user
                    self.user_type = user_type
                    self.session_expiry = datetime.now() + timedelta(hours=2)  # 会话有效期2小时
                    logging.info(f"用户 {username} 登录成功，类型: {user_type}")
                    
                    # 如果是个人用户且提供了口令码，验证口令码
                    if user_type == 'personal' and passcode:
                        passcode_valid, passcode_info = self.validate_passcode(passcode)
                        if passcode_valid:
                            # 将口令码信息添加到用户信息中
                            user['passcode_info'] = passcode_info
                            logging.info(f"用户 {username} 使用口令码 {passcode} 登录成功")
                        else:
                            # 口令码无效，但仍然允许登录，只是不添加口令码信息
                            logging.warning(f"用户 {username} 提供的口令码 {passcode} 无效")
                    
                    return True, user
            
            logging.warning(f"用户 {username} 登录失败，类型: {user_type}")
            return False, None
        except Exception as e:
            logging.error(f"登录过程中发生错误: {str(e)}")
            return False, None
    
    def logout(self):
        """用户登出"""
        if self.current_user:
            username = self.current_user.get('username', 'unknown')
            self.current_user = None
            self.user_type = None
            self.session_expiry = None
            logging.info(f"用户 {username} 已登出")
            return True
        return False
    
    def is_authenticated(self):
        """检查用户是否已认证且会话未过期"""
        if not self.current_user or not self.session_expiry:
            return False
        return datetime.now() < self.session_expiry
    
    def get_current_user(self):
        """获取当前登录用户信息"""
        if self.is_authenticated():
            return self.current_user, self.user_type
        return None, None
    
    def update_enterprise_settings(self, settings):
        """更新企业用户设置
        
        Args:
            settings: 包含设置的字典
            
        Returns:
            bool: 更新是否成功
        """
        if not self.is_authenticated() or self.user_type != 'enterprise':
            logging.warning("未授权的企业设置更新尝试")
            return False
        
        try:
            # 读取并解密企业用户数据
            try:
                with open(self.enterprise_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 尝试解析为JSON，如果失败则可能是加密文件
                    try:
                        user_data = json.loads(content)
                    except json.JSONDecodeError:
                        # 尝试解密
                        try:
                            user_data = self.data_security.decrypt_data(content)
                        except Exception:
                            logging.error(f"无法解析企业用户文件: {self.enterprise_file}")
                            return False
            except Exception as e:
                logging.error(f"读取企业用户文件时出错: {str(e)}")
                return False
            
            for user in user_data.get('users', []):
                if user['username'] == self.current_user['username']:
                    user['settings'] = settings
                    self.current_user = user  # 更新当前用户信息
                    
                    # 加密保存企业用户数据
                    encrypted_data = self.data_security.encrypt_data(user_data)
                    with open(self.enterprise_file, 'w', encoding='utf-8') as f:
                        f.write(encrypted_data)
                    
                    logging.info(f"企业用户 {self.current_user['username']} 设置已更新")
                    return True
            
            return False
        except Exception as e:
            logging.error(f"更新企业设置时发生错误: {str(e)}")
            return False
    
    def get_enterprise_settings(self):
        """获取企业设置"""
        if not self.is_authenticated():
            return None
        
        try:
            # 读取并解密企业用户数据
            try:
                with open(self.enterprise_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 尝试解析为JSON，如果失败则可能是加密文件
                    try:
                        user_data = json.loads(content)
                    except json.JSONDecodeError:
                        # 尝试解密
                        try:
                            user_data = self.data_security.decrypt_data(content)
                        except Exception:
                            logging.error(f"无法解析企业用户文件: {self.enterprise_file}")
                            return {}
            except Exception as e:
                logging.error(f"读取企业用户文件时出错: {str(e)}")
                return {}
            
            for user in user_data.get('users', []):
                if user['role'] == 'admin':  # 获取管理员设置
                    return user.get('settings', {})
            
            return {}
        except Exception as e:
            logging.error(f"获取企业设置时发生错误: {str(e)}")
            return {}
            
    def validate_passcode(self, passcode):
        """验证企业口令码
        
        Args:
            passcode: 企业口令码
            
        Returns:
            tuple: (是否有效, 口令码信息)
        """
        if not passcode:
            return False, None
            
        try:
            # 获取企业设置
            settings = self.get_enterprise_settings()
            if not settings:
                logging.error("无法获取企业设置")
                return False, None
                
            # 获取口令码列表
            passcodes = settings.get("passcodes", [])
            if not passcodes:
                logging.warning("企业未设置任何口令码")
                return False, None
                
            # 查找匹配的口令码
            for p in passcodes:
                if p["passcode"] == passcode:
                    # 检查口令码状态
                    if p["status"] != "有效":
                        logging.warning(f"口令码 {passcode} 状态为 {p['status']}")
                        return False, None
                        
                    # 检查是否过期
                    expiry_date = datetime.strptime(p["expiry_date"], "%Y-%m-%d")
                    now = datetime.now()
                    if now > expiry_date:
                        logging.warning(f"口令码 {passcode} 已过期")
                        # 更新口令码状态
                        p["status"] = "已过期"
                        self.update_enterprise_settings(settings)
                        return False, None
                        
                    # 检查使用次数
                    if p["used_count"] >= p["max_usage"]:
                        logging.warning(f"口令码 {passcode} 已达到最大使用次数")
                        # 更新口令码状态
                        p["status"] = "已用完"
                        self.update_enterprise_settings(settings)
                        return False, None
                        
                    # 口令码有效，增加使用次数
                    p["used_count"] += 1
                    self.update_enterprise_settings(settings)
                    
                    return True, p
                    
            logging.warning(f"未找到匹配的口令码: {passcode}")
            return False, None
        except Exception as e:
            logging.error(f"验证口令码时发生错误: {str(e)}")
            return False, None
    
    def register_personal_user(self, username, password, personal_info):
        """注册个人用户
        
        Args:
            username: 用户名
            password: 密码
            personal_info: 个人信息
            
        Returns:
            bool: 注册是否成功
        """
        try:
            # 读取并解密用户数据
            try:
                with open(self.personal_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    # 尝试解析为JSON，如果失败则可能是加密文件
                    try:
                        user_data = json.loads(content)
                    except json.JSONDecodeError:
                        # 尝试解密
                        try:
                            user_data = self.data_security.decrypt_data(content)
                        except Exception:
                            logging.error(f"无法解析用户文件: {self.personal_file}")
                            return False
            except Exception as e:
                logging.error(f"读取用户文件时出错: {str(e)}")
                return False
            
            # 检查用户名是否已存在
            for user in user_data.get('users', []):
                if user['username'] == username:
                    logging.warning(f"用户名 {username} 已存在")
                    return False
            
            # 添加新用户
            new_user = {
                "username": username,
                "password_hash": self._hash_password(password),
                "role": "user",
                "personal_info": personal_info
            }
            
            user_data['users'].append(new_user)
            
            # 加密保存用户数据
            encrypted_data = self.data_security.encrypt_data(user_data)
            with open(self.personal_file, 'w', encoding='utf-8') as f:
                f.write(encrypted_data)
            
            logging.info(f"个人用户 {username} 注册成功")
            return True
        except Exception as e:
            logging.error(f"注册个人用户时发生错误: {str(e)}")
            return False