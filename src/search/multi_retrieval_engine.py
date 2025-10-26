#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多路召回融合引擎
整合混合搜索、Query2doc和HyDE三种搜索策略
"""

import asyncio
import logging
import time
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict

from .hybrid_search_engine import HybridSearchEngine
from .vector_search_engine import VectorSearchEngine

logger = logging.getLogger(__name__)

class MultiRetrievalEngine:
    """三路召回融合引擎
    
    整合以下三种搜索策略：
    1. 混合搜索 (Hybrid Search): BM25 + 向量搜索融合
    2. Query2doc搜索: LLM生成假设文档片段进行搜索
    3. HyDE搜索: LLM生成假设答案进行搜索
    
    通过加权融合和RRF(Reciprocal Rank Fusion)获得最终结果
    """

    def __init__(self, hybrid_engine, query2doc_enhancer, hyde_enhancer, config):
        """
        初始化多路召回引擎
        
        Args:
            hybrid_engine: 混合搜索引擎
            query2doc_enhancer: Query2doc增强器
            hyde_enhancer: HyDE增强器
            config: 配置对象
        """
        self.hybrid_engine = hybrid_engine
        self.query2doc_enhancer = query2doc_enhancer
        self.hyde_enhancer = hyde_enhancer
        self.config = config

        # 从配置获取权重
        self.hybrid_weight = config.HYBRID_WEIGHT
        self.query2doc_weight = config.QUERY2DOC_WEIGHT
        self.hyde_weight = config.HYDE_WEIGHT

        # 归一化权重
        total_weight = self.hybrid_weight + self.query2doc_weight + self.hyde_weight
        self.hybrid_weight /= total_weight
        self.query2doc_weight /= total_weight
        self.hyde_weight /= total_weight

        logger.info(f"多路召回引擎初始化完成")
        logger.info(f"  - 混合搜索权重: {self.hybrid_weight:.3f}")
        logger.info(f"  - Query2doc权重: {self.query2doc_weight:.3f}")
        logger.info(f"  - HyDE权重: {self.hyde_weight:.3f}")

    async def three_way_retrieval(self, query: str, top_k: int = 20) -> List[Dict]:
        """
        三路召回融合搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            融合后的搜索结果
        """
        logger.debug(f"开始三路召回搜索: {query}")
        start_time = time.time()
        
        try:
            # 并行执行三种搜索策略
            tasks = [
                self._hybrid_search_task(query, top_k),
                self._query2doc_search_task(query, top_k),
                self._hyde_search_task(query, top_k)
            ]
            
            # 等待所有任务完成
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理结果
            hybrid_results = results[0] if not isinstance(results[0], Exception) else []
            query2doc_results = results[1] if not isinstance(results[1], Exception) else []
            hyde_results = results[2] if not isinstance(results[2], Exception) else []
            
            # 融合结果
            fused_results = self._fuse_results(
                hybrid_results, query2doc_results, hyde_results, top_k
            )
            
            elapsed_time = time.time() - start_time
            logger.debug(f"三路召回搜索完成: {len(fused_results)} 个结果，耗时 {elapsed_time:.2f}s")
            
            return fused_results

        except Exception as e:
            logger.error(f"三路召回失败: {e}")
            # 降级到混合搜索
            return await self._fallback_search(query, top_k)

    async def _hybrid_search_task(self, query: str, top_k: int) -> List[Dict]:
        """混合搜索任务"""
        try:
            logger.debug("执行混合搜索")
            # 检查是否是异步方法
            if hasattr(self.hybrid_engine, 'hybrid_search'):
                if asyncio.iscoroutinefunction(self.hybrid_engine.hybrid_search):
                    results = await self.hybrid_engine.hybrid_search(query, top_k)
                else:
                    results = self.hybrid_engine.hybrid_search(query, top_k)
            else:
                logger.error("hybrid_engine没有hybrid_search方法")
                return []

            # 标记来源
            for result in results:
                result['source'] = 'hybrid'
                result['original_query'] = query

            logger.debug(f"混合搜索完成: {len(results)}个结果")
            return results

        except Exception as e:
            logger.error(f"混合搜索失败: {e}")
            return []

    async def _query2doc_search_task(self, query: str, top_k: int) -> List[Dict]:
        """Query2doc搜索任务"""
        try:
            if not self.config.ENABLE_QUERY2DOC:
                logger.debug("Query2doc已禁用")
                return []

            logger.debug("执行Query2doc搜索")

            # 生成增强查询
            enhanced_query = await self.query2doc_enhancer.enhance_query(query)

            # 执行向量搜索
            if hasattr(self.hybrid_engine, 'vector_engine') and hasattr(self.hybrid_engine.vector_engine, 'search'):
                if asyncio.iscoroutinefunction(self.hybrid_engine.vector_engine.search):
                    results = await self.hybrid_engine.vector_engine.search(enhanced_query, top_k, include_content=True)
                else:
                    results = self.hybrid_engine.vector_engine.search(enhanced_query, top_k, include_content=True)
            else:
                logger.error("hybrid_engine.vector_engine没有search方法")
                return []

            # 标记来源和增强信息
            for result in results:
                result['source'] = 'query2doc'
                result['original_query'] = query
                result['enhanced_query'] = enhanced_query

            logger.debug(f"Query2doc搜索完成: {len(results)}个结果")
            return results

        except Exception as e:
            logger.error(f"Query2doc搜索失败: {e}")
            return []

    async def _hyde_search_task(self, query: str, top_k: int) -> List[Dict]:
        """HyDE搜索任务"""
        try:
            if not self.config.ENABLE_HYDE:
                logger.debug("HyDE已禁用")
                return []

            logger.debug("执行HyDE搜索")

            # 生成假设答案
            hypothetical_answer = await self.hyde_enhancer.generate_hypothetical_answer(query)

            # 执行向量搜索
            if hasattr(self.hybrid_engine, 'vector_engine') and hasattr(self.hybrid_engine.vector_engine, 'search'):
                if asyncio.iscoroutinefunction(self.hybrid_engine.vector_engine.search):
                    results = await self.hybrid_engine.vector_engine.search(hypothetical_answer, top_k, include_content=True)
                else:
                    results = self.hybrid_engine.vector_engine.search(hypothetical_answer, top_k, include_content=True)
            else:
                logger.error("hybrid_engine.vector_engine没有search方法")
                return []

            # 标记来源和增强信息
            for result in results:
                result['source'] = 'hyde'
                result['original_query'] = query
                result['hypothetical_answer'] = hypothetical_answer

            logger.debug(f"HyDE搜索完成: {len(results)}个结果")
            return results

        except Exception as e:
            logger.error(f"HyDE搜索失败: {e}")
            return []

    def _fuse_results(self, hybrid_results: List[Dict], query2doc_results: List[Dict], 
                     hyde_results: List[Dict], top_k: int) -> List[Dict]:
        """
        融合三种搜索结果
        
        Args:
            hybrid_results: 混合搜索结果
            query2doc_results: Query2doc搜索结果
            hyde_results: HyDE搜索结果
            top_k: 返回结果数量
            
        Returns:
            融合后的结果
        """
        # 使用RRF (Reciprocal Rank Fusion) 算法
        rrf_scores = defaultdict(float)
        all_results = {}
        
        # 处理混合搜索结果
        for rank, result in enumerate(hybrid_results):
            idx = result['index']
            rrf_scores[idx] += self.hybrid_weight / (60 + rank + 1)  # RRF公式
            all_results[idx] = result
        
        # 处理Query2doc搜索结果
        for rank, result in enumerate(query2doc_results):
            idx = result['index']
            rrf_scores[idx] += self.query2doc_weight / (60 + rank + 1)
            if idx not in all_results:
                all_results[idx] = result
        
        # 处理HyDE搜索结果
        for rank, result in enumerate(hyde_results):
            idx = result['index']
            rrf_scores[idx] += self.hyde_weight / (60 + rank + 1)
            if idx not in all_results:
                all_results[idx] = result
        
        # 按RRF分数排序
        sorted_indices = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
        
        # 构建最终结果
        fused_results = []
        for idx in sorted_indices[:top_k]:
            result = all_results[idx].copy()
            result['rrf_score'] = rrf_scores[idx]
            result['source'] = 'multi_retrieval'
            fused_results.append(result)
        
        return fused_results

    async def _fallback_search(self, query: str, top_k: int) -> List[Dict]:
        """降级搜索 - 当多路召回失败时使用"""
        try:
            logger.warning("多路召回失败，降级到混合搜索")
            if hasattr(self.hybrid_engine, 'hybrid_search'):
                if asyncio.iscoroutinefunction(self.hybrid_engine.hybrid_search):
                    results = await self.hybrid_engine.hybrid_search(query, top_k)
                else:
                    results = self.hybrid_engine.hybrid_search(query, top_k)
            else:
                logger.error("hybrid_engine没有hybrid_search方法")
                return []
            
            for result in results:
                result['source'] = 'fallback_hybrid'
                result['original_query'] = query
            
            return results
            
        except Exception as e:
            logger.error(f"降级搜索也失败: {e}")
            return []

    def get_engine_statistics(self) -> Dict[str, Any]:
        """获取引擎统计信息"""
        return {
            'hybrid_weight': self.hybrid_weight,
            'query2doc_weight': self.query2doc_weight,
            'hyde_weight': self.hyde_weight,
            'query2doc_enabled': self.config.ENABLE_QUERY2DOC,
            'hyde_enabled': self.config.ENABLE_HYDE,
            'vector_engine_stats': self.hybrid_engine.get_search_statistics()
        }

