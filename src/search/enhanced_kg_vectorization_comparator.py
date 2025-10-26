# -*- coding: utf-8 -*-
"""
增强版知识图谱 vs 向量化对比工具
支持使用预生成的向量和chunks数据
"""

from typing import Dict, Any, List
import time
import os
import pickle
import numpy as np
from pathlib import Path

class EnhancedKGVectorizationComparator:
    """增强版知识图谱 vs 向量化对比器"""

    def __init__(self, embedder, kg_builder, data_files=None, use_generated_data=True):
        """
        初始化对比器
        
        Args:
            embedder: 向量化模型
            kg_builder: 知识图谱构建器
            data_files: 原始数据文件列表
            use_generated_data: 是否使用预生成的向量数据
        """
        self.embedder = embedder
        self.kg_builder = kg_builder
        self.data_files = data_files or []
        self.use_generated_data = use_generated_data
        
        # 预生成的向量和chunks数据
        self.generated_chunks = None
        self.generated_vectors = None
        self.generated_metadata = None
        
        # 加载预生成数据
        if self.use_generated_data:
            self._load_generated_data()
    
    def _load_generated_data(self):
        """加载预生成的分离向量和chunks数据"""
        try:
            # 获取项目根目录
            project_root = Path(__file__).parent.parent.parent.absolute()
            
            # 优先尝试分离数据目录
            separated_data_dir = project_root / "processed" / "separated_vectors_chunks"
            if separated_data_dir.exists():
                print(f"使用分离数据目录: {separated_data_dir}")
                self._load_separated_data(separated_data_dir)
                return
            
            # 回退到合并数据目录
            generated_data_dir = project_root / "processed" / "vectors_chunks"
            if generated_data_dir.exists():
                print(f"使用合并数据目录: {generated_data_dir}")
                self._load_merged_data(generated_data_dir)
                return
                
            print(f"未找到预生成数据目录，搜索路径: {separated_data_dir}, {generated_data_dir}")
            self.generated_chunks = None
            self.generated_vectors = None
            self.generated_metadata = None
                
        except Exception as e:
            print(f"加载预生成数据失败: {e}")
            self.generated_chunks = None
            self.generated_vectors = None
            self.generated_metadata = None
    
    def _load_separated_data(self, data_dir: Path):
        """加载分离的数据"""
        all_chunks = []
        all_vectors = []
        all_metadata = []
        
        # 加载文件列表
        files_list_file = data_dir / "files_list.json"
        if files_list_file.exists():
            import json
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
                        
                        print(f"加载文件 {file_name}: {len(file_chunks)} chunks")
                        
                    except Exception as e:
                        print(f"加载文件 {file_name} 失败: {e}")
                        continue
            
            self.generated_chunks = all_chunks
            self.generated_vectors = np.array(all_vectors)
            self.generated_metadata = all_metadata
            
            print(f"加载分离数据完成: {len(all_chunks)} chunks, {self.generated_vectors.shape} vectors")
    
    def _load_merged_data(self, data_dir: Path):
        """加载合并的数据（向后兼容）"""
        # 加载chunks
        chunks_file = data_dir / "all_chunks.pkl"
        if chunks_file.exists():
            with open(chunks_file, 'rb') as f:
                self.generated_chunks = pickle.load(f)
            print(f"加载预生成chunks: {len(self.generated_chunks)} 个")
        
        # 加载向量
        vectors_file = data_dir / "all_vectors.npy"
        if vectors_file.exists():
            self.generated_vectors = np.load(vectors_file)
            print(f"加载预生成向量: {self.generated_vectors.shape}")
        
        # 加载元数据
        metadata_file = data_dir / "metadata.json"
        if metadata_file.exists():
            import json
            with open(metadata_file, 'r', encoding='utf-8') as f:
                self.generated_metadata = json.load(f)
            print(f"加载预生成元数据: {len(self.generated_metadata)} 条")
    
    def _search_generated_vectors(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        使用预生成的向量进行搜索
        """
        if not self.generated_chunks or self.generated_vectors is None or len(self.generated_vectors) == 0:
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
                similarity_score = float(similarity)  # 确保是标量
                if similarity_score > 0.01:  # 相似度阈值
                    chunk_data = self.generated_chunks[chunk_idx]
                    results.append({
                        'text': chunk_data['chunk']['text'],
                        'score': similarity_score,
                        'source': f"generated_{chunk_data['file_name']}",
                        'chunk_type': chunk_data['chunk']['chunk_type'],
                        'file_name': chunk_data['file_name'],
                        'chunk_id': chunk_data['chunk_id']
                    })
            
            return results
            
        except Exception as e:
            print(f"预生成向量搜索失败: {e}")
            return []
    
    def _load_and_vectorize_files(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        从原始文件实时向量化搜索（备用方案）
        """
        results = []
        
        try:
            print(f"开始实时向量化搜索，查询: {query}")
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
                        similarity = np.dot(query_vector, para_vector) / (
                            np.linalg.norm(query_vector) * np.linalg.norm(para_vector)
                        )
                        
                        # 确保similarity是标量
                        similarity_score = float(similarity)
                        
                        # 降低阈值，确保有结果返回
                        if similarity_score > 0.01:  # 进一步降低相似度阈值
                            print(f"找到相似段落 {i}, 相似度: {similarity_score:.4f}")
                            results.append({
                                'text': paragraph,
                                'score': similarity_score,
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
            
            # 获取检测到的实体
            detected_entities = kg_expansion.get('detected_entities', {})
            
            # 查询相关实体关系（如果有检测到的实体）
            if kg_expansion.get('expansion_successful', False):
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
            
            # 如果知识图谱扩展失败或没有结果，尝试直接查询
            if not results:
                print("知识图谱扩展没有结果，尝试直接查询Neo4j...")
                try:
                    # 直接查询Neo4j - 使用更宽松的匹配条件
                    with self.kg_builder.neo4j_importer.driver.session() as session:
                        # 先尝试精确匹配
                        result = session.run("""
                            MATCH (n)
                            WHERE n.crime_name CONTAINS $query 
                               OR n.chapter_title CONTAINS $query
                               OR n.content CONTAINS $query
                            RETURN 
                                n.crime_name as crime_name,
                                n.chapter_title as chapter_title,
                                n.content as content,
                                labels(n)[0] as entity_type
                            LIMIT $top_k
                        """, {"query": query, "top_k": top_k})
                        
                        records = list(result)
                        print(f"精确匹配结果数: {len(records)}")
                        
                        # 如果精确匹配没有结果，尝试关键词匹配
                        if not records:
                            print("精确匹配没有结果，尝试关键词匹配...")
                            # 智能分割中文查询
                            keywords = self._split_chinese_query(query)
                            print(f"关键词列表: {keywords}")
                            for keyword in keywords:
                                if len(keyword) > 1:  # 跳过单字符
                                    print(f"尝试关键词: {keyword}")
                                    result = session.run("""
                                        MATCH (n)
                                        WHERE n.crime_name CONTAINS $keyword 
                                           OR n.chapter_title CONTAINS $keyword
                                           OR n.content CONTAINS $keyword
                                        RETURN 
                                            n.crime_name as crime_name,
                                            n.chapter_title as chapter_title,
                                            n.content as content,
                                            labels(n)[0] as entity_type
                                        LIMIT 5
                                    """, {"keyword": keyword})
                                    keyword_records = list(result)
                                    print(f"关键词 '{keyword}' 匹配结果数: {len(keyword_records)}")
                                    records.extend(keyword_records)
                        
                        print(f"总共找到 {len(records)} 条记录")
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
                        print(f"最终知识图谱搜索结果数: {len(results)}")
                except Exception as e:
                    print(f"直接KG查询失败: {e}")
            
            print(f"知识图谱搜索完成，总结果数: {len(results)}")
            return results[:top_k]
            
        except Exception as e:
            print(f"知识图谱搜索失败: {e}")
            return []
    
    def _split_chinese_query(self, query: str) -> List[str]:
        """智能分割中文查询"""
        keywords = []
        
        # 1. 按空格分割
        space_split = query.split()
        keywords.extend(space_split)
        
        # 2. 提取法律相关关键词
        legal_keywords = [
            "诈骗", "诈骗罪", "合同诈骗", "普通诈骗", "盗窃", "盗窃罪", 
            "抢劫", "抢劫罪", "故意伤害", "故意杀人", "贪污", "受贿",
            "刑法", "民法", "商法", "行政法", "劳动法", "知识产权法",
            "量刑", "刑罚", "处罚", "构成", "要件", "标准", "规定"
        ]
        
        for keyword in legal_keywords:
            if keyword in query and keyword not in keywords:
                keywords.append(keyword)
        
        # 3. 提取罪名关键词（包含"罪"的词）
        import re
        crime_pattern = r'[\u4e00-\u9fff]+罪'
        crimes = re.findall(crime_pattern, query)
        keywords.extend(crimes)
        
        # 4. 去重并过滤
        keywords = list(set(keywords))
        keywords = [k for k in keywords if len(k) > 1]
        
        return keywords
    
    def compare(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """
        对比纯向量化 vs 纯知识图谱搜索
        """
        start_time = time.time()
        
        # 路径1：向量化搜索（优先使用预生成数据）
        vector_start = time.time()
        if self.use_generated_data and self.generated_chunks is not None and len(self.generated_chunks) > 0:
            vector_results = self._search_generated_vectors(query, top_k)
            print(f"使用预生成向量搜索，结果数: {len(vector_results)}")
        else:
            vector_results = self._load_and_vectorize_files(query, top_k)
            print(f"使用实时向量化搜索，结果数: {len(vector_results)}")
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
                    "engine": "pre_generated_vectors" if self.use_generated_data and self.generated_chunks is not None and len(self.generated_chunks) > 0 else "real_time_vectorization",
                    "files_processed": len(self.data_files) if not self.use_generated_data else len(self.generated_chunks)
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
                        "file": r.get("file_name", "").replace("file_", ""),
                        "chunk_type": r.get("chunk_type", "")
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
