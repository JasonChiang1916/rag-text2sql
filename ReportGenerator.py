# 可视化与报告模块:生成评估报告和可视化图表

import matplotlib.pyplot as plt
import seaborn as sns
from pandas import DataFrame
from typing import List
from EvaluationResult import EvaluationResult

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

class ReportGenerator:
    def __init__(self, evaluation_results: List[EvaluationResult]):
        self.results = evaluation_results
        self.df = self._to_dataframe()
    
    def _to_dataframe(self) -> DataFrame:
        """将评估结果转换为DataFrame"""
        return DataFrame([{
            "SampleID": r.sample_id,
            "Question": r.question,
            "OverallScore": r.overall_score,
            "ContextRelevance": r.context_relevance,
            "SchemaCoverage": r.schema_coverage,
            "Redundancy": r.redundancy,
            "SQLCorrectness": r.sql_correctness,
            "SyntaxValid": r.syntax_valid,
            "FieldCompleteness": r.field_completeness
        } for r in self.results])
    
    def generate_report(self, output_path: str):
        """生成评估报告"""
        # 创建多子图
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        fig.suptitle("Q2SQL RAG系统评估报告", fontsize=16)
        
        # 1. 整体得分分布
        sns.histplot(self.df["OverallScore"], bins=20, ax=axes[0, 0], kde=True)
        axes[0, 0].set_title("综合得分分布")
        axes[0, 0].set_xlabel("得分")
        axes[0, 0].set_ylabel("样本数量")
        
        # 2. 检索指标箱线图
        retrieval_metrics = ["ContextRelevance", "SchemaCoverage", "Redundancy"]
        sns.boxplot(data=self.df[retrieval_metrics], ax=axes[0, 1])
        axes[0, 1].set_title("检索指标分布")
        axes[0, 1].set_ylabel("得分")
        
        # 3. 生成指标箱线图
        generation_metrics = ["SQLCorrectness", "FieldCompleteness"]
        sns.boxplot(data=self.df[generation_metrics + ["SyntaxValid"]], ax=axes[0, 2])
        axes[0, 2].set_title("生成指标分布")
        axes[0, 2].set_ylabel("得分")
        
        # 4. 指标相关性热力图
        corr_metrics = ["OverallScore", "ContextRelevance", "SchemaCoverage", 
                       "SQLCorrectness", "FieldCompleteness"]
        sns.heatmap(self.df[corr_metrics].corr(), annot=True, cmap="coolwarm", ax=axes[1, 0])
        axes[1, 0].set_title("指标相关性")
        
        # 5. 错误样本分析（综合得分<0.6）
        low_score_samples = self.df[self.df["OverallScore"] < 0.6]
        axes[1, 1].bar(["检索问题", "生成问题", "综合问题"], 
                      [
                          (low_score_samples["ContextRelevance"] < 0.5).sum(),
                          (low_score_samples["SQLCorrectness"] < 0.5).sum(),
                          (low_score_samples["OverallScore"] < 0.5).sum()
                      ])
        axes[1, 1].set_title("低分样本问题分析")
        axes[1, 1].set_ylabel("样本数量")
        
        # 6. 优化建议
        suggestions = self._generate_suggestions()
        axes[1, 2].axis('off')
        axes[1, 2].text(0.1, 0.9, "优化建议:", fontsize=14, weight='bold', transform=axes[1, 2].transAxes)
        for i, suggestion in enumerate(suggestions):
            axes[1, 2].text(0.1, 0.8 - i*0.08, f"{i+1}. {suggestion}", 
                           fontsize=12, transform=axes[1, 2].transAxes)
        
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
    
    def _generate_suggestions(self) -> List[str]:
        """生成优化建议"""
        avg_metrics = {
            "ContextRelevance": self.df["ContextRelevance"].mean(),
            "SchemaCoverage": self.df["SchemaCoverage"].mean(),
            "SQLCorrectness": self.df["SQLCorrectness"].mean(),
            "FieldCompleteness": self.df["FieldCompleteness"].mean()
        }
        
        suggestions = []
        
        if avg_metrics["ContextRelevance"] < 0.7:
            suggestions.append("检索相关性不足，优化检索策略或增加问题-SQL对示例")
        if avg_metrics["SchemaCoverage"] < 0.7:
            suggestions.append("Schema覆盖度不足，增强数据库Schema的检索能力")
        if avg_metrics["SQLCorrectness"] < 0.7:
            suggestions.append("SQL生成准确率低，改进提示词或微调生成模型")
        if avg_metrics["FieldCompleteness"] < 0.7:
            suggestions.append("字段完整性不足，增强模型对问题意图的理解")
        
        return suggestions if suggestions else ["系统整体表现良好，可进一步优化检索和生成策略"]
