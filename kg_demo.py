#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱功能专门演示
展示知识图谱的实体关系、查询扩展、统计分析等功能
"""

import asyncio
import logging
import json
import sys
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

class KnowledgeGraphDemo:
    """知识图谱功能演示"""
    
    def __init__(self):
        self.kg_builder = None
        self.connected = False
    
    async def connect_to_neo4j(self):
        """连接到Neo4j数据库"""
        print("🔗 连接到Neo4j数据库...")
        
        try:
            self.kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI,
                config.NEO4J_USERNAME,
                config.NEO4J_PASSWORD,
                config=config
            )
            
            # 测试连接
            self.kg_builder.neo4j_importer.connect()
            self.connected = True
            
            print("✅ Neo4j连接成功！")
            return True
            
        except Exception as e:
            print(f"❌ Neo4j连接失败: {e}")
            logger.error(f"Neo4j连接失败: {e}")
            return False
    
    async def demonstrate_kg_statistics(self):
        """演示知识图谱统计功能"""
        print("\n📊 知识图谱统计功能演示")
        print("=" * 50)
        
        try:
            # 获取知识图谱统计
            stats = self.kg_builder.get_knowledge_graph_statistics()
            
            print("📈 知识图谱统计信息:")
            print(json.dumps(stats, indent=2, ensure_ascii=False))
            
            # 分析统计信息
            if 'nodes' in stats:
                print(f"\n🔍 节点分析:")
                for node_stat in stats['nodes']:
                    print(f"  - {node_stat['label']}: {node_stat['count']} 个")
            
            if 'relations' in stats:
                print(f"\n🔗 关系分析:")
                for rel_stat in stats['relations']:
                    print(f"  - {rel_stat['type']}: {rel_stat['count']} 个")
            
            return True
            
        except Exception as e:
            print(f"❌ 统计功能演示失败: {e}")
            logger.error(f"统计功能演示失败: {e}")
            return False
    
    async def demonstrate_query_expansion(self):
        """演示查询扩展功能"""
        print("\n🔍 查询扩展功能演示")
        print("=" * 50)
        
        # 测试查询
        test_queries = [
            "故意伤害罪",
            "盗窃罪量刑标准",
            "交通肇事罪构成要件",
            "诈骗罪和盗窃罪的区别",
            "故意杀人罪量刑"
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n📝 测试查询 {i}: {query}")
            print("-" * 30)
            
            try:
                # 执行查询扩展
                expansion = self.kg_builder.expand_query_with_relations(query)
                
                print(f"🔍 扩展结果:")
                print(f"  - 原始查询: {expansion.get('original_query', 'N/A')}")
                print(f"  - 扩展成功: {expansion.get('expansion_successful', False)}")
                
                # 显示检测到的实体
                if 'detected_entities' in expansion:
                    entities = expansion['detected_entities']
                    print(f"  - 检测到的实体:")
                    for entity_type, entity_list in entities.items():
                        if entity_list:
                            print(f"    * {entity_type}: {entity_list}")
                
                # 显示相关关系
                if 'related_relations' in expansion:
                    relations = expansion['related_relations']
                    print(f"  - 相关关系数量: {len(relations)}")
                    for j, relation in enumerate(relations[:3], 1):  # 只显示前3个
                        print(f"    {j}. {relation}")
                
            except Exception as e:
                print(f"❌ 查询扩展失败: {e}")
                logger.error(f"查询扩展失败: {e}")
    
    async def demonstrate_entity_relations(self):
        """演示实体关系查询功能"""
        print("\n🔗 实体关系查询功能演示")
        print("=" * 50)
        
        # 测试实体
        test_entities = [
            "CRIME_故意伤害罪",
            "ARTICLE_234",
            "CHAPTER_1",
            "CASE_case_000001"
        ]
        
        for i, entity_id in enumerate(test_entities, 1):
            print(f"\n🔍 测试实体 {i}: {entity_id}")
            print("-" * 30)
            
            try:
                # 查询相关实体
                relations = self.kg_builder.query_related_entities(entity_id)
                
                print(f"📊 相关实体数量: {len(relations)}")
                
                if relations:
                    print(f"🔗 相关实体列表:")
                    for j, relation in enumerate(relations[:5], 1):  # 只显示前5个
                        print(f"  {j}. {relation}")
                else:
                    print("  (无相关实体)")
                
            except Exception as e:
                print(f"❌ 实体关系查询失败: {e}")
                logger.error(f"实体关系查询失败: {e}")
    
    async def demonstrate_kg_export(self):
        """演示知识图谱导出功能"""
        print("\n📤 知识图谱导出功能演示")
        print("=" * 50)
        
        try:
            # 导出知识图谱
            export_file = "knowledge_graph_demo_export.json"
            print(f"📤 正在导出知识图谱到: {export_file}")
            
            success = self.kg_builder.export_knowledge_graph(export_file)
            
            if success:
                print("✅ 知识图谱导出成功！")
                
                # 检查导出文件
                if Path(export_file).exists():
                    file_size = Path(export_file).stat().st_size
                    print(f"📁 导出文件大小: {file_size} 字节")
                    
                    # 读取并显示部分内容
                    with open(export_file, 'r', encoding='utf-8') as f:
                        export_data = json.load(f)
                    
                    print(f"📊 导出数据统计:")
                    print(f"  - 节点数量: {export_data.get('total_nodes', 0)}")
                    print(f"  - 关系数量: {export_data.get('total_relations', 0)}")
                    
                    # 显示部分节点
                    if 'nodes' in export_data and export_data['nodes']:
                        print(f"🔍 部分节点示例:")
                        for i, node in enumerate(export_data['nodes'][:3], 1):
                            print(f"  {i}. ID: {node.get('id', 'N/A')}")
                            print(f"     类型: {node.get('type', 'N/A')}")
                            print(f"     属性: {node.get('properties', {})}")
                    
                    # 显示部分关系
                    if 'relations' in export_data and export_data['relations']:
                        print(f"🔗 部分关系示例:")
                        for i, relation in enumerate(export_data['relations'][:3], 1):
                            print(f"  {i}. 源: {relation.get('source_id', 'N/A')}")
                            print(f"     目标: {relation.get('target_id', 'N/A')}")
                            print(f"     类型: {relation.get('relation_type', 'N/A')}")
                
            else:
                print("❌ 知识图谱导出失败")
            
        except Exception as e:
            print(f"❌ 导出功能演示失败: {e}")
            logger.error(f"导出功能演示失败: {e}")
    
    async def demonstrate_kg_build_simulation(self):
        """演示知识图谱构建模拟"""
        print("\n🏗️ 知识图谱构建模拟演示")
        print("=" * 50)
        
        try:
            # 检查数据目录
            data_dir = Path("data")
            if not data_dir.exists():
                print("⚠️ data目录不存在，跳过构建演示")
                return True
            
            # 检查法律数据文件
            laws_dir = data_dir / "laws"
            cases_dir = data_dir / "cases"
            
            has_laws = laws_dir.exists() and any(laws_dir.glob("*.md"))
            has_cases = cases_dir.exists() and any(cases_dir.glob("*.json"))
            
            print(f"📁 数据目录检查:")
            print(f"  - 法律文件存在: {has_laws}")
            print(f"  - 案例文件存在: {has_cases}")
            
            if has_laws or has_cases:
                print("✅ 发现法律数据文件")
                print("💡 可以运行完整构建:")
                print("   kg_builder.build_from_data('data')")
                
                # 显示数据文件
                if has_laws:
                    law_files = list(laws_dir.glob("*.md"))
                    print(f"📚 法律文件 ({len(law_files)} 个):")
                    for file in law_files[:5]:  # 只显示前5个
                        print(f"  - {file.name}")
                
                if has_cases:
                    case_files = list(cases_dir.glob("*.json"))
                    print(f"📋 案例文件 ({len(case_files)} 个):")
                    for file in case_files[:5]:  # 只显示前5个
                        print(f"  - {file.name}")
            else:
                print("⚠️ 未发现法律数据文件")
                print("💡 请将法律数据放入data/laws和data/cases目录")
            
            return True
            
        except Exception as e:
            print(f"❌ 构建模拟演示失败: {e}")
            logger.error(f"构建模拟演示失败: {e}")
            return False
    
    async def demonstrate_advanced_queries(self):
        """演示高级查询功能"""
        print("\n🔬 高级查询功能演示")
        print("=" * 50)
        
        # 复杂查询示例
        complex_queries = [
            {
                "query": "故意伤害罪",
                "description": "测试单一罪名查询"
            },
            {
                "query": "盗窃罪和诈骗罪的区别",
                "description": "测试多罪名对比查询"
            },
            {
                "query": "交通肇事罪的量刑标准",
                "description": "测试量刑标准查询"
            },
            {
                "query": "故意杀人罪的构成要件",
                "description": "测试犯罪构成要件查询"
            }
        ]
        
        for i, query_info in enumerate(complex_queries, 1):
            print(f"\n📝 高级查询 {i}: {query_info['query']}")
            print(f"💡 测试目标: {query_info['description']}")
            print("-" * 40)
            
            try:
                # 执行查询扩展
                expansion = self.kg_builder.expand_query_with_relations(query_info['query'])
                
                print(f"🔍 扩展分析:")
                print(f"  - 扩展成功: {expansion.get('expansion_successful', False)}")
                
                # 分析检测到的实体
                if 'detected_entities' in expansion:
                    entities = expansion['detected_entities']
                    total_entities = sum(len(entity_list) for entity_list in entities.values())
                    print(f"  - 检测实体总数: {total_entities}")
                    
                    for entity_type, entity_list in entities.items():
                        if entity_list:
                            print(f"    * {entity_type}: {len(entity_list)} 个")
                            for entity in entity_list[:3]:  # 只显示前3个
                                print(f"      - {entity}")
                
                # 分析相关关系
                if 'related_relations' in expansion:
                    relations = expansion['related_relations']
                    print(f"  - 相关关系数量: {len(relations)}")
                    
                    # 按关系类型分组
                    relation_types = {}
                    for relation in relations:
                        rel_type = relation.get('type', 'unknown')
                        if rel_type not in relation_types:
                            relation_types[rel_type] = 0
                        relation_types[rel_type] += 1
                    
                    print(f"  - 关系类型分布:")
                    for rel_type, count in relation_types.items():
                        print(f"    * {rel_type}: {count} 个")
                
            except Exception as e:
                print(f"❌ 高级查询失败: {e}")
                logger.error(f"高级查询失败: {e}")
    
    async def run_complete_demo(self):
        """运行完整演示"""
        print("🔗 知识图谱功能专门演示")
        print("=" * 60)
        print("本演示将展示知识图谱的各种功能")
        print()
        
        # 1. 连接到Neo4j
        if not await self.connect_to_neo4j():
            print("❌ 无法连接到Neo4j，演示终止")
            return
        
        # 2. 演示统计功能
        await self.demonstrate_kg_statistics()
        
        # 3. 演示查询扩展功能
        await self.demonstrate_query_expansion()
        
        # 4. 演示实体关系查询功能
        await self.demonstrate_entity_relations()
        
        # 5. 演示导出功能
        await self.demonstrate_kg_export()
        
        # 6. 演示构建模拟
        await self.demonstrate_kg_build_simulation()
        
        # 7. 演示高级查询功能
        await self.demonstrate_advanced_queries()
        
        print("\n🎉 知识图谱功能演示结束！")
        print("=" * 60)
        print("感谢使用知识图谱功能演示！")

async def main():
    """主函数"""
    demo = KnowledgeGraphDemo()
    await demo.run_complete_demo()

if __name__ == "__main__":
    asyncio.run(main())


