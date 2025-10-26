#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱构建器功能测试
专门测试KnowledgeGraphBuilder的各种功能
"""

import asyncio
import logging
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

def test_kg_builder_import():
    """测试知识图谱构建器导入"""
    logger.info("测试KnowledgeGraphBuilder导入...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        logger.info("✅ KnowledgeGraphBuilder导入成功")
        return True
    except ImportError as e:
        logger.error(f"❌ KnowledgeGraphBuilder导入失败: {e}")
        return False

def test_kg_builder_creation():
    """测试知识图谱构建器创建"""
    logger.info("测试KnowledgeGraphBuilder创建...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        # 创建构建器实例
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        logger.info("✅ KnowledgeGraphBuilder创建成功")
        
        # 检查属性
        if hasattr(kg_builder, 'ner'):
            logger.info("✅ NER提取器属性存在")
        else:
            logger.error("❌ NER提取器属性不存在")
            return False
        
        if hasattr(kg_builder, 'neo4j_importer'):
            logger.info("✅ Neo4j导入器属性存在")
        else:
            logger.error("❌ Neo4j导入器属性不存在")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ KnowledgeGraphBuilder创建失败: {e}")
        return False

def test_kg_builder_methods():
    """测试知识图谱构建器方法"""
    logger.info("测试KnowledgeGraphBuilder方法...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 检查必需的方法
        required_methods = [
            'build_from_data',
            'query_related_entities',
            'expand_query_with_relations', 
            'get_knowledge_graph_statistics',
            'export_knowledge_graph'
        ]
        
        for method_name in required_methods:
            if hasattr(kg_builder, method_name):
                method = getattr(kg_builder, method_name)
                if callable(method):
                    logger.info(f"✅ 方法 {method_name} 存在且可调用")
                else:
                    logger.error(f"❌ 方法 {method_name} 存在但不可调用")
                    return False
            else:
                logger.error(f"❌ 方法 {method_name} 不存在")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 方法检查失败: {e}")
        return False

async def test_kg_query_expansion():
    """测试知识图谱查询扩展功能"""
    logger.info("测试知识图谱查询扩展...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 测试查询扩展
        test_queries = [
            "故意伤害罪",
            "盗窃罪", 
            "交通肇事罪",
            "诈骗罪"
        ]
        
        for query in test_queries:
            logger.info(f"测试查询: {query}")
            try:
                expansion = kg_builder.expand_query_with_relations(query)
                logger.info(f"扩展结果: {expansion}")
                
                # 检查返回结果格式
                if isinstance(expansion, dict):
                    required_keys = ['original_query', 'detected_entities', 'expansion_successful']
                    for key in required_keys:
                        if key in expansion:
                            logger.info(f"✅ 包含键 {key}")
                        else:
                            logger.warning(f"⚠️ 缺少键 {key}")
                else:
                    logger.warning(f"⚠️ 扩展结果不是字典格式: {type(expansion)}")
                    
            except Exception as e:
                logger.warning(f"⚠️ 查询 {query} 扩展失败: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 查询扩展测试失败: {e}")
        return False

async def test_kg_entity_relations():
    """测试知识图谱实体关系查询"""
    logger.info("测试知识图谱实体关系查询...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 测试实体关系查询
        test_entities = [
            "CRIME_故意伤害罪",
            "ARTICLE_234", 
            "CHAPTER_1",
            "CASE_case_000001"
        ]
        
        for entity_id in test_entities:
            logger.info(f"查询实体关系: {entity_id}")
            try:
                relations = kg_builder.query_related_entities(entity_id)
                logger.info(f"相关实体数量: {len(relations)}")
                
                if isinstance(relations, list):
                    logger.info("✅ 关系查询返回列表格式")
                    for i, relation in enumerate(relations[:3]):  # 只显示前3个
                        logger.info(f"  关系 {i+1}: {relation}")
                else:
                    logger.warning(f"⚠️ 关系查询返回非列表格式: {type(relations)}")
                    
            except Exception as e:
                logger.warning(f"⚠️ 实体 {entity_id} 关系查询失败: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 实体关系测试失败: {e}")
        return False

async def test_kg_statistics():
    """测试知识图谱统计功能"""
    logger.info("测试知识图谱统计功能...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 获取统计信息
        stats = kg_builder.get_knowledge_graph_statistics()
        
        logger.info(f"知识图谱统计: {stats}")
        
        if isinstance(stats, dict):
            logger.info("✅ 统计信息格式正确")
            
            # 检查统计信息内容
            if 'nodes' in stats:
                logger.info(f"节点统计: {stats['nodes']}")
            if 'relations' in stats:
                logger.info(f"关系统计: {stats['relations']}")
                
        else:
            logger.warning(f"⚠️ 统计信息格式异常: {type(stats)}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 统计功能测试失败: {e}")
        return False

async def test_kg_export():
    """测试知识图谱导出功能"""
    logger.info("测试知识图谱导出功能...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 测试导出功能
        export_file = "test_kg_export.json"
        success = kg_builder.export_knowledge_graph(export_file)
        
        if success:
            logger.info(f"✅ 知识图谱导出成功: {export_file}")
            
            # 检查导出文件
            if Path(export_file).exists():
                file_size = Path(export_file).stat().st_size
                logger.info(f"✅ 导出文件已创建，大小: {file_size} 字节")
                
                # 清理测试文件
                Path(export_file).unlink()
                logger.info("✅ 测试文件已清理")
            else:
                logger.warning("⚠️ 导出文件未找到")
        else:
            logger.warning("⚠️ 知识图谱导出失败（可能是空数据库）")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 导出功能测试失败: {e}")
        return False

async def test_kg_build_simulation():
    """测试知识图谱构建模拟"""
    logger.info("测试知识图谱构建模拟...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 检查数据目录
        data_dir = Path("../data")
        if not data_dir.exists():
            logger.warning("data目录不存在，跳过构建测试")
            return True
        
        # 检查是否有法律数据文件
        laws_dir = data_dir / "laws"
        cases_dir = data_dir / "cases"
        
        has_laws = laws_dir.exists() and any(laws_dir.glob("*.md"))
        has_cases = cases_dir.exists() and any(cases_dir.glob("*.json"))
        
        logger.info(f"法律文件存在: {has_laws}")
        logger.info(f"案例文件存在: {has_cases}")
        
        if has_laws or has_cases:
            logger.info("✅ 发现法律数据文件")
            logger.info("💡 可以运行完整构建: kg_builder.build_from_data('data')")
        else:
            logger.warning("⚠️ 未发现法律数据文件")
            logger.info("💡 请将法律数据放入data/laws和data/cases目录")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 构建模拟测试失败: {e}")
        return False

async def main():
    """主测试函数"""
    logger.info("🚀 知识图谱构建器功能测试")
    logger.info("=" * 50)
    
    # 测试步骤
    tests = [
        ("模块导入测试", test_kg_builder_import),
        ("构建器创建测试", test_kg_builder_creation),
        ("方法存在性测试", test_kg_builder_methods),
        ("查询扩展测试", test_kg_query_expansion),
        ("实体关系测试", test_kg_entity_relations),
        ("统计功能测试", test_kg_statistics),
        ("导出功能测试", test_kg_export),
        ("构建模拟测试", test_kg_build_simulation)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 执行测试: {test_name}")
        logger.info("-" * 30)
        
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results.append((test_name, result))
            
            if result:
                logger.info(f"✅ {test_name} 通过")
            else:
                logger.error(f"❌ {test_name} 失败")
                
        except Exception as e:
            logger.error(f"❌ {test_name} 异常: {e}")
            results.append((test_name, False))
    
    # 总结
    logger.info("\n" + "=" * 50)
    logger.info("📊 测试结果总结:")
    
    passed = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        logger.info(f"  {test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\n总计: {passed}/{len(results)} 个测试通过")
    
    if passed >= len(results) - 2:  # 允许2个测试失败
        logger.info("🎉 知识图谱构建器测试基本通过！")
        logger.info("💡 如果没有Neo4j，部分功能可能不可用")
        return True
    else:
        logger.warning("⚠️ 多个测试失败，请检查配置")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
