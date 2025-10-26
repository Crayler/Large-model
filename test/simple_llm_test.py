#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单LLM测试脚本
快速测试LLMClient的基本功能
"""

import asyncio
import logging
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from src.llm.llm_client import LLMClient
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

async def test_llm_basic():
    """测试LLM基本功能"""
    print("🤖 简单LLM测试")
    print("=" * 30)
    
    try:
        # 创建LLM客户端
        print("📱 创建LLM客户端...")
        llm_client = LLMClient(config)
        
        # 检查可用服务
        print("🔍 检查可用服务...")
        available_services = llm_client.get_available_services()
        print(f"可用服务: {available_services}")
        
        # 测试generate_text方法
        print("\n💬 测试generate_text方法...")
        test_prompt = "请简单解释什么是故意伤害罪？"
        print(f"问题: {test_prompt}")
        
        response = await llm_client.generate_text(test_prompt, max_tokens=200)
        print(f"回答: {response}")
        
        # 测试generate_with_context方法
        print("\n🧠 测试generate_with_context方法...")
        context = "故意伤害罪是指故意非法损害他人身体健康的行为。"
        query = "故意伤害罪的量刑标准是什么？"
        print(f"上下文: {context}")
        print(f"问题: {query}")
        
        response = await llm_client.generate_with_context(query, context, max_tokens=200)
        print(f"回答: {response}")
        
        print("\n✅ LLM测试完成！")
        return True
        
    except Exception as e:
        print(f"❌ LLM测试失败: {e}")
        logger.error(f"LLM测试失败: {e}")
        return False

async def main():
    """主函数"""
    success = await test_llm_basic()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    asyncio.run(main())
