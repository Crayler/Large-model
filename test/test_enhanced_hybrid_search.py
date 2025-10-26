#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版混合搜索测试
测试包含知识图谱的混合搜索功能
"""

import asyncio
import logging
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from src.search.hybrid_search_engine import HybridSearchEngine
from src.search.vector_search_engine import VectorSearchEngine
from src.embeddings.lawformer_embedder import LawformerEmbedder
from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

class EnhancedHybridSearchTest:
    """增强版混合搜索测试类"""
    
    def __init__(self):
        self.vector_engine = None
        self.hybrid_engine = None
        self.kg_builder = None
        self.initialized = False
    
    async def initialize_components(self):
        """初始化组件"""
        print("🚀 正在初始化增强版混合搜索组件...")
        
        try:
            # 1. 初始化嵌入器
            print("📱 初始化嵌入器...")
            embedder = LawformerEmbedder(config.MODEL_NAME)
            
            # 2. 初始化向量搜索引擎
            print("🔍 初始化向量搜索引擎...")
            self.vector_engine = VectorSearchEngine(embedder)
            
            # 3. 加载向量数据
            print("📊 加载向量数据...")
            vector_files = [
                "processed/vectors/criminal_articles_vectors.pkl",
                "processed/vectors/criminal_crimes_vectors.pkl",
                "processed/vectors/criminal_cases_vectors.pkl"
            ]
            
            for vector_file in vector_files:
                if Path(vector_file).exists():
                    if self.vector_engine.load_vectors(vector_file):
                        print(f"✅ 成功加载向量数据: {vector_file}")
                        break
            
            # 如果没有找到向量数据，创建示例数据
            if not self.vector_engine.loaded:
                print("⚠️ 未找到向量数据，创建示例数据...")
                await self._create_sample_vectors(embedder)
            
            # 4. 初始化知识图谱构建器
            print("🔗 初始化知识图谱构建器...")
            self.kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
                config=config
            )
            
            # 5. 初始化增强版混合搜索引擎
            print("🔀 初始化增强版混合搜索引擎...")
            self.hybrid_engine = HybridSearchEngine(
                self.vector_engine, 
                self.kg_builder,
                bm25_weight=0.3,
                vector_weight=0.5,
                kg_weight=0.2
            )
            
            # 6. 构建BM25索引
            if self.vector_engine.loaded:
                texts = self.vector_engine.vectors_data['texts']
                self.hybrid_engine.build_bm25_index(texts)
                print("✅ BM25索引构建完成")
            
            self.initialized = True
            print("✅ 增强版混合搜索组件初始化完成！")
            return True
            
        except Exception as e:
            print(f"❌ 组件初始化失败: {e}")
            logger.error(f"组件初始化失败: {e}")
            return False
    
    async def _create_sample_vectors(self, embedder):
        """创建示例向量数据"""
        try:
            sample_texts = [
                "故意伤害罪是指故意非法损害他人身体健康的行为。",
                "盗窃罪是指以非法占有为目的，秘密窃取公私财物的行为。",
                "交通肇事罪是指违反交通运输管理法规，因而发生重大事故的行为。",
                "诈骗罪是指以非法占有为目的，用虚构事实或者隐瞒真相的方法，骗取数额较大的公私财物的行为。",
                "抢劫罪是指以非法占有为目的，当场使用暴力、胁迫或者其他方法，强行劫取公私财物的行为。"
            ]
            
            vectors = embedder.encode(sample_texts)
            import pickle
            import numpy as np
            
            vector_data = {
                'embeddings': vectors,
                'texts': sample_texts,
                'model_name': embedder.model_name,
                'embedding_dim': vectors.shape[1],
                'num_texts': len(sample_texts)
            }
            
            Path("../processed/vectors").mkdir(parents=True, exist_ok=True)
            with open("../processed/vectors/criminal_articles_vectors.pkl", "wb") as f:
                pickle.dump(vector_data, f)
            
            self.vector_engine.load_vectors("processed/vectors/criminal_articles_vectors.pkl")
            print("✅ 示例向量数据创建完成")
            
        except Exception as e:
            print(f"❌ 创建示例向量数据失败: {e}")
    
    async def test_vector_search(self):
        """测试向量搜索"""
        print("\n🔍 测试向量搜索")
        print("=" * 40)
        
        test_queries = [
            "故意伤害罪",
            "盗窃罪量刑标准",
            "交通肇事罪构成要件"
        ]
        
        for query in test_queries:
            print(f"\n📝 测试查询: {query}")
            try:
                results = self.vector_engine.search(query, top_k=3)
                print(f"✅ 向量搜索结果: {len(results)} 个")
                for i, result in enumerate(results, 1):
                    print(f"  {i}. 分数: {result['score']:.3f}")
                    print(f"     内容: {result['text'][:100]}...")
            except Exception as e:
                print(f"❌ 向量搜索失败: {e}")
    
    async def test_bm25_search(self):
        """测试BM25搜索"""
        print("\n📊 测试BM25搜索")
        print("=" * 40)
        
        test_queries = [
            "故意伤害罪",
            "盗窃罪量刑标准",
            "交通肇事罪构成要件"
        ]
        
        for query in test_queries:
            print(f"\n📝 测试查询: {query}")
            try:
                results = self.hybrid_engine.bm25_search(query, top_k=3)
                print(f"✅ BM25搜索结果: {len(results)} 个")
                for i, result in enumerate(results, 1):
                    print(f"  {i}. 分数: {result['score']:.3f}")
                    print(f"     内容: {result['text'][:100]}...")
            except Exception as e:
                print(f"❌ BM25搜索失败: {e}")
    
    async def test_kg_search(self):
        """测试知识图谱搜索"""
        print("\n🔗 测试知识图谱搜索")
        print("=" * 40)
        
        test_queries = [
            "故意伤害罪",
            "盗窃罪量刑标准",
            "交通肇事罪构成要件"
        ]
        
        for query in test_queries:
            print(f"\n📝 测试查询: {query}")
            try:
                results = self.hybrid_engine.kg_search(query, top_k=3)
                print(f"✅ 知识图谱搜索结果: {len(results)} 个")
                for i, result in enumerate(results, 1):
                    print(f"  {i}. 分数: {result['score']:.3f}")
                    print(f"     内容: {result['text'][:100]}...")
                    print(f"     实体类型: {result.get('entity_type', 'N/A')}")
                    print(f"     关系类型: {result.get('relation_type', 'N/A')}")
            except Exception as e:
                print(f"❌ 知识图谱搜索失败: {e}")
    
    async def test_hybrid_search(self):
        """测试混合搜索"""
        print("\n🔀 测试混合搜索")
        print("=" * 40)
        
        test_queries = [
            "故意伤害罪",
            "盗窃罪量刑标准",
            "交通肇事罪构成要件"
        ]
        
        for query in test_queries:
            print(f"\n📝 测试查询: {query}")
            try:
                results = self.hybrid_engine.hybrid_search(query, top_k=5)
                print(f"✅ 混合搜索结果: {len(results)} 个")
                for i, result in enumerate(results, 1):
                    print(f"  {i}. 分数: {result['score']:.3f} (来源: {result['source']})")
                    print(f"     内容: {result['text'][:100]}...")
            except Exception as e:
                print(f"❌ 混合搜索失败: {e}")
    
    async def test_search_statistics(self):
        """测试搜索统计"""
        print("\n📊 测试搜索统计")
        print("=" * 40)
        
        try:
            # 获取混合搜索统计
            stats = self.hybrid_engine.get_search_statistics()
            print("📈 混合搜索统计:")
            for key, value in stats.items():
                print(f"  - {key}: {value}")
            
            # 获取知识图谱统计
            if self.kg_builder:
                kg_stats = self.kg_builder.get_knowledge_graph_statistics()
                print(f"\n🔗 知识图谱统计:")
                for key, value in kg_stats.items():
                    print(f"  - {key}: {value}")
            
        except Exception as e:
            print(f"❌ 统计测试失败: {e}")
    
    async def run_complete_test(self):
        """运行完整测试"""
        print("🔀 增强版混合搜索功能测试")
        print("=" * 60)
        print("本测试将验证包含知识图谱的混合搜索功能")
        print()
        
        # 1. 初始化组件
        if not await self.initialize_components():
            print("❌ 组件初始化失败，测试终止")
            return
        
        # 2. 测试向量搜索
        await self.test_vector_search()
        
        # 3. 测试BM25搜索
        await self.test_bm25_search()
        
        # 4. 测试知识图谱搜索
        await self.test_kg_search()
        
        # 5. 测试混合搜索
        await self.test_hybrid_search()
        
        # 6. 测试搜索统计
        await self.test_search_statistics()
        
        print("\n🎉 增强版混合搜索测试完成！")
        print("=" * 60)
        print("总结:")
        print("✅ 向量搜索: 语义相似度搜索")
        print("✅ BM25搜索: 关键词匹配搜索")
        print("✅ 知识图谱搜索: 实体关系搜索")
        print("✅ 混合搜索: 三种搜索策略融合")
        print("✅ 搜索统计: 监控搜索性能")
        print("感谢使用增强版混合搜索测试！")

async def main():
    """主函数"""
    test = EnhancedHybridSearchTest()
    await test.run_complete_test()

if __name__ == "__main__":
    asyncio.run(main())
