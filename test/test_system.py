#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统测试脚本
用于验证各个组件是否正常工作
"""

import os
import sys
import logging
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s:%(funcName)s:%(lineno)d - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def test_imports():
    """测试模块导入"""
    logger.info("开始测试模块导入...")
    
    try:
        # 测试配置导入
        from config.settings import config
        logger.info("✅ 配置模块导入成功")
        
        # 测试数据处理模块
        from src.data_processing.legal_ner import LegalNER
        logger.info("✅ 数据处理模块导入成功")
        
        # 测试嵌入模块
        from src.embeddings.lawformer_embedder import LawformerEmbedder
        logger.info("✅ 嵌入模块导入成功")
        
        # 测试知识图谱模块
        from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
        logger.info("✅ 知识图谱模块导入成功")
        
        # 测试搜索模块
        from src.search.vector_search_engine import VectorSearchEngine
        logger.info("✅ 搜索模块导入成功")
        
        # 测试LLM模块
        from src.llm.llm_client import LLMClient
        logger.info("✅ LLM模块导入成功")
        
        # 测试RAG模块
        from src.rag.rag_system import RAGSystem
        logger.info("✅ RAG模块导入成功")
        
        logger.info("🎉 所有模块导入成功！")
        return True
        
    except ImportError as e:
        logger.error(f"❌ 模块导入失败: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ 其他错误: {e}")
        return False

def test_config():
    """测试配置"""
    logger.info("开始测试配置...")
    
    try:
        from config.settings import config
        
        # 检查必要目录
        required_dirs = ['data', 'logs', 'processed', 'processed/vectors']
        for dir_name in required_dirs:
            dir_path = Path(dir_name)
            if not dir_path.exists():
                dir_path.mkdir(parents=True, exist_ok=True)
                logger.info(f"✅ 创建目录: {dir_name}")
            else:
                logger.info(f"✅ 目录已存在: {dir_name}")
        
        # 检查配置项
        config_items = [
            'MODEL_NAME', 'NEO4J_URI', 'NEO4J_USERNAME', 'NEO4J_PASSWORD',
            'LLM_ENABLED', 'LOG_LEVEL', 'LOG_FORMAT'
        ]
        
        for item in config_items:
            if hasattr(config, item):
                logger.info(f"✅ 配置项 {item}: {getattr(config, item)}")
            else:
                logger.warning(f"⚠️ 配置项 {item} 不存在")
        
        logger.info("🎉 配置测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"❌ 配置测试失败: {e}")
        return False

def test_basic_functionality():
    """测试基本功能"""
    logger.info("开始测试基本功能...")
    
    try:
        # 测试NER
        from src.data_processing.legal_ner import LegalNER
        ner = LegalNER()
        logger.info("✅ NER初始化成功")
        
        # 测试嵌入器
        from src.embeddings.lawformer_embedder import LawformerEmbedder
        embedder = LawformerEmbedder()
        logger.info("✅ 嵌入器初始化成功")
        
        # 测试LLM客户端
        from src.llm.llm_client import LLMClient
        from config.settings import config
        llm_client = LLMClient(config)
        logger.info("✅ LLM客户端初始化成功")
        
        logger.info("🎉 基本功能测试完成！")
        return True
        
    except Exception as e:
        logger.error(f"❌ 基本功能测试失败: {e}")
        return False

def main():
    """主测试函数"""
    logger.info("🚀 开始系统测试...")
    logger.info("=" * 50)
    
    # 测试导入
    if not test_imports():
        logger.error("❌ 模块导入测试失败，请检查依赖安装")
        return False
    
    logger.info("-" * 30)
    
    # 测试配置
    if not test_config():
        logger.error("❌ 配置测试失败，请检查配置文件")
        return False
    
    logger.info("-" * 30)
    
    # 测试基本功能
    if not test_basic_functionality():
        logger.error("❌ 基本功能测试失败，请检查代码")
        return False
    
    logger.info("=" * 50)
    logger.info("🎉 所有测试通过！系统可以正常运行")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

