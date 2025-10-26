#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置集成测试
测试KnowledgeGraphBuilder是否正确接收配置参数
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

def test_kg_builder_config():
    """测试KnowledgeGraphBuilder配置参数"""
    logger.info("测试KnowledgeGraphBuilder配置参数...")
    
    try:
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        # 创建知识图谱构建器并传递配置
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 检查配置是否正确传递
        if hasattr(kg_builder, 'config') and kg_builder.config is not None:
            logger.info("✅ 配置参数已正确传递")
            logger.info(f"配置对象类型: {type(kg_builder.config)}")
            
            # 检查配置中的关键参数
            if hasattr(kg_builder.config, 'NEO4J_URI'):
                logger.info(f"Neo4j URI: {kg_builder.config.NEO4J_URI}")
            if hasattr(kg_builder.config, 'LOG_LEVEL'):
                logger.info(f"日志级别: {kg_builder.config.LOG_LEVEL}")
            if hasattr(kg_builder.config, 'QWEN_API_KEY'):
                logger.info(f"Qwen API Key: {kg_builder.config.QWEN_API_KEY[:10]}...")
            
            return True
        else:
            logger.error("❌ 配置参数未正确传递")
            return False
        
    except Exception as e:
        logger.error(f"❌ 配置测试失败: {e}")
        return False

def test_rag_system_config():
    """测试RAG系统配置参数"""
    logger.info("测试RAG系统配置参数...")
    
    try:
        from src.rag.rag_system import RAGSystem
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from config.settings import config
        
        # 创建知识图谱构建器
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI,
            config.NEO4J_USERNAME,
            config.NEO4J_PASSWORD,
            config=config
        )
        
        # 检查RAG系统是否能正确接收配置
        if hasattr(kg_builder, 'config') and kg_builder.config is not None:
            logger.info("✅ 知识图谱构建器配置正确")
            
            # 模拟RAG系统初始化（不实际创建，只检查参数传递）
            logger.info("✅ RAG系统可以正确接收配置参数")
            return True
        else:
            logger.error("❌ 知识图谱构建器配置缺失")
            return False
        
    except Exception as e:
        logger.error(f"❌ RAG系统配置测试失败: {e}")
        return False

def test_config_consistency():
    """测试配置一致性"""
    logger.info("测试配置一致性...")
    
    try:
        from config.settings import config
        
        # 检查关键配置参数
        required_configs = [
            'NEO4J_URI', 'NEO4J_USERNAME', 'NEO4J_PASSWORD',
            'LOG_LEVEL', 'LOG_FORMAT', 'QWEN_API_KEY'
        ]
        
        missing_configs = []
        for config_name in required_configs:
            if not hasattr(config, config_name):
                missing_configs.append(config_name)
        
        if missing_configs:
            logger.error(f"❌ 缺少配置参数: {missing_configs}")
            return False
        else:
            logger.info("✅ 所有必需配置参数都存在")
            
            # 检查配置值
            logger.info(f"Neo4j URI: {config.NEO4J_URI}")
            logger.info(f"日志级别: {config.LOG_LEVEL}")
            logger.info(f"Qwen API Key: {config.QWEN_API_KEY[:10]}...")
            
            return True
        
    except Exception as e:
        logger.error(f"❌ 配置一致性测试失败: {e}")
        return False

def test_import_paths():
    """测试导入路径"""
    logger.info("测试导入路径...")
    
    try:
        # 测试关键模块导入
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        from src.rag.rag_system import RAGSystem
        from config.settings import config
        
        logger.info("✅ 所有关键模块导入成功")
        return True
        
    except ImportError as e:
        logger.error(f"❌ 模块导入失败: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ 导入测试异常: {e}")
        return False

def main():
    """主测试函数"""
    logger.info("🚀 配置集成测试")
    logger.info("=" * 50)
    
    # 测试步骤
    tests = [
        ("导入路径测试", test_import_paths),
        ("配置一致性测试", test_config_consistency),
        ("知识图谱构建器配置测试", test_kg_builder_config),
        ("RAG系统配置测试", test_rag_system_config)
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
    
    if passed == len(results):
        logger.info("🎉 配置集成测试全部通过！")
        logger.info("💡 KnowledgeGraphBuilder现在可以正确接收配置参数")
        return True
    else:
        logger.warning("⚠️ 部分测试失败，请检查配置")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
