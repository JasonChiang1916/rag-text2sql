# 数据集管理模块

import json
import random
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
from sklearn.model_selection import train_test_split
import numpy as np

class DatasetSplit(Enum):
    """数据集划分类型"""
    TRAIN = "train"
    VALIDATION = "validation"
    TEST = "test"

class SamplingStrategy(Enum):
    """采样策略"""
    RANDOM = "random"
    STRATIFIED = "stratified"
    SEQUENTIAL = "sequential"

@dataclass
class DatasetInfo:
    """数据集信息"""
    name: str
    total_samples: int
    splits: Dict[str, int]
    schema_info: Dict[str, Any]
    created_at: str
    description: str = ""

class DatasetManager:
    """数据集管理器"""
    
    def __init__(self, dataset_path: str):
        self.dataset_path = dataset_path
        self.data = self._load_data()
        self.dataset_info = None
        
    def _load_data(self) -> List[Dict[str, Any]]:
        """加载数据集"""
        with open(self.dataset_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_basic_stats(self) -> Dict[str, Any]:
        """获取基本统计信息"""
        sql_types = {}
        table_usage = {}
        complexity_scores = []
        
        for sample in self.data:
            # 分析SQL类型
            sql = sample.get("sql", "").upper().strip()
            if sql.startswith("SELECT"):
                sql_types["SELECT"] = sql_types.get("SELECT", 0) + 1
            elif sql.startswith("INSERT"):
                sql_types["INSERT"] = sql_types.get("INSERT", 0) + 1
            elif sql.startswith("UPDATE"):
                sql_types["UPDATE"] = sql_types.get("UPDATE", 0) + 1
            elif sql.startswith("DELETE"):
                sql_types["DELETE"] = sql_types.get("DELETE", 0) + 1
            
            # 分析表使用情况
            sql_lower = sample.get("sql", "").lower()
            words = sql_lower.split()
            for i, word in enumerate(words):
                if word in ["from", "insert", "update", "delete", "join"] and i + 1 < len(words):
                    table_name = words[i + 1].rstrip(";,")
                    table_usage[table_name] = table_usage.get(table_name, 0) + 1
            
            # 计算复杂度
            complexity = self._calculate_sql_complexity(sample.get("sql", ""))
            complexity_scores.append(complexity)
        
        return {
            "total_samples": len(self.data),
            "sql_types": sql_types,
            "table_usage": table_usage,
            "avg_complexity": np.mean(complexity_scores) if complexity_scores else 0,
            "complexity_distribution": {
                "simple": len([c for c in complexity_scores if c < 0.3]),
                "medium": len([c for c in complexity_scores if 0.3 <= c < 0.7]),
                "complex": len([c for c in complexity_scores if c >= 0.7])
            }
        }
    
    def _calculate_sql_complexity(self, sql: str) -> float:
        """计算SQL复杂度"""
        sql_upper = sql.upper()
        
        # 复杂度因子
        factors = {
            "joins": sql_upper.count("JOIN"),
            "subqueries": sql_upper.count("SELECT") - 1,
            "unions": sql_upper.count("UNION"),
            "aggregations": len([word for word in sql_upper.split() if word in ["COUNT", "SUM", "AVG", "MIN", "MAX"]]),
            "group_by": sql_upper.count("GROUP BY"),
            "order_by": sql_upper.count("ORDER BY"),
            "having": sql_upper.count("HAVING"),
            "where_conditions": sql_upper.count("WHERE"),
            "nested_functions": sql_upper.count("(") - sql_upper.count("CASE")  # 简单统计
        }
        
        # 归一化复杂度分数
        max_factors = {
            "joins": 5, "subqueries": 3, "unions": 2, "aggregations": 5,
            "group_by": 2, "order_by": 2, "having": 2, "where_conditions": 3, "nested_functions": 10
        }
        
        weighted_sum = sum(
            min(factors[factor] / max_factors[factor], 1.0) * weight
            for factor, weight in {
                "joins": 0.2, "subqueries": 0.15, "unions": 0.1, "aggregations": 0.1,
                "group_by": 0.1, "order_by": 0.05, "having": 0.1, "where_conditions": 0.1, "nested_functions": 0.1
            }.items()
        )
        
        return min(weighted_sum, 1.0)
    
    def split_dataset(
        self,
        train_ratio: float = 0.7,
        val_ratio: float = 0.15,
        test_ratio: float = 0.15,
        strategy: SamplingStrategy = SamplingStrategy.RANDOM,
        stratify_column: Optional[str] = None,
        shuffle: bool = True,
        random_seed: int = 42
    ) -> Tuple[List[Dict], List[Dict], List[Dict]]:
        """划分数据集"""
        
        if abs(train_ratio + val_ratio + test_ratio - 1.0) > 0.001:
            raise ValueError("划分比例之和必须等于1.0")
        
        if shuffle:
            random.seed(random_seed)
        
        # 根据策略进行采样
        if strategy == SamplingStrategy.RANDOM:
            indices = list(range(len(self.data)))
            if shuffle:
                random.shuffle(indices)
            
            train_end = int(len(indices) * train_ratio)
            val_end = int(len(indices) * (train_ratio + val_ratio))
            
            train_indices = indices[:train_end]
            val_indices = indices[train_end:val_end]
            test_indices = indices[val_end:]
            
        elif strategy == SamplingStrategy.STRATIFIED:
            if not stratify_column:
                # 默认按SQL类型分层
                stratify_labels = []
                for sample in self.data:
                    sql = sample.get("sql", "").upper().strip()
                    if sql.startswith("SELECT"):
                        stratify_labels.append("SELECT")
                    elif sql.startswith("INSERT"):
                        stratify_labels.append("INSERT")
                    elif sql.startswith("UPDATE"):
                        stratify_labels.append("UPDATE")
                    elif sql.startswith("DELETE"):
                        stratify_labels.append("DELETE")
                    else:
                        stratify_labels.append("OTHER")
            else:
                stratify_labels = [sample.get(stratify_column, "unknown") for sample in self.data]
            
            # 使用sklearn的分层划分
            train_data, temp_data, train_labels, temp_labels = train_test_split(
                self.data, stratify_labels, test_size=(val_ratio + test_ratio), 
                random_state=random_seed, stratify=stratify_labels
            )
            
            # 进一步划分验证集和测试集
            if val_ratio > 0:
                val_data, test_data = train_test_split(
                    temp_data, test_size=test_ratio/(val_ratio + test_ratio),
                    random_state=random_seed
                )
            else:
                val_data = []
                test_data = temp_data
            
            return train_data, val_data, test_data
            
        elif strategy == SamplingStrategy.SEQUENTIAL:
            total = len(self.data)
            train_end = int(total * train_ratio)
            val_end = int(total * (train_ratio + val_ratio))
            
            train_data = self.data[:train_end]
            val_data = self.data[train_end:val_end]
            test_data = self.data[val_end:]
            
            return train_data, val_data, test_data
        
        # 转换为数据
        train_data = [self.data[i] for i in train_indices]
        val_data = [self.data[i] for i in val_indices]
        test_data = [self.data[i] for i in test_indices]
        
        return train_data, val_data, test_data
    
    def save_splits(
        self,
        train_data: List[Dict],
        val_data: List[Dict],
        test_data: List[Dict],
        output_dir: str = "dataset_splits"
    ) -> Dict[str, str]:
        """保存划分后的数据集"""
        import os
        
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存训练集
        train_path = os.path.join(output_dir, "train.json")
        with open(train_path, 'w', encoding='utf-8') as f:
            json.dump(train_data, f, indent=2, ensure_ascii=False)
        
        # 保存验证集
        val_path = os.path.join(output_dir, "validation.json")
        with open(val_path, 'w', encoding='utf-8') as f:
            json.dump(val_data, f, indent=2, ensure_ascii=False)
        
        # 保存测试集
        test_path = os.path.join(output_dir, "test.json")
        with open(test_path, 'w', encoding='utf-8') as f:
            json.dump(test_data, f, indent=2, ensure_ascii=False)
        
        # 保存数据集信息
        info = {
            "dataset_name": os.path.basename(self.dataset_path),
            "total_samples": len(self.data),
            "splits": {
                "train": len(train_data),
                "validation": len(val_data),
                "test": len(test_data)
            },
            "split_ratios": {
                "train": len(train_data) / len(self.data),
                "validation": len(val_data) / len(self.data),
                "test": len(test_data) / len(self.data)
            },
            "basic_stats": self.get_basic_stats()
        }
        
        info_path = os.path.join(output_dir, "dataset_info.json")
        with open(info_path, 'w', encoding='utf-8') as f:
            json.dump(info, f, indent=2, ensure_ascii=False)
        
        return {
            "train": train_path,
            "validation": val_path,
            "test": test_path,
            "info": info_path
        }
    
    def create_subset(
        self,
        size: int,
        strategy: SamplingStrategy = SamplingStrategy.RANDOM,
        stratify_column: Optional[str] = None,
        random_seed: int = 42
    ) -> List[Dict[str, Any]]:
        """创建子集"""
        if size > len(self.data):
            raise ValueError(f"子集大小({size})不能大于数据集大小({len(self.data)})")
        
        if strategy == SamplingStrategy.RANDOM:
            return random.sample(self.data, size)
        
        elif strategy == SamplingStrategy.STRATIFIED:
            if not stratify_column:
                # 按SQL类型分层
                groups = {"SELECT": [], "INSERT": [], "UPDATE": [], "DELETE": [], "OTHER": []}
                for sample in self.data:
                    sql = sample.get("sql", "").upper().strip()
                    if sql.startswith("SELECT"):
                        groups["SELECT"].append(sample)
                    elif sql.startswith("INSERT"):
                        groups["INSERT"].append(sample)
                    elif sql.startswith("UPDATE"):
                        groups["UPDATE"].append(sample)
                    elif sql.startswith("DELETE"):
                        groups["DELETE"].append(sample)
                    else:
                        groups["OTHER"].append(sample)
            else:
                # 按指定列分层
                groups = {}
                for sample in self.data:
                    key = sample.get(stratify_column, "unknown")
                    if key not in groups:
                        groups[key] = []
                    groups[key].append(sample)
            
            # 按比例采样
            subset = []
            for group_name, group_data in groups.items():
                group_size = int(len(group_data) * size / len(self.data))
                subset.extend(random.sample(group_data, min(group_size, len(group_data))))
            
            # 如果采样不足，随机补充
            while len(subset) < size:
                remaining = [s for s in self.data if s not in subset]
                if remaining:
                    subset.append(random.choice(remaining))
                else:
                    break
            
            return subset[:size]
        
        else:  # SEQUENTIAL
            return self.data[:size]
    
    def analyze_splits(
        self,
        train_data: List[Dict],
        val_data: List[Dict],
        test_data: List[Dict]
    ) -> Dict[str, Any]:
        """分析划分结果"""
        def analyze_split(split_data, split_name):
            sql_types = {}
            table_usage = {}
            complexity_scores = []
            
            for sample in split_data:
                sql = sample.get("sql", "").upper().strip()
                if sql.startswith("SELECT"):
                    sql_types["SELECT"] = sql_types.get("SELECT", 0) + 1
                elif sql.startswith("INSERT"):
                    sql_types["INSERT"] = sql_types.get("INSERT", 0) + 1
                elif sql.startswith("UPDATE"):
                    sql_types["UPDATE"] = sql_types.get("UPDATE", 0) + 1
                elif sql.startswith("DELETE"):
                    sql_types["DELETE"] = sql_types.get("DELETE", 0) + 1
                
                complexity = self._calculate_sql_complexity(sample.get("sql", ""))
                complexity_scores.append(complexity)
            
            return {
                "size": len(split_data),
                "sql_types": sql_types,
                "avg_complexity": np.mean(complexity_scores) if complexity_scores else 0,
                "complexity_std": np.std(complexity_scores) if complexity_scores else 0
            }
        
        return {
            "train": analyze_split(train_data, "train"),
            "validation": analyze_split(val_data, "validation"),
            "test": analyze_split(test_data, "test"),
            "split_comparison": {
                "train_ratio": len(train_data) / len(self.data),
                "validation_ratio": len(val_data) / len(self.data),
                "test_ratio": len(test_data) / len(self.data)
            }
        }
    
    def cross_validation_splits(
        self,
        n_folds: int = 5,
        shuffle: bool = True,
        random_seed: int = 42
    ) -> List[Tuple[List[Dict], List[Dict]]]:
        """创建交叉验证划分"""
        if n_folds < 2:
            raise ValueError("交叉验证折数必须大于等于2")
        
        if shuffle:
            random.seed(random_seed)
            indices = list(range(len(self.data)))
            random.shuffle(indices)
        else:
            indices = list(range(len(self.data)))
        
        fold_size = len(indices) // n_folds
        folds = []
        
        for i in range(n_folds):
            start = i * fold_size
            end = (i + 1) * fold_size if i < n_folds - 1 else len(indices)
            
            test_indices = indices[start:end]
            train_indices = indices[:start] + indices[end:]
            
            train_data = [self.data[idx] for idx in train_indices]
            test_data = [self.data[idx] for idx in test_indices]
            
            folds.append((train_data, test_data))
        
        return folds