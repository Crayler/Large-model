#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律知识图谱构建演示程序
展示如何从案例数据中构建知识图谱并进行智能查询
"""

import sys
import os
import pickle
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from collections import defaultdict
import time

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# 导入项目模块
from src.infrastructure.knowledge.relation_extractor import RelationExtractor
from src.infrastructure.knowledge.graph_storage import GraphStorage
from src.infrastructure.knowledge.legal_knowledge_graph import LegalKnowledgeGraph

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('knowledge_graph_demo.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class KnowledgeGraphDemo:
    """知识图谱构建演示类"""

    def __init__(self):
        """初始化演示程序"""
        self.data_loader = None
        self.relation_extractor = None
        self.graph_storage = None
        self.knowledge_graph = None

        # 数据路径
        self.data_path = Path("data")
        self.processed_path = self.data_path / "processed"
        self.cases_path = self.data_path / "cases" / "legal_cases.json"

        logger.info("知识图谱演示程序初始化完成")

    def load_sample_data(self) -> Dict[str, Any]:
        """加载示例数据"""
        logger.info("开始加载示例数据...")

        try:
            # 加载案例数据
            if self.cases_path.exists():
                with open(self.cases_path, 'r', encoding='utf-8') as f:
                    cases_data = []
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        if line:
                            try:
                                case = json.loads(line)
                                cases_data.append(case)
                                # 限制加载前1000个案例用于演示
                                if len(cases_data) >= 1000:
                                    break
                            except json.JSONDecodeError as e:
                                logger.warning(f"第{line_num}行JSON解析失败: {e}")
                                continue

                logger.info(f"成功加载 {len(cases_data)} 个案例用于演示")
                return {'cases': cases_data}
            else:
                logger.error(f"案例数据文件不存在: {self.cases_path}")
                return {'cases': []}

        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            return {'cases': []}

    def create_mock_data_loader(self, cases_data: List[Dict]) -> Any:
        """创建模拟数据加载器"""

        class MockDataLoader:
            def __init__(self, cases):
                self.cases = cases

            def get_cases(self):
                return self.cases

        return MockDataLoader(cases_data)

    def demonstrate_relation_extraction(self) -> Dict[str, Any]:
        """演示关系抽取过程"""
        logger.info("=" * 60)
        logger.info("演示1: 关系抽取过程")
        logger.info("=" * 60)

        # 加载数据
        data = self.load_sample_data()
        if not data['cases']:
            logger.error("无法加载案例数据，演示终止")
            return {}

        # 创建数据加载器
        self.data_loader = self.create_mock_data_loader(data['cases'])

        # 创建关系抽取器
        self.relation_extractor = RelationExtractor(self.data_loader)

        # 执行关系抽取
        logger.info("开始执行关系抽取...")
        start_time = time.time()

        relation_data = self.relation_extractor.extract_relations_from_cases()

        extraction_time = time.time() - start_time
        logger.info(f"关系抽取完成，耗时: {extraction_time:.2f}秒")

        # 显示抽取结果
        if relation_data.get('success', False):
            logger.info(f"抽取成功!")
            logger.info(f"- 罪名种类: {relation_data.get('total_crimes', 0)}")
            logger.info(f"- 法条数量: {relation_data.get('total_articles', 0)}")
            logger.info(f"- 关系总数: {relation_data.get('total_relations', 0)}")

            # 显示最频繁的罪名
            top_crimes = relation_data.get('extraction_summary', {}).get('most_frequent_crimes', [])
            if top_crimes:
                logger.info("最频繁的罪名:")
                for i, (crime, count) in enumerate(top_crimes[:5], 1):
                    logger.info(f"  {i}. {crime}: {count}个关系")

            # 显示最常引用的法条
            top_articles = relation_data.get('extraction_summary', {}).get('most_referenced_articles', [])
            if top_articles:
                logger.info("最常引用的法条:")
                for i, (article, count) in enumerate(top_articles[:5], 1):
                    logger.info(f"  {i}. 第{article}条: {count}次引用")
        else:
            logger.error("关系抽取失败")

        return relation_data

    def demonstrate_graph_storage(self, relation_data: Dict[str, Any]) -> bool:
        """演示图谱存储过程"""
        logger.info("=" * 60)
        logger.info("演示2: 图谱存储管理")
        logger.info("=" * 60)

        if not relation_data.get('success', False):
            logger.error("没有有效的关系数据可存储")
            return False

        # 创建存储管理器
        self.graph_storage = GraphStorage()

        # 保存图谱数据
        logger.info("保存知识图谱数据...")
        save_success = self.graph_storage.save_graph_data(relation_data, force_rebuild=True)

        if save_success:
            logger.info("图谱数据保存成功!")

            # 获取图谱信息
            graph_info = self.graph_storage.get_graph_info()
            logger.info(f"图谱文件路径: {graph_info['storage_path']}")
            logger.info(f"文件大小: {graph_info['file_size_mb']}MB")
            logger.info(f"最后修改: {graph_info['last_modified']}")

            # 验证数据完整性
            logger.info("验证数据完整性...")
            loaded_data = self.graph_storage.load_graph_data()
            if loaded_data:
                logger.info("数据完整性验证通过!")
                return True
            else:
                logger.error("数据完整性验证失败")
                return False
        else:
            logger.error("图谱数据保存失败")
            return False

    def demonstrate_knowledge_graph_queries(self) -> None:
        """演示知识图谱查询功能"""
        logger.info("=" * 60)
        logger.info("演示3: 知识图谱智能查询")
        logger.info("=" * 60)

        # 加载图谱数据
        if not self.graph_storage:
            self.graph_storage = GraphStorage()

        graph_data = self.graph_storage.load_graph_data()
        if not graph_data:
            logger.error("无法加载图谱数据")
            return

        # 创建知识图谱实例
        self.knowledge_graph = LegalKnowledgeGraph(graph_data)

        # 显示图谱统计信息
        stats = self.knowledge_graph.get_graph_statistics()
        logger.info("知识图谱统计信息:")
        logger.info(f"- 罪名种类: {stats['total_crimes']}")
        logger.info(f"- 法条数量: {stats['total_articles']}")
        logger.info(f"- 关系总数: {stats['total_relations']}")
        logger.info(f"- 平均每罪名关联法条数: {stats['avg_articles_per_crime']:.2f}")
        logger.info(f"- 平均每法条关联罪名数: {stats['avg_crimes_per_article']:.2f}")

        # 演示查询功能
        self._demo_crime_to_articles_query()
        self._demo_article_to_crimes_query()
        self._demo_query_expansion()
        self._demo_relation_details()

    def _demo_crime_to_articles_query(self):
        """演示罪名查询法条"""
        logger.info("\n--- 查询演示: 根据罪名查找相关法条 ---")

        test_crimes = ["盗窃", "诈骗", "故意伤害", "抢劫", "交通肇事"]

        for crime in test_crimes:
            logger.info(f"\n查询罪名: {crime}")
            related_articles = self.knowledge_graph.get_related_articles(crime, top_k=3, include_confidence=True)

            if related_articles:
                logger.info(f"找到 {len(related_articles)} 个相关法条:")
                for i, article in enumerate(related_articles, 1):
                    logger.info(f"  {i}. {article['article_display']} - "
                                f"案例数: {article['case_count']}, "
                                f"置信度: {article.get('confidence', 0):.3f} "
                                f"({article.get('confidence_level', '未知')})")
            else:
                logger.info("  未找到相关法条")

    def _demo_article_to_crimes_query(self):
        """演示法条查询罪名"""
        logger.info("\n--- 查询演示: 根据法条查找相关罪名 ---")

        test_articles = ["264", "266", "234", "263", "133"]

        for article in test_articles:
            logger.info(f"\n查询法条: 第{article}条")
            related_crimes = self.knowledge_graph.get_related_crimes(article, top_k=3, include_confidence=True)

            if related_crimes:
                logger.info(f"找到 {len(related_crimes)} 个相关罪名:")
                for i, crime in enumerate(related_crimes, 1):
                    logger.info(f"  {i}. {crime['crime_display']} - "
                                f"案例数: {crime['case_count']}, "
                                f"置信度: {crime.get('confidence', 0):.3f} "
                                f"({crime.get('confidence_level', '未知')})")
            else:
                logger.info("  未找到相关罪名")

    def _demo_query_expansion(self):
        """演示查询扩展功能"""
        logger.info("\n--- 查询扩展演示 ---")

        test_queries = [
            "盗窃罪量刑标准",
            "诈骗罪相关法条",
            "故意伤害罪处罚",
            "交通肇事罪认定"
        ]

        for query in test_queries:
            logger.info(f"\n原始查询: {query}")

            # 查询扩展
            expansion = self.knowledge_graph.expand_query_with_relations(query)
            expanded_query = self.knowledge_graph.generate_expanded_query(query)

            logger.info(f"扩展查询: {expanded_query}")

            # 显示检测到的实体
            detected_crimes = expansion['detected_entities']['crimes']
            detected_articles = expansion['detected_entities']['articles']

            if detected_crimes:
                logger.info(f"检测到罪名: {', '.join(detected_crimes)}")
            if detected_articles:
                logger.info(f"检测到法条: {', '.join(detected_articles)}")

            # 显示扩展建议
            suggestions = expansion['expansion_suggestions']
            if suggestions:
                logger.info("扩展建议:")
                for suggestion in suggestions[:3]:  # 只显示前3个建议
                    logger.info(f"  - {suggestion}")

    def _demo_relation_details(self):
        """演示关系详情查询"""
        logger.info("\n--- 关系详情查询演示 ---")

        test_relations = [
            ("盗窃", "264"),
            ("诈骗", "266"),
            ("故意伤害", "234"),
            ("抢劫", "263")
        ]

        for crime, article in test_relations:
            logger.info(f"\n查询关系: {crime}罪 - 第{article}条")

            # 获取关系详情
            relation_details = self.knowledge_graph.get_relation_details(crime, article)

            if relation_details['exists']:
                logger.info(f"关系存在: {relation_details['display_text']}")
                logger.info(f"置信度: {relation_details['confidence']:.3f}")
            else:
                logger.info("关系不存在")

    def demonstrate_visualization(self):
        """演示可视化功能"""
        logger.info("=" * 60)
        logger.info("演示4: 知识图谱可视化")
        logger.info("=" * 60)

        if not self.knowledge_graph:
            logger.error("知识图谱未初始化")
            return

        # 演示实体关系可视化
        test_entities = ["盗窃", "诈骗", "264", "266"]

        for entity in test_entities:
            logger.info(f"\n生成 {entity} 的关系可视化数据...")

            try:
                viz_data = self.knowledge_graph.visualize_relations(entity)

                if 'error' not in viz_data:
                    logger.info(f"中心节点: {viz_data['center_node']['label']}")
                    logger.info(f"关系节点数: {len(viz_data['nodes']) - 1}")
                    logger.info(f"关系边数: {len(viz_data['edges'])}")

                    # 显示部分关系
                    logger.info("主要关系:")
                    for edge in viz_data['edges'][:3]:  # 只显示前3个关系
                        logger.info(f"  {edge['source']} -> {edge['target']} "
                                    f"(权重: {edge['weight']:.3f}, {edge['label']})")
                else:
                    logger.error(f"可视化失败: {viz_data['error']}")

            except Exception as e:
                logger.error(f"可视化过程出错: {e}")

    def run_complete_demo(self):
        """运行完整的演示程序"""
        logger.info("🚀 开始法律知识图谱构建演示")
        logger.info("=" * 80)

        try:
            # 步骤1: 关系抽取
            relation_data = self.demonstrate_relation_extraction()
            if not relation_data.get('success', False):
                logger.error("关系抽取失败，演示终止")
                return

            # 步骤2: 图谱存储
            storage_success = self.demonstrate_graph_storage(relation_data)
            if not storage_success:
                logger.error("图谱存储失败，演示终止")
                return

            # 步骤3: 智能查询
            self.demonstrate_knowledge_graph_queries()

            # 步骤4: 可视化
            self.demonstrate_visualization()

            logger.info("=" * 80)
            logger.info("🎉 知识图谱构建演示完成!")
            logger.info("=" * 80)

        except Exception as e:
            logger.error(f"演示过程中出现错误: {e}", exc_info=True)

    def run_quick_demo(self):
        """运行快速演示（仅查询功能）"""
        logger.info("🚀 开始知识图谱快速查询演示")
        logger.info("=" * 60)

        try:
            # 直接加载现有图谱
            self.graph_storage = GraphStorage()
            graph_data = self.graph_storage.load_graph_data()

            if not graph_data:
                logger.error("无法加载现有图谱数据，请先运行完整演示构建图谱")
                return

            # 创建知识图谱实例
            self.knowledge_graph = LegalKnowledgeGraph(graph_data)

            # 执行查询演示
            self.demonstrate_knowledge_graph_queries()
            self.demonstrate_visualization()

            logger.info("=" * 60)
            logger.info("🎉 快速查询演示完成!")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"快速演示过程中出现错误: {e}", exc_info=True)


def main():
    """主函数"""
    print("法律知识图谱构建演示程序")
    print("=" * 50)
    print("1. 完整演示 (构建+查询)")
    print("2. 快速演示 (仅查询)")
    print("3. 退出")
    print("=" * 50)

    choice = input("请选择演示模式 (1-3): ").strip()

    demo = KnowledgeGraphDemo()

    if choice == "1":
        demo.run_complete_demo()
    elif choice == "2":
        demo.run_quick_demo()
    elif choice == "3":
        print("退出演示程序")
        return
    else:
        print("无效选择，退出程序")


if __name__ == "__main__":
    main()
