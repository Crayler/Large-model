#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
混合搜索引擎
结合向量搜索和BM25搜索
"""

import numpy as np
import logging
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi
from collections import defaultdict

from .vector_search_engine import VectorSearchEngine

logger = logging.getLogger(__name__)

class HybridSearchEngine:
    """混合搜索引擎 - 向量搜索 + BM25 + 知识图谱搜索"""
    
    def __init__(self, vector_engine: VectorSearchEngine, 
                 knowledge_graph_builder=None,
                 bm25_weight: float = 0.3, 
                 vector_weight: float = 0.5,
                 kg_weight: float = 0.2):
        """
        初始化混合搜索引擎
        
        Args:
            vector_engine: 向量搜索引擎
            knowledge_graph_builder: 知识图谱构建器
            bm25_weight: BM25权重
            vector_weight: 向量搜索权重
            kg_weight: 知识图谱搜索权重
        """
        self.vector_engine = vector_engine
        self.kg_builder = knowledge_graph_builder
        self.bm25_weight = bm25_weight
        self.vector_weight = vector_weight
        self.kg_weight = kg_weight
        self.bm25_index = None
        self.bm25_loaded = False
        
        # 归一化权重
        total_weight = bm25_weight + vector_weight + kg_weight
        self.bm25_weight /= total_weight
        self.vector_weight /= total_weight
        self.kg_weight /= total_weight
        
        logger.info(f"混合搜索引擎初始化完成")
        logger.info(f"  - BM25权重: {self.bm25_weight:.3f}")
        logger.info(f"  - 向量权重: {self.vector_weight:.3f}")
        logger.info(f"  - 知识图谱权重: {self.kg_weight:.3f}")

    def build_bm25_index(self, texts: List[str]) -> bool:
        """
        构建BM25索引
        
        Args:
            texts: 文本列表
            
        Returns:
            是否构建成功
        """
        try:
            # 分词处理
            tokenized_texts = [text.split() for text in texts]
            
            # 构建BM25索引
            self.bm25_index = BM25Okapi(tokenized_texts)
            self.bm25_loaded = True
            
            logger.info(f"BM25索引构建完成: {len(texts)} 个文档")
            return True
            
        except Exception as e:
            logger.error(f"构建BM25索引失败: {e}")
            return False

    def bm25_search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """
        执行BM25搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            BM25搜索结果
        """
        if not self.bm25_loaded:
            logger.error("BM25索引未构建")
            return []
        
        try:
            # 分词查询
            query_tokens = query.split()
            
            # 计算BM25分数
            scores = self.bm25_index.get_scores(query_tokens)
            
            # 获取top_k结果
            top_indices = np.argsort(scores)[::-1][:top_k]
            
            results = []
            for idx in top_indices:
                if scores[idx] > 0:  # 只返回有分数的结果
                    result = {
                        'index': int(idx),
                        'score': float(scores[idx]),
                        'text': self.vector_engine.vectors_data['texts'][idx],
                        'source': 'bm25_search'
                    }
                    results.append(result)
            
            logger.debug(f"BM25搜索完成: {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"BM25搜索失败: {e}")
            return []

    def kg_search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """
        执行知识图谱搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            知识图谱搜索结果
        """
        if not self.kg_builder:
            logger.debug("知识图谱构建器未提供")
            return []
        
        try:
            # 使用知识图谱扩展查询
            kg_expansion = self.kg_builder.expand_query_with_relations(query)
            
            if not kg_expansion.get('expansion_successful', False):
                logger.debug("知识图谱扩展失败")
                return []
            
            # 获取相关实体关系
            kg_relations = []
            detected_entities = kg_expansion.get('detected_entities', {})
            
            for entity_type, entities in detected_entities.items():
                for entity in entities:
                    relations = self.kg_builder.query_related_entities(
                        f"{entity_type.upper()}_{entity}"
                    )
                    kg_relations.extend(relations)
            
            # 构建知识图谱搜索结果
            results = []
            for i, relation in enumerate(kg_relations[:top_k]):
                result = {
                    'index': f"kg_{i}",  # 使用特殊索引
                    'score': 1.0 - (i * 0.1),  # 简单的分数递减
                    'text': relation.get('context', ''),
                    'source': 'kg_search',
                    'entity_type': relation.get('target_type', ''),
                    'relation_type': relation.get('type', ''),
                    'kg_metadata': relation
                }
                results.append(result)
            
            logger.debug(f"知识图谱搜索完成: {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"知识图谱搜索失败: {e}")
            return []

    def hybrid_search(self, query: str, top_k: int = 20, 
                     include_content: bool = False) -> List[Dict[str, Any]]:
        """
        执行混合搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            include_content: 是否包含完整内容
            
        Returns:
            混合搜索结果
        """
        logger.debug(f"执行混合搜索: {query}")
        
        # 1. 向量搜索
        vector_results = self.vector_engine.search(query, top_k * 2, include_content)
        
        # 2. BM25搜索
        bm25_results = []
        if self.bm25_loaded:
            bm25_results = self.bm25_search(query, top_k * 2)
        
        # 3. 知识图谱搜索
        kg_results = []
        if self.kg_builder:
            kg_results = self.kg_search(query, top_k * 2)
        
        # 4. 融合结果
        if not bm25_results and not kg_results:
            # 如果只有向量搜索可用
            logger.debug("只有向量搜索可用")
            return vector_results[:top_k]
        
        # 归一化分数
        vector_scores = self._normalize_scores([r['score'] for r in vector_results])
        bm25_scores = self._normalize_scores([r['score'] for r in bm25_results])
        kg_scores = self._normalize_scores([r['score'] for r in kg_results])
        
        # 创建分数映射
        score_map = defaultdict(float)
        all_results = {}
        
        # 添加向量搜索分数
        for i, result in enumerate(vector_results):
            idx = result['index']
            score_map[idx] += self.vector_weight * vector_scores[i]
            all_results[idx] = result
        
        # 添加BM25分数
        for i, result in enumerate(bm25_results):
            idx = result['index']
            score_map[idx] += self.bm25_weight * bm25_scores[i]
            if idx not in all_results:
                all_results[idx] = result
        
        # 添加知识图谱分数
        for i, result in enumerate(kg_results):
            idx = result['index']
            score_map[idx] += self.kg_weight * kg_scores[i]
            if idx not in all_results:
                all_results[idx] = result
        
        # 创建融合结果
        fused_results = []
        for idx, score in score_map.items():
            if idx in all_results:
                fused_result = all_results[idx].copy()
                fused_result['score'] = score
                fused_result['source'] = 'hybrid_search'
                fused_results.append(fused_result)
        
        # 按分数排序并返回top_k
        fused_results.sort(key=lambda x: x['score'], reverse=True)
        
        logger.debug(f"混合搜索完成: {len(fused_results)} 个结果")
        return fused_results[:top_k]

    def _normalize_scores(self, scores: List[float]) -> List[float]:
        """归一化分数"""
        if not scores:
            return []
        
        scores = np.array(scores)
        if scores.max() == scores.min():
            return [1.0] * len(scores)
        
        return ((scores - scores.min()) / (scores.max() - scores.min())).tolist()

    def get_search_statistics(self) -> Dict[str, Any]:
        """获取搜索统计信息"""
        return {
            'vector_engine_loaded': self.vector_engine.loaded,
            'bm25_loaded': self.bm25_loaded,
            'kg_available': self.kg_builder is not None,
            'total_documents': self.vector_engine.get_total_documents(),
            'embedding_dimension': self.vector_engine.get_embedding_dimension(),
            'bm25_weight': self.bm25_weight,
            'vector_weight': self.vector_weight,
            'kg_weight': self.kg_weight
        }

