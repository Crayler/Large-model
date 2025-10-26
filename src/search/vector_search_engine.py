#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量搜索引擎
基于向量相似度的语义搜索
"""

import numpy as np
import logging
from typing import List, Dict, Any, Optional, Union
from sklearn.metrics.pairwise import cosine_similarity
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)

class VectorSearchEngine:
    """向量搜索引擎"""
    
    def __init__(self, embedder, vectors_data: Dict[str, Any] = None):
        """
        初始化向量搜索引擎
        
        Args:
            embedder: 嵌入模型
            vectors_data: 向量数据字典
        """
        self.embedder = embedder
        self.vectors_data = vectors_data or {}
        self.loaded = False
        
        logger.info("向量搜索引擎初始化完成")

    def load_vectors(self, vectors_file: str) -> bool:
        """
        加载向量数据
        
        Args:
            vectors_file: 向量文件路径
            
        Returns:
            是否加载成功
        """
        try:
            with open(vectors_file, 'rb') as f:
                data = pickle.load(f)
            
            # 假设数据格式为 {'embeddings': np.array, 'texts': list}
            if 'embeddings' in data and 'texts' in data:
                self.vectors_data = {
                    'vectors': data['embeddings'],
                    'texts': data['texts'],
                    'metadata': data.get('metadata', [])
                }
                self.loaded = True
                logger.info(f"向量数据加载成功: {len(data['texts'])} 个文本")
                return True
            else:
                logger.error("向量数据格式不正确")
                return False
                
        except Exception as e:
            logger.error(f"加载向量数据失败: {e}")
            return False

    def search(self, query: str, top_k: int = 20, 
               include_content: bool = False) -> List[Dict[str, Any]]:
        """
        执行向量搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            include_content: 是否包含完整内容
            
        Returns:
            搜索结果列表
        """
        if not self.loaded:
            logger.error("向量数据未加载")
            return []
        
        try:
            # 编码查询
            query_vector = self.embedder.encode([query])
            if query_vector is None or len(query_vector) == 0:
                logger.error("查询编码失败")
                return []
            
            # 计算相似度
            similarities = cosine_similarity(
                query_vector, 
                self.vectors_data['vectors']
            )[0]
            
            # 获取top_k结果
            top_indices = np.argsort(similarities)[::-1][:top_k]
            
            results = []
            for idx in top_indices:
                result = {
                    'index': int(idx),
                    'score': float(similarities[idx]),
                    'text': self.vectors_data['texts'][idx],
                    'source': 'vector_search'
                }
                
                if include_content:
                    result['content'] = self.vectors_data['texts'][idx]
                
                # 添加元数据
                if 'metadata' in self.vectors_data and idx < len(self.vectors_data['metadata']):
                    result['metadata'] = self.vectors_data['metadata'][idx]
                
                results.append(result)
            
            logger.debug(f"向量搜索完成: {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"向量搜索失败: {e}")
            return []

    def batch_search(self, queries: List[str], top_k: int = 20) -> List[List[Dict[str, Any]]]:
        """
        批量搜索
        
        Args:
            queries: 查询列表
            top_k: 每个查询返回结果数量
            
        Returns:
            每个查询的搜索结果列表
        """
        results = []
        for query in queries:
            result = self.search(query, top_k)
            results.append(result)
        return results

    def get_embedding_dimension(self) -> int:
        """获取向量维度"""
        if self.loaded and 'vectors' in self.vectors_data:
            return self.vectors_data['vectors'].shape[1]
        return 0

    def get_total_documents(self) -> int:
        """获取总文档数量"""
        if self.loaded and 'vectors' in self.vectors_data:
            return self.vectors_data['vectors'].shape[0]
        return 0



