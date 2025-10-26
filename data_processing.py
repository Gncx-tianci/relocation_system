"""
数据处理模块（Relocation System）

作用：
- 统一读取与写入各类表格数据（CSV、Excel）。
- 执行数据校验、缺失值处理、类型转换与标准化。
- 支持特征工程与可配置的权重/评分计算。
- 对外提供清晰的函数接口，便于其他子系统调用。
- 内置日志记录与错误捕获，便于排查与审计。

"""

import os
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Tuple, Optional, Union
from path_config import root_path
from logging_config import get_logger

# 统一日志
logger = get_logger('data_processing')

class DataProcessor:
    """数据处理类，负责数据读取、标准化和权重计算"""
    
    def __init__(self, data_file_path: str = None):
        """
        初始化数据处理器
        
        Args:
            data_file_path: 数据文件路径，默认为None，使用默认路径
        """
        self.data_file_path = data_file_path or root_path('data1', '附件一：老城街区地块信息处理后.xlsx')
        self.data = None
        self.has_residents_data = None
        self.no_residents_data = None
        self.has_residents_weights = None
        self.no_residents_weights = None
        
        # 定义采光等级映射
        self.light_level = {'南': 3, '北': 3, '东': 2, '西': 1}
        
        logger.info(f"DataProcessor initialized with data file: {self.data_file_path}")
    
    def load_data(self) -> bool:
        """
        加载数据文件
        
        Returns:
            bool: 是否成功加载数据
        """
        try:
            if not os.path.exists(self.data_file_path):
                logger.error(f"Data file not found: {self.data_file_path}")
                return False
            
            self.data = pd.read_excel(self.data_file_path)
            logger.info(f"Data loaded successfully with {len(self.data)} records")
            return True
        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
            return False
    
    def split_data(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        将数据分为有住户和无住户两部分
        
        Returns:
            Tuple[pd.DataFrame, pd.DataFrame]: 有住户数据和无住户数据
        """
        if self.data is None:
            success = self.load_data()
            if not success:
                logger.error("Failed to split data: data not loaded")
                return None, None
        
        try:
            self.has_residents_data = self.data[self.data['是否有住户'] == 1].copy()
            self.no_residents_data = self.data[self.data['是否有住户'] == 0].copy()
            
            logger.info(f"Data split: {len(self.has_residents_data)} records with residents, "
                       f"{len(self.no_residents_data)} records without residents")
            
            return self.has_residents_data, self.no_residents_data
        except Exception as e:
            logger.error(f"Error splitting data: {str(e)}")
            return None, None
    
    def calculate_far(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算容积率
        
        Args:
            df: 输入数据框
            
        Returns:
            pd.DataFrame: 添加了容积率的数据框
        """
        try:
            # 复制数据，确保是对副本进行操作
            df = df.copy()
            df['容积率'] = df['地块面积'] / df['院落面积']
            logger.info("Calculated FAR (容积率) successfully")
            return df
        except Exception as e:
            logger.error(f"Error calculating FAR: {str(e)}")
            return df
    
    def standardize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化数据
        
        Args:
            df: 输入数据框
            
        Returns:
            pd.DataFrame: 标准化后的数据框
        """
        try:
            def direction_to_score(direction):
                return self.light_level.get(direction, np.nan)
            
            # 复制数据，确保是对副本进行操作
            df = df.copy()
            df['地块方向评分'] = df['地块方位'].apply(direction_to_score)
            
            # 修改为对容积率进行标准化，排除是否临街列
            cols_to_standardize = ['地块面积', '容积率', '地块方向评分']
            
            for col in cols_to_standardize:
                min_val = df[col].min()
                max_val = df[col].max()
                if max_val > min_val:  # 避免除以零
                    df[col + '_标准化'] = (df[col] - min_val) / (max_val - min_val)
                else:
                    df[col + '_标准化'] = 0
                    logger.warning(f"Column {col} has equal min and max values, standardized to 0")
            
            df = df.drop(columns=['地块方向评分'], errors='ignore')
            logger.info("Data standardized successfully")
            return df
        except Exception as e:
            logger.error(f"Error standardizing data: {str(e)}")
            return df
    
    def entropy_weight_method(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        使用熵权法计算指标权重
        
        Args:
            df: 输入数据框
            
        Returns:
            pd.DataFrame: 权重结果数据框
        """
        try:
            # 提取标准化后的列
            standardized_cols = [col for col in df.columns if col.endswith('_标准化')]
            # 加入是否临街列
            if '是否临街' in df.columns:
                standardized_cols.append('是否临街')
            
            data = df[standardized_cols].values
            
            # 检查是否存在全零列
            zero_cols = np.where(data.sum(axis=0) == 0)[0]
            if len(zero_cols) > 0:
                logger.warning(f"Warning: The following columns are all zeros and will be removed: "
                              f"{[standardized_cols[i] for i in zero_cols]}")
                data = np.delete(data, zero_cols, axis=1)
                standardized_cols = [col for i, col in enumerate(standardized_cols) if i not in zero_cols]
            
            # 计算每个指标的概率
            p = data / (data.sum(axis=0) + 1e-10)  # 添加小值避免除以零
            
            # 计算每个指标的熵值
            entropy = -np.sum(p * np.log(p + 1e-10), axis=0) / np.log(data.shape[0] + 1e-10)
            
            # 计算每个指标的差异系数
            diff_coef = 1 - entropy
            
            # 计算每个指标的权重
            weights = diff_coef / (diff_coef.sum() + 1e-10)
            
            # 将权重保存为DataFrame
            weight_df = pd.DataFrame({'指标': standardized_cols, '权重': weights})
            logger.info("Entropy weight method completed successfully")
            return weight_df
        except Exception as e:
            logger.error(f"Error in entropy weight method: {str(e)}")
            # 返回一个空的DataFrame，避免程序崩溃
            return pd.DataFrame(columns=['指标', '权重'])
    
    def process_data(self, save_results: bool = True) -> Dict[str, Union[pd.DataFrame, Dict]]:
        """
        处理数据的主函数，包括加载、分割、计算容积率、标准化和计算权重
        
        Args:
            save_results: 是否保存结果到文件
            
        Returns:
            Dict: 包含处理后的数据和权重
        """
        try:
            # 加载数据
            success = self.load_data()
            if not success:
                return {}
            
            # 分割数据
            self.has_residents_data, self.no_residents_data = self.split_data()
            
            # 计算容积率
            self.has_residents_data = self.calculate_far(self.has_residents_data)
            self.no_residents_data = self.calculate_far(self.no_residents_data)
            
            # 标准化数据
            self.has_residents_data = self.standardize_data(self.has_residents_data)
            self.no_residents_data = self.standardize_data(self.no_residents_data)
            
            # 计算权重
            self.has_residents_weights = self.entropy_weight_method(self.has_residents_data)
            self.no_residents_weights = self.entropy_weight_method(self.no_residents_data)
            
            # 保存结果
            if save_results:
                self._save_results()
            
            # 返回处理结果
            return {
                'has_residents_data': self.has_residents_data,
                'no_residents_data': self.no_residents_data,
                'has_residents_weights': self.has_residents_weights,
                'no_residents_weights': self.no_residents_weights,
                'has_residents_weights_dict': self.has_residents_weights.set_index('指标')['权重'].to_dict(),
                'no_residents_weights_dict': self.no_residents_weights.set_index('指标')['权重'].to_dict()
            }
        except Exception as e:
            logger.error(f"数据处理失败: {str(e)}")
            return None

# 删除测试代码，仅保留核心功能
    def _save_results(self) -> None:
        """保存处理结果到文件"""
        try:
            output_dir = os.path.dirname(self.data_file_path)
            
            # 保存数据处理结果
            self.has_residents_data.to_excel(os.path.join(output_dir, '有住户数据集处理结果.xlsx'), index=False)
            self.no_residents_data.to_excel(os.path.join(output_dir, '无住户数据集处理结果.xlsx'), index=False)
            
            # 保存权重结果
            self.has_residents_weights.to_excel(os.path.join(output_dir, '有住户数据集权重结果.xlsx'), index=False)
            self.no_residents_weights.to_excel(os.path.join(output_dir, '无住户数据集权重结果.xlsx'), index=False)
            
            logger.info("Results saved successfully")
        except Exception as e:
            logger.error(f"Error saving results: {str(e)}")
    
    def get_plot_by_id(self, plot_id: int, has_residents: bool = True) -> Optional[pd.Series]:
        """
        根据地块ID获取地块信息
        
        Args:
            plot_id: 地块ID
            has_residents: 是否有住户
            
        Returns:
            Optional[pd.Series]: 地块信息，如果未找到则返回None
        """
        try:
            # 确保数据已加载
            if self.has_residents_data is None or self.no_residents_data is None:
                self.process_data(save_results=False)
            
            # 获取正确的地块ID列名
            df = self.has_residents_data if has_residents else self.no_residents_data
            plot_id_column = [col for col in df.columns if '地块' in col and 'ID' in col]
            
            if not plot_id_column:
                logger.error("Plot ID column not found in the data")
                return None
            
            plot_id_column = plot_id_column[0]
            plot_info = df[df[plot_id_column] == plot_id]
            
            if len(plot_info) == 0:
                logger.warning(f"Plot ID {plot_id} not found in {'occupied' if has_residents else 'unoccupied'} data")
                return None
            
            return plot_info.iloc[0]
        except Exception as e:
            logger.error(f"Error getting plot by ID: {str(e)}")
            return None
    
    def get_light_level(self, direction: str) -> int:
        """
        获取方位对应的采光等级
        
        Args:
            direction: 方位
            
        Returns:
            int: 采光等级
        """
        return self.light_level.get(direction, 0)