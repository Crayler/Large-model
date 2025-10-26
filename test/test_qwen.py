#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试Qwen-Plus配置
验证API连接和基本功能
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

async def test_qwen_connection():
    """测试Qwen连接"""
    logger.info("测试Qwen-Plus连接...")
    
    try:
        from src.llm.llm_client import LLMClient
        from config.settings import config
        
        # 创建LLM客户端
        llm_client = LLMClient(config)
        
        # 检查可用服务
        available_services = llm_client.get_available_services()
        logger.info(f"可用服务: {available_services}")
        
        if "Qwen" not in available_services:
            logger.error("❌ Qwen服务不可用，请检查配置")
            return False
        
        # 测试简单问答
        test_prompt = "请简单介绍一下什么是法律知识图谱？"
        logger.info(f"测试问题: {test_prompt}")
        
        response = await llm_client.generate_text(test_prompt, max_tokens=200, temperature=0.3)
        
        if response:
            logger.info("✅ Qwen-Plus连接成功！")
            logger.info(f"回答: {response[:100]}...")
            return True
        else:
            logger.error("❌ Qwen-Plus返回空结果")
            return False
            
    except Exception as e:
        logger.error(f"❌ Qwen连接测试失败: {e}")
        import traceback
        logger.error(f"详细错误: {traceback.format_exc()}")
        return False

async def test_legal_question():
    """测试法律问题回答"""
    logger.info("测试法律问题回答...")
    
    try:
        from src.llm.llm_client import LLMClient
        from config.settings import config
        
        llm_client = LLMClient(config)
        
        # 法律问题测试
        legal_questions = [
            "什么是故意伤害罪？",
            "盗窃罪的量刑标准是什么？",
            "交通肇事罪的构成要件有哪些？"
        ]
        
        for i, question in enumerate(legal_questions, 1):
            logger.info(f"\n问题 {i}: {question}")
            
            try:
                response = await llm_client.generate_text(question, max_tokens=300, temperature=0.2)
                if response:
                    logger.info(f"✅ 回答: {response[:150]}...")
                else:
                    logger.warning("⚠️ 返回空回答")
            except Exception as e:
                logger.error(f"❌ 问题 {i} 回答失败: {e}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 法律问题测试失败: {e}")
        return False

async def test_rag_system():
    """测试RAG系统"""
    logger.info("测试RAG系统...")
    
    try:
        from main import LegalKnowledgeGraphSystem
        
        # 创建系统实例
        system = LegalKnowledgeGraphSystem()
        
        # 初始化系统（不重建数据）
        logger.info("初始化系统...")
        await system.initialize(rebuild_kg=False, rebuild_vectors=False)
        
        # 测试问答
        test_question = "什么是故意伤害罪？"
        logger.info(f"RAG测试问题: {test_question}")
        
        result = await system.ask_question(test_question, enable_kg=False)
        
        if result['success']:
            logger.info("✅ RAG系统测试成功！")
            logger.info(f"回答: {result['answer'][:200]}...")
            logger.info(f"响应时间: {result['response_time']:.2f}秒")
            return True
        else:
            logger.error(f"❌ RAG系统测试失败: {result.get('error', '未知错误')}")
            return False
            
    except Exception as e:
        logger.error(f"❌ RAG系统测试失败: {e}")
        import traceback
        logger.error(f"详细错误: {traceback.format_exc()}")
        return False

async def main():
    """主测试函数"""
    logger.info("🚀 Qwen-Plus配置测试")
    logger.info("=" * 50)
    
    # 测试步骤
    tests = [
        ("Qwen连接测试", test_qwen_connection),
        ("法律问题测试", test_legal_question),
        ("RAG系统测试", test_rag_system)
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
    
    if passed == len(results):
        logger.info("🎉 所有测试通过！Qwen-Plus配置成功！")
        return True
    else:
        logger.warning("⚠️ 部分测试失败，请检查配置")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
