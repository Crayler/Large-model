#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版混合搜索引擎
支持使用分离的chunks数据和知识图谱
"""

import numpy as np
import logging
import pickle
import json
from typing import List, Dict, Any, Optional
from collections import defaultdict
from pathlib import Path

# 尝试导入BM25，如果没有则使用简单实现
try:
    from rank_bm25 import BM25Okapi
    BM25_AVAILABLE = True
except ImportError:
    BM25_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("rank_bm25未安装，BM25搜索功能将不可用")

logger = logging.getLogger(__name__)

class EnhancedHybridSearchEngine:
    """增强版混合搜索引擎 - 支持分离的chunks数据"""

    def __init__(self, embedder, knowledge_graph_builder=None,
                 bm25_weight: float = 0.3, 
                 vector_weight: float = 0.5,
                 kg_weight: float = 0.2):
        """
        初始化增强版混合搜索引擎
        
        Args:
            embedder: 嵌入模型
            knowledge_graph_builder: 知识图谱构建器
            bm25_weight: BM25权重
            vector_weight: 向量搜索权重
            kg_weight: 知识图谱搜索权重
        """
        self.embedder = embedder
        self.kg_builder = knowledge_graph_builder
        self.bm25_weight = bm25_weight
        self.vector_weight = vector_weight
        self.kg_weight = kg_weight
        
        # 分离的chunks数据
        self.generated_chunks = None
        self.generated_vectors = None
        self.generated_metadata = None
        self.bm25_index = None
        self.bm25_loaded = False
        
        # 兼容性：创建模拟的vector_engine属性
        self.vector_engine = self._create_compatible_vector_engine()
        
        # 归一化权重
        total_weight = bm25_weight + vector_weight + kg_weight
        self.bm25_weight /= total_weight
        self.vector_weight /= total_weight
        self.kg_weight /= total_weight
        
        # 加载分离的chunks数据
        self._load_separated_chunks()
        
        logger.info(f"增强版混合搜索引擎初始化完成")
        logger.info(f"  - BM25权重: {self.bm25_weight:.3f}")
        logger.info(f"  - 向量权重: {self.vector_weight:.3f}")
        logger.info(f"  - 知识图谱权重: {self.kg_weight:.3f}")

    def _create_compatible_vector_engine(self):
        """创建兼容的vector_engine对象"""
        class CompatibleVectorEngine:
            def __init__(self, enhanced_engine):
                self.enhanced_engine = enhanced_engine
                self.loaded = enhanced_engine.generated_chunks is not None and len(enhanced_engine.generated_chunks) > 0
            
            def search(self, query: str, top_k: int = 20, include_content: bool = False):
                """兼容的search方法"""
                return self.enhanced_engine.vector_search(query, top_k)
            
            def get_total_documents(self) -> int:
                """获取总文档数量"""
                return len(self.enhanced_engine.generated_chunks) if self.enhanced_engine.generated_chunks else 0
            
            def get_embedding_dimension(self) -> int:
                """获取向量维度"""
                return self.enhanced_engine.generated_vectors.shape[1] if self.enhanced_engine.generated_vectors is not None else 0
        
        return CompatibleVectorEngine(self)

    def _load_separated_chunks(self):
        """加载分离的chunks数据"""
        try:
            # 获取项目根目录
            project_root = Path(__file__).parent.parent.parent.absolute()
            
            # 尝试分离数据目录
            separated_data_dir = project_root / "processed" / "separated_vectors_chunks"
            if separated_data_dir.exists():
                logger.info(f"加载分离数据目录: {separated_data_dir}")
                self._load_separated_data(separated_data_dir)
                return
            
            # 回退到合并数据目录
            generated_data_dir = project_root / "processed" / "vectors_chunks"
            if generated_data_dir.exists():
                logger.info(f"加载合并数据目录: {generated_data_dir}")
                self._load_merged_data(generated_data_dir)
                return
                
            logger.warning("未找到预生成数据目录")
            self.generated_chunks = None
            self.generated_vectors = None
            self.generated_metadata = None
            # 更新兼容的vector_engine状态
            self.vector_engine.loaded = False
                
        except Exception as e:
            logger.error(f"加载预生成数据失败: {e}")
            self.generated_chunks = None
            self.generated_vectors = None
            self.generated_metadata = None
            # 更新兼容的vector_engine状态
            self.vector_engine.loaded = False

    def _load_separated_data(self, data_dir: Path):
        """加载分离的数据"""
        all_chunks = []
        all_vectors = []
        all_metadata = []
        
        # 加载文件列表
        files_list_file = data_dir / "files_list.json"
        if files_list_file.exists():
            with open(files_list_file, 'r', encoding='utf-8') as f:
                files_list = json.load(f)
            
            # 加载每个文件的数据
            for file_info in files_list:
                file_name = file_info['file_name']
                safe_file_name = "".join(c for c in file_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
                file_dir = data_dir / safe_file_name
                
                if file_dir.exists():
                    try:
                        # 加载chunks
                        chunks_file = file_dir / "chunks.pkl"
                        with open(chunks_file, 'rb') as f:
                            file_chunks = pickle.load(f)
                        
                        # 加载向量
                        vectors_file = file_dir / "vectors.npy"
                        file_vectors = np.load(vectors_file)
                        
                        # 加载文件信息
                        info_file = file_dir / "file_info.json"
                        with open(info_file, 'r', encoding='utf-8') as f:
                            file_info_data = json.load(f)
                        
                        # 为每个chunk添加文件信息
                        for i, (chunk, vector) in enumerate(zip(file_chunks, file_vectors)):
                            chunk_data = {
                                'chunk_id': f"{file_name}_{i}",
                                'file_name': file_name,
                                'file_path': file_info_data['file_path'],
                                'file_type': file_info_data['file_type'],
                                'chunk': chunk,
                                'vector': vector,
                                'timestamp': file_info_data['processing_time']
                            }
                            all_chunks.append(chunk_data)
                            all_vectors.append(vector)
                            all_metadata.append({
                                'chunk_id': chunk_data['chunk_id'],
                                'file_name': file_name,
                                'chunk_type': chunk['chunk_type'],
                                'length': chunk['length']
                            })
                        
                        logger.info(f"加载文件 {file_name}: {len(file_chunks)} chunks")
                        
                    except Exception as e:
                        logger.error(f"加载文件 {file_name} 失败: {e}")
                        continue
            
            self.generated_chunks = all_chunks
            self.generated_vectors = np.array(all_vectors)
            self.generated_metadata = all_metadata
            
            # 更新兼容的vector_engine状态
            self.vector_engine.loaded = len(all_chunks) > 0
            
            # 构建BM25索引
            if all_chunks and BM25_AVAILABLE:
                texts = [chunk['chunk']['text'] for chunk in all_chunks]
                self.bm25_index = BM25Okapi(texts)
                self.bm25_loaded = True
                logger.info(f"BM25索引构建完成: {len(texts)} 个文档")
            elif all_chunks and not BM25_AVAILABLE:
                logger.warning("BM25不可用，跳过BM25索引构建")
            
            logger.info(f"加载分离数据完成: {len(all_chunks)} chunks, {self.generated_vectors.shape} vectors")

    def _load_merged_data(self, data_dir: Path):
        """加载合并的数据（向后兼容）"""
        # 加载chunks
        chunks_file = data_dir / "all_chunks.pkl"
        if chunks_file.exists():
            with open(chunks_file, 'rb') as f:
                self.generated_chunks = pickle.load(f)
            logger.info(f"加载预生成chunks: {len(self.generated_chunks)} 个")
        
        # 加载向量
        vectors_file = data_dir / "all_vectors.npy"
        if vectors_file.exists():
            self.generated_vectors = np.load(vectors_file)
            logger.info(f"加载预生成向量: {self.generated_vectors.shape}")
        
        # 加载元数据
        metadata_file = data_dir / "metadata.json"
        if metadata_file.exists():
            with open(metadata_file, 'r', encoding='utf-8') as f:
                self.generated_metadata = json.load(f)
            logger.info(f"加载预生成元数据: {len(self.generated_metadata)} 条")
        
        # 更新兼容的vector_engine状态
        self.vector_engine.loaded = self.generated_chunks is not None and len(self.generated_chunks) > 0
        
        # 构建BM25索引
        if self.generated_chunks and BM25_AVAILABLE:
            texts = [chunk['text'] for chunk in self.generated_chunks]
            self.bm25_index = BM25Okapi(texts)
            self.bm25_loaded = True
            logger.info(f"BM25索引构建完成: {len(texts)} 个文档")
        elif self.generated_chunks and not BM25_AVAILABLE:
            logger.warning("BM25不可用，跳过BM25索引构建")

    def vector_search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """向量搜索"""
        if not self.generated_chunks or self.generated_vectors is None or len(self.generated_vectors) == 0:
            logger.warning("向量数据未加载")
            return []
        
        try:
            # 对查询进行向量化
            query_vector = self.embedder.encode([query])[0]
            
            # 计算与所有预生成向量的相似度
            similarities = []
            for i, chunk_vector in enumerate(self.generated_vectors):
                # 计算余弦相似度
                similarity = np.dot(query_vector, chunk_vector) / (
                    np.linalg.norm(query_vector) * np.linalg.norm(chunk_vector)
                )
                # 确保similarity是标量
                similarity_score = float(similarity)
                similarities.append((i, similarity_score))
            
            # 按相似度排序
            similarities.sort(key=lambda x: x[1], reverse=True)
            
            # 返回top_k结果
            results = []
            for i, (chunk_idx, similarity) in enumerate(similarities[:top_k]):
                if similarity > 0.01:  # 相似度阈值
                    chunk_data = self.generated_chunks[chunk_idx]
                    results.append({
                        'index': chunk_idx,
                        'score': similarity,
                        'text': chunk_data['chunk']['text'],
                        'source': f"vector_{chunk_data['file_name']}",
                        'chunk_type': chunk_data['chunk']['chunk_type'],
                        'file_name': chunk_data['file_name'],
                        'chunk_id': chunk_data['chunk_id']
                    })
            
            logger.debug(f"向量搜索完成: {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"向量搜索失败: {e}")
            return []

    def bm25_search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """BM25搜索"""
        if not BM25_AVAILABLE:
            logger.warning("BM25不可用")
            return []
        
        if not self.bm25_loaded or not self.generated_chunks:
            logger.warning("BM25索引未构建")
            return []
        
        try:
            # 分词查询
            query_tokens = query.split()
            
            # 获取BM25分数
            scores = self.bm25_index.get_scores(query_tokens)
            
            # 获取top_k结果
            top_indices = np.argsort(scores)[::-1][:top_k]
            
            results = []
            for idx in top_indices:
                if scores[idx] > 0:  # 只返回有分数的结果
                    chunk_data = self.generated_chunks[idx]
                    results.append({
                        'index': int(idx),
                        'score': float(scores[idx]),
                        'text': chunk_data['chunk']['text'],
                        'source': f"bm25_{chunk_data['file_name']}",
                        'chunk_type': chunk_data['chunk']['chunk_type'],
                        'file_name': chunk_data['file_name'],
                        'chunk_id': chunk_data['chunk_id']
                    })
            
            logger.debug(f"BM25搜索完成: {len(results)} 个结果")
            return results
            
        except Exception as e:
            logger.error(f"BM25搜索失败: {e}")
            return []

    def kg_search(self, query: str, top_k: int = 20) -> List[Dict[str, Any]]:
        """知识图谱搜索"""
        if not self.kg_builder:
            logger.warning("知识图谱构建器未初始化")
            return []
        
        try:
            # 使用知识图谱构建器进行搜索
            kg_expansion = self.kg_builder.expand_query_with_relations(query)
            
            results = []
            if kg_expansion.get("expansion_successful", False):
                detected_entities = kg_expansion.get("detected_entities", {})
                
                # 将实体信息转换为搜索结果
                for entity_type, entities in detected_entities.items():
                    for entity in entities:
                        results.append({
                            'index': len(results),  # 使用递增索引
                            'score': 1.0,  # 知识图谱结果给固定分数
                            'text': f"{entity_type}: {entity}",
                            'source': f"kg_{entity_type}",
                            'entity_type': entity_type,
                            'entity': entity,
                            'chunk_type': 'kg_entity'
                        })
            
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
        vector_results = self.vector_search(query, top_k * 2)
        
        # 2. BM25搜索
        bm25_results = []
        if BM25_AVAILABLE and self.bm25_loaded:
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
        
        # 按融合分数排序
        sorted_results = sorted(score_map.items(), key=lambda x: x[1], reverse=True)
        
        # 构建最终结果
        final_results = []
        for idx, score in sorted_results[:top_k]:
            result = all_results[idx].copy()
            result['score'] = score
            result['fusion_score'] = score
            final_results.append(result)
        
        logger.debug(f"混合搜索完成: {len(final_results)} 个结果")
        return final_results

    def _normalize_scores(self, scores: List[float]) -> List[float]:
        """归一化分数"""
        if not scores:
            return []
        
        min_score = min(scores)
        max_score = max(scores)
        
        if max_score == min_score:
            return [1.0] * len(scores)
        
        return [(score - min_score) / (max_score - min_score) for score in scores]

    def get_stats(self) -> Dict[str, Any]:
        """获取搜索引擎统计信息"""
        return {
            'chunks_loaded': len(self.generated_chunks) if self.generated_chunks else 0,
            'vectors_loaded': self.generated_vectors.shape[0] if self.generated_vectors is not None else 0,
            'bm25_loaded': self.bm25_loaded,
            'kg_available': self.kg_builder is not None,
            'weights': {
                'vector': self.vector_weight,
                'bm25': self.bm25_weight,
                'kg': self.kg_weight
            }
        }

    def get_search_statistics(self) -> Dict[str, Any]:
        """获取搜索统计信息（兼容原始HybridSearchEngine接口）"""
        try:
            return {
                'vector_engine_loaded': self.generated_chunks is not None and len(self.generated_chunks) > 0,
                'bm25_loaded': self.bm25_loaded,
                'kg_available': self.kg_builder is not None,
                'total_documents': len(self.generated_chunks) if self.generated_chunks else 0,
                'embedding_dimension': self.generated_vectors.shape[1] if self.generated_vectors is not None else 0,
                'bm25_weight': self.bm25_weight,
                'vector_weight': self.vector_weight,
                'kg_weight': self.kg_weight,
                'enhanced_engine': True,  # 标识这是增强版引擎
                'data_source': 'separated_chunks' if self.generated_chunks else 'none'
            }
        except Exception as e:
            logger.error(f"获取搜索统计信息失败: {e}")
            return {
                'vector_engine_loaded': False,
                'bm25_loaded': False,
                'kg_available': False,
                'total_documents': 0,
                'embedding_dimension': 0,
                'bm25_weight': self.bm25_weight,
                'vector_weight': self.vector_weight,
                'kg_weight': self.kg_weight,
                'enhanced_engine': True,
                'data_source': 'error'
            }