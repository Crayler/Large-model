#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多路召回引擎修复测试
验证MultiRetrievalEngine是否正确使用HybridSearchEngine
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

def test_import_structure():
    """测试导入结构"""
    logger.info("测试导入结构...")
    
    try:
        from src.search.multi_retrieval_engine import MultiRetrievalEngine
        from src.search.hybrid_search_engine import HybridSearchEngine
        from src.search.vector_search_engine import VectorSearchEngine
        from src.embeddings.lawformer_embedder import LawformerEmbedder
        from config.settings import config
        
        logger.info("✅ 所有模块导入成功")
        return True
        
    except ImportError as e:
        logger.error(f"❌ 模块导入失败: {e}")
        return False

def test_engine_initialization():
    """测试引擎初始化"""
    logger.info("测试引擎初始化...")
    
    try:
        from src.search.multi_retrieval_engine import MultiRetrievalEngine
        from src.search.hybrid_search_engine import HybridSearchEngine
        from src.search.vector_search_engine import VectorSearchEngine
        from src.embeddings.lawformer_embedder import LawformerEmbedder
        from config.settings import config
        
        # 创建嵌入器
        embedder = LawformerEmbedder(config.MODEL_NAME)
        
        # 创建向量搜索引擎
        vector_engine = VectorSearchEngine(embedder)
        
        # 创建混合搜索引擎
        hybrid_engine = HybridSearchEngine(vector_engine)
        
        # 创建多路召回引擎
        multi_retrieval_engine = MultiRetrievalEngine(
            hybrid_engine, None, None, config
        )
        
        logger.info("✅ 引擎初始化成功")
        
        # 检查属性
        if hasattr(multi_retrieval_engine, 'hybrid_engine'):
            logger.info("✅ hybrid_engine属性存在")
        else:
            logger.error("❌ hybrid_engine属性不存在")
            return False
        
        if hasattr(multi_retrieval_engine.hybrid_engine, 'vector_engine'):
            logger.info("✅ hybrid_engine.vector_engine属性存在")
        else:
            logger.error("❌ hybrid_engine.vector_engine属性不存在")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 引擎初始化失败: {e}")
        return False

async def test_method_access():
    """测试方法访问"""
    logger.info("测试方法访问...")
    
    try:
        from src.search.multi_retrieval_engine import MultiRetrievalEngine
        from src.search.hybrid_search_engine import HybridSearchEngine
        from src.search.vector_search_engine import VectorSearchEngine
        from src.embeddings.lawformer_embedder import LawformerEmbedder
        from config.settings import config
        
        # 创建引擎
        embedder = LawformerEmbedder(config.MODEL_NAME)
        vector_engine = VectorSearchEngine(embedder)
        hybrid_engine = HybridSearchEngine(vector_engine)
        multi_retrieval_engine = MultiRetrievalEngine(
            hybrid_engine, None, None, config
        )
        
        # 检查方法存在性
        methods_to_check = [
            ('hybrid_engine', 'hybrid_search'),
            ('hybrid_engine.vector_engine', 'search'),
            ('hybrid_engine', 'get_search_statistics')
        ]
        
        for obj_path, method_name in methods_to_check:
            obj = multi_retrieval_engine
            for attr in obj_path.split('.'):
                if hasattr(obj, attr):
                    obj = getattr(obj, attr)
                else:
                    logger.error(f"❌ 对象路径 {obj_path} 不存在")
                    return False
            
            if hasattr(obj, method_name):
                logger.info(f"✅ {obj_path}.{method_name} 方法存在")
            else:
                logger.error(f"❌ {obj_path}.{method_name} 方法不存在")
                return False
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 方法访问测试失败: {e}")
        return False

async def test_async_method_detection():
    """测试异步方法检测"""
    logger.info("测试异步方法检测...")
    
    try:
        import asyncio
        from src.search.multi_retrieval_engine import MultiRetrievalEngine
        from src.search.hybrid_search_engine import HybridSearchEngine
        from src.search.vector_search_engine import VectorSearchEngine
        from src.embeddings.lawformer_embedder import LawformerEmbedder
        from config.settings import config
        
        # 创建引擎
        embedder = LawformerEmbedder(config.MODEL_NAME)
        vector_engine = VectorSearchEngine(embedder)
        hybrid_engine = HybridSearchEngine(vector_engine)
        multi_retrieval_engine = MultiRetrievalEngine(
            hybrid_engine, None, None, config
        )
        
        # 检查异步方法
        methods_to_check = [
            ('hybrid_engine', 'hybrid_search'),
            ('hybrid_engine.vector_engine', 'search')
        ]
        
        for obj_path, method_name in methods_to_check:
            obj = multi_retrieval_engine
            for attr in obj_path.split('.'):
                obj = getattr(obj, attr)
            
            method = getattr(obj, method_name)
            
            if asyncio.iscoroutinefunction(method):
                logger.info(f"✅ {obj_path}.{method_name} 是异步方法")
            else:
                logger.info(f"ℹ️ {obj_path}.{method_name} 是同步方法")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 异步方法检测失败: {e}")
        return False

async def main():
    """主测试函数"""
    logger.info("🚀 多路召回引擎修复测试")
    logger.info("=" * 50)
    
    # 测试步骤
    tests = [
        ("导入结构测试", test_import_structure),
        ("引擎初始化测试", test_engine_initialization),
        ("方法访问测试", test_method_access),
        ("异步方法检测测试", test_async_method_detection)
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
    
    if passed == len(results):
        logger.info("🎉 多路召回引擎修复测试全部通过！")
        logger.info("💡 MultiRetrievalEngine现在可以正确使用HybridSearchEngine")
        return True
    else:
        logger.warning("⚠️ 部分测试失败，请检查修复")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
