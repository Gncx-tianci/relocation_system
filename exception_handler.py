"""
搬迁方案软件系统 - 异常处理模块 - 负责系统异常的捕获、记录和恢复

本模块实现了异常处理机制，包括自定义异常类、异常捕获装饰器和异常日志记录功能。
"""

import os
import sys
import traceback
import logging
from logging_config import get_logger
import functools
import time
import json
from datetime import datetime
from typing import Dict, List, Callable, Any, Optional, Union, Type, Tuple

# 统一日志
logger = get_logger('exception_handler')

# 自定义异常类
class RelocationSystemError(Exception):
    """搬迁系统基础异常类"""
    def __init__(self, message: str, error_code: int = 1000):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class DataLoadError(RelocationSystemError):
    """数据加载错误"""
    def __init__(self, message: str, file_path: str = None):
        self.file_path = file_path
        error_message = f"数据加载错误: {message}"
        if file_path:
            error_message += f" (文件: {file_path})"
        super().__init__(error_message, 1001)

class DataProcessError(RelocationSystemError):
    """数据处理错误"""
    def __init__(self, message: str, data_info: str = None):
        self.data_info = data_info
        error_message = f"数据处理错误: {message}"
        if data_info:
            error_message += f" (数据: {data_info})"
        super().__init__(error_message, 1002)

class ScoreCalculationError(RelocationSystemError):
    """评分计算错误"""
    def __init__(self, message: str, plot_id: str = None):
        self.plot_id = plot_id
        error_message = f"评分计算错误: {message}"
        if plot_id:
            error_message += f" (地块ID: {plot_id})"
        super().__init__(error_message, 1003)

class PlanGenerationError(RelocationSystemError):
    """方案生成错误"""
    def __init__(self, message: str, constraints: str = None):
        self.constraints = constraints
        error_message = f"方案生成错误: {message}"
        if constraints:
            error_message += f" (约束条件: {constraints})"
        super().__init__(error_message, 1004)

class UserInputError(RelocationSystemError):
    """用户输入错误"""
    def __init__(self, message: str, field: str = None):
        self.field = field
        error_message = f"用户输入错误: {message}"
        if field:
            error_message += f" (字段: {field})"
        super().__init__(error_message, 1005)

class SecurityError(RelocationSystemError):
    """安全错误"""
    def __init__(self, message: str, security_type: str = None):
        self.security_type = security_type
        error_message = f"安全错误: {message}"
        if security_type:
            error_message += f" (类型: {security_type})"
        super().__init__(error_message, 1006)

class ExplainabilityError(RelocationSystemError):
    """可解释性错误"""
    def __init__(self, message: str, explanation_type: str = None):
        self.explanation_type = explanation_type
        error_message = f"可解释性错误: {message}"
        if explanation_type:
            error_message += f" (类型: {explanation_type})"
        super().__init__(error_message, 1007)

class ConfigurationError(RelocationSystemError):
    """配置错误"""
    def __init__(self, message: str, config_key: str = None):
        self.config_key = config_key
        error_message = f"配置错误: {message}"
        if config_key:
            error_message += f" (配置项: {config_key})"
        super().__init__(error_message, 1008)

