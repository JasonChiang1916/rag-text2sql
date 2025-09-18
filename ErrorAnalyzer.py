# 错误分析模块

from typing import Dict, Any, List, Set
from dataclasses import dataclass
from enum import Enum
import json

class ErrorType(Enum):
    """错误类型枚举"""
    # 检索错误
    RETRIEVAL_NO_CONTEXT = "retrieval_no_context"
    RETRIEVAL_IRRELEVANT = "retrieval_irrelevant"
    RETRIEVAL_INCOMPLETE = "retrieval_incomplete"
    RETRIEVAL_REDUNDANT = "retrieval_redundant"
    
    # SQL语法错误
    SYNTAX_ERROR = "syntax_error"
    SQL_STRUCTURE_ERROR = "sql_structure_error"
    
    # SQL语义错误
    SEMANTIC_WRONG_TABLE = "semantic_wrong_table"
    SEMANTIC_WRONG_COLUMN = "semantic_wrong_column"
    SEMANTIC_WRONG_CONDITION = "semantic_wrong_condition"
    SEMANTIC_WRONG_JOIN = "semantic_wrong_join"
    
    # 执行错误
    EXECUTION_RUNTIME_ERROR = "execution_runtime_error"
    EXECUTION_TIMEOUT = "execution_timeout"
    EXECUTION_PERMISSION_ERROR = "execution_permission_error"
    
    # 逻辑错误
    LOGIC_WRONG_RESULT = "logic_wrong_result"
    LOGIC_INCOMPLETE_RESULT = "logic_incomplete_result"
    LOGIC_EXTRA_RESULT = "logic_extra_result"

@dataclass
class ErrorAnalysis:
    """错误分析结果"""
    error_type: ErrorType
    error_message: str
    severity: str  # low, medium, high, critical
    confidence: float  # 0-1
    suggestions: List[str]
    context: Dict[str, Any]

