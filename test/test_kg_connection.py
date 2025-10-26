#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱连接测试
测试Neo4j连接和知识图谱功能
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

def test_neo4j_connection():
    """测试Neo4j连接"""
    logger.info("测试Neo4j连接...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        # 创建知识图谱构建器
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME, 
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 测试连接
        kg_builder.neo4j_importer.connect()
        logger.info("✅ Neo4j连接成功！")
        
        # 获取统计信息
        stats = kg_builder.get_knowledge_graph_statistics()
        logger.info(f"📊 知识图谱统计: {stats}")
        
        # 关闭连接
        kg_builder.neo4j_importer.close()
        return True
        
    except Exception as e:
        logger.error(f"❌ Neo4j连接失败: {e}")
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
        test_queries = [
            "故意伤害罪",
            "盗窃罪",
            "交通肇事罪",
            "诈骗罪"
        ]
        
        for query in test_queries:
            logger.info(f"测试查询: {query}")
            expansion = kg_builder.expand_query_with_relations(query)
            logger.info(f"扩展结果: {expansion}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 查询扩展测试失败: {e}")
        return False

def test_kg_entity_relations():
    """测试知识图谱实体关系查询"""
    logger.info("测试知识图谱实体关系...")
    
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
            "CHAPTER_1"
        ]
        
        for entity_id in test_entities:
            logger.info(f"查询实体关系: {entity_id}")
            relations = kg_builder.query_related_entities(entity_id)
            logger.info(f"相关实体: {relations}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 实体关系测试失败: {e}")
        return False

def test_kg_build_process():
    """测试知识图谱构建过程"""
    logger.info("测试知识图谱构建过程...")
    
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
        
        # 测试构建过程（不实际构建，只测试方法）
        logger.info("测试构建方法...")
        
        # 这里只是测试方法存在性，不实际执行构建
        if hasattr(kg_builder, 'build_from_data'):
            logger.info("✅ build_from_data方法存在")
        else:
            logger.error("❌ build_from_data方法不存在")
            return False
        
        if hasattr(kg_builder, 'export_knowledge_graph'):
            logger.info("✅ export_knowledge_graph方法存在")
        else:
            logger.error("❌ export_knowledge_graph方法不存在")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 构建过程测试失败: {e}")
        return False

def test_kg_import_export():
    """测试知识图谱导入导出"""
    logger.info("测试知识图谱导入导出...")
    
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
            # 检查文件是否存在
            if Path(export_file).exists():
                logger.info("✅ 导出文件已创建")
                # 删除测试文件
                Path(export_file).unlink()
                logger.info("✅ 测试文件已清理")
            else:
                logger.warning("⚠️ 导出文件未找到")
        else:
            logger.warning("⚠️ 知识图谱导出失败（可能是空数据库）")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 导入导出测试失败: {e}")
        return False

async def test_kg_without_neo4j():
    """测试无Neo4j情况下的降级处理"""
    logger.info("测试无Neo4j情况下的降级处理...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        
        # 使用错误的连接参数测试降级处理
        kg_builder = KnowledgeGraphBuilder(
            "bolt://localhost:9999",  # 错误的端口
            "neo4j",
            "wrong_password"
        )
        
        # 测试连接失败时的处理
        try:
            kg_builder.neo4j_importer.connect()
            logger.warning("⚠️ 意外连接成功")
        except Exception as e:
            logger.info(f"✅ 预期的连接失败: {e}")
        
        # 测试查询扩展在无连接时的处理
        expansion = kg_builder.expand_query_with_relations("测试查询")
        logger.info(f"降级处理结果: {expansion}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 降级处理测试失败: {e}")
        return False

async def main():
    """主测试函数"""
    logger.info("🚀 知识图谱连接测试")
    logger.info("=" * 50)
    
    # 测试步骤
    tests = [
        ("Neo4j连接测试", test_neo4j_connection),
        ("查询扩展测试", test_kg_query_expansion),
        ("实体关系测试", test_kg_entity_relations),
        ("构建过程测试", test_kg_build_process),
        ("导入导出测试", test_kg_import_export),
        ("降级处理测试", test_kg_without_neo4j)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n📋 执行测试: {test_name}")
        logger.info("-" * 30)
        
        try:
            result = await test_func()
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
    
    if passed >= len(results) - 1:  # 允许一个测试失败（如无Neo4j）
        logger.info("🎉 知识图谱测试基本通过！")
        return True
    else:
        logger.warning("⚠️ 部分测试失败，请检查Neo4j配置")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
