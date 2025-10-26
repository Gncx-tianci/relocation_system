"""
搬迁方案软件系统 - 数据安全模块

本模块实现了用户数据的加密存储、访问控制和隐私保护功能。
"""

import os
import json
import base64
import hashlib
import logging
import uuid
import shutil
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from path_config import root_path
from logging_config import get_logger

# 统一日志
logger = get_logger('data_security')

class DataSecurity:
    """数据安全类，负责用户数据的加密存储和隐私保护"""
    
    def __init__(self, app_key: str = None, user_auth=None):
        """
        初始化数据安全模块
        
        Args:
            app_key: 应用密钥，用于加密数据，如果为None则自动生成
            user_auth: 用户认证模块实例
        """
        self.app_key = app_key or self._generate_app_key()
        self.cipher_suite = self._create_cipher_suite()
        self.data_dir = root_path('secure_data')
        os.makedirs(self.data_dir, exist_ok=True)
        
        # 用户认证模块
        self.user_auth = user_auth
        
        # 当前登录用户信息
        self.current_user = None
        self.user_type = None
        
        logger.info("DataSecurity initialized")
    
    def set_user_auth(self, user_auth):
        """
        设置用户认证模块
        
        Args:
            user_auth: 用户认证模块实例
        """
        self.user_auth = user_auth
    
    def set_current_user(self, username, user_type):
        """
        设置当前登录用户
        
        Args:
            username: 用户名
            user_type: 用户类型 (enterprise/personal)
        """
        self.current_user = username
        self.user_type = user_type
        logger.info(f"Current user set to {username} ({user_type})")
    
    def check_permission(self, operation, resource=None):
        """
        检查用户权限
        
        Args:
            operation: 操作类型 (read/write/configure)
            resource: 资源名称
            
        Returns:
            bool: 是否有权限
        """
        if not self.user_auth or not self.current_user:
            logger.warning("Permission check failed: No user authentication or current user")
            return False
        
        # 企业用户拥有所有权限
        if self.user_type == "enterprise":
            return True
        
        # 个人用户只有基本权限
        if self.user_type == "personal":
            # 个人用户可以读取数据，但不能修改配置
            if operation == "read":
                return True
            elif operation == "write" and resource != "configuration":
                return True
            else:
                logger.warning(f"Permission denied for personal user: {operation} on {resource}")
                return False
        
        logger.warning(f"Permission check failed for unknown user type: {self.user_type}")
        return False
    
    def _generate_app_key(self) -> str:
        """
        生成应用密钥
        
        Returns:
            str: 应用密钥
        """
        # 检查是否已有密钥文件
        key_file = root_path('app_key.txt')
        if os.path.exists(key_file):
            with open(key_file, 'r') as f:
                return f.read().strip()
        
        # 生成新密钥
        key = base64.urlsafe_b64encode(os.urandom(32)).decode()
        
        # 保存密钥
        with open(key_file, 'w') as f:
            f.write(key)
        
        logger.info("Generated new application key")
        return key
    
    def _create_cipher_suite(self) -> Fernet:
        """
        创建加密套件
        
        Returns:
            Fernet: 加密套件
        """
        # 使用应用密钥创建加密套件
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'relocation_system_salt',
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.app_key.encode()))
        return Fernet(key)
    
    def encrypt_data(self, data: Any) -> str:
        """
        加密数据
        
        Args:
            data: 要加密的数据
            
        Returns:
            str: 加密后的数据
        """
        try:
            # 将数据转换为JSON字符串
            json_data = json.dumps(data)
            
            # 加密数据
            encrypted_data = self.cipher_suite.encrypt(json_data.encode())
            
            # 返回Base64编码的加密数据
            return base64.urlsafe_b64encode(encrypted_data).decode()
        except Exception as e:
            logger.error(f"Error encrypting data: {str(e)}")
            return ""
    
    def decrypt_data(self, encrypted_data: str) -> Any:
        """
        解密数据
        
        Args:
            encrypted_data: 加密的数据
            
        Returns:
            Any: 解密后的数据
        """
        try:
            # 解码Base64
            decoded_data = base64.urlsafe_b64decode(encrypted_data)
            
            # 解密数据
            decrypted_data = self.cipher_suite.decrypt(decoded_data).decode()
            
            # 解析JSON
            return json.loads(decrypted_data)
        except Exception as e:
            logger.error(f"Error decrypting data: {str(e)}")
            return None
    
    def hash_sensitive_data(self, data: str) -> str:
        """
        对敏感数据进行哈希处理
        
        Args:
            data: 敏感数据
            
        Returns:
            str: 哈希后的数据
        """
        try:
            # 使用SHA-256哈希算法
            hash_obj = hashlib.sha256(data.encode())
            return hash_obj.hexdigest()
        except Exception as e:
            logger.error(f"Error hashing data: {str(e)}")
            return ""
    
    def anonymize_user_data(self, user_data: Dict) -> Dict:
        """
        匿名化用户数据
        
        Args:
            user_data: 用户数据
            
        Returns:
            Dict: 匿名化后的用户数据
        """
        try:
            # 创建数据副本
            anonymized_data = user_data.copy()
            
            # 匿名化敏感字段
            if 'current_id' in anonymized_data and anonymized_data['current_id']:
                anonymized_data['current_id'] = self.hash_sensitive_data(anonymized_data['current_id'])
            
            # 添加匿名ID
            anonymized_data['anonymous_id'] = str(uuid.uuid4())
            
            return anonymized_data
        except Exception as e:
            logger.error(f"Error anonymizing user data: {str(e)}")
            return user_data
    
    def save_user_data(self, user_id: str, user_data: Dict) -> bool:
        """
        保存用户数据
        
        Args:
            user_id: 用户ID
            user_data: 用户数据
            
        Returns:
            bool: 是否成功保存
        """
        try:
            # 匿名化用户数据
            anonymized_data = self.anonymize_user_data(user_data)
            
            # 添加时间戳
            anonymized_data['timestamp'] = datetime.now().isoformat()
            
            # 加密数据
            encrypted_data = self.encrypt_data(anonymized_data)
            
            # 保存到文件
            file_path = os.path.join(self.data_dir, f"{self.hash_sensitive_data(user_id)}.dat")
            with open(file_path, 'w') as f:
                f.write(encrypted_data)
            
            logger.info(f"User data saved for user {self.hash_sensitive_data(user_id)}")
            return True
        except Exception as e:
            logger.error(f"Error saving user data: {str(e)}")
            return False
    
    def load_user_data(self, user_id: str) -> Optional[Dict]:
        """
        加载用户数据
        
        Args:
            user_id: 用户ID
            
        Returns:
            Optional[Dict]: 用户数据，如果不存在则返回None
        """
        try:
            # 构建文件路径
            file_path = os.path.join(self.data_dir, f"{self.hash_sensitive_data(user_id)}.dat")
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"User data not found for user {self.hash_sensitive_data(user_id)}")
                return None
            
            # 读取加密数据
            with open(file_path, 'r') as f:
                encrypted_data = f.read()
            
            # 解密数据
            user_data = self.decrypt_data(encrypted_data)
            
            logger.info(f"User data loaded for user {self.hash_sensitive_data(user_id)}")
            return user_data
        except Exception as e:
            logger.error(f"Error loading user data: {str(e)}")
            return None
    
    def delete_user_data(self, user_id: str) -> bool:
        """
        删除用户数据
        
        Args:
            user_id: 用户ID
            
        Returns:
            bool: 是否成功删除
        """
        try:
            # 构建文件路径
            file_path = os.path.join(self.data_dir, f"{self.hash_sensitive_data(user_id)}.dat")
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"User data not found for user {self.hash_sensitive_data(user_id)}")
                return False
            
            # 删除文件
            os.remove(file_path)
            
            logger.info(f"User data deleted for user {self.hash_sensitive_data(user_id)}")
            return True
        except Exception as e:
            logger.error(f"Error deleting user data: {str(e)}")
            return False
    
    def encrypt_user_login_file(self, file_path: str) -> bool:
        """
        加密用户登录数据文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否成功加密
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"User login file not found: {file_path}")
                return False
            
            # 读取JSON数据
            with open(file_path, 'r', encoding='utf-8') as f:
                user_data = json.load(f)
            
            # 加密数据
            encrypted_data = self.encrypt_data(user_data)
            
            # 备份原始文件
            backup_path = f"{file_path}.bak"
            shutil.copy2(file_path, backup_path)
            
            # 保存加密数据
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(encrypted_data)
            
            logger.info(f"User login file encrypted: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Error encrypting user login file: {str(e)}")
            return False
    
    def decrypt_user_login_file(self, file_path: str) -> bool:
        """
        解密用户登录数据文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否成功解密
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"User login file not found: {file_path}")
                return False
            
            # 读取加密数据
            with open(file_path, 'r', encoding='utf-8') as f:
                encrypted_data = f.read()
            
            # 尝试解密数据
            try:
                user_data = self.decrypt_data(encrypted_data)
            except Exception:
                logger.warning(f"File is not encrypted or invalid format: {file_path}")
                return False
            
            # 备份加密文件
            backup_path = f"{file_path}.enc"
            shutil.copy2(file_path, backup_path)
            
            # 保存解密数据
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(user_data, f, ensure_ascii=False, indent=4)
            
            logger.info(f"User login file decrypted: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Error decrypting user login file: {str(e)}")
            return False
    
    def delete_user_data(self, user_id: str) -> bool:
        """
        删除用户数据
        
        Args:
            user_id: 用户ID
            
        Returns:
            bool: 是否成功删除
        """
        try:
            # 构建文件路径
            file_path = os.path.join(self.data_dir, f"{self.hash_sensitive_data(user_id)}.dat")
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"User data not found for user {self.hash_sensitive_data(user_id)}")
                return False
            
            # 删除文件
            os.remove(file_path)
            
            logger.info(f"User data deleted for user {self.hash_sensitive_data(user_id)}")
            return True
        except Exception as e:
            logger.error(f"Error deleting user data: {str(e)}")
            return False
    
    def mask_sensitive_data(self, data: Dict, sensitive_fields: List[str]) -> Dict:
        """
        掩码敏感数据
        
        Args:
            data: 数据字典
            sensitive_fields: 敏感字段列表
            
        Returns:
            Dict: 掩码后的数据
        """
        try:
            # 创建数据副本
            masked_data = data.copy()
            
            # 掩码敏感字段
            for field in sensitive_fields:
                if field in masked_data and masked_data[field]:
                    if isinstance(masked_data[field], str):
                        # 字符串类型，保留前两个和后两个字符
                        if len(masked_data[field]) > 4:
                            masked_data[field] = masked_data[field][:2] + '*' * (len(masked_data[field]) - 4) + masked_data[field][-2:]
                        else:
                            masked_data[field] = '*' * len(masked_data[field])
                    elif isinstance(masked_data[field], (int, float)):
                        # 数值类型，替换为范围
                        masked_data[field] = f"范围: {masked_data[field] * 0.9:.2f} - {masked_data[field] * 1.1:.2f}"
            
            return masked_data
        except Exception as e:
            logger.error(f"Error masking sensitive data: {str(e)}")
            return data
    
    def generate_access_token(self, user_id: str, expiry_minutes: int = 60) -> str:
        """
        生成访问令牌
        
        Args:
            user_id: 用户ID
            expiry_minutes: 过期时间（分钟）
            
        Returns:
            str: 访问令牌
        """
        try:
            # 创建令牌数据
            token_data = {
                'user_id': self.hash_sensitive_data(user_id),
                'expiry': (datetime.now().timestamp() + expiry_minutes * 60),
                'random': str(uuid.uuid4())
            }
            
            # 加密令牌数据
            return self.encrypt_data(token_data)
        except Exception as e:
            logger.error(f"Error generating access token: {str(e)}")
            return ""
    
    def validate_access_token(self, token: str) -> Optional[str]:
        """
        验证访问令牌
        
        Args:
            token: 访问令牌
            
        Returns:
            Optional[str]: 用户ID，如果令牌无效则返回None
        """
        try:
            # 解密令牌
            token_data = self.decrypt_data(token)
            if not token_data:
                return None
            
            # 检查是否过期
            if token_data['expiry'] < datetime.now().timestamp():
                logger.warning("Access token expired")
                return None
            
            return token_data['user_id']
        except Exception as e:
            logger.error(f"Error validating access token: {str(e)}")
            return None
    
    def log_data_access(self, user_id: str, data_type: str, action: str) -> None:
        """
        记录数据访问日志
        
        Args:
            user_id: 用户ID
            data_type: 数据类型
            action: 操作类型
        """
        try:
            # 创建日志目录
            log_dir = os.path.join(self.data_dir, 'access_logs')
            os.makedirs(log_dir, exist_ok=True)
            
            # 创建日志数据
            log_data = {
                'user_id': self.hash_sensitive_data(user_id),
                'data_type': data_type,
                'action': action,
                'timestamp': datetime.now().isoformat(),
                'ip_address': '127.0.0.1'  # 在实际应用中，应该获取真实IP
            }
            
            # 保存日志
            log_file = os.path.join(log_dir, f"{datetime.now().strftime('%Y%m%d')}.log")
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_data) + '\n')
            
            logger.info(f"Data access logged: {action} {data_type} by {self.hash_sensitive_data(user_id)}")
        except Exception as e:
            logger.error(f"Error logging data access: {str(e)}")


