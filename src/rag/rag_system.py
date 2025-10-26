#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG (检索增强生成) 系统
整合知识图谱、多路召回和大模型
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..search.multi_retrieval_engine import MultiRetrievalEngine
from ..knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from ..llm.llm_client import LLMClient
from ..llm.query_enhancers import LegalQueryEnhancer

logger = logging.getLogger(__name__)

class RAGSystem:
    """RAG系统 - 检索增强生成"""
    
    def __init__(self, multi_retrieval_engine: MultiRetrievalEngine,
                 knowledge_graph_builder: KnowledgeGraphBuilder,
                 llm_client: LLMClient, config):
        """
        初始化RAG系统
        
        Args:
            multi_retrieval_engine: 多路召回引擎
            knowledge_graph_builder: 知识图谱构建器
            llm_client: LLM客户端
            config: 配置对象
        """
        self.multi_retrieval_engine = multi_retrieval_engine
        self.knowledge_graph_builder = knowledge_graph_builder
        self.llm_client = llm_client
        self.config = config
        
        # 查询增强器
        self.query_enhancer = LegalQueryEnhancer(llm_client)
        
        # 统计信息
        self.stats = {
            'total_queries': 0,
            'successful_queries': 0,
            'kg_enhanced_queries': 0,
            'avg_response_time': 0.0,
            'error_count': 0
        }
        
        logger.info("RAG系统初始化完成")

    async def answer_question(self, question: str, 
                             enable_kg_enhancement: bool = True,
                             max_context_length: int = 4000) -> Dict[str, Any]:
        """
        回答法律问题
        
        Args:
            question: 用户问题
            enable_kg_enhancement: 是否启用知识图谱增强
            max_context_length: 最大上下文长度
            
        Returns:
            回答结果
        """
        start_time = datetime.now()
        self.stats['total_queries'] += 1
        
        try:
            logger.info(f"处理问题: {question}")
            
            # 1. 知识图谱增强查询
            enhanced_query = question
            kg_relations = []
            
            if enable_kg_enhancement:
                try:
                    kg_expansion = self.knowledge_graph_builder.expand_query_with_relations(question)
                    if kg_expansion['expansion_successful']:
                        self.stats['kg_enhanced_queries'] += 1
                        logger.info(f"知识图谱增强成功: {kg_expansion['detected_entities']}")
                        
                        # 获取相关实体关系
                        for entity_type, entities in kg_expansion['detected_entities'].items():
                            for entity in entities:
                                relations = self.knowledge_graph_builder.query_related_entities(
                                    f"{entity_type.upper()}_{entity}"
                                )
                                kg_relations.extend(relations)
                except Exception as e:
                    logger.warning(f"知识图谱增强失败: {e}")
            
            # 2. 多路召回搜索
            search_results = await self.multi_retrieval_engine.three_way_retrieval(question, top_k=20)
            
            # 3. 构建上下文
            context = self._build_context(search_results, kg_relations, max_context_length)
            
            # 4. 生成回答
            answer = await self.llm_client.generate_with_context(
                question, context, max_tokens=4500, temperature=0.2
            )
            
            # 5. 构建结果
            result = {
                'question': question,
                'answer': answer,
                'context_sources': len(search_results),
                'kg_relations': len(kg_relations),
                'response_time': (datetime.now() - start_time).total_seconds(),
                'timestamp': datetime.now().isoformat(),
                'success': True
            }
            
            self.stats['successful_queries'] += 1
            self._update_avg_response_time(result['response_time'])
            
            logger.info(f"问题回答完成: {result['response_time']:.2f}s")
            return result
            
        except Exception as e:
            error_msg = f"回答问题时出错: {e}"
            logger.error(error_msg)
            self.stats['error_count'] += 1
            
            return {
                'question': question,
                'answer': "抱歉，处理您的问题时出现了错误。请稍后重试。",
                'error': error_msg,
                'success': False,
                'timestamp': datetime.now().isoformat()
            }

    def _build_context(self, search_results: List[Dict], kg_relations: List[Dict], 
                      max_length: int) -> str:
        """
        构建上下文信息
        
        Args:
            search_results: 搜索结果
            kg_relations: 知识图谱关系
            max_length: 最大长度
            
        Returns:
            上下文字符串
        """
        context_parts = []
        current_length = 0
        
        # 添加搜索结果
        if search_results:
            context_parts.append("相关法律条文和案例：")
            for i, result in enumerate(search_results[:10]):  # 限制前10个结果
                content = result.get('content', result.get('text', ''))
                if content and current_length + len(content) < max_length:
                    context_parts.append(f"{i+1}. {content}")
                    current_length += len(content)
        
        # 添加知识图谱关系
        if kg_relations and current_length < max_length:
            context_parts.append("\n相关知识关系：")
            for relation in kg_relations[:5]:  # 限制前5个关系
                relation_text = f"- {relation.get('target_type', '')}: {relation.get('context', '')}"
                if current_length + len(relation_text) < max_length:
                    context_parts.append(relation_text)
                    current_length += len(relation_text)
        
        return "\n".join(context_parts)

    def _update_avg_response_time(self, response_time: float):
        """更新平均响应时间"""
        total_queries = self.stats['successful_queries']
        if total_queries == 1:
            self.stats['avg_response_time'] = response_time
        else:
            # 计算移动平均
            self.stats['avg_response_time'] = (
                (self.stats['avg_response_time'] * (total_queries - 1) + response_time) / total_queries
            )

    async def batch_answer_questions(self, questions: List[str]) -> List[Dict[str, Any]]:
        """
        批量回答问题
        
        Args:
            questions: 问题列表
            
        Returns:
            回答结果列表
        """
        logger.info(f"批量处理 {len(questions)} 个问题")
        
        tasks = [self.answer_question(question) for question in questions]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常结果
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                processed_results.append({
                    'question': questions[i],
                    'answer': "处理问题时出现错误",
                    'error': str(result),
                    'success': False,
                    'timestamp': datetime.now().isoformat()
                })
            else:
                processed_results.append(result)
        
        return processed_results

    def get_system_statistics(self) -> Dict[str, Any]:
        """获取系统统计信息"""
        return {
            'rag_stats': self.stats.copy(),
            'multi_retrieval_stats': self.multi_retrieval_engine.get_engine_statistics(),
            'llm_services': self.llm_client.get_available_services(),
            'kg_available': self.knowledge_graph_builder is not None
        }

    def reset_statistics(self):
        """重置统计信息"""
        self.stats = {
            'total_queries': 0,
            'successful_queries': 0,
            'kg_enhanced_queries': 0,
            'avg_response_time': 0.0,
            'error_count': 0
        }
        logger.info("统计信息已重置")



