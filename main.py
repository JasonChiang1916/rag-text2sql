# 增强版主程序

from Q2SQLDataset import Q2SQLDataset
from Config import EvaluationConfig
from DatasetManager import DatasetManager, SamplingStrategy
from SQLEvaluator import SQLEvaluator
from RetrievalEvaluator import RetrievalEvaluator
from EvaluationResult import EvaluationResult, EndToEndEvaluator
from ErrorAnalyzer import ErrorAnalyzer
from ExportManager import ExportManager
from ReportGenerator import ReportGenerator
import json
import os

def main():
    """主程序 - 展示增强功能"""
    
    print("🚀 Q2SQL RAG评估系统 - 增强版")
    print("=" * 50)
    
    # 1. 加载数据集
    print("\n📊 1. 加载数据集...")
    dataset = Q2SQLDataset("q2sql_pairs.json")
    print(f"✅ 成功加载数据集，共 {len(dataset.get_samples())} 个样本")
    
    # 2. 数据集分析
    print("\n🔍 2. 数据集分析...")
    dataset_manager = DatasetManager("q2sql_pairs.json")
    basic_stats = dataset_manager.get_basic_stats()
    
    print(f"📈 数据集统计:")
    print(f"  - 总样本数: {basic_stats['total_samples']}")
    print(f"  - SQL类型分布: {basic_stats['sql_types']}")
    print(f"  - 平均复杂度: {basic_stats['avg_complexity']:.3f}")
    print(f"  - 复杂度分布: {basic_stats['complexity_distribution']}")
    
    # 3. 数据集划分
    print("\n✂️ 3. 数据集划分...")
    train_data, val_data, test_data = dataset_manager.split_dataset(
        train_ratio=0.7,
        val_ratio=0.15,
        test_ratio=0.15,
        strategy=SamplingStrategy.STRATIFIED,
        random_seed=42
    )
    
    print(f"📊 划分结果:")
    print(f"  - 训练集: {len(train_data)} 样本")
    print(f"  - 验证集: {len(val_data)} 样本")
    print(f"  - 测试集: {len(test_data)} 样本")
    
    # 保存划分结果
    split_files = dataset_manager.save_splits(train_data, val_data, test_data)
    print(f"💾 划分结果已保存到: dataset_splits/ 目录")
    
    # 4. 配置管理
    print("\n⚙️ 4. 配置管理...")
    config = EvaluationConfig()
    config.save_default_config()
    print("✅ 默认配置已保存到: evaluation_config.json")
    
    # 5. 增强评估
    print("\n🔬 5. 增强评估...")
    
    # 准备Schema信息
    schema_dict = {
        "actor": {"actor_id", "first_name", "last_name"},
        "film": {"film_id", "title", "description", "rating"},
        "category": {"category_id", "name"},
        "customer": {"customer_id", "store_id", "email"},
        "inventory": {"inventory_id", "film_id", "store_id"},
        "rental": {"rental_id", "rental_date", "customer_id", "inventory_id"},
        "payment": {"payment_id", "customer_id", "amount", "payment_date"},
        "staff": {"staff_id", "first_name", "last_name", "email"},
        "store": {"store_id", "manager_staff_id", "address_id"}
    }
    
    # 创建评估器
    evaluator = EndToEndEvaluator(dataset, schema_dict)
    
    # 模拟RAG系统输出（使用整个数据集）
    mock_results = []
    all_samples = dataset.get_samples()
    for i, sample in enumerate(all_samples):  # 使用整个数据集
        mock_results.append({
            "sample_id": i,
            "question": sample["question"],
            "generated_sql": sample["sql"],  # 使用标准SQL作为"生成"的SQL（完美情况）
            "retrieval_contexts": [
                f"表 {list(schema_dict.keys())[i % len(schema_dict)]} 包含相关字段",
                f"SQL操作示例: {sample['sql'][:50]}..."
            ]
        })
    
    # 执行评估
    print("📊 执行端到端评估...")
    evaluation_results = evaluator.evaluate_all(mock_results)
    
    # 6. 错误分析
    print("\n🔍 6. 错误分析...")
    error_analyzer = ErrorAnalyzer(schema_dict)
    
    # 转换结果格式用于错误分析
    analysis_results = []
    for result in evaluation_results:
        analysis_result = {
            "sample_id": result.sample_id,
            "question": result.question,
            "generated_sql": result.generated_sql,
            "retrieval_contexts": result.retrieval_contexts,
            "context_relevance": result.context_relevance,
            "schema_coverage": result.schema_coverage,
            "sql_correctness": result.sql_correctness,
            "syntax_valid": result.syntax_valid,
            "field_completeness": result.field_completeness,
            "overall_score": result.overall_score
        }
        analysis_results.append(analysis_result)
    
    # 执行错误分析
    error_analysis = error_analyzer.analyze_batch(analysis_results)
    improvement_plan = error_analyzer.generate_improvement_plan(error_analysis)
    
    print(f"📋 错误分析结果:")
    print(f"  - 总错误数: {error_analysis['total_errors']}")
    print(f"  - 错误类型数: {len(error_analysis['error_statistics'])}")
    print(f"  - 整体优先级: {improvement_plan['overall_priority']}")
    
    # 7. 导出功能
    print("\n📤 7. 导出结果...")
    
    # 准备导出数据
    export_data = []
    for result in evaluation_results:
        export_data.append({
            "sample_id": result.sample_id,
            "question": result.question,
            "golden_sql": result.golden_sql,
            "generated_sql": result.generated_sql,
            "retrieval_contexts": result.retrieval_contexts,
            "overall_score": result.overall_score,
            "context_relevance": result.context_relevance,
            "schema_coverage": result.schema_coverage,
            "redundancy": result.redundancy,
            "sql_correctness": result.sql_correctness,
            "syntax_valid": result.syntax_valid,
            "field_completeness": result.field_completeness
        })
    
    # 创建导出管理器
    export_manager = ExportManager(export_data)
    
    # 导出多种格式
    export_dir = "export_results"
    exported_files = export_manager.export_all_formats(export_dir)
    
    print(f"📁 导出完成，文件保存在: {export_dir}/")
    for fmt, filepath in exported_files.items():
        print(f"  - {fmt.upper()}: {os.path.basename(filepath)}")
    
    # 8. 生成可视化报告
    print("\n📊 8. 生成可视化报告...")
    report_generator = ReportGenerator(evaluation_results)
    report_path = "enhanced_evaluation_report.png"
    report_generator.generate_report(report_path)
    print(f"📈 可视化报告已生成: {report_path}")
    
    # 9. 打印评估摘要
    print("\n📋 评估摘要:")
    print(f"  评估样本数: {len(evaluation_results)}")
    print(f" 平均综合得分: {sum(r.overall_score for r in evaluation_results)/len(evaluation_results):.3f}")
    print(f" SQL正确率: {sum(1 for r in evaluation_results if r.sql_correctness > 0.8)/len(evaluation_results):.1%}")
    print(f" 语法正确率: {sum(1 for r in evaluation_results if r.syntax_valid)/len(evaluation_results):.1%}")
    
    # 10. 显示改进建议
    print("\n💡 改进建议:")
    for i, suggestion in enumerate(improvement_plan['action_items'][:3], 1):
        print(f"  {i}. {suggestion['issue']}: {suggestion['actions'][0]}")
    
    print("\n🎉 评估完成！")
    print("\n📁 生成的文件:")
    print(f"  - 数据集划分: dataset_splits/")
    print(f"  - 配置文件: evaluation_config.json")
    print(f"  - 导出结果: {export_dir}/")
    print(f"  - 可视化报告: {report_path}")

if __name__ == "__main__":
    main()