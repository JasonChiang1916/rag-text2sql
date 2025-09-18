# 配置管理模块

from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional
import json

@dataclass
class EvaluationConfig:
    """评估配置类"""
    
    # 检索评估权重
    retrieval_weights: Dict[str, float] = field(default_factory=lambda: {
        "context_relevance": 0.3,
        "schema_coverage": 0.4,
        "redundancy": 0.3
    })
    
    # 生成评估权重
    generation_weights: Dict[str, float] = field(default_factory=lambda: {
        "sql_correctness": 0.5,
        "syntax_valid": 0.2,
        "field_completeness": 0.3
    })
    
    # 综合评估权重
    overall_weights: Dict[str, float] = field(default_factory=lambda: {
        "retrieval_score": 0.4,
        "generation_score": 0.6
    })
    
    # 阈值设置
    thresholds: Dict[str, float] = field(default_factory=lambda: {
        "low_score": 0.6,
        "medium_score": 0.8,
        "high_score": 0.9
    })
    
    # 数据库配置（用于SQL执行验证）
    db_config: Optional[Dict[str, str]] = field(default_factory=lambda: {
        "host": "localhost",
        "port": "3306",
        "database": "sakila",
        "user": "root",
        "password": "your_password"
    })
    
    # 评估设置
    enable_sql_execution: bool = True
    enable_performance_analysis: bool = True
    enable_error_analysis: bool = True
    save_detailed_results: bool = True
    
    # 输出设置
    output_formats: List[str] = field(default_factory=lambda: ["html"])
    report_path: str = "evaluation_report"
    
    @classmethod
    def from_json(cls, config_path: str) -> 'EvaluationConfig':
        """从JSON文件加载配置"""
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls(**data)
    
    def to_json(self, config_path: str) -> None:
        """保存配置到JSON文件"""
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(self.__dict__, f, indent=2, ensure_ascii=False)
    
    def save_default_config(self, config_path: str = "evaluation_config.json") -> None:
        """保存默认配置"""
        self.to_json(config_path)