# 端到端评估模块:综合评估检索和生成阶段的整体表现

from dataclasses import dataclass
from typing import Dict, Any, List, Set

from Q2SQLDataset import Q2SQLDataset
from RetrievalEvaluator import RetrievalEvaluator
from SQLEvaluator import SQLEvaluator

@dataclass
class EvaluationResult:
    sample_id: int
    question: str
    golden_sql: str
    generated_sql: str
    retrieval_contexts: List[str]
    
    # 检索指标
    context_relevance: float
    schema_coverage: float
    redundancy: float
    
    # 生成指标
    sql_correctness: float
    syntax_valid: bool
    field_completeness: float
    
    # 综合得分
    overall_score: float

class EndToEndEvaluator:
    def __init__(self, dataset: Q2SQLDataset, schema_dict: Dict[str, Set[str]]):
        self.dataset = dataset
        self.retrieval_evaluator = RetrievalEvaluator(schema_dict)
        self.sql_evaluator = SQLEvaluator(dataset.get_sqls())
    
    def evaluate_sample(self, sample_id: int, generated_sql: str, retrieval_contexts: List[str]) -> EvaluationResult:
        """评估单个样本"""
        sample = self.dataset.get_sample_by_id(sample_id)
        
        # 检索评估 - 使用新的综合评估方法
        retrieval_result = self.retrieval_evaluator.evaluate_comprehensive_retrieval(
            sample["question"], retrieval_contexts
        )
        context_relevance = retrieval_result["relevance"]["relevance_score"]
        schema_coverage = retrieval_result["coverage"]["coverage_score"]
        redundancy = retrieval_result["redundancy"]["redundancy_score"]
        
        # 生成评估
        sql_correctness = self.sql_evaluator.evaluate_correctness(
            generated_sql, sample["sql"]
        )
        syntax_valid = self.sql_evaluator.evaluate_syntax(generated_sql)
        field_completeness = self.sql_evaluator.evaluate_field_completeness(
            generated_sql, sample["sql"]
        )
        
        # 计算综合得分（权重可调整）
        overall_score = (
            0.2 * context_relevance +
            0.2 * schema_coverage +
            0.1 * (1 - redundancy) +  # 冗余度越低分数越高
            0.3 * sql_correctness +
            0.1 * syntax_valid +
            0.1 * field_completeness
        )
        
        return EvaluationResult(
            sample_id=sample_id,
            question=sample["question"],
            golden_sql=sample["sql"],
            generated_sql=generated_sql,
            retrieval_contexts=retrieval_contexts,
            context_relevance=context_relevance,
            schema_coverage=schema_coverage,
            redundancy=redundancy,
            sql_correctness=sql_correctness,
            syntax_valid=syntax_valid,
            field_completeness=field_completeness,
            overall_score=overall_score
        )
    
    def evaluate_all(self, results: List[Dict[str, Any]]) -> List[EvaluationResult]:
        """批量评估所有样本"""
        evaluation_results = []
        
        for result in results:
            eval_result = self.evaluate_sample(
                sample_id=result["sample_id"],
                generated_sql=result["generated_sql"],
                retrieval_contexts=result["retrieval_contexts"]
            )
            evaluation_results.append(eval_result)
        
        return evaluation_results