class ErrorAnalyzer:
    """错误分析器"""
    
    def __init__(self, schema_dict: Dict[str, Set[str]]):
        self.schema_dict = schema_dict
        self.error_patterns = self._initialize_error_patterns()
    
    def _initialize_error_patterns(self) -> Dict[ErrorType, Dict[str, Any]]:
        """初始化错误模式"""
        return {
            ErrorType.RETRIEVAL_NO_CONTEXT: {
                "keywords": ["no context", "empty context"],
                "suggestions": [
                    "检查检索系统是否正常工作",
                    "增加检索的文档范围",
                    "优化检索查询的关键词"
                ]
            },
            ErrorType.SYNTAX_ERROR: {
                "patterns": [r"syntax error", r"parse error", r"unexpected"],
                "suggestions": [
                    "检查SQL语法规则",
                    "使用SQL解析器验证语法",
                    "参考标准SQL语法手册"
                ]
            },
            ErrorType.SEMANTIC_WRONG_TABLE: {
                "patterns": [r"relation.*does not exist", r"table.*not found"],
                "suggestions": [
                    "验证表名拼写",
                    "检查表是否存在于数据库中",
                    "确认用户是否有访问权限"
                ]
            },
            ErrorType.SEMANTIC_WRONG_COLUMN: {
                "patterns": [r"column.*does not exist", r"column.*not found"],
                "suggestions": [
                    "验证字段名拼写",
                    "检查字段是否存在于表中",
                    "确认字段名的命名规范"
                ]
            },
            ErrorType.EXECUTION_RUNTIME_ERROR: {
                "patterns": [r"runtime error", r"division by zero", r"out of memory"],
                "suggestions": [
                    "检查数据类型兼容性",
                    "处理可能的异常情况",
                    "增加错误处理机制"
                ]
            }
        }
    
    def analyze_sample(self, sample_id: int, evaluation_result: Dict[str, Any]) -> List[ErrorAnalysis]:
        """分析单个样本的错误"""
        errors = []
        
        # 分析检索错误
        retrieval_errors = self._analyze_retrieval_errors(evaluation_result)
        errors.extend(retrieval_errors)
        
        # 分析SQL错误
        sql_errors = self._analyze_sql_errors(evaluation_result)
        errors.extend(sql_errors)
        
        # 分析执行错误
        execution_errors = self._analyze_execution_errors(evaluation_result)
        errors.extend(execution_errors)
        
        # 分析逻辑错误
        logic_errors = self._analyze_logic_errors(evaluation_result)
        errors.extend(logic_errors)
        
        return errors
    
    def _analyze_retrieval_errors(self, result: Dict[str, Any]) -> List[ErrorAnalysis]:
        """分析检索错误"""
        errors = []
        
        retrieval_contexts = result.get("retrieval_contexts", [])
        question = result.get("question", "")
        
        # 检查是否没有检索到上下文
        if not retrieval_contexts or len(retrieval_contexts) == 0:
            errors.append(ErrorAnalysis(
                error_type=ErrorType.RETRIEVAL_NO_CONTEXT,
                error_message="未检索到任何上下文信息",
                severity="high",
                confidence=1.0,
                suggestions=self.error_patterns[ErrorType.RETRIEVAL_NO_CONTEXT]["suggestions"],
                context={"question": question}
            ))
        
        # 检查检索质量
        if retrieval_contexts:
            relevance = result.get("context_relevance", 0)
            if relevance < 0.3:
                errors.append(ErrorAnalysis(
                    error_type=ErrorType.RETRIEVAL_IRRELEVANT,
                    error_message=f"检索结果相关性低 ({relevance:.2f})",
                    severity="medium",
                    confidence=0.8,
                    suggestions=[
                        "优化检索算法：使用向量数据库或语义搜索提升相关性",
                        "改进文档索引策略：建立更好的Schema-问题映射关系",
                        "增加相关性评分机制：引入多维度评分（语义相似度、实体匹配度）"
                    ],
                    context={"relevance_score": relevance}
                ))
            
            coverage = result.get("schema_coverage", 0)
            if coverage < 0.5:
                errors.append(ErrorAnalysis(
                    error_type=ErrorType.RETRIEVAL_INCOMPLETE,
                    error_message=f"Schema覆盖度不足 ({coverage:.2f})",
                    severity="medium",
                    confidence=0.8,
                    suggestions=[
                        "增加Schema文档：完善表结构说明、字段含义和关系描述",
                        "改进Schema索引：构建基于语义的字段索引，支持模糊匹配",
                        "扩展检索范围：包括相关表的字段、外键关系和业务规则"
                    ],
                    context={"coverage_score": coverage}
                ))
        
        return errors
    
    def _analyze_sql_errors(self, result: Dict[str, Any]) -> List[ErrorAnalysis]:
        """分析SQL错误"""
        errors = []
        
        generated_sql = result.get("generated_sql", "")
        syntax_valid = result.get("syntax_valid", True)
        
        # 语法错误分析
        if not syntax_valid:
            errors.append(ErrorAnalysis(
                error_type=ErrorType.SYNTAX_ERROR,
                error_message="SQL语法错误",
                severity="high",
                confidence=0.9,
                suggestions=self.error_patterns[ErrorType.SYNTAX_ERROR]["suggestions"],
                context={"generated_sql": generated_sql}
            ))
        
        # 结构错误分析
        sql_correctness = result.get("sql_correctness", 0)
        if sql_correctness < 0.5 and syntax_valid:
            errors.append(ErrorAnalysis(
                error_type=ErrorType.SQL_STRUCTURE_ERROR,
                error_message=f"SQL结构相似度低 ({sql_correctness:.2f})",
                severity="medium",
                confidence=0.7,
                suggestions=[
                    "检查SQL结构设计",
                    "参考标准SQL模板",
                    "改进SQL生成逻辑"
                ],
                context={"correctness_score": sql_correctness}
            ))
        
        return errors
    
    def _analyze_execution_errors(self, result: Dict[str, Any]) -> List[ErrorAnalysis]:
        """分析执行错误"""
        errors = []
        
        execution_result = result.get("execution_correctness", {})
        
        if isinstance(execution_result, dict):
            executable = execution_result.get("executable", True)
            error = execution_result.get("error")
            
            if not executable and error:
                # 根据错误消息分类
                error_lower = error.lower()
                
                if "does not exist" in error_lower and "table" in error_lower:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.SEMANTIC_WRONG_TABLE,
                        error_message=f"表不存在错误: {error}",
                        severity="high",
                        confidence=0.95,
                        suggestions=self.error_patterns[ErrorType.SEMANTIC_WRONG_TABLE]["suggestions"],
                        context={"error_message": error}
                    ))
                
                elif "does not exist" in error_lower and "column" in error_lower:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.SEMANTIC_WRONG_COLUMN,
                        error_message=f"字段不存在错误: {error}",
                        severity="high",
                        confidence=0.95,
                        suggestions=self.error_patterns[ErrorType.SEMANTIC_WRONG_COLUMN]["suggestions"],
                        context={"error_message": error}
                    ))
                
                elif "timeout" in error_lower:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.EXECUTION_TIMEOUT,
                        error_message=f"SQL执行超时: {error}",
                        severity="medium",
                        confidence=0.9,
                        suggestions=[
                            "优化SQL查询性能",
                            "添加适当的索引",
                            "重写复杂的查询",
                            "增加查询超时时间"
                        ],
                        context={"error_message": error}
                    ))
                
                else:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.EXECUTION_RUNTIME_ERROR,
                        error_message=f"执行时错误: {error}",
                        severity="high",
                        confidence=0.8,
                        suggestions=self.error_patterns[ErrorType.EXECUTION_RUNTIME_ERROR]["suggestions"],
                        context={"error_message": error}
                    ))
        
        return errors
    
    def _analyze_logic_errors(self, result: Dict[str, Any]) -> List[ErrorAnalysis]:
        """分析逻辑错误"""
        errors = []
        
        execution_result = result.get("execution_correctness", {})
        
        if isinstance(execution_result, dict):
            executable = execution_result.get("executable", False)
            results_match = execution_result.get("results_match", False)
            
            if executable and not results_match:
                golden_count = execution_result.get("golden_result_count", 0)
                gen_count = execution_result.get("generated_result_count", 0)
                
                if gen_count == 0 and golden_count > 0:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.LOGIC_INCOMPLETE_RESULT,
                        error_message=f"结果不完整，期望{golden_count}条，实际{gen_count}条",
                        severity="high",
                        confidence=0.9,
                        suggestions=[
                            "检查查询条件是否过于严格",
                            "验证数据过滤逻辑",
                            "检查连接条件是否正确"
                        ],
                        context={"golden_count": golden_count, "generated_count": gen_count}
                    ))
                
                elif gen_count > golden_count and golden_count > 0:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.LOGIC_EXTRA_RESULT,
                        error_message=f"结果过多，期望{golden_count}条，实际{gen_count}条",
                        severity="medium",
                        confidence=0.8,
                        suggestions=[
                            "检查查询条件是否过于宽松",
                            "验证数据过滤逻辑",
                            "添加必要的WHERE条件"
                        ],
                        context={"golden_count": golden_count, "generated_count": gen_count}
                    ))
                
                else:
                    errors.append(ErrorAnalysis(
                        error_type=ErrorType.LOGIC_WRONG_RESULT,
                        error_message=f"结果不匹配，期望{golden_count}条，实际{gen_count}条",
                        severity="high",
                        confidence=0.8,
                        suggestions=[
                            "检查查询逻辑",
                            "验证计算逻辑",
                            "检查数据类型转换"
                        ],
                        context={"golden_count": golden_count, "generated_count": gen_count}
                    ))
        
        return errors
    
    def analyze_batch(self, evaluation_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """批量分析错误"""
        batch_errors = []
        error_statistics = {}
        
        for result in evaluation_results:
            sample_id = result.get("sample_id", 0)
            errors = self.analyze_sample(sample_id, result)
            batch_errors.extend(errors)
        
        # 统计错误类型
        for error in batch_errors:
            error_type = error.error_type.value
            if error_type not in error_statistics:
                error_statistics[error_type] = {
                    "count": 0,
                    "severity_distribution": {"low": 0, "medium": 0, "high": 0, "critical": 0},
                    "suggestions": set()
                }
            
            error_statistics[error_type]["count"] += 1
            error_statistics[error_type]["severity_distribution"][error.severity] += 1
            error_statistics[error_type]["suggestions"].update(error.suggestions)
        
        # 转换set为list以便JSON序列化
        for error_type in error_statistics:
            error_statistics[error_type]["suggestions"] = list(error_statistics[error_type]["suggestions"])
        
        return {
            "total_errors": len(batch_errors),
            "error_statistics": error_statistics,
            "error_details": [
                {
                    "sample_id": error.context.get("sample_id", "unknown"),
                    "error_type": error.error_type.value,
                    "error_message": error.error_message,
                    "severity": error.severity,
                    "confidence": error.confidence,
                    "suggestions": error.suggestions
                }
                for error in batch_errors
            ]
        }
    
    def generate_improvement_plan(self, error_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """生成改进计划"""
        error_stats = error_analysis.get("error_statistics", {})
        
        # 按错误严重程度和频率排序
        prioritized_errors = []
        
        for error_type, stats in error_stats.items():
            severity_score = {
                "low": 1, "medium": 2, "high": 3, "critical": 4
            }
            
            # 计算优先级分数
            max_severity = max(severity_score.keys(), 
                             key=lambda s: stats["severity_distribution"][s])
            priority_score = stats["count"] * severity_score[max_severity]
            
            prioritized_errors.append({
                "error_type": error_type,
                "count": stats["count"],
                "priority_score": priority_score,
                "max_severity": max_severity,
                "suggestions": stats["suggestions"]
            })
        
        # 按优先级排序
        prioritized_errors.sort(key=lambda x: x["priority_score"], reverse=True)
        
        # 生成改进计划
        improvement_plan = {
            "top_issues": prioritized_errors[:5],  # 前5个最重要的问题
            "overall_priority": self._calculate_overall_priority(prioritized_errors),
            "action_items": self._generate_action_items(prioritized_errors),
            "estimated_effort": self._estimate_effort(prioritized_errors)
        }
        
        return improvement_plan
    
    def _calculate_overall_priority(self, errors: List[Dict]) -> str:
        """计算整体优先级"""
        total_score = sum(e["priority_score"] for e in errors)
        
        if total_score > 50:
            return "critical"
        elif total_score > 20:
            return "high"
        elif total_score > 10:
            return "medium"
        else:
            return "low"
    
    def _generate_action_items(self, errors: List[Dict]) -> List[Dict]:
        """生成行动项"""
        action_items = []
        
        for i, error in enumerate(errors[:5]):
            action_items.append({
                "priority": i + 1,
                "issue": error["error_type"],
                "actions": error["suggestions"],
                "estimated_time": self._estimate_fix_time(error["error_type"]),
                "impact": "high" if error["priority_score"] > 10 else "medium"
            })
        
        return action_items
    
    def _estimate_effort(self, errors: List[Dict]) -> Dict[str, Any]:
        """估算工作量"""
        total_effort = sum(self._estimate_fix_time(e["error_type"]) for e in errors)
        
        return {
            "total_days": total_effort,
            "complexity": "high" if total_effort > 10 else "medium" if total_effort > 5 else "low",
            "resource_needs": self._suggest_resources(total_effort)
        }
    
    def _estimate_fix_time(self, error_type: str) -> int:
        """估算修复时间（天）"""
        time_map = {
            "syntax_error": 1,
            "semantic_wrong_table": 1,
            "semantic_wrong_column": 1,
            "retrieval_no_context": 3,
            "logic_wrong_result": 2,
            "execution_runtime_error": 2,
            "execution_timeout": 3
        }
        return time_map.get(error_type, 2)
    
    def _suggest_resources(self, total_days: int) -> str:
        """建议资源"""
        if total_days > 15:
            return "需要团队协作，建议分配2-3名开发人员"
        elif total_days > 7:
            return "需要1-2名开发人员专注处理"
        else:
            return "可由1名开发人员兼职处理"