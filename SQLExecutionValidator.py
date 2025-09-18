# SQL执行验证模块

import sqlite3
import pymysql
from typing import Dict, Any, List, Optional, Tuple
import time
import hashlib

class SQLExecutionValidator:
    """SQL执行验证器"""
    
    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.connection = None
        self.setup_connection()
    
    def setup_connection(self):
        """设置数据库连接"""
        try:
            # 尝试MySQL连接
            if self.db_config.get("database_type", "mysql") == "mysql":
                self.connection = pymysql.connect(
                    host=self.db_config.get("host", "localhost"),
                    port=int(self.db_config.get("port", 3306)),
                    database=self.db_config.get("database", "sakila"),
                    user=self.db_config.get("user", "root"),
                    password=self.db_config.get("password", ""),
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor
                )
            else:
                # SQLite作为备选
                self.connection = sqlite3.connect(
                    self.db_config.get("database", ":memory:")
                )
            
            # MySQL默认自动提交，SQLite需要设置
            if isinstance(self.connection, sqlite3.Connection):
                self.connection.autocommit = False
            
        except Exception as e:
            print(f"数据库连接失败: {e}")
            self.connection = None
    
    def execute_sql(self, sql: str, timeout: int = 30) -> Tuple[bool, List[Dict], str]:
        """执行SQL并返回结果"""
        if not self.connection:
            return False, [], "数据库连接未建立"
        
        cursor = None
        try:
            cursor = self.connection.cursor()
            
            # 记录开始时间
            start_time = time.time()
            
            # 执行SQL
            cursor.execute(sql)
            
            # 获取执行时间
            execution_time = time.time() - start_time
            
            # 获取结果
            if isinstance(self.connection, pymysql.connections.Connection):
                # MySQL连接
                results = cursor.fetchall()
            else:
                # SQLite连接
                if cursor.description:
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    results = [dict(zip(columns, row)) for row in rows]
                else:
                    results = []
            
            # 提交事务（MySQL默认自动提交，SQLite需要手动提交）
            if isinstance(self.connection, sqlite3.Connection):
                self.connection.commit()
            
            return True, results, f"执行成功，耗时: {execution_time:.4f}秒"
            
        except Exception as e:
            # 回滚事务
            if self.connection and isinstance(self.connection, sqlite3.Connection):
                self.connection.rollback()
            
            error_msg = str(e)
            return False, [], f"执行失败: {error_msg}"
            
        finally:
            if cursor:
                cursor.close()
    
    def compare_results(self, golden_sql: str, generated_sql: str) -> Dict[str, Any]:
        """比较两个SQL的执行结果"""
        # 执行标准SQL
        golden_success, golden_results, golden_msg = self.execute_sql(golden_sql)
        
        # 执行生成的SQL
        gen_success, gen_results, gen_msg = self.execute_sql(generated_sql)
        
        if not golden_success:
            return {
                "executable": False,
                "results_match": False,
                "error": f"标准SQL执行失败: {golden_msg}",
                "golden_result_count": 0,
                "generated_result_count": 0,
                "execution_time_diff": 0
            }
        
        if not gen_success:
            return {
                "executable": False,
                "results_match": False,
                "error": f"生成SQL执行失败: {gen_msg}",
                "golden_result_count": len(golden_results),
                "generated_result_count": 0,
                "execution_time_diff": 0
            }
        
        # 比较结果
        results_match = self._compare_result_sets(golden_results, gen_results)
        
        # 计算执行时间差异（如果有时间信息）
        time_diff = 0
        
        return {
            "executable": True,
            "results_match": results_match,
            "error": None,
            "golden_result_count": len(golden_results),
            "generated_result_count": len(gen_results),
            "execution_time_diff": time_diff,
            "golden_results": golden_results[:10],  # 只保存前10条结果
            "generated_results": gen_results[:10]
        }
    
    def _compare_result_sets(self, results1: List[Dict], results2: List[Dict]) -> bool:
        """比较两个结果集是否相等"""
        if len(results1) != len(results2):
            return False
        
        # 对结果进行排序以确保顺序一致
        sorted_results1 = sorted([str(r) for r in results1])
        sorted_results2 = sorted([str(r) for r in results2])
        
        return sorted_results1 == sorted_results2
    
    def get_execution_plan(self, sql: str) -> Dict[str, Any]:
        """获取SQL执行计划"""
        if not self.connection:
            return {"error": "数据库连接未建立"}
        
        try:
            cursor = self.connection.cursor()
            
            # MySQL执行计划
            if isinstance(self.connection, pymysql.connections.Connection):
                explain_sql = f"EXPLAIN FORMAT=JSON {sql}"
                cursor.execute(explain_sql)
                plan_data = cursor.fetchone()
                
                if plan_data and 'EXPLAIN' in plan_data:
                    explain_result = plan_data['EXPLAIN']
                    if isinstance(explain_result, list) and len(explain_result) > 0:
                        plan_info = explain_result[0]
                        return {
                            "execution_plan": plan_info,
                            "estimated_cost": plan_info.get("cost_info", {}).get("query_cost", 0),
                            "estimated_rows": plan_info.get("rows_examined_per_scan", 0)
                        }
                
                # 简单EXPLAIN作为备选
                cursor.execute(f"EXPLAIN {sql}")
                simple_plan = cursor.fetchall()
                return {
                    "execution_plan": simple_plan,
                    "estimated_cost": 0,
                    "estimated_rows": 0
                }
            
            return {"error": "不支持的数据库类型"}
            
        except Exception as e:
            return {"error": f"获取执行计划失败: {str(e)}"}
            
        finally:
            if cursor:
                cursor.close()
    
    def analyze_performance(self, sql: str) -> Dict[str, Any]:
        """分析SQL性能"""
        plan_info = self.get_execution_plan(sql)
        
        if "error" in plan_info:
            return plan_info
        
        # 基于执行计划进行性能分析
        plan = plan_info.get("execution_plan", [{}])[0].get("Plan", {})
        
        performance_analysis = {
            "estimated_cost": plan_info.get("estimated_cost", 0),
            "estimated_rows": plan_info.get("estimated_rows", 0),
            "plan_type": plan.get("Node Type", "Unknown"),
            "scan_type": self._extract_scan_type(plan),
            "indexes_used": self._extract_indexes_used(plan),
            "join_type": self._extract_join_type(plan),
            "performance_score": self._calculate_performance_score(plan)
        }
        
        return performance_analysis
    
    def _extract_scan_type(self, plan: Dict) -> str:
        """提取扫描类型"""
        node_type = plan.get("Node Type", "")
        if "Seq Scan" in node_type:
            return "Sequential Scan"
        elif "Index Scan" in node_type:
            return "Index Scan"
        elif "Index Only Scan" in node_type:
            return "Index Only Scan"
        else:
            return node_type
    
    def _extract_indexes_used(self, plan: Dict) -> List[str]:
        """提取使用的索引"""
        indexes = []
        
        def _scan_plan(node):
            if "Index Name" in node:
                indexes.append(node["Index Name"])
            
            for child in node.get("Plans", []):
                _scan_plan(child)
        
        _scan_plan(plan)
        return indexes
    
    def _extract_join_type(self, plan: Dict) -> str:
        """提取连接类型"""
        if "Join Type" in plan:
            return plan["Join Type"]
        
        def _scan_plan(node):
            if "Join Type" in node:
                return node["Join Type"]
            
            for child in node.get("Plans", []):
                result = _scan_plan(child)
                if result:
                    return result
            
            return None
        
        return _scan_plan(plan) or "Unknown"
    
    def _calculate_performance_score(self, plan: Dict) -> float:
        """计算性能分数（0-1，1为最好）"""
        cost = plan.get("Total Cost", 0)
        node_type = plan.get("Node Type", "")
        
        # 基于成本和节点类型计算分数
        score = 1.0
        
        # 高成本扣分
        if cost > 1000:
            score *= 0.7
        elif cost > 100:
            score *= 0.85
        elif cost > 10:
            score *= 0.95
        
        # 基于扫描类型调整
        if "Seq Scan" in node_type:
            score *= 0.8  # 全表扫描扣分
        elif "Index Only Scan" in node_type:
            score *= 1.1  # 索引只读加分
        
        return min(score, 1.0)
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            self.connection = None