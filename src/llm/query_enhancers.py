#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询增强器
实现Query2doc和HyDE等查询增强技术
"""

import logging
from typing import Optional, Dict, Any
from .llm_client import LLMClient

logger = logging.getLogger(__name__)

class Query2docEnhancer:
    """Query2doc查询增强器"""
    
    def __init__(self, llm_client: LLMClient):
        """
        初始化Query2doc增强器
        
        Args:
            llm_client: LLM客户端
        """
        self.llm_client = llm_client
        logger.info("Query2doc增强器初始化完成")

    async def enhance_query(self, query: str) -> str:
        """
        使用Query2doc技术增强查询
        
        Args:
            query: 原始查询
            
        Returns:
            增强后的查询
        """
        try:
            prompt = f"""
请基于以下查询生成一个假设的法律文档片段，该片段应该包含回答查询所需的信息：

用户查询：{query}

请生成一个包含相关法律条文、案例或解释的文档片段，格式如下：
"根据相关法律规定，[具体条文内容]...在实际案例中，[案例描述]...因此，[结论]..."

增强查询：
"""
            
            enhanced_query = await self.llm_client.generate_text(prompt, max_tokens=500, temperature=0.3)
            
            if enhanced_query:
                logger.debug(f"Query2doc增强完成: {query} -> {enhanced_query[:100]}...")
                return enhanced_query
            else:
                logger.warning("Query2doc增强失败，返回原始查询")
                return query
                
        except Exception as e:
            logger.error(f"Query2doc增强失败: {e}")
            return query

class HyDEEnhancer:
    """HyDE (Hypothetical Document Embeddings) 增强器"""
    
    def __init__(self, llm_client: LLMClient):
        """
        初始化HyDE增强器
        
        Args:
            llm_client: LLM客户端
        """
        self.llm_client = llm_client
        logger.info("HyDE增强器初始化完成")

    async def generate_hypothetical_answer(self, query: str) -> str:
        """
        生成假设答案用于搜索
        
        Args:
            query: 原始查询
            
        Returns:
            假设答案
        """
        try:
            prompt = f"""
请基于以下法律问题生成一个假设的答案，该答案应该包含相关的法律条文、案例分析和结论：

用户问题：{query}

请生成一个详细的法律回答，包含：
1. 相关法律条文
2. 案例分析
3. 法律解释
4. 结论

假设答案：
"""
            
            hypothetical_answer = await self.llm_client.generate_text(prompt, max_tokens=800, temperature=0.4)
            
            if hypothetical_answer:
                logger.debug(f"HyDE假设答案生成完成: {query} -> {hypothetical_answer[:100]}...")
                return hypothetical_answer
            else:
                logger.warning("HyDE假设答案生成失败，返回原始查询")
                return query
                
        except Exception as e:
            logger.error(f"HyDE假设答案生成失败: {e}")
            return query

class LegalQueryEnhancer:
    """法律查询增强器 - 结合多种技术"""
    
    def __init__(self, llm_client: LLMClient):
        """
        初始化法律查询增强器
        
        Args:
            llm_client: LLM客户端
        """
        self.llm_client = llm_client
        self.query2doc_enhancer = Query2docEnhancer(llm_client)
        self.hyde_enhancer = HyDEEnhancer(llm_client)
        
        logger.info("法律查询增强器初始化完成")

    async def enhance_legal_query(self, query: str, enhancement_type: str = "auto") -> Dict[str, str]:
        """
        增强法律查询
        
        Args:
            query: 原始查询
            enhancement_type: 增强类型 ("auto", "query2doc", "hyde", "both")
            
        Returns:
            增强结果字典
        """
        result = {
            'original_query': query,
            'enhanced_queries': {},
            'enhancement_type': enhancement_type
        }
        
        try:
            if enhancement_type in ["auto", "query2doc", "both"]:
                # Query2doc增强
                query2doc_result = await self.query2doc_enhancer.enhance_query(query)
                result['enhanced_queries']['query2doc'] = query2doc_result
            
            if enhancement_type in ["auto", "hyde", "both"]:
                # HyDE增强
                hyde_result = await self.hyde_enhancer.generate_hypothetical_answer(query)
                result['enhanced_queries']['hyde'] = hyde_result
            
            if enhancement_type == "auto":
                # 自动选择最佳增强方式
                best_enhancement = await self._select_best_enhancement(query, result['enhanced_queries'])
                result['best_enhancement'] = best_enhancement
            
            logger.debug(f"法律查询增强完成: {enhancement_type}")
            return result
            
        except Exception as e:
            logger.error(f"法律查询增强失败: {e}")
            result['error'] = str(e)
            return result

    async def _select_best_enhancement(self, original_query: str, enhanced_queries: Dict[str, str]) -> str:
        """
        选择最佳增强方式
        
        Args:
            original_query: 原始查询
            enhanced_queries: 增强查询字典
            
        Returns:
            最佳增强查询
        """
        try:
            # 使用LLM评估增强效果
            evaluation_prompt = f"""
请评估以下查询增强的效果，选择最适合用于法律文档搜索的版本：

原始查询：{original_query}

Query2doc增强：{enhanced_queries.get('query2doc', '')}

HyDE增强：{enhanced_queries.get('hyde', '')}

请选择最佳版本（query2doc 或 hyde）并说明理由：
"""
            
            evaluation = await self.llm_client.generate_text(evaluation_prompt, max_tokens=200, temperature=0.1)
            
            # 简单的关键词匹配来选择最佳增强
            if "query2doc" in evaluation.lower():
                return enhanced_queries.get('query2doc', original_query)
            elif "hyde" in evaluation.lower():
                return enhanced_queries.get('hyde', original_query)
            else:
                # 默认返回Query2doc
                return enhanced_queries.get('query2doc', original_query)
                
        except Exception as e:
            logger.error(f"选择最佳增强失败: {e}")
            return enhanced_queries.get('query2doc', original_query)



