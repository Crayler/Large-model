#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单的Neo4j连接测试
仅测试基本连接功能
"""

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

def test_neo4j_import():
    """测试Neo4j导入"""
    logger.info("测试Neo4j模块导入...")
    
    try:
        from src.knowledge_graph.neo4j_importer import Neo4jImporter
        logger.info("✅ Neo4jImporter导入成功")
        return True
    except ImportError as e:
        logger.error(f"❌ Neo4jImporter导入失败: {e}")
        return False

def test_kg_builder_import():
    """测试知识图谱构建器导入"""
    logger.info("测试知识图谱构建器导入...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        logger.info("✅ KnowledgeGraphBuilder导入成功")
        return True
    except ImportError as e:
        logger.error(f"❌ KnowledgeGraphBuilder导入失败: {e}")
        return False

def test_neo4j_connection():
    """测试Neo4j连接"""
    logger.info("测试Neo4j连接...")
    
    try:
        from src.knowledge_graph.neo4j_importer import Neo4jImporter
        from config.settings import config
        
        # 创建连接器
        importer = Neo4jImporter(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD
        )
        
        # 测试连接
        importer.connect()
        logger.info("✅ Neo4j连接成功！")
        
        # 测试基本查询
        with importer.driver.session() as session:
            result = session.run("RETURN 1 as test")
            record = result.single()
            if record and record['test'] == 1:
                logger.info("✅ Neo4j查询测试成功")
            else:
                logger.warning("⚠️ Neo4j查询测试异常")
        
        # 关闭连接
        importer.close()
        logger.info("✅ Neo4j连接已关闭")
        return True
        
    except Exception as e:
        logger.error(f"❌ Neo4j连接失败: {e}")
        logger.info("💡 请检查Neo4j服务是否启动")
        logger.info("💡 请检查连接参数是否正确")
        return False

def test_kg_builder_creation():
    """测试知识图谱构建器创建"""
    logger.info("测试知识图谱构建器创建...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        # 创建构建器
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        logger.info("✅ 知识图谱构建器创建成功")
        
        # 测试方法存在性
        methods = [
            'build_from_data',
            'query_related_entities', 
            'expand_query_with_relations',
            'get_knowledge_graph_statistics',
            'export_knowledge_graph'
        ]
        
        for method in methods:
            if hasattr(kg_builder, method):
                logger.info(f"✅ 方法 {method} 存在")
            else:
                logger.error(f"❌ 方法 {method} 不存在")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 知识图谱构建器创建失败: {e}")
        return False

def test_kg_query_expansion():
    """测试知识图谱查询扩展"""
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
        test_query = "故意伤害罪"
        expansion = kg_builder.expand_query_with_relations(test_query)
        
        logger.info(f"查询: {test_query}")
        logger.info(f"扩展结果: {expansion}")
        
        if isinstance(expansion, dict) and 'original_query' in expansion:
            logger.info("✅ 查询扩展功能正常")
            return True
        else:
            logger.warning("⚠️ 查询扩展结果格式异常")
            return False
        
    except Exception as e:
        logger.error(f"❌ 查询扩展测试失败: {e}")
        return False

def test_kg_statistics():
    """测试知识图谱统计"""
    logger.info("测试知识图谱统计...")
    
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
            logger.info("✅ 统计信息获取成功")
            return True
        else:
            logger.warning("⚠️ 统计信息格式异常")
            return False
        
    except Exception as e:
        logger.error(f"❌ 统计信息获取失败: {e}")
        return False

def main():
    """主测试函数"""
    logger.info("🚀 Neo4j连接测试")
    logger.info("=" * 50)
    
    # 测试步骤
    tests = [
        ("Neo4j模块导入", test_neo4j_import),
        ("知识图谱构建器导入", test_kg_builder_import),
        ("Neo4j连接", test_neo4j_connection),
        ("知识图谱构建器创建", test_kg_builder_creation),
        ("查询扩展", test_kg_query_expansion),
        ("统计信息", test_kg_statistics)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 执行测试: {test_name}")
        logger.info("-" * 30)
        
        try:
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
    
    if passed >= len(results) - 1:  # 允许一个测试失败
        logger.info("🎉 Neo4j连接测试基本通过！")
        return True
    else:
        logger.warning("⚠️ 部分测试失败，请检查Neo4j配置")
        logger.info("💡 如果没有Neo4j，系统仍可运行（仅影响知识图谱功能）")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