# 异常处理类
class ExceptionHandler:
    """异常处理类，负责异常的捕获、记录和恢复"""
    
    def __init__(self):
        """初始化异常处理器"""
        self.error_log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'error_logs')
        os.makedirs(self.error_log_dir, exist_ok=True)
        
        # 错误代码和描述映射
        self.error_codes = {
            1000: "系统通用错误",
            1001: "数据加载错误",
            1002: "数据处理错误",
            1003: "评分计算错误",
            1004: "方案生成错误",
            1005: "用户输入错误",
            1006: "安全错误",
            1007: "可解释性错误",
            1008: "配置错误"
        }
        
        # 错误处理策略映射
        self.error_handlers = {
            DataLoadError: self._handle_data_load_error,
            DataProcessError: self._handle_data_process_error,
            ScoreCalculationError: self._handle_score_calculation_error,
            PlanGenerationError: self._handle_plan_generation_error,
            UserInputError: self._handle_user_input_error,
            SecurityError: self._handle_security_error,
            ExplainabilityError: self._handle_explainability_error,
            ConfigurationError: self._handle_configuration_error,
            Exception: self._handle_generic_error
        }
        
        logger.info("ExceptionHandler initialized")
    
    def handle_exception(self, exception: Exception) -> Dict:
        """
        处理异常
        
        Args:
            exception: 异常对象
            
        Returns:
            Dict: 包含错误信息的字典
        """
        # 记录异常
        self.log_exception(exception)
        
        # 根据异常类型调用相应的处理方法
        for exception_type, handler in self.error_handlers.items():
            if isinstance(exception, exception_type):
                return handler(exception)
        
        # 默认处理
        return self._handle_generic_error(exception)
    
    def log_exception(self, exception: Exception) -> None:
        """
        记录异常到日志
        
        Args:
            exception: 异常对象
        """
        # 获取异常信息
        exc_type, exc_value, exc_traceback = sys.exc_info()
        
        # 格式化异常信息
        exception_info = {
            'timestamp': datetime.now().isoformat(),
            'type': exc_type.__name__ if exc_type else type(exception).__name__,
            'message': str(exception),
            'traceback': traceback.format_exc()
        }
        
        # 如果是自定义异常，添加错误代码
        if isinstance(exception, RelocationSystemError):
            exception_info['error_code'] = exception.error_code
            exception_info['error_description'] = self.error_codes.get(exception.error_code, "未知错误")
        
        # 记录到日志文件
        logger.error(f"Exception: {exception_info['type']}: {exception_info['message']}")
        logger.error(f"Traceback: {exception_info['traceback']}")
        
        # 保存详细错误信息到JSON文件
        error_file = os.path.join(
            self.error_log_dir,
            f"error_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        with open(error_file, 'w', encoding='utf-8') as f:
            json.dump(exception_info, f, ensure_ascii=False, indent=2)
    
    def _handle_data_load_error(self, exception: DataLoadError) -> Dict:
        """
        处理数据加载错误
        
        Args:
            exception: 数据加载错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'data_load_error',
            'message': exception.message,
            'file_path': exception.file_path,
            'suggestion': '请检查数据文件是否存在且格式正确，或联系系统管理员。',
            'recovery_action': 'reload_data'
        }
    
    def _handle_data_process_error(self, exception: DataProcessError) -> Dict:
        """
        处理数据处理错误
        
        Args:
            exception: 数据处理错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'data_process_error',
            'message': exception.message,
            'data_info': exception.data_info,
            'suggestion': '请检查数据格式是否正确，或尝试重新加载数据。',
            'recovery_action': 'retry_process'
        }
    
    def _handle_score_calculation_error(self, exception: ScoreCalculationError) -> Dict:
        """
        处理评分计算错误
        
        Args:
            exception: 评分计算错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'score_calculation_error',
            'message': exception.message,
            'plot_id': exception.plot_id,
            'suggestion': '评分计算出现问题，请检查评分参数或联系系统管理员。',
            'recovery_action': 'recalculate_score'
        }
    
    def _handle_plan_generation_error(self, exception: PlanGenerationError) -> Dict:
        """
        处理方案生成错误
        
        Args:
            exception: 方案生成错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'plan_generation_error',
            'message': exception.message,
            'constraints': exception.constraints,
            'suggestion': '方案生成失败，请尝试调整约束条件或联系系统管理员。',
            'recovery_action': 'adjust_constraints'
        }
    
    def _handle_user_input_error(self, exception: UserInputError) -> Dict:
        """
        处理用户输入错误
        
        Args:
            exception: 用户输入错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'user_input_error',
            'message': exception.message,
            'field': exception.field,
            'suggestion': '请检查输入数据是否正确，并按照提示进行修改。',
            'recovery_action': 'correct_input'
        }
    
    def _handle_security_error(self, exception: SecurityError) -> Dict:
        """
        处理安全错误
        
        Args:
            exception: 安全错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'security_error',
            'message': exception.message,
            'security_type': exception.security_type,
            'suggestion': '系统安全问题，请联系系统管理员。',
            'recovery_action': 'contact_admin'
        }
    
    def _handle_explainability_error(self, exception: ExplainabilityError) -> Dict:
        """
        处理可解释性错误
        
        Args:
            exception: 可解释性错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'explainability_error',
            'message': exception.message,
            'explanation_type': exception.explanation_type,
            'suggestion': '生成解释信息失败，但不影响方案结果，请继续使用。',
            'recovery_action': 'ignore'
        }
    
    def _handle_configuration_error(self, exception: ConfigurationError) -> Dict:
        """
        处理配置错误
        
        Args:
            exception: 配置错误异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': exception.error_code,
            'error_type': 'configuration_error',
            'message': exception.message,
            'config_key': exception.config_key,
            'suggestion': '系统配置错误，请联系系统管理员。',
            'recovery_action': 'reset_config'
        }
    
    def _handle_generic_error(self, exception: Exception) -> Dict:
        """
        处理通用错误
        
        Args:
            exception: 通用异常
            
        Returns:
            Dict: 包含错误信息的字典
        """
        return {
            'error_code': 1000,
            'error_type': 'generic_error',
            'message': str(exception),
            'suggestion': '系统发生未知错误，请联系系统管理员。',
            'recovery_action': 'restart'
        }
    
    def format_error_message(self, error_info: Dict) -> str:
        """
        格式化错误信息为用户友好的消息
        
        Args:
            error_info: 错误信息字典
            
        Returns:
            str: 格式化的错误消息
        """
        message = f"错误: {error_info['message']}\n\n"
        message += f"建议: {error_info['suggestion']}"
        return message
    
    def get_recovery_action(self, error_info: Dict) -> str:
        """
        获取恢复操作
        
        Args:
            error_info: 错误信息字典
            
        Returns:
            str: 恢复操作
        """
        return error_info.get('recovery_action', 'restart')


# 异常处理装饰器
def exception_handler(func: Callable) -> Callable:
    """
    异常处理装饰器，用于捕获和处理函数执行过程中的异常
    
    Args:
        func: 被装饰的函数
        
    Returns:
        Callable: 包装后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # 创建异常处理器
            handler = ExceptionHandler()
            
            # 处理异常
            error_info = handler.handle_exception(e)
            
            # 记录错误信息
            logger.error(f"Function {func.__name__} failed: {error_info['message']}")
            
            # 返回错误信息
            return {
                'success': False,
                'error': error_info,
                'error_message': handler.format_error_message(error_info)
            }
    
    return wrapper


# 重试装饰器
def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0, 
          exceptions: Union[Type[Exception], Tuple[Type[Exception], ...]] = Exception) -> Callable:
    """
    重试装饰器，用于在函数执行失败时进行重试
    
    Args:
        max_attempts: 最大尝试次数
        delay: 初始延迟时间（秒）
        backoff: 延迟时间的增长因子
        exceptions: 需要捕获的异常类型
        
    Returns:
        Callable: 装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 1
            current_delay = delay
            
            while attempt <= max_attempts:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_attempts:
                        logger.error(f"Function {func.__name__} failed after {max_attempts} attempts: {str(e)}")
                        raise
                    
                    logger.warning(f"Attempt {attempt} of {max_attempts} for {func.__name__} failed: {str(e)}")
                    logger.warning(f"Retrying in {current_delay} seconds...")
                    
                    time.sleep(current_delay)
                    current_delay *= backoff
                    attempt += 1
        
        return wrapper
    
    return decorator