class UserConsent:
    """用户同意类，负责管理用户隐私同意"""
    
    def __init__(self, data_security: DataSecurity):
        """
        初始化用户同意管理器
        
        Args:
            data_security: 数据安全实例
        """
        self.data_security = data_security
        self.consent_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'user_consent')
        os.makedirs(self.consent_dir, exist_ok=True)
        
        logger.info("UserConsent initialized")
    
    def save_consent(self, user_id: str, consent_data: Dict) -> bool:
        """
        保存用户同意信息
        
        Args:
            user_id: 用户ID
            consent_data: 同意数据
            
        Returns:
            bool: 是否成功保存
        """
        try:
            # 添加时间戳
            consent_data['timestamp'] = datetime.now().isoformat()
            
            # 加密数据
            encrypted_data = self.data_security.encrypt_data(consent_data)
            
            # 保存到文件
            file_path = os.path.join(self.consent_dir, f"{self.data_security.hash_sensitive_data(user_id)}_consent.dat")
            with open(file_path, 'w') as f:
                f.write(encrypted_data)
            
            logger.info(f"User consent saved for user {self.data_security.hash_sensitive_data(user_id)}")
            return True
        except Exception as e:
            logger.error(f"Error saving user consent: {str(e)}")
            return False
    
    def check_consent(self, user_id: str, consent_type: str) -> bool:
        """
        检查用户是否同意
        
        Args:
            user_id: 用户ID
            consent_type: 同意类型
            
        Returns:
            bool: 是否同意
        """
        try:
            # 构建文件路径
            file_path = os.path.join(self.consent_dir, f"{self.data_security.hash_sensitive_data(user_id)}_consent.dat")
            
            # 检查文件是否存在
            if not os.path.exists(file_path):
                logger.warning(f"User consent not found for user {self.data_security.hash_sensitive_data(user_id)}")
                return False
            
            # 读取加密数据
            with open(file_path, 'r') as f:
                encrypted_data = f.read()
            
            # 解密数据
            consent_data = self.data_security.decrypt_data(encrypted_data)
            
            # 检查同意类型
            if consent_type in consent_data and consent_data[consent_type]:
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error checking user consent: {str(e)}")
            return False
    
    def get_consent_form_text(self) -> str:
        """
        获取用户同意书文本
        
        Returns:
            str: 用户同意书文本
        """
        return """
        # 用户数据隐私同意书
        
        ## 1. 数据收集
        我们收集以下类型的信息：
        - 您提供的当前住房信息（面积、采光等）
        - 您提供的期望住房信息（面积、采光等）
        - 系统生成的搬迁方案数据
        
        ## 2. 数据使用
        我们使用您的数据用于：
        - 生成个性化的搬迁方案建议
        - 改进我们的算法和服务质量
        - 进行匿名统计分析
        
        ## 3. 数据保护
        我们采取以下措施保护您的数据：
        - 所有数据均进行加密存储
        - 敏感信息进行匿名化处理
        - 严格控制数据访问权限
        
        ## 4. 数据共享
        我们不会与第三方共享您的个人信息，除非：
        - 您明确授权
        - 法律法规要求
        
        ## 5. 您的权利
        您有权：
        - 访问您的个人数据
        - 更正不准确的数据
        - 删除您的数据
        - 撤回同意
        
        ## 6. 联系方式
        如有任何问题，请联系：1362289637@qq.com
        """
