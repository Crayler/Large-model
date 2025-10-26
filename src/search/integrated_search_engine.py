#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
集成搜索引擎
整合向量搜索、知识图谱搜索和LLM生成
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from .vector_search_engine import VectorSearchEngine
from .hybrid_search_engine import HybridSearchEngine

logger = logging.getLogger(__name__)

class IntegratedSearchEngine:
    """集成搜索引擎 - 向量搜索 + 知识图谱 + LLM生成"""
    
    def __init__(self, vector_engine: VectorSearchEngine, 
                 hybrid_engine: HybridSearchEngine,
                 kg_builder, llm_client):
        """
        初始化集成搜索引擎
        
        Args:
            vector_engine: 向量搜索引擎
            hybrid_engine: 混合搜索引擎
            kg_builder: 知识图谱构建器
            llm_client: LLM客户端
        """
        self.vector_engine = vector_engine
        self.hybrid_engine = hybrid_engine
        self.kg_builder = kg_builder
        self.llm_client = llm_client
        
        logger.info("集成搜索引擎初始化完成")

    async def search_and_generate(self, user_query: str, top_k: int = 3) -> Dict[str, Any]:
        """
        搜索并生成回答
        
        Args:
            user_query: 用户查询
            top_k: 返回结果数量
            
        Returns:
            搜索结果和生成的回答
        """
        logger.info(f"开始集成搜索: {user_query}")
        start_time = datetime.now()
        
        try:
            # ① 向量库召回相似法律文本
            logger.debug("步骤1: 向量搜索")
            vector_results = self.vector_engine.search(user_query, top_k=top_k)
            vector_context = self._format_vector_context(vector_results)
            
            # ② 知识图谱中查询相关实体关系
            logger.debug("步骤2: 知识图谱搜索")
            kg_results = self.kg_builder.expand_query_with_relations(user_query)
            kg_context = self._format_kg_context(kg_results)
            
            # ③ 混合搜索获取更多相关信息
            logger.debug("步骤3: 混合搜索")
            hybrid_results = self.hybrid_engine.hybrid_search(user_query, top_k=top_k)
            hybrid_context = self._format_hybrid_context(hybrid_results)
            
            # ④ 拼接增强后的prompt
            enhanced_prompt = self._build_enhanced_prompt(
                user_query, vector_context, kg_context, hybrid_context
            )
            
            # ⑤ 生成回答
            logger.debug("步骤4: LLM生成")
            response = await self.llm_client.generate_text(enhanced_prompt, max_tokens=500)
            
            # ⑥ 构建结果
            result = {
                'user_query': user_query,
                'response': response,
                'vector_context': vector_context,
                'kg_context': kg_context,
                'hybrid_context': hybrid_context,
                'vector_results_count': len(vector_results),
                'kg_entities_count': len(kg_results.get('detected_entities', {})),
                'hybrid_results_count': len(hybrid_results),
                'response_time': (datetime.now() - start_time).total_seconds(),
                'timestamp': datetime.now().isoformat(),
                'success': True
            }
            
            logger.info(f"集成搜索完成: {result['response_time']:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"集成搜索失败: {e}")
            return {
                'user_query': user_query,
                'response': f"抱歉，处理您的问题时出现了错误: {e}",
                'error': str(e),
                'success': False,
                'timestamp': datetime.now().isoformat()
            }

    def _format_vector_context(self, vector_results: List[Dict]) -> str:
        """格式化向量搜索结果"""
        if not vector_results:
            return "未找到相关的法律条文。"
        
        context_parts = ["相关法律条文："]
        for i, result in enumerate(vector_results, 1):
            context_parts.append(f"{i}. {result['text']}")
        
        return "\n".join(context_parts)

    def _format_kg_context(self, kg_results: Dict) -> str:
        """格式化知识图谱结果"""
        if not kg_results.get('expansion_successful', False):
            return "未找到相关的知识图谱信息。"
        
        context_parts = ["相关知识关系："]
        detected_entities = kg_results.get('detected_entities', {})
        
        for entity_type, entities in detected_entities.items():
            if entities:
                context_parts.append(f"- {entity_type}: {', '.join(entities)}")
        
        return "\n".join(context_parts)

    def _format_hybrid_context(self, hybrid_results: List[Dict]) -> str:
        """格式化混合搜索结果"""
        if not hybrid_results:
            return "未找到相关的混合搜索结果。"
        
        context_parts = ["综合搜索结果："]
        for i, result in enumerate(hybrid_results, 1):
            source = result.get('source', 'unknown')
            context_parts.append(f"{i}. [{source}] {result['text']}")
        
        return "\n".join(context_parts)

    def _build_enhanced_prompt(self, user_query: str, vector_context: str, 
                              kg_context: str, hybrid_context: str) -> str:
        """构建增强的prompt"""
        return f"""
用户问题：{user_query}

以下是相关的法律知识与图谱信息：

{vector_context}

{kg_context}

{hybrid_context}

请基于以上知识，为用户提供准确、详细的法律回答。回答应该：
1. 直接回答用户的问题
2. 引用相关的法律条文
3. 解释相关的法律概念
4. 提供实用的法律建议

回答：
"""

    async def batch_search_and_generate(self, queries: List[str]) -> List[Dict[str, Any]]:
        """批量搜索并生成回答"""
        logger.info(f"开始批量搜索: {len(queries)} 个查询")
        
        tasks = [self.search_and_generate(query) for query in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    'user_query': queries[i],
                    'response': f"处理查询时出现错误: {result}",
                    'error': str(result),
                    'success': False,
                    'timestamp': datetime.now().isoformat()
                })
            else:
                processed_results.append(result)
        
        return processed_results

    def get_search_statistics(self) -> Dict[str, Any]:
        """获取搜索统计信息"""
        return {
            'vector_engine_loaded': self.vector_engine.loaded,
            'hybrid_engine_stats': self.hybrid_engine.get_search_statistics(),
            'kg_available': self.kg_builder is not None,
            'llm_available': self.llm_client is not None
        }


