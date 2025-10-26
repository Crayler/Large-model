# -*- coding: utf-8 -*-
"""
真正的知识图谱 vs 向量化对比工具
- 纯向量化路径：从原始文件实时向量化
- 纯知识图谱路径：仅使用知识图谱关系检索
"""

from typing import Dict, Any, List
import time
import os
from pathlib import Path

class TrueKGVectorizationComparator:
    """真正的知识图谱 vs 向量化对比器"""

    def __init__(self, embedder, kg_builder, data_files=None):
        """
        初始化对比器
        
        Args:
            embedder: 向量化模型
            kg_builder: 知识图谱构建器
            data_files: 原始数据文件列表
        """
        self.embedder = embedder
        self.kg_builder = kg_builder
        self.data_files = data_files or []
        
    def _load_and_vectorize_files(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        从原始文件实时向量化搜索
        """
        results = []
        
        try:
            print(f"开始向量化搜索，查询: {query}")
            print(f"数据文件数: {len(self.data_files)}")
            
            # 对查询进行向量化
            query_vector = self.embedder.encode([query])[0]
            print(f"查询向量维度: {query_vector.shape}")
            
            # 遍历所有数据文件
            for file_path in self.data_files:
                if not os.path.exists(file_path):
                    print(f"文件不存在: {file_path}")
                    continue
                    
                try:
                    print(f"处理文件: {file_path}")
                    
                    # 根据文件类型选择读取方式
                    file_ext = Path(file_path).suffix.lower()
                    
                    if file_ext in ['.txt', '.md', '.csv']:
                        # 文本文件
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                    elif file_ext in ['.json']:
                        # JSON文件
                        import json
                        with open(file_path, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            # 将JSON数据转换为文本
                            if isinstance(data, dict):
                                content = ' '.join([f"{k}: {v}" for k, v in data.items() if isinstance(v, str)])
                            elif isinstance(data, list):
                                content = ' '.join([str(item) for item in data if isinstance(item, str)])
                            else:
                                content = str(data)
                    else:
                        # 其他文件类型，尝试以文本方式读取
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                        except:
                            print(f"无法读取文件: {file_path}")
                            continue
                    
                    # 按段落分割
                    paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
                    print(f"文件段落数: {len(paragraphs)}")
                    
                    # 对每个段落进行向量化
                    for i, paragraph in enumerate(paragraphs):
                        if len(paragraph) < 10:  # 跳过太短的段落
                            continue
                            
                        # 向量化段落
                        para_vector = self.embedder.encode([paragraph])[0]
                        
                        # 计算相似度（使用余弦相似度）
                        import numpy as np
                        similarity = np.dot(query_vector, para_vector) / (
                            np.linalg.norm(query_vector) * np.linalg.norm(para_vector)
                        )
                        
                        # 降低阈值，确保有结果返回
                        if similarity > 0.01:  # 进一步降低相似度阈值
                            print(f"找到相似段落 {i}, 相似度: {similarity:.4f}")
                            results.append({
                                'text': paragraph,
                                'score': float(similarity),
                                'source': f'file_{Path(file_path).name}',
                                'paragraph_index': i
                            })
                        
                except Exception as e:
                    print(f"处理文件 {file_path} 时出错: {e}")
                    continue
            
            # 按相似度排序
            results.sort(key=lambda x: x['score'], reverse=True)
            return results[:top_k]
            
        except Exception as e:
            print(f"向量化搜索失败: {e}")
            return []
    
    def _kg_only_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        纯知识图谱搜索
        """
        results = []
        
        try:
            print(f"开始知识图谱搜索，查询: {query}")
            # 使用知识图谱扩展查询
            kg_expansion = self.kg_builder.expand_query_with_relations(query)
            print(f"知识图谱扩展结果: {kg_expansion}")
            
            if not kg_expansion.get('expansion_successful', False):
                return []
            
            # 获取检测到的实体
            detected_entities = kg_expansion.get('detected_entities', {})
            
            # 查询相关实体关系
            for entity_type, entities in detected_entities.items():
                for entity in entities:
                    entity_id = f"{entity_type.upper()}_{entity}"
                    relations = self.kg_builder.query_related_entities(entity_id)
                    
                    for relation in relations:
                        results.append({
                            'text': relation.get('context', ''),
                            'score': 1.0,  # 知识图谱关系默认高分
                            'source': 'kg_relation',
                            'entity_type': entity_type,
                            'relation_type': relation.get('type', ''),
                            'kg_metadata': relation
                        })
            
            # 如果知识图谱扩展失败，尝试直接查询
            if not results:
                try:
                    # 直接查询Neo4j - 使用更宽松的匹配条件
                    with self.kg_builder.neo4j_importer.driver.session() as session:
                        # 先尝试精确匹配
                        result = session.run("""
                            MATCH (n)
                            WHERE toLower(n.crime_name) CONTAINS toLower($query) 
                               OR toLower(n.chapter_title) CONTAINS toLower($query)
                               OR toLower(n.content) CONTAINS toLower($query)
                            RETURN 
                                n.crime_name as crime_name,
                                n.chapter_title as chapter_title,
                                n.content as content,
                                labels(n)[0] as entity_type
                            LIMIT $top_k
                        """, {"query": query, "top_k": top_k})
                        
                        records = list(result)
                        
                        # 如果精确匹配没有结果，尝试关键词匹配
                        if not records:
                            keywords = query.split()
                            for keyword in keywords:
                                if len(keyword) > 1:  # 跳过单字符
                                    result = session.run("""
                                        MATCH (n)
                                        WHERE toLower(n.crime_name) CONTAINS toLower($keyword) 
                                           OR toLower(n.chapter_title) CONTAINS toLower($keyword)
                                           OR toLower(n.content) CONTAINS toLower($keyword)
                                        RETURN 
                                            n.crime_name as crime_name,
                                            n.chapter_title as chapter_title,
                                            n.content as content,
                                            labels(n)[0] as entity_type
                                        LIMIT 5
                                    """, {"keyword": keyword})
                                    records.extend(list(result))
                        
                        for record in records:
                            content = record.get("content", record.get("crime_name", ""))
                            if content and len(content.strip()) > 0:
                                results.append({
                                    'text': content,
                                    'score': 1.0,
                                    'source': 'kg_direct',
                                    'entity_type': record.get("entity_type", ""),
                                    'relation_type': 'direct_match'
                                })
                except Exception as e:
                    print(f"直接KG查询失败: {e}")
            
            return results[:top_k]
            
        except Exception as e:
            print(f"知识图谱搜索失败: {e}")
            return []
    
    def compare(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """
        对比纯向量化 vs 纯知识图谱搜索
        """
        start_time = time.time()
        
        # 路径1：纯向量化搜索（从文件实时向量化）
        vector_start = time.time()
        vector_results = self._load_and_vectorize_files(query, top_k)
        vector_time = time.time() - vector_start
        
        # 路径2：纯知识图谱搜索
        kg_start = time.time()
        kg_results = self._kg_only_search(query, top_k)
        kg_time = time.time() - kg_start
        
        total_time = time.time() - start_time
        
        return {
            "query": query,
            "summary": {
                "vector_only": {
                    "num_results": len(vector_results),
                    "time_sec": round(vector_time, 4),
                    "engine": "real_time_vectorization",
                    "files_processed": len(self.data_files)
                },
                "kg_only": {
                    "num_results": len(kg_results),
                    "time_sec": round(kg_time, 4),
                    "engine": "knowledge_graph_only"
                },
                "total_time_sec": round(total_time, 4)
            },
            "samples": {
                "vector_only": [
                    {
                        "text": r.get("text", ""),
                        "score": r.get("score"),
                        "source": r.get("source", "vectorization"),
                        "file": r.get("source", "").replace("file_", "")
                    }
                    for r in vector_results[:min(top_k, 5)]
                ],
                "kg_only": [
                    {
                        "text": r.get("text", ""),
                        "score": r.get("score"),
                        "source": r.get("source", "kg"),
                        "entity_type": r.get("entity_type", ""),
                        "relation_type": r.get("relation_type", "")
                    }
                    for r in kg_results[:min(top_k, 5)]
                ]
            }
        }
