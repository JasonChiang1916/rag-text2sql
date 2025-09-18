# 导出功能模块

import json
import csv
import pandas as pd
from typing import List, Dict, Any, Optional
from dataclasses import asdict
import os
from datetime import datetime
import xml.etree.ElementTree as ET
from prettytable import PrettyTable

class ExportManager:
    """导出管理器"""
    
    def __init__(self, evaluation_results: List[Dict[str, Any]]):
        self.evaluation_results = evaluation_results
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    def export_to_json(
        self,
        output_path: str,
        include_details: bool = True,
        indent: int = 2,
        ensure_ascii: bool = False
    ) -> str:
        """导出到JSON格式"""
        export_data = {
            "metadata": {
                "export_time": datetime.now().isoformat(),
                "total_samples": len(self.evaluation_results),
                "version": "1.0"
            },
            "summary": self._generate_summary(),
            "results": self.evaluation_results if include_details else []
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=indent, ensure_ascii=ensure_ascii)
        
        return output_path
    
    def export_to_csv(
        self,
        output_path: str,
        include_advanced_metrics: bool = True
    ) -> str:
        """导出到CSV格式"""
        # 准备CSV数据
        rows = []
        headers = [
            "sample_id", "question", "golden_sql", "generated_sql",
            "overall_score", "context_relevance", "schema_coverage", "redundancy",
            "sql_correctness", "syntax_valid", "field_completeness"
        ]
        
        if include_advanced_metrics:
            headers.extend([
                "execution_score", "performance_score", "complexity_score",
                "optimization_score", "readability_score"
            ])
        
        # 添加检索上下文
        headers.append("retrieval_contexts")
        
        for result in self.evaluation_results:
            row = {
                "sample_id": result.get("sample_id", ""),
                "question": result.get("question", ""),
                "golden_sql": result.get("golden_sql", ""),
                "generated_sql": result.get("generated_sql", ""),
                "overall_score": result.get("overall_score", 0),
                "context_relevance": result.get("context_relevance", 0),
                "schema_coverage": result.get("schema_coverage", 0),
                "redundancy": result.get("redundancy", 0),
                "sql_correctness": result.get("sql_correctness", 0),
                "syntax_valid": result.get("syntax_valid", False),
                "field_completeness": result.get("field_completeness", 0),
                "retrieval_contexts": "; ".join(result.get("retrieval_contexts", []))
            }
            
            if include_advanced_metrics:
                advanced_metrics = result.get("advanced_metrics", {})
                row.update({
                    "execution_score": advanced_metrics.get("execution_correctness", {}).get("score", 0),
                    "performance_score": advanced_metrics.get("performance_analysis", {}).get("performance_score", 0),
                    "complexity_score": advanced_metrics.get("complexity_score", 0),
                    "optimization_score": advanced_metrics.get("optimization_score", 0),
                    "readability_score": advanced_metrics.get("readability_score", 0)
                })
            
            rows.append(row)
        
        # 写入CSV
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)
        
        return output_path
    
    def export_to_excel(
        self,
        output_path: str,
        multiple_sheets: bool = True
    ) -> str:
        """导出到Excel格式"""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # 主结果表
            main_df = pd.DataFrame(self.evaluation_results)
            
            # 简化主表
            main_columns = [
                "sample_id", "question", "overall_score", "context_relevance",
                "schema_coverage", "redundancy", "sql_correctness", "syntax_valid"
            ]
            main_df_simple = main_df[main_columns].copy()
            main_df_simple.to_excel(writer, sheet_name='Summary', index=False)
            
            if multiple_sheets:
                # 详细结果表
                main_df.to_excel(writer, sheet_name='Detailed Results', index=False)
                
                # 检索指标表
                retrieval_df = pd.DataFrame([
                    {
                        "sample_id": r.get("sample_id", ""),
                        "relevance": self._safe_get_nested(r, "relevance", "relevance_score", 0),
                        "coverage": self._safe_get_nested(r, "coverage", "coverage_score", 0),
                        "redundancy": self._safe_get_nested(r, "redundancy", "redundancy_score", 0)
                    }
                    for r in self.evaluation_results
                ])
                retrieval_df.to_excel(writer, sheet_name='Retrieval Metrics', index=False)
                
                # 高级指标表
                advanced_data = []
                for r in self.evaluation_results:
                    advanced = r.get("advanced_metrics", {})
                    advanced_data.append({
                        "sample_id": r.get("sample_id", ""),
                        "execution_score": self._safe_get_nested(advanced, "execution_correctness", "score", 0),
                        "performance_score": self._safe_get_nested(advanced, "performance_analysis", "performance_score", 0),
                        "complexity_score": advanced.get("complexity_score", 0),
                        "optimization_score": advanced.get("optimization_score", 0),
                        "readability_score": advanced.get("readability_score", 0)
                    })
                
                if advanced_data:
                    advanced_df = pd.DataFrame(advanced_data)
                    advanced_df.to_excel(writer, sheet_name='Advanced Metrics', index=False)
                
                # 统计信息表
                summary_stats = self._generate_summary_stats()
                stats_df = pd.DataFrame(list(summary_stats.items()), columns=['Metric', 'Value'])
                stats_df.to_excel(writer, sheet_name='Statistics', index=False)
        
        return output_path
    
    def export_to_html(
        self,
        output_path: str,
        include_plots: bool = True,
        template_name: str = "default"
    ) -> str:
        """导出到HTML格式"""
        html_content = self._generate_html_report(include_plots)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    def export_to_xml(
        self,
        output_path: str,
        root_tag: str = "evaluation_results"
    ) -> str:
        """导出到XML格式"""
        root = ET.Element(root_tag)
        
        # 添加元数据
        metadata = ET.SubElement(root, "metadata")
        ET.SubElement(metadata, "export_time").text = datetime.now().isoformat()
        ET.SubElement(metadata, "total_samples").text = str(len(self.evaluation_results))
        
        # 添加摘要
        summary = ET.SubElement(root, "summary")
        summary_stats = self._generate_summary_stats()
        for key, value in summary_stats.items():
            stat = ET.SubElement(summary, "statistic")
            stat.set("name", key)
            stat.text = str(value)
        
        # 添加结果
        results = ET.SubElement(root, "results")
        for result in self.evaluation_results:
            sample = ET.SubElement(results, "sample")
            sample.set("id", str(result.get("sample_id", "")))
            
            for key, value in result.items():
                if key not in ["advanced_metrics", "retrieval_contexts"]:
                    elem = ET.SubElement(sample, key)
                    elem.text = str(value)
                
                # 特殊处理复杂字段
                if key == "retrieval_contexts":
                    contexts = ET.SubElement(sample, "retrieval_contexts")
                    for i, ctx in enumerate(value):
                        context = ET.SubElement(contexts, "context")
                        context.set("index", str(i))
                        context.text = ctx
        
        # 格式化和保存
        self._indent_xml(root)
        tree = ET.ElementTree(root)
        tree.write(output_path, encoding='utf-8', xml_declaration=True)
        
        return output_path
    
    def export_to_markdown(
        self,
        output_path: str,
        include_tables: bool = True
    ) -> str:
        """导出到Markdown格式"""
        md_content = []
        
        # 标题和元数据
        md_content.append("# Q2SQL RAG评估报告")
        md_content.append("")
        md_content.append(f"**导出时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        md_content.append(f"**样本总数**: {len(self.evaluation_results)}")
        md_content.append("")
        
        # 摘要统计
        md_content.append("## 摘要统计")
        md_content.append("")
        summary_stats = self._generate_summary_stats()
        for key, value in summary_stats.items():
            md_content.append(f"- **{key}**: {value}")
        md_content.append("")
        
        if include_tables:
            # 详细结果表格
            md_content.append("## 详细结果")
            md_content.append("")
            
            # 创建表格
            table = PrettyTable()
            table.field_names = ["ID", "问题", "综合得分", "检索得分", "生成得分", "SQL正确率"]
            
            for result in self.evaluation_results[:20]:  # 限制显示前20个
                question = result.get("question", "")[:50] + "..." if len(result.get("question", "")) > 50 else result.get("question", "")
                table.add_row([
                    result.get("sample_id", ""),
                    question,
                    f"{result.get('overall_score', 0):.3f}",
                    f"{result.get('retrieval_score', 0):.3f}",
                    f"{result.get('generation_score', 0):.3f}",
                    f"{result.get('sql_correctness', 0):.3f}"
                ])
            
            md_content.append("```")
            md_content.append(str(table))
            md_content.append("```")
            md_content.append("")
        
        # 错误分析
        md_content.append("## 错误分析")
        md_content.append("")
        
        low_score_samples = [r for r in self.evaluation_results if r.get("overall_score", 0) < 0.6]
        if low_score_samples:
            md_content.append(f"### 低分样本 ({len(low_score_samples)}个)")
            md_content.append("")
            for sample in low_score_samples[:5]:  # 显示前5个
                md_content.append(f"**样本ID {sample.get('sample_id', '')}**: 得分={sample.get('overall_score', 0):.3f}")
                md_content.append(f"- 问题: {sample.get('question', '')}")
                md_content.append(f"- 主要问题: 检索={sample.get('context_relevance', 0):.3f}, 生成={sample.get('sql_correctness', 0):.3f}")
                md_content.append("")
        else:
            md_content.append("✅ 所有样本表现良好")
        
        # 改进建议
        md_content.append("## 改进建议")
        md_content.append("")
        suggestions = self._generate_suggestions()
        for i, suggestion in enumerate(suggestions, 1):
            md_content.append(f"{i}. {suggestion}")
        md_content.append("")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(md_content))
        
        return output_path
    
    def export_all_formats(
        self,
        output_dir: str = "export_results",
        formats: List[str] = None
    ) -> Dict[str, str]:
        """导出所有格式"""
        if formats is None:
            formats = ["html"]
        
        os.makedirs(output_dir, exist_ok=True)
        exported_files = {}
        
        base_filename = f"evaluation_report_{self.timestamp}"
        
        for fmt in formats:
            try:
                if fmt == "json":
                    path = os.path.join(output_dir, f"{base_filename}.json")
                    exported_files["json"] = self.export_to_json(path)
                
                elif fmt == "csv":
                    path = os.path.join(output_dir, f"{base_filename}.csv")
                    exported_files["csv"] = self.export_to_csv(path)
                
                elif fmt == "excel":
                    path = os.path.join(output_dir, f"{base_filename}.xlsx")
                    exported_files["excel"] = self.export_to_excel(path)
                
                elif fmt == "html":
                    path = os.path.join(output_dir, f"{base_filename}.html")
                    exported_files["html"] = self.export_to_html(path)
                
                elif fmt == "markdown":
                    path = os.path.join(output_dir, f"{base_filename}.md")
                    exported_files["markdown"] = self.export_to_markdown(path)
                
                elif fmt == "xml":
                    path = os.path.join(output_dir, f"{base_filename}.xml")
                    exported_files["xml"] = self.export_to_xml(path)
                
            except Exception as e:
                print(f"导出{fmt}格式失败: {e}")
        
        # 创建导出清单
        manifest = {
            "export_time": datetime.now().isoformat(),
            "total_samples": len(self.evaluation_results),
            "exported_files": exported_files,
            "formats": formats
        }
        
        manifest_path = os.path.join(output_dir, "export_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        
        return exported_files
    
    # 辅助方法
    def _generate_summary(self) -> Dict[str, Any]:
        """生成摘要信息"""
        scores = [r.get("overall_score", 0) for r in self.evaluation_results]
        
        return {
            "total_samples": len(self.evaluation_results),
            "average_score": sum(scores) / len(scores) if scores else 0,
            "min_score": min(scores) if scores else 0,
            "max_score": max(scores) if scores else 0,
            "high_score_count": len([s for s in scores if s >= 0.8]),
            "medium_score_count": len([s for s in scores if 0.6 <= s < 0.8]),
            "low_score_count": len([s for s in scores if s < 0.6])
        }
    
    def _generate_summary_stats(self) -> Dict[str, Any]:
        """生成统计摘要"""
        if not self.evaluation_results:
            return {}
        
        numeric_fields = [
            "overall_score", "context_relevance", "schema_coverage", "redundancy",
            "sql_correctness", "field_completeness"
        ]
        
        stats = {}
        for field in numeric_fields:
            values = [r.get(field, 0) for r in self.evaluation_results]
            if values:
                stats[f"{field}_avg"] = sum(values) / len(values)
                stats[f"{field}_min"] = min(values)
                stats[f"{field}_max"] = max(values)
        
        return stats
    
    def _generate_html_report(self, include_plots: bool = True) -> str:
        """生成HTML报告"""
        summary = self._generate_summary()
        
        html_template = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Q2SQL RAG评估报告</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .summary {{ background-color: #e8f5e8; padding: 15px; margin: 20px 0; border-radius: 5px; }}
                .metrics {{ display: flex; flex-wrap: wrap; gap: 20px; margin: 20px 0; }}
                .metric-card {{ background-color: #f9f9f9; padding: 15px; border-radius: 5px; flex: 1; min-width: 200px; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                .score-high {{ color: #28a745; font-weight: bold; }}
                .score-medium {{ color: #ffc107; font-weight: bold; }}
                .score-low {{ color: #dc3545; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Q2SQL RAG评估报告</h1>
                <p>导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <p>样本总数: {summary['total_samples']}</p>
            </div>
            
            <div class="summary">
                <h2>评估摘要</h2>
                <ul>
                    <li>平均综合得分: <strong>{summary['average_score']:.3f}</strong></li>
                    <li>最高分: {summary['max_score']:.3f}</li>
                    <li>最低分: {summary['min_score']:.3f}</li>
                    <li>高分样本(≥0.8): {summary['high_score_count']}个</li>
                    <li>中等分数样本(0.6-0.8): {summary['medium_score_count']}个</li>
                    <li>低分样本(<0.6): {summary['low_score_count']}个</li>
                </ul>
            </div>
            
            <div class="metrics">
                <div class="metric-card">
                    <h3>检索性能</h3>
                    <p>平均相关性: {self._get_average_metric('context_relevance'):.3f}</p>
                    <p>平均覆盖度: {self._get_average_metric('schema_coverage'):.3f}</p>
                </div>
                <div class="metric-card">
                    <h3>生成质量</h3>
                    <p>平均正确率: {self._get_average_metric('sql_correctness'):.3f}</p>
                    <p>平均完整性: {self._get_average_metric('field_completeness'):.3f}</p>
                </div>
            </div>
            
            <h2>详细结果</h2>
            <table>
                <thead>
                    <tr>
                        <th>样本ID</th>
                        <th>问题</th>
                        <th>综合得分</th>
                        <th>检索相关性</th>
                        <th>SQL正确率</th>
                        <th>语法正确</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for result in self.evaluation_results:
            overall_score = result.get("overall_score", 0)
            score_class = "score-high" if overall_score >= 0.8 else "score-medium" if overall_score >= 0.6 else "score-low"
            
            question = result.get("question", "")[:60] + "..." if len(result.get("question", "")) > 60 else result.get("question", "")
            
            html_template += f"""
                    <tr>
                        <td>{result.get('sample_id', '')}</td>
                        <td>{question}</td>
                        <td class="{score_class}">{overall_score:.3f}</td>
                        <td>{result.get('context_relevance', 0):.3f}</td>
                        <td>{result.get('sql_correctness', 0):.3f}</td>
                        <td>{"✓" if result.get('syntax_valid', False) else "✗"}</td>
                    </tr>
            """
        
        html_template += """
                </tbody>
            </table>
            
            <div class="summary">
                <h2>改进建议</h2>
                <ul>"""
        
        suggestions = self._generate_suggestions()
        for suggestion in suggestions:
            html_template += f"<li>{suggestion}</li>"
        
        html_template += """
                </ul>
            </div>
        </body>
        </html>
        """
        
        return html_template
    
    def _get_average_metric(self, metric_name: str) -> float:
        """获取指标平均值"""
        values = [r.get(metric_name, 0) for r in self.evaluation_results]
        return sum(values) / len(values) if values else 0
    
    def _generate_suggestions(self) -> List[str]:
        """生成改进建议"""
        suggestions = []
        
        avg_relevance = self._get_average_metric('context_relevance')
        avg_coverage = self._get_average_metric('schema_coverage')
        avg_correctness = self._get_average_metric('sql_correctness')
        
        if avg_relevance < 0.7:
            suggestions.append("优化检索算法：使用向量数据库或语义搜索提升相关性")
            suggestions.append("改进文档索引策略：建立更好的Schema-问题映射关系")
            suggestions.append("增加相关性评分机制：引入多维度评分（语义相似度、实体匹配度）")
        
        if avg_coverage < 0.7:
            suggestions.append("增加Schema文档：完善表结构说明、字段含义和关系描述")
            suggestions.append("改进Schema索引：构建基于语义的字段索引，支持模糊匹配")
            suggestions.append("扩展检索范围：包括相关表的字段、外键关系和业务规则")
        
        if avg_correctness < 0.7:
            suggestions.append("改进SQL生成模型：增加对复杂查询的支持")
            suggestions.append("优化语法检查：增加SQL语法验证和纠错机制")
            suggestions.append("加强字段映射：改进问题到字段的映射准确性")
        
        if not suggestions:
            suggestions.append("系统表现良好，可继续优化细节")
        
        return suggestions
    
    def _indent_xml(self, elem, level=0):
        """缩进XML格式"""
        i = "\n" + level * "  "
        if len(elem):
            if not elem.text or not elem.text.strip():
                elem.text = i + "  "
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
            for elem in elem:
                self._indent_xml(elem, level + 1)
            if not elem.tail or not elem.tail.strip():
                elem.tail = i
        else:
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = i
    
    def _safe_get_nested(self, data: Dict, key1: str, key2: str, default: Any = 0) -> Any:
        """安全获取嵌套字典值"""
        try:
            if isinstance(data, dict):
                nested = data.get(key1, {})
                if isinstance(nested, dict):
                    return nested.get(key2, default)
                else:
                    return nested if nested is not None else default
            else:
                return default
        except (AttributeError, TypeError):
            return default