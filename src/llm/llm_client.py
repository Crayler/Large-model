#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM客户端
支持多个大模型服务商的统一接口
"""

import os
import asyncio
import logging
import httpx
import json
import random
from typing import Optional, Dict, Any, List
from openai import AsyncOpenAI, APIError

logger = logging.getLogger(__name__)

class LLMClient:
    """支持多个LLM服务商的统一客户端"""

    def __init__(self, config):
        self.config = config

        # 检查LLM总开关
        self.llm_enabled = getattr(config, 'LLM_ENABLED', True)
        if not self.llm_enabled:
            logger.info("LLM功能已禁用，跳过所有LLM服务初始化")
            self.cf_client = None
            self.glm_client = None
            self.gemini_client = None
            self.siliconflow_client = None
            return

        # 读取各服务商开关
        self.cf_enabled = getattr(config, 'LLM_PROVIDER_CLOUDFLARE', True)
        self.glm_enabled = getattr(config, 'LLM_PROVIDER_GLM', False)
        self.gemini_enabled = getattr(config, 'LLM_PROVIDER_GEMINI', False)
        self.siliconflow_enabled = getattr(config, 'LLM_PROVIDER_SILICONFLOW', False)
        self.qwen_enabled = getattr(config, 'LLM_PROVIDER_QWEN', False)

        # Cloudflare 配置 (主服务)
        self.cf_config = {
            'account_id': getattr(config, 'CF_ACCOUNT_ID', None),
            'api_token': getattr(config, 'CF_API_TOKEN', None),
            'model': getattr(config, 'CF_MODEL', '@cf/openai/gpt-oss-20b')
        }

        # GLM配置 (备选1)
        self.glm_config = {
            'api_key': getattr(config, 'GLM_API_KEY', None),
            'base_url': getattr(config, 'GLM_BASE_URL', 'https://open.bigmodel.cn/api/paas/v4/'),
            'model': getattr(config, 'GLM_MODEL', 'glm-4')
        }

        # Gemini配置 (备选2)
        self.gemini_config = {
            'api_key': getattr(config, 'GEMINI_API_KEY', None),
            'model': getattr(config, 'GEMINI_MODEL', 'gemini-pro')
        }

        # SiliconFlow配置 (备选3)
        self.siliconflow_config = {
            'api_key': getattr(config, 'SILICONFLOW_API_KEY', None),
            'base_url': getattr(config, 'SILICONFLOW_BASE_URL', 'https://api.siliconflow.cn/v1'),
            'models': getattr(config, 'SILICONFLOW_MODELS', ['Qwen/Qwen2.5-7B-Instruct', 'Qwen/Qwen2.5-14B-Instruct'])
        }

        # Qwen配置 (主服务)
        self.qwen_config = {
            'api_key': getattr(config, 'QWEN_API_KEY', None),
            'base_url': getattr(config, 'QWEN_BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1'),
            'model': getattr(config, 'QWEN_MODEL', 'qwen-plus')
        }

        # 初始化客户端
        self.cf_client = self._create_openai_client(self.cf_config, "Cloudflare") if self.cf_enabled else None
        self.glm_client = self._create_openai_client(self.glm_config, "GLM") if self.glm_enabled else None
        self.gemini_client = self._create_openai_client(self.gemini_config, "Gemini") if self.gemini_enabled else None
        self.siliconflow_client = self._create_openai_client(self.siliconflow_config, "SiliconFlow") if self.siliconflow_enabled else None
        self.qwen_client = self._create_openai_client(self.qwen_config, "Qwen") if self.qwen_enabled else None

        # 失败模型记录
        self.failed_models = set()

        logger.info("LLM客户端初始化完成")

    def _create_openai_client(self, config: Dict[str, Any], service_name: str) -> Optional[AsyncOpenAI]:
        """创建OpenAI兼容客户端"""
        try:
            if not config.get('api_key'):
                logger.warning(f"{service_name} API密钥未配置")
                return None

            return AsyncOpenAI(
                api_key=config['api_key'],
                base_url=config.get('base_url', None)
            )
        except Exception as e:
            logger.error(f"创建{service_name}客户端失败: {e}")
            return None

    async def generate_text(self, prompt: str, max_tokens: int = 1500, temperature: float = 0.2) -> str:
        """生成文本"""
        if not self.llm_enabled:
            logger.warning("LLM功能已禁用，返回空结果")
            return ""
        return await self._try_with_fallback(prompt, max_tokens, temperature)

    async def _try_with_fallback(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """尝试多个服务商，按优先级顺序"""
        
        # 1. 优先尝试 Qwen (如果启用)
        if self.qwen_enabled and self.qwen_client:
            logger.info("🚀 使用Qwen主服务")
            try:
                response = await self.qwen_client.chat.completions.create(
                    model=self.qwen_config['model'],
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Qwen服务失败: {e}")
        
        # 2. 备选 SiliconFlow (如果启用)
        if self.siliconflow_enabled and self.siliconflow_client and self.siliconflow_config['models']:
            logger.info("🔄 切换到SiliconFlow服务")
            
            # 对每个模型进行多次重试（指数退避）
            for model in self.siliconflow_config['models']:
                if model in self.failed_models:
                    continue
                
                # 对每个模型进行最多2次重试
                for attempt in range(2):
                    try:
                        response = await self.siliconflow_client.chat.completions.create(
                            model=model,
                            messages=[{"role": "user", "content": prompt}],
                            max_tokens=max_tokens,
                            temperature=temperature
                        )
                        return response.choices[0].message.content
                    except Exception as e:
                        logger.warning(f"SiliconFlow {model} 尝试 {attempt + 1} 失败: {e}")
                        if attempt == 1:  # 最后一次尝试失败
                            self.failed_models.add(model)
                        await asyncio.sleep(2 ** attempt)  # 指数退避

        # 3. 备选 Cloudflare
        if self.cf_enabled and self.cf_client:
            logger.info("🔄 切换到Cloudflare服务")
            try:
                response = await self.cf_client.chat.completions.create(
                    model=self.cf_config['model'],
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Cloudflare服务失败: {e}")

        # 4. 备选 Gemini
        if self.gemini_enabled and self.gemini_client:
            logger.info("🔄 切换到Gemini服务")
            try:
                response = await self.gemini_client.chat.completions.create(
                    model=self.gemini_config['model'],
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"Gemini服务失败: {e}")

        # 5. 最后备选 GLM
        if self.glm_enabled and self.glm_client:
            logger.info("🔄 切换到GLM服务")
            try:
                response = await self.glm_client.chat.completions.create(
                    model=self.glm_config['model'],
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.warning(f"GLM服务失败: {e}")

        # 所有服务都失败
        logger.error("所有LLM服务都失败，返回空结果")
        return ""

    async def generate_with_context(self, query: str, context: str, 
                                  max_tokens: int = 4500, temperature: float = 0.2) -> str:
        """基于上下文生成回答"""
        prompt = f"""
基于以下法律知识回答用户问题：

上下文信息：
{context}

用户问题：{query}

请提供准确、详细、包含基本信息、犯罪事实、法律定性、共同犯罪中的地位与作用、量刑情节、判决结果等法律回答：
"""
        return await self.generate_text(prompt, max_tokens, temperature)

    def get_available_services(self) -> List[str]:
        """获取可用的服务列表"""
        services = []
        if self.qwen_enabled and self.qwen_client:
            services.append("Qwen")
        if self.cf_enabled and self.cf_client:
            services.append("Cloudflare")
        if self.glm_enabled and self.glm_client:
            services.append("GLM")
        if self.gemini_enabled and self.gemini_client:
            services.append("Gemini")
        if self.siliconflow_enabled and self.siliconflow_client:
            services.append("SiliconFlow")
        return services

    def reset_failed_models(self):
        """重置失败模型列表"""
        self.failed_models.clear()
        logger.info("已重置失败模型列表")

