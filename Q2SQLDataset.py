# 数据预处理模块:加载和解析原始数据集，构建评估所需的参照体系。

import json
from typing import List, Dict, Any

class Q2SQLDataset:
    def __init__(self, dataset_path: str):
        self.dataset_path = dataset_path
        self.data = self._load_data()
    
    def _load_data(self) -> List[Dict[str, Any]]:
        with open(self.dataset_path, 'r') as f:
            return json.load(f)
    
    def get_samples(self) -> List[Dict[str, Any]]:
        """获取所有样本"""
        return self.data
    
    def get_sample_by_id(self, sample_id: int) -> Dict[str, Any]:
        """根据ID获取样本"""
        return self.data[sample_id]
    
    def get_questions(self) -> List[str]:
        """获取所有问题"""
        return [item["question"] for item in self.data]
    
    def get_sqls(self) -> List[str]:
        """获取所有SQL语句"""
        return [item["sql"] for item in self.data]