# 超时装饰器
def timeout(seconds: float) -> Callable:
    """
    超时装饰器，用于限制函数执行时间
    
    Args:
        seconds: 超时时间（秒）
        
    Returns:
        Callable: 装饰器函数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import signal
            
            def handler(signum, frame):
                raise TimeoutError(f"Function {func.__name__} timed out after {seconds} seconds")
            
            # 设置信号处理器
            original_handler = signal.signal(signal.SIGALRM, handler)
            signal.alarm(int(seconds))
            
            try:
                result = func(*args, **kwargs)
            finally:
                # 恢复原始信号处理器
                signal.alarm(0)
                signal.signal(signal.SIGALRM, original_handler)
            
            return result
        
        # 如果在Windows上，signal模块可能不支持SIGALRM
        if os.name == 'nt':
            logger.warning("Timeout decorator not supported on Windows")
            return func
        
        return wrapper
    
    return decorator


# 错误恢复类
class ErrorRecovery:
    """错误恢复类，负责系统错误后的恢复操作"""
    
    def __init__(self):
        """初始化错误恢复器"""
        self.recovery_actions = {
            'reload_data': self.reload_data,
            'retry_process': self.retry_process,
            'recalculate_score': self.recalculate_score,
            'adjust_constraints': self.adjust_constraints,
            'correct_input': self.correct_input,
            'contact_admin': self.contact_admin,
            'ignore': self.ignore,
            'reset_config': self.reset_config,
            'restart': self.restart
        }
        
        logger.info("ErrorRecovery initialized")
    
    def recover(self, action: str, context: Dict = None) -> Dict:
        """
        执行恢复操作
        
        Args:
            action: 恢复操作名称
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        if action in self.recovery_actions:
            return self.recovery_actions[action](context)
        else:
            logger.warning(f"Unknown recovery action: {action}")
            return {
                'success': False,
                'message': f"未知的恢复操作: {action}"
            }
    
    def reload_data(self, context: Dict = None) -> Dict:
        """
        重新加载数据
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: reload_data")
        # 实际实现中，这里应该调用数据处理模块的重新加载方法
        return {
            'success': True,
            'message': "数据已重新加载",
            'action': 'reload_data'
        }
    
    def retry_process(self, context: Dict = None) -> Dict:
        """
        重试处理
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: retry_process")
        # 实际实现中，这里应该重试之前失败的处理
        return {
            'success': True,
            'message': "处理已重试",
            'action': 'retry_process'
        }
    
    def recalculate_score(self, context: Dict = None) -> Dict:
        """
        重新计算评分
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: recalculate_score")
        # 实际实现中，这里应该重新计算评分
        return {
            'success': True,
            'message': "评分已重新计算",
            'action': 'recalculate_score'
        }
    
    def adjust_constraints(self, context: Dict = None) -> Dict:
        """
        调整约束条件
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: adjust_constraints")
        # 实际实现中，这里应该提示用户调整约束条件
        return {
            'success': True,
            'message': "请调整约束条件后重试",
            'action': 'adjust_constraints'
        }
    
    def correct_input(self, context: Dict = None) -> Dict:
        """
        修正输入
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: correct_input")
        # 实际实现中，这里应该提示用户修正输入
        field = context.get('field', '未知字段') if context else '未知字段'
        return {
            'success': True,
            'message': f"请修正输入字段: {field}",
            'action': 'correct_input',
            'field': field
        }
    
    def contact_admin(self, context: Dict = None) -> Dict:
        """
        联系管理员
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: contact_admin")
        # 实际实现中，这里应该提供管理员联系方式
        return {
            'success': False,
            'message': "请联系系统管理员: admin@relocationsystem.com",
            'action': 'contact_admin'
        }
    
    def ignore(self, context: Dict = None) -> Dict:
        """
        忽略错误
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: ignore")
        # 实际实现中，这里应该忽略错误并继续
        return {
            'success': True,
            'message': "错误已忽略，继续执行",
            'action': 'ignore'
        }
    
    def reset_config(self, context: Dict = None) -> Dict:
        """
        重置配置
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: reset_config")
        # 实际实现中，这里应该重置配置
        return {
            'success': True,
            'message': "配置已重置",
            'action': 'reset_config'
        }
    
    def restart(self, context: Dict = None) -> Dict:
        """
        重启系统
        
        Args:
            context: 恢复上下文
            
        Returns:
            Dict: 恢复结果
        """
        logger.info("Executing recovery action: restart")
        # 实际实现中，这里应该重启系统
        return {
            'success': True,
            'message': "系统将重启",
            'action': 'restart'
        }