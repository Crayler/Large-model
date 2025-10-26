# -*- coding: utf-8 -*-
"""
知识图谱向量化 vs 非向量化 对比工具
提供统一接口对同一查询进行两条路径的效果对比：
- 向量化路径（向量搜索或混合搜索）
- 非向量化路径（仅知识图谱扩展/关系检索）
"""

from typing import Dict, Any, List
import time

class KGVectorizationComparator:
    """向量化与非向量化对比器"""

    def __init__(self, vector_engine, kg_builder, hybrid_engine=None) -> None:
        self.vector_engine = vector_engine
        self.kg_builder = kg_builder
        self.hybrid_engine = hybrid_engine

    def compare(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """
        对比纯向量搜索 vs 向量+知识图谱混合搜索
        """
        start_time = time.time()

        # 路径1：纯向量搜索（不使用知识图谱）
        vector_only_start = time.time()
        vector_only_results = []
        try:
            # 直接使用向量引擎，不使用知识图谱
            vector_only_results = self.vector_engine.search(query, top_k, include_content=True)
        except Exception as e:
            vector_only_results = [{"error": str(e)}]
        vector_only_time = time.time() - vector_only_start

        # 路径2：向量+知识图谱混合搜索
        hybrid_start = time.time()
        hybrid_results = []
        kg_enhancement_info = {}
        try:
            if self.hybrid_engine is not None:
                # 使用混合搜索引擎（包含知识图谱增强）
                hybrid_results = self.hybrid_engine.hybrid_search(query, top_k, include_content=True)
                
                # 获取知识图谱增强信息
                try:
                    kg_expansion = self.kg_builder.expand_query_with_relations(query)
                    kg_enhancement_info = {
                        "expansion_successful": kg_expansion.get("expansion_successful", False),
                        "detected_entities": kg_expansion.get("detected_entities", {}),
                        "kg_relations_count": 0
                    }
                    
                    # 统计知识图谱关系数量
                    if kg_expansion.get("expansion_successful"):
                        detected = kg_expansion.get("detected_entities", {})
                        for etype, entities in detected.items():
                            for ent in entities:
                                entity_id = f"{etype.upper()}_{ent}"
                                rels = self.kg_builder.query_related_entities(entity_id)
                                kg_enhancement_info["kg_relations_count"] += len(rels)
                except Exception as e:
                    kg_enhancement_info = {"error": str(e)}
            else:
                # 如果没有混合引擎，回退到纯向量
                hybrid_results = self.vector_engine.search(query, top_k, include_content=True)
                kg_enhancement_info = {"error": "混合引擎不可用"}
        except Exception as e:
            hybrid_results = [{"error": str(e)}]
        hybrid_time = time.time() - hybrid_start

        total_time = time.time() - start_time

        # 规整输出
        return {
            "query": query,
            "summary": {
                "vector_only": {
                    "num_results": len(vector_only_results),
                    "time_sec": round(vector_only_time, 4),
                    "engine": "pure_vector"
                },
                "vector_plus_kg": {
                    "num_results": len(hybrid_results),
                    "time_sec": round(hybrid_time, 4),
                    "engine": "hybrid_with_kg",
                    "kg_enhancement": kg_enhancement_info
                },
                "total_time_sec": round(total_time, 4)
            },
            "samples": {
                "vector_only": [
                    {
                        "text": r.get("content") or r.get("text", ""),
                        "score": r.get("score"),
                        "source": "pure_vector"
                    }
                    for r in vector_only_results[:min(top_k, 5)]
                ],
                "vector_plus_kg": [
                    {
                        "text": r.get("content") or r.get("text", ""),
                        "score": r.get("score"),
                        "source": r.get("source", "hybrid_with_kg")
                    }
                    for r in hybrid_results[:min(top_k, 5)]
                ]
            }
        }
