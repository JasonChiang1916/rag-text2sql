# 生成评估模块:评估生成的SQL语句质量

import sqlparse
from sqlparse.sql import IdentifierList, Identifier
from sqlparse.tokens import Keyword, DML
from typing import List, Dict, Any, Optional
from SQLExecutionValidator import SQLExecutionValidator

class SQLEvaluator:
    def __init__(self, golden_sqls: List[str], db_config: Optional[Dict[str, str]] = None):
        self.golden_sqls = golden_sqls
        self.sql_validator = None
        if db_config and db_config.get("enable_sql_execution", False):
            self.sql_validator = SQLExecutionValidator(db_config)
    
    def parse_sql(self, sql: str) -> Dict[str, Any]:
        """解析SQL结构"""
        parsed = sqlparse.parse(sql)[0]
        tables = set()
        columns = set()
        
        for token in parsed.tokens:
            if token.is_group:
                # 提取表名和字段名
                for subtoken in token.tokens:
                    if isinstance(subtoken, IdentifierList):
                        for identifier in subtoken.get_identifiers():
                            if identifier.get_name():
                                columns.add(identifier.get_name())
                    elif isinstance(subtoken, Identifier):
                        if subtoken.get_name():
                            tables.add(subtoken.get_name())
        
        return {
            "tables": tables,
            "columns": columns,
            "raw_sql": sql
        }
    
    def evaluate_syntax(self, sql: str) -> bool:
        """评估SQL语法正确性"""
        try:
            sqlparse.parse(sql)
            return True
        except:
            return False
    
    def evaluate_correctness(self, generated_sql: str, golden_sql: str) -> float:
        """评估SQL正确性（基于结构相似度）"""
        gen_parsed = self.parse_sql(generated_sql)
        gold_parsed = self.parse_sql(golden_sql)
        
        # 计算表和字段的Jaccard相似度
        table_sim = len(gen_parsed["tables"] & gold_parsed["tables"]) / \
                    len(gen_parsed["tables"] | gold_parsed["tables"]) if \
                    (gen_parsed["tables"] or gold_parsed["tables"]) else 1.0
                    
        col_sim = len(gen_parsed["columns"] & gold_parsed["columns"]) / \
                  len(gen_parsed["columns"] | gold_parsed["columns"]) if \
                  (gen_parsed["columns"] or gold_parsed["columns"]) else 1.0
        
        # 综合相似度（表权重0.6，字段权重0.4）
        return 0.6 * table_sim + 0.4 * col_sim
    
    def evaluate_field_completeness(self, generated_sql: str, golden_sql: str) -> float:
        """评估字段完整性"""
        gen_cols = set(self.parse_sql(generated_sql)["columns"])
        gold_cols = set(self.parse_sql(golden_sql)["columns"])
        
        return len(gen_cols & gold_cols) / len(gold_cols) if gold_cols else 0
    
    def evaluate_execution_correctness(self, generated_sql: str, golden_sql: str) -> Dict[str, Any]:
        """评估SQL执行正确性"""
        if not self.sql_validator:
            return {
                "executable": False,
                "results_match": False,
                "score": 0.0,
                "error": "SQL执行验证未启用"
            }
        
        comparison_result = self.sql_validator.compare_results(golden_sql, generated_sql)
        
        # 计算执行正确性分数
        if comparison_result["executable"]:
            if comparison_result["results_match"]:
                score = 1.0
            else:
                # 结果不匹配但可执行，部分分数
                score = 0.5
        else:
            score = 0.0
        
        comparison_result["score"] = score
        return comparison_result
    
    def evaluate_performance(self, generated_sql: str) -> Dict[str, Any]:
        """评估SQL性能"""
        if not self.sql_validator:
            return {
                "performance_score": 0.0,
                "error": "SQL执行验证未启用"
            }
        
        return self.sql_validator.analyze_performance(generated_sql)
    
    def evaluate_advanced_metrics(self, generated_sql: str, golden_sql: str) -> Dict[str, Any]:
        """评估高级指标"""
        results = {
            "complexity_score": self._evaluate_complexity(generated_sql),
            "optimization_score": self._evaluate_optimization(generated_sql),
            "readability_score": self._evaluate_readability(generated_sql)
        }
        
        # 添加执行验证结果
        execution_result = self.evaluate_execution_correctness(generated_sql, golden_sql)
        results["execution_correctness"] = execution_result
        
        # 添加性能分析
        performance_result = self.evaluate_performance(generated_sql)
        results["performance_analysis"] = performance_result
        
        return results
    
    def _evaluate_complexity(self, sql: str) -> float:
        """评估SQL复杂度（0-1，越简单分数越高）"""
        complexity_factors = {
            "joins": sql.upper().count("JOIN"),
            "subqueries": sql.upper().count("SELECT") - 1,
            "aggregations": len([word for word in sql.upper().split() if word in ["COUNT", "SUM", "AVG", "MIN", "MAX"]]),
            "group_by": sql.upper().count("GROUP BY"),
            "order_by": sql.upper().count("ORDER BY"),
            "having": sql.upper().count("HAVING")
        }
        
        # 计算复杂度分数
        total_complexity = sum(complexity_factors.values())
        
        # 越简单分数越高
        if total_complexity == 0:
            return 1.0
        elif total_complexity <= 2:
            return 0.8
        elif total_complexity <= 4:
            return 0.6
        elif total_complexity <= 6:
            return 0.4
        else:
            return 0.2
    
    def _evaluate_optimization(self, sql: str) -> float:
        """评估SQL优化程度"""
        optimization_checks = {
            "has_where": "WHERE" in sql.upper(),
            "has_index_hint": "USE INDEX" in sql.upper() or "FORCE INDEX" in sql.upper(),
            "has_limit": "LIMIT" in sql.upper(),
            "select_star": "SELECT *" in sql.upper(),
            "has_distinct": "DISTINCT" in sql.upper()
        }
        
        score = 1.0
        
        # 基础优化项加分
        if optimization_checks["has_where"]:
            score += 0.1
        if optimization_checks["has_limit"]:
            score += 0.1
        if optimization_checks["has_index_hint"]:
            score += 0.2
        
        # 问题项扣分
        if optimization_checks["select_star"]:
            score -= 0.2
        if optimization_checks["has_distinct"]:
            score -= 0.1
        
        return max(0.0, min(1.0, score))
    
    def _evaluate_readability(self, sql: str) -> float:
        """评估SQL可读性"""
        # 简单的可读性评估
        readability_factors = {
            "has_line_breaks": '\n' in sql,
            "has_proper_case": not sql.isupper(),
            "has_comments": '--' in sql or '/*' in sql,
            "proper_indentation": '  ' in sql or '\t' in sql
        }
        
        score = 0.5  # 基础分数
        
        if readability_factors["has_line_breaks"]:
            score += 0.2
        if readability_factors["has_proper_case"]:
            score += 0.1
        if readability_factors["has_comments"]:
            score += 0.1
        if readability_factors["proper_indentation"]:
            score += 0.1
        
        return min(1.0, score)
    
    def close(self):
        """关闭连接"""
        if self.sql_validator:
            self.sql_validator.close()
