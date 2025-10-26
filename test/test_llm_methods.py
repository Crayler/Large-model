#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM方法测试脚本
测试LLMClient的所有可用方法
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

class LLMMethodsTest:
    """LLM方法测试类"""
    
    def __init__(self):
        self.llm_client = None
        self.initialized = False
    
    async def initialize_llm(self):
        """初始化LLM客户端"""
        print("🤖 正在初始化LLM客户端...")
        
        try:
            self.llm_client = LLMClient(config)
            self.initialized = True
            
            print("✅ LLM客户端初始化完成！")
            
            # 显示可用服务
            available_services = self.llm_client.get_available_services()
            print(f"📊 可用服务: {available_services}")
            
            return True
            
        except Exception as e:
            print(f"❌ LLM客户端初始化失败: {e}")
            logger.error(f"LLM客户端初始化失败: {e}")
            return False
    
    async def test_generate_text(self):
        """测试generate_text方法"""
        print("\n💬 测试generate_text方法")
        print("=" * 40)
        
        test_prompts = [
            "请简单解释什么是故意伤害罪？",
            "盗窃罪的量刑标准是什么？",
            "交通肇事罪的构成要件有哪些？"
        ]
        
        for i, prompt in enumerate(test_prompts, 1):
            print(f"\n📝 测试 {i}: {prompt}")
            print("🤔 正在生成...")
            
            try:
                response = await self.llm_client.generate_text(prompt, max_tokens=200)
                print(f"✅ 生成成功:")
                print(f"回答: {response}")
                
            except Exception as e:
                print(f"❌ 生成失败: {e}")
                logger.error(f"generate_text失败: {e}")
    
    async def test_generate_with_context(self):
        """测试generate_with_context方法"""
        print("\n🧠 测试generate_with_context方法")
        print("=" * 40)
        
        # 测试用例
        test_cases = [
            {
                "query": "故意伤害罪的量刑标准是什么？",
                "context": "故意伤害罪是指故意非法损害他人身体健康的行为。根据刑法第234条，故意伤害他人身体的，处三年以下有期徒刑、拘役或者管制。"
            },
            {
                "query": "盗窃罪和诈骗罪有什么区别？",
                "context": "盗窃罪是指以非法占有为目的，秘密窃取公私财物的行为。诈骗罪是指以非法占有为目的，用虚构事实或者隐瞒真相的方法，骗取数额较大的公私财物的行为。"
            }
        ]
        
        for i, case in enumerate(test_cases, 1):
            print(f"\n📝 测试 {i}: {case['query']}")
            print(f"📚 上下文: {case['context'][:100]}...")
            print("🤔 正在基于上下文生成...")
            
            try:
                response = await self.llm_client.generate_with_context(
                    case['query'], 
                    case['context'], 
                    max_tokens=300
                )
                print(f"✅ 基于上下文生成成功:")
                print(f"回答: {response}")
                
            except Exception as e:
                print(f"❌ 基于上下文生成失败: {e}")
                logger.error(f"generate_with_context失败: {e}")
    
    async def test_llm_services(self):
        """测试LLM服务状态"""
        print("\n🔧 测试LLM服务状态")
        print("=" * 40)
        
        try:
            # 获取可用服务
            available_services = self.llm_client.get_available_services()
            print(f"📊 可用服务: {available_services}")
            
            # 检查各个服务状态
            services_to_check = [
                ('qwen_enabled', 'Qwen服务'),
                ('cf_enabled', 'Cloudflare服务'),
                ('glm_enabled', 'GLM服务'),
                ('gemini_enabled', 'Gemini服务'),
                ('siliconflow_enabled', 'SiliconFlow服务')
            ]
            
            print(f"\n🔍 服务状态检查:")
            for attr_name, service_name in services_to_check:
                if hasattr(self.llm_client, attr_name):
                    status = getattr(self.llm_client, attr_name)
                    print(f"  - {service_name}: {'启用' if status else '禁用'}")
                else:
                    print(f"  - {service_name}: 属性不存在")
            
            # 检查客户端对象
            clients_to_check = [
                ('qwen_client', 'Qwen客户端'),
                ('cf_client', 'Cloudflare客户端'),
                ('glm_client', 'GLM客户端'),
                ('gemini_client', 'Gemini客户端'),
                ('siliconflow_client', 'SiliconFlow客户端')
            ]
            
            print(f"\n🔗 客户端状态检查:")
            for attr_name, client_name in clients_to_check:
                if hasattr(self.llm_client, attr_name):
                    client = getattr(self.llm_client, attr_name)
                    print(f"  - {client_name}: {'已创建' if client else '未创建'}")
                else:
                    print(f"  - {client_name}: 属性不存在")
            
        except Exception as e:
            print(f"❌ 服务状态检查失败: {e}")
            logger.error(f"服务状态检查失败: {e}")
    
    async def test_llm_configuration(self):
        """测试LLM配置"""
        print("\n⚙️ 测试LLM配置")
        print("=" * 40)
        
        try:
            # 检查配置
            config_items = [
                ('llm_enabled', 'LLM总开关'),
                ('qwen_enabled', 'Qwen开关'),
                ('cf_enabled', 'Cloudflare开关'),
                ('glm_enabled', 'GLM开关'),
                ('gemini_enabled', 'Gemini开关'),
                ('siliconflow_enabled', 'SiliconFlow开关')
            ]
            
            print(f"📋 LLM配置检查:")
            for attr_name, config_name in config_items:
                if hasattr(self.llm_client, attr_name):
                    value = getattr(self.llm_client, attr_name)
                    print(f"  - {config_name}: {value}")
                else:
                    print(f"  - {config_name}: 属性不存在")
            
            # 检查API密钥配置
            api_keys = [
                ('qwen_config', 'Qwen API Key'),
                ('cf_config', 'Cloudflare API Token'),
                ('glm_config', 'GLM API Key'),
                ('gemini_config', 'Gemini API Key'),
                ('siliconflow_config', 'SiliconFlow API Key')
            ]
            
            print(f"\n🔑 API密钥配置检查:")
            for attr_name, key_name in api_keys:
                if hasattr(self.llm_client, attr_name):
                    config_obj = getattr(self.llm_client, attr_name)
                    if isinstance(config_obj, dict):
                        # 检查是否有API密钥
                        has_key = any('key' in k.lower() or 'token' in k.lower() 
                                    for k in config_obj.keys())
                        print(f"  - {key_name}: {'已配置' if has_key else '未配置'}")
                    else:
                        print(f"  - {key_name}: 配置对象类型异常")
                else:
                    print(f"  - {key_name}: 配置对象不存在")
            
        except Exception as e:
            print(f"❌ 配置检查失败: {e}")
            logger.error(f"配置检查失败: {e}")
    
    async def test_error_handling(self):
        """测试错误处理"""
        print("\n🛡️ 测试错误处理")
        print("=" * 40)
        
        try:
            # 测试空输入
            print("📝 测试空输入...")
            try:
                response = await self.llm_client.generate_text("", max_tokens=50)
                print(f"空输入结果: '{response}'")
            except Exception as e:
                print(f"空输入处理: {e}")
            
            # 测试超长输入
            print("\n📝 测试超长输入...")
            long_prompt = "请解释" + "法律" * 1000 + "问题"
            try:
                response = await self.llm_client.generate_text(long_prompt, max_tokens=50)
                print(f"超长输入结果: {response[:100]}...")
            except Exception as e:
                print(f"超长输入处理: {e}")
            
            # 测试无效参数
            print("\n📝 测试无效参数...")
            try:
                response = await self.llm_client.generate_text("测试", max_tokens=-1)
                print(f"无效参数结果: '{response}'")
            except Exception as e:
                print(f"无效参数处理: {e}")
            
        except Exception as e:
            print(f"❌ 错误处理测试失败: {e}")
            logger.error(f"错误处理测试失败: {e}")
    
    async def run_complete_test(self):
        """运行完整测试"""
        print("🤖 LLM方法完整测试")
        print("=" * 50)
        print("本测试将验证LLMClient的所有可用方法")
        print()
        
        # 1. 初始化LLM
        if not await self.initialize_llm():
            print("❌ LLM初始化失败，测试终止")
            return
        
        # 2. 测试generate_text方法
        await self.test_generate_text()
        
        # 3. 测试generate_with_context方法
        await self.test_generate_with_context()
        
        # 4. 测试LLM服务状态
        await self.test_llm_services()
        
        # 5. 测试LLM配置
        await self.test_llm_configuration()
        
        # 6. 测试错误处理
        await self.test_error_handling()
        
        print("\n🎉 LLM方法测试完成！")
        print("=" * 50)
        print("总结:")
        print("✅ generate_text: 基础文本生成")
        print("✅ generate_with_context: 基于上下文的生成")
        print("✅ 服务状态检查: 监控LLM服务可用性")
        print("✅ 配置检查: 验证API密钥和配置")
        print("✅ 错误处理: 测试异常情况处理")
        print("感谢使用LLM方法测试！")

async def main():
    """主函数"""
    test = LLMMethodsTest()
    await test.run_complete_test()

if __name__ == "__main__":
    asyncio.run(main())
