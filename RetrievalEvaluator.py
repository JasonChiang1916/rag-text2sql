# 检索评估模块:评估RAG系统检索到的上下文质量
# 核心指标：上下文相关性、Schema覆盖度、上下文冗余度

from typing import List, Set, Dict, Any
from collections import Counter
import re
from difflib import SequenceMatcher
import numpy as np

class RetrievalEvaluator:
    def __init__(self, schema_dict: Dict[str, Set[str]]):
        """
        schema_dict: {表名: {字段1, 字段2, ...}}
        """
        self.schema_dict = schema_dict
    
    def extract_entities(self, text: str) -> Dict[str, Set[str]]:
        """提取文本中的表名和字段名，返回更详细的信息"""
        entities = {
            "tables": set(),
            "columns": set(),
            "all_entities": set(),
            "entity_positions": {}
        }
        
        # 改进的实体提取
        words = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*', text)
        
        for i, word in enumerate(words):
            word_lower = word.lower()
            
            # 检查是否是表名
            if word_lower in self.schema_dict:
                entities["tables"].add(word_lower)
                entities["all_entities"].add(word_lower)
                entities["entity_positions"][word_lower] = entities["entity_positions"].get(word_lower, []) + [i]
            
            # 检查是否是字段名
            for table, fields in self.schema_dict.items():
                if word in fields or word_lower in fields:
                    entities["columns"].add(word)
                    entities["all_entities"].add(word)
                    entities["entity_positions"][word] = entities["entity_positions"].get(word, []) + [i]
                    break
        
        return entities
    
    def evaluate_context_relevance(self, question: str, retrieved_contexts: List[str]) -> Dict[str, float]:
        """评估上下文相关性，返回多个相关性指标"""
        question_entities = self.extract_entities(question)
        
        if not question_entities["all_entities"]:
            return {
                "entity_coverage": 0.0,
                "semantic_similarity": 0.0,
                "context_completeness": 0.0,
                "relevance_score": 0.0
            }
        
        relevant_entities = set()
        context_similarities = []
        
        for ctx in retrieved_contexts:
            ctx_entities = self.extract_entities(ctx)
            
            # 实体匹配
            entity_overlap = question_entities["all_entities"] & ctx_entities["all_entities"]
            relevant_entities.update(entity_overlap)
            
            # 语义相似度
            semantic_sim = self._calculate_semantic_similarity(question, ctx)
            context_similarities.append(semantic_sim)
        
        # 实体覆盖率
        entity_coverage = len(relevant_entities) / len(question_entities["all_entities"])
        
        # 平均语义相似度
        semantic_similarity = np.mean(context_similarities) if context_similarities else 0.0
        
        # 上下文完整性
        context_completeness = self._evaluate_context_completeness(question_entities, retrieved_contexts)
        
        # 综合相关性分数
        relevance_score = (
            0.4 * entity_coverage +
            0.3 * semantic_similarity +
            0.3 * context_completeness
        )
        
        return {
            "entity_coverage": entity_coverage,
            "semantic_similarity": semantic_similarity,
            "context_completeness": context_completeness,
            "relevance_score": relevance_score
        }
    
    def evaluate_schema_coverage(self, question: str, retrieved_contexts: List[str]) -> Dict[str, float]:
        """评估Schema覆盖度，返回多个覆盖度指标"""
        question_entities = self.extract_entities(question)
        
        if not question_entities["all_entities"]:
            return {
                "table_coverage": 0.0,
                "column_coverage": 0.0,
                "schema_completeness": 0.0,
                "coverage_score": 0.0
            }
        
        # 表覆盖度
        question_tables = question_entities["tables"]
        covered_tables = set()
        
        # 字段覆盖度
        question_columns = question_entities["columns"]
        covered_columns = set()
        
        # 收集检索到的Schema信息
        for ctx in retrieved_contexts:
            ctx_entities = self.extract_entities(ctx)
            covered_tables.update(ctx_entities["tables"])
            covered_columns.update(ctx_entities["columns"])
        
        # 计算覆盖度
        table_coverage = len(question_tables & covered_tables) / len(question_tables) if question_tables else 1.0
        column_coverage = len(question_columns & covered_columns) / len(question_columns) if question_columns else 1.0
        
        # Schema完整性（考虑表-字段关系）
        schema_completeness = self._evaluate_schema_completeness(question_entities, retrieved_contexts)
        
        # 综合覆盖度分数
        coverage_score = (
            0.4 * table_coverage +
            0.4 * column_coverage +
            0.2 * schema_completeness
        )
        
        return {
            "table_coverage": table_coverage,
            "column_coverage": column_coverage,
            "schema_completeness": schema_completeness,
            "coverage_score": coverage_score
        }
    
    def evaluate_redundancy(self, retrieved_contexts: List[str]) -> Dict[str, float]:
        """评估上下文冗余度，返回多个冗余度指标"""
        if len(retrieved_contexts) <= 1:
            return {
                "word_redundancy": 0.0,
                "entity_redundancy": 0.0,
                "semantic_redundancy": 0.0,
                "redundancy_score": 0.0
            }
        
        # 词级冗余度
        word_redundancy = self._calculate_word_redundancy(retrieved_contexts)
        
        # 实体级冗余度
        entity_redundancy = self._calculate_entity_redundancy(retrieved_contexts)
        
        # 语义级冗余度
        semantic_redundancy = self._calculate_semantic_redundancy(retrieved_contexts)
        
        # 综合冗余度分数
        redundancy_score = (
            0.3 * word_redundancy +
            0.4 * entity_redundancy +
            0.3 * semantic_redundancy
        )
        
        return {
            "word_redundancy": word_redundancy,
            "entity_redundancy": entity_redundancy,
            "semantic_redundancy": semantic_redundancy,
            "redundancy_score": redundancy_score
        }
    
    def evaluate_comprehensive_retrieval(self, question: str, retrieved_contexts: List[str]) -> Dict[str, Any]:
        """综合检索评估"""
        relevance_metrics = self.evaluate_context_relevance(question, retrieved_contexts)
        coverage_metrics = self.evaluate_schema_coverage(question, retrieved_contexts)
        redundancy_metrics = self.evaluate_redundancy(retrieved_contexts)
        
        # 计算综合检索分数
        retrieval_score = (
            0.4 * relevance_metrics["relevance_score"] +
            0.4 * coverage_metrics["coverage_score"] +
            0.2 * (1 - redundancy_metrics["redundancy_score"])  # 冗余度越低分数越高
        )
        
        return {
            "retrieval_score": retrieval_score,
            "relevance": relevance_metrics,
            "coverage": coverage_metrics,
            "redundancy": redundancy_metrics,
            "suggestions": self._generate_retrieval_suggestions(relevance_metrics, coverage_metrics, redundancy_metrics)
        }
    
    # 辅助方法
    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本的语义相似度"""
        # 使用简单的字符串相似度算法
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
    
    def _evaluate_context_completeness(self, question_entities: Dict, retrieved_contexts: List[str]) -> float:
        """评估上下文完整性"""
        # 检查是否包含了问题中所有关键实体的信息
        required_entities = question_entities["all_entities"]
        found_entities = set()
        
        for ctx in retrieved_contexts:
            ctx_entities = self.extract_entities(ctx)
            found_entities.update(ctx_entities["all_entities"])
        
        completeness = len(found_entities & required_entities) / len(required_entities) if required_entities else 0
        return completeness
    
    def _evaluate_schema_completeness(self, question_entities: Dict, retrieved_contexts: List[str]) -> float:
        """评估Schema完整性"""
        # 检查表-字段关系的完整性
        required_tables = question_entities["tables"]
        required_columns = question_entities["columns"]
        
        # 计算表和字段的匹配度
        table_matches = 0
        column_matches = 0
        
        for ctx in retrieved_contexts:
            ctx_entities = self.extract_entities(ctx)
            
            # 表匹配
            for table in required_tables:
                if table in ctx_entities["tables"]:
                    table_matches += 1
            
            # 字段匹配
            for column in required_columns:
                if column in ctx_entities["columns"]:
                    column_matches += 1
        
        total_expected = len(required_tables) + len(required_columns)
        total_matches = table_matches + column_matches
        
        return total_matches / total_expected if total_expected > 0 else 0
    
    def _calculate_word_redundancy(self, retrieved_contexts: List[str]) -> float:
        """计算词级冗余度"""
        all_words = []
        for ctx in retrieved_contexts:
            words = re.findall(r'\b\w+\b', ctx.lower())
            all_words.extend(words)
        
        if not all_words:
            return 0.0
        
        word_counts = Counter(all_words)
        redundant_words = [word for word, count in word_counts.items() if count > 1]
        
        return len(redundant_words) / len(set(all_words))
    
    def _calculate_entity_redundancy(self, retrieved_contexts: List[str]) -> float:
        """计算实体级冗余度"""
        all_entities = []
        
        for ctx in retrieved_contexts:
            ctx_entities = self.extract_entities(ctx)
            all_entities.extend(list(ctx_entities["all_entities"]))
        
        if not all_entities:
            return 0.0
        
        entity_counts = Counter(all_entities)
        redundant_entities = [entity for entity, count in entity_counts.items() if count > 1]
        
        return len(redundant_entities) / len(set(all_entities))
    
    def _calculate_semantic_redundancy(self, retrieved_contexts: List[str]) -> float:
        """计算语义级冗余度"""
        if len(retrieved_contexts) <= 1:
            return 0.0
        
        # 计算所有上下文对之间的相似度
        similarities = []
        for i in range(len(retrieved_contexts)):
            for j in range(i + 1, len(retrieved_contexts)):
                similarity = self._calculate_semantic_similarity(retrieved_contexts[i], retrieved_contexts[j])
                similarities.append(similarity)
        
        # 高相似度表示语义冗余
        high_similarity_threshold = 0.8
        redundant_pairs = [sim for sim in similarities if sim > high_similarity_threshold]
        
        return len(redundant_pairs) / len(similarities) if similarities else 0
    
    def _generate_retrieval_suggestions(self, relevance_metrics: Dict, coverage_metrics: Dict, redundancy_metrics: Dict) -> List[str]:
        """生成检索改进建议"""
        suggestions = []
        
        # 基于相关性分数的建议
        if relevance_metrics["relevance_score"] < 0.7:
            if relevance_metrics["entity_coverage"] < 0.5:
                suggestions.append("实体覆盖率低，建议改进实体识别和匹配算法")
            if relevance_metrics["semantic_similarity"] < 0.6:
                suggestions.append("语义相似度低，建议改进文本相似度计算方法")
            if relevance_metrics["context_completeness"] < 0.6:
                suggestions.append("上下文完整性不足，建议扩展检索范围")
        
        # 基于覆盖度分数的建议
        if coverage_metrics["coverage_score"] < 0.7:
            if coverage_metrics["table_coverage"] < 0.7:
                suggestions.append("表覆盖度低，建议增加表相关的文档")
            if coverage_metrics["column_coverage"] < 0.7:
                suggestions.append("字段覆盖度低，建议增加字段定义文档")
            if coverage_metrics["schema_completeness"] < 0.7:
                suggestions.append("Schema完整性不足，建议改进Schema文档组织")
        
        # 基于冗余度分数的建议
        if redundancy_metrics["redundancy_score"] > 0.5:
            if redundancy_metrics["entity_redundancy"] > 0.6:
                suggestions.append("实体冗余度高，建议优化去重算法")
            if redundancy_metrics["semantic_redundancy"] > 0.6:
                suggestions.append("语义冗余度高，建议改进多样性优化")
        
        if not suggestions:
            suggestions.append("检索表现良好，可继续优化细节")
        
        return suggestions
