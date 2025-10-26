"""
搬迁方案软件系统 - 性能优化模块 - 负责系统性能优化

本模块实现了性能优化功能，包括数据缓存、并行计算和资源管理。
"""

import os
import time
import pickle
import hashlib
import logging
from logging_config import get_logger
import functools
import threading
import multiprocessing
from typing import Dict, List, Callable, Any, Optional, Union, Tuple
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import pandas as pd
import numpy as np

# 统一日志
logger = get_logger('performance_optimizer')

class PerformanceMonitor:
    """性能监控类，负责监控和记录系统性能"""
    
    def __init__(self):
        """初始化性能监控器"""
        self.metrics = {}
        self.start_times = {}
        
        logger.info("PerformanceMonitor initialized")
    
    def start_timer(self, name: str) -> None:
        """
        开始计时
        
        Args:
            name: 计时器名称
        """
        self.start_times[name] = time.time()
    
    def stop_timer(self, name: str) -> float:
        """
        停止计时并记录耗时
        
        Args:
            name: 计时器名称
            
        Returns:
            float: 耗时（秒）
        """
        if name not in self.start_times:
            logger.warning(f"Timer {name} not started")
            return 0.0
        
        elapsed = time.time() - self.start_times[name]
        
        if name not in self.metrics:
            self.metrics[name] = {
                'count': 0,
                'total_time': 0.0,
                'min_time': float('inf'),
                'max_time': 0.0
            }
        
        self.metrics[name]['count'] += 1
        self.metrics[name]['total_time'] += elapsed
        self.metrics[name]['min_time'] = min(self.metrics[name]['min_time'], elapsed)
        self.metrics[name]['max_time'] = max(self.metrics[name]['max_time'], elapsed)
        
        logger.debug(f"Timer {name} stopped: {elapsed:.6f} seconds")
        return elapsed
    
    def get_metrics(self) -> Dict:
        """
        获取性能指标
        
        Returns:
            Dict: 性能指标字典
        """
        result = {}
        
        for name, data in self.metrics.items():
            result[name] = {
                'count': data['count'],
                'total_time': data['total_time'],
                'avg_time': data['total_time'] / data['count'] if data['count'] > 0 else 0,
                'min_time': data['min_time'] if data['min_time'] != float('inf') else 0,
                'max_time': data['max_time']
            }
        
        return result
    
    def reset_metrics(self) -> None:
        """重置性能指标"""
        self.metrics = {}
        self.start_times = {}
        
        logger.info("Performance metrics reset")
    
    def print_metrics(self) -> None:
        """打印性能指标"""
        metrics = self.get_metrics()
        
        logger.info("\n=== Performance Metrics ===")
        for name, data in metrics.items():
            logger.info(f"{name}:")
            logger.info(f"  Count: {data['count']}")
            logger.info(f"  Total Time: {data['total_time']:.6f} seconds")
            logger.info(f"  Average Time: {data['avg_time']:.6f} seconds")
            logger.info(f"  Min Time: {data['min_time']:.6f} seconds")
            logger.info(f"  Max Time: {data['max_time']:.6f} seconds")
            logger.info("")


class DataCache:
    """数据缓存类，负责缓存计算结果以提高性能"""
    
    def __init__(self, cache_dir: str = None, max_size: int = 100, ttl: int = 3600):
        """
        初始化数据缓存
        
        Args:
            cache_dir: 缓存目录，如果为None则使用默认目录
            max_size: 最大缓存条目数
            ttl: 缓存生存时间（秒）
        """
        self.cache_dir = cache_dir or os.path.join(os.path.dirname(os.path.dirname(__file__)), 'cache')
        os.makedirs(self.cache_dir, exist_ok=True)
        
        self.max_size = max_size
        self.ttl = ttl
        self.cache = {}
        self.access_times = {}
        self.lock = threading.RLock()
        
        # 加载现有缓存
        self._load_cache()
        
        logger.info(f"DataCache initialized with max_size={max_size}, ttl={ttl}")
    
    def _load_cache(self) -> None:
        """加载现有缓存文件"""
        try:
            cache_files = [f for f in os.listdir(self.cache_dir) if f.endswith('.cache')]
            
            for cache_file in cache_files[:self.max_size]:
                try:
                    file_path = os.path.join(self.cache_dir, cache_file)
                    key = cache_file[:-6]  # 去掉 .cache 后缀
                    
                    # 检查文件是否过期
                    if time.time() - os.path.getmtime(file_path) > self.ttl:
                        os.remove(file_path)
                        continue
                    
                    # 不立即加载内容，而是在需要时才加载
                    self.cache[key] = None
                    self.access_times[key] = os.path.getmtime(file_path)
                except Exception as e:
                    logger.warning(f"Failed to load cache file {cache_file}: {str(e)}")
            
            logger.info(f"Loaded {len(self.cache)} cache entries")
        except Exception as e:
            logger.error(f"Error loading cache: {str(e)}")
    
    def _generate_key(self, *args, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            str: 缓存键
        """
        # 将参数转换为字符串
        key_parts = [str(arg) for arg in args]
        key_parts.extend([f"{k}={v}" for k, v in sorted(kwargs.items())])
        key_str = "|".join(key_parts)
        
        # 使用MD5哈希生成键
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, key: str) -> Any:
        """
        获取缓存数据
        
        Args:
            key: 缓存键
            
        Returns:
            Any: 缓存数据，如果不存在则返回None
        """
        with self.lock:
            if key not in self.cache:
                return None
            
            # 检查缓存是否过期
            if key in self.access_times and time.time() - self.access_times[key] > self.ttl:
                self._remove(key)
                return None
            
            # 如果缓存项是None，从文件加载
            if self.cache[key] is None:
                try:
                    file_path = os.path.join(self.cache_dir, f"{key}.cache")
                    with open(file_path, 'rb') as f:
                        self.cache[key] = pickle.load(f)
                except Exception as e:
                    logger.warning(f"Failed to load cache for key {key}: {str(e)}")
                    self._remove(key)
                    return None
            
            # 更新访问时间
            self.access_times[key] = time.time()
            
            return self.cache[key]
    
    def set(self, key: str, value: Any) -> None:
        """
        设置缓存数据
        
        Args:
            key: 缓存键
            value: 缓存数据
        """
        with self.lock:
            # 如果缓存已满，移除最久未访问的项
            if len(self.cache) >= self.max_size and key not in self.cache:
                self._evict()
            
            # 保存到内存缓存
            self.cache[key] = value
            self.access_times[key] = time.time()
            
            # 保存到文件
            try:
                file_path = os.path.join(self.cache_dir, f"{key}.cache")
                with open(file_path, 'wb') as f:
                    pickle.dump(value, f)
            except Exception as e:
                logger.warning(f"Failed to save cache for key {key}: {str(e)}")
    
    def _remove(self, key: str) -> None:
        """
        移除缓存项
        
        Args:
            key: 缓存键
        """
        if key in self.cache:
            del self.cache[key]
        
        if key in self.access_times:
            del self.access_times[key]
        
        # 删除缓存文件
        try:
            file_path = os.path.join(self.cache_dir, f"{key}.cache")
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            logger.warning(f"Failed to remove cache file for key {key}: {str(e)}")
    
    def _evict(self) -> None:
        """移除最久未访问的缓存项"""
        if not self.access_times:
            return
        
        # 找到最久未访问的键
        oldest_key = min(self.access_times.items(), key=lambda x: x[1])[0]
        self._remove(oldest_key)
    
    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            # 清空内存缓存
            self.cache = {}
            self.access_times = {}
            
            # 删除缓存文件
            try:
                cache_files = [f for f in os.listdir(self.cache_dir) if f.endswith('.cache')]
                for cache_file in cache_files:
                    os.remove(os.path.join(self.cache_dir, cache_file))
            except Exception as e:
                logger.error(f"Error clearing cache: {str(e)}")
            
            logger.info("Cache cleared")


class ParallelComputing:
    """并行计算类，负责并行处理任务以提高性能"""
    
    def __init__(self, max_workers: int = None):
        """
        初始化并行计算器
        
        Args:
            max_workers: 最大工作线程数，如果为None则使用CPU核心数
        """
        self.max_workers = max_workers or multiprocessing.cpu_count()
        
        logger.info(f"ParallelComputing initialized with max_workers={self.max_workers}")
    
    def parallel_map(self, func: Callable, items: List, use_processes: bool = False) -> List:
        """
        并行映射函数到列表项
        
        Args:
            func: 要应用的函数
            items: 输入列表
            use_processes: 是否使用进程而不是线程
            
        Returns:
            List: 结果列表
        """
        executor_class = ProcessPoolExecutor if use_processes else ThreadPoolExecutor
        
        with executor_class(max_workers=self.max_workers) as executor:
            results = list(executor.map(func, items))
        
        return results
    
    def parallel_apply_df(self, df: pd.DataFrame, func: Callable, column: str, use_processes: bool = False) -> pd.Series:
        """
        并行应用函数到DataFrame列
        
        Args:
            df: 输入DataFrame
            func: 要应用的函数
            column: 列名
            use_processes: 是否使用进程而不是线程
            
        Returns:
            pd.Series: 结果Series
        """
        items = df[column].tolist()
        results = self.parallel_map(func, items, use_processes)
        return pd.Series(results, index=df.index)
    
    def chunked_processing(self, func: Callable, items: List, chunk_size: int = 100) -> List:
        """
        分块处理大列表
        
        Args:
            func: 要应用的函数
            items: 输入列表
            chunk_size: 块大小
            
        Returns:
            List: 结果列表
        """
        results = []
        
        # 分块处理
        for i in range(0, len(items), chunk_size):
            chunk = items[i:i + chunk_size]
            chunk_results = self.parallel_map(func, chunk)
            results.extend(chunk_results)
        
        return results


class ResourceManager:
    """资源管理类，负责管理系统资源使用"""
    
    def __init__(self):
        """初始化资源管理器"""
        self.memory_threshold = 0.8  # 内存使用阈值（80%）
        self.cpu_threshold = 0.9  # CPU使用阈值（90%）
        
        logger.info("ResourceManager initialized")
    
    def get_memory_usage(self) -> float:
        """
        获取内存使用率
        
        Returns:
            float: 内存使用率（0-1）
        """
        try:
            import psutil
            return psutil.virtual_memory().percent / 100.0
        except ImportError:
            logger.warning("psutil not installed, cannot get memory usage")
            return 0.0
    
    def get_cpu_usage(self) -> float:
        """
        获取CPU使用率
        
        Returns:
            float: CPU使用率（0-1）
        """
        try:
            import psutil
            return psutil.cpu_percent(interval=0.1) / 100.0
        except ImportError:
            logger.warning("psutil not installed, cannot get CPU usage")
            return 0.0
    
    def is_resource_available(self) -> bool:
        """
        检查资源是否可用
        
        Returns:
            bool: 资源是否可用
        """
        memory_usage = self.get_memory_usage()
        cpu_usage = self.get_cpu_usage()
        
        return memory_usage < self.memory_threshold and cpu_usage < self.cpu_threshold
    
    def optimize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        优化DataFrame内存使用
        
        Args:
            df: 输入DataFrame
            
        Returns:
            pd.DataFrame: 优化后的DataFrame
        """
        result = df.copy()
        
        # 优化数值列
        for col in result.select_dtypes(include=['int']).columns:
            # 检查列的最大值和最小值
            col_min = result[col].min()
            col_max = result[col].max()
            
            # 根据值范围选择最小的整数类型
            if col_min >= 0:
                if col_max < 256:
                    result[col] = result[col].astype(np.uint8)
                elif col_max < 65536:
                    result[col] = result[col].astype(np.uint16)
                elif col_max < 4294967296:
                    result[col] = result[col].astype(np.uint32)
            else:
                if col_min > -128 and col_max < 128:
                    result[col] = result[col].astype(np.int8)
                elif col_min > -32768 and col_max < 32768:
                    result[col] = result[col].astype(np.int16)
                elif col_min > -2147483648 and col_max < 2147483648:
                    result[col] = result[col].astype(np.int32)
        
        # 优化浮点列
        for col in result.select_dtypes(include=['float']).columns:
            result[col] = result[col].astype(np.float32)
        
        # 优化对象列（主要是字符串）
        for col in result.select_dtypes(include=['object']).columns:
            # 如果列中的唯一值较少，使用类别类型
            if result[col].nunique() / len(result) < 0.5:  # 如果唯一值比例小于50%
                result[col] = result[col].astype('category')
        
        return result


# 性能优化装饰器
def cache_result(ttl: int = 3600, max_size: int = 100):
    """
    缓存函数结果的装饰器
    
    Args:
        ttl: 缓存生存时间（秒）
        max_size: 最大缓存条目数
        
    Returns:
        Callable: 装饰器函数
    """
    cache = DataCache(max_size=max_size, ttl=ttl)
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = cache._generate_key(func.__name__, *args, **kwargs)
            
            # 尝试从缓存获取结果
            result = cache.get(cache_key)
            if result is not None:
                logger.debug(f"Cache hit for {func.__name__}")
                return result
            
            # 缓存未命中，执行函数
            logger.debug(f"Cache miss for {func.__name__}")
            result = func(*args, **kwargs)
            
            # 缓存结果
            cache.set(cache_key, result)
            
            return result
        
        return wrapper
    
    return decorator


def measure_time(func: Callable) -> Callable:
    """
    测量函数执行时间的装饰器
    
    Args:
        func: 被装饰的函数
        
    Returns:
        Callable: 包装后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        elapsed_time = time.time() - start_time
        
        logger.info(f"Function {func.__name__} took {elapsed_time:.6f} seconds to execute")
        
        return result
    
    return wrapper


def optimize_memory(func: Callable) -> Callable:
    """
    优化内存使用的装饰器
    
    Args:
        func: 被装饰的函数
        
    Returns:
        Callable: 包装后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # 执行函数
        result = func(*args, **kwargs)
        
        # 如果结果是DataFrame，优化内存使用
        if isinstance(result, pd.DataFrame):
            resource_manager = ResourceManager()
            result = resource_manager.optimize_dataframe(result)
        
        return result
    
    return wrapper


class PerformanceOptimizer:
    """性能优化器，集成各种性能优化功能"""
    
    def __init__(self):
        """初始化性能优化器"""
        self.monitor = PerformanceMonitor()
        self.cache = DataCache()
        self.parallel = ParallelComputing()
        self.resource_manager = ResourceManager()
        
        logger.info("PerformanceOptimizer initialized")
    
    def optimize_dataframe_operations(self, df: pd.DataFrame, operations: List[Tuple[str, Callable, List, Dict]]) -> pd.DataFrame:
        """
        优化DataFrame操作
        
        Args:
            df: 输入DataFrame
            operations: 操作列表，每个操作是一个元组 (name, func, args, kwargs)
            
        Returns:
            pd.DataFrame: 处理后的DataFrame
        """
        result = df.copy()
        
        for name, func, args, kwargs in operations:
            self.monitor.start_timer(name)
            
            # 生成缓存键
            cache_key = self.cache._generate_key(name, *args, **kwargs)
            
            # 尝试从缓存获取结果
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                result = cached_result
            else:
                # 执行操作
                result = func(result, *args, **kwargs)
                
                # 缓存结果
                self.cache.set(cache_key, result)
            
            self.monitor.stop_timer(name)
        
        # 优化内存使用
        result = self.resource_manager.optimize_dataframe(result)
        
        return result
    
    def parallel_process_plots(self, func: Callable, plots: List[pd.Series], use_processes: bool = False) -> List:
        """
        并行处理地块
        
        Args:
            func: 要应用的函数
            plots: 地块列表
            use_processes: 是否使用进程而不是线程
            
        Returns:
            List: 结果列表
        """
        self.monitor.start_timer("parallel_process_plots")
        
        # 检查资源是否可用
        if not self.resource_manager.is_resource_available():
            logger.warning("Resources are limited, using sequential processing")
            results = [func(plot) for plot in plots]
        else:
            # 使用并行计算
            results = self.parallel.parallel_map(func, plots, use_processes)
        
        self.monitor.stop_timer("parallel_process_plots")
        
        return results
    
    def get_performance_report(self) -> str:
        """
        获取性能报告
        
        Returns:
            str: 性能报告
        """
        metrics = self.monitor.get_metrics()
        
        report = "=== Performance Report ===\n\n"
        
        # 添加计时器指标
        report += "Timing Metrics:\n"
        for name, data in metrics.items():
            report += f"  {name}:\n"
            report += f"    Count: {data['count']}\n"
            report += f"    Total Time: {data['total_time']:.6f} seconds\n"
            report += f"    Average Time: {data['avg_time']:.6f} seconds\n"
            report += f"    Min Time: {data['min_time']:.6f} seconds\n"
            report += f"    Max Time: {data['max_time']:.6f} seconds\n\n"
        
        # 添加资源使用情况
        report += "Resource Usage:\n"
        report += f"  Memory Usage: {self.resource_manager.get_memory_usage() * 100:.2f}%\n"
        report += f"  CPU Usage: {self.resource_manager.get_cpu_usage() * 100:.2f}%\n\n"
        
        # 添加缓存统计
        report += "Cache Statistics:\n"
        report += f"  Cache Size: {len(self.cache.cache)} items\n"
        report += f"  Max Cache Size: {self.cache.max_size} items\n"
        report += f"  Cache TTL: {self.cache.ttl} seconds\n\n"
        
        # 添加并行计算统计
        report += "Parallel Computing:\n"
        report += f"  Max Workers: {self.parallel.max_workers}\n"
        
        return report