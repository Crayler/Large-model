#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
法律知识图谱系统主程序
整合所有组件，提供完整的RAG功能
"""

import asyncio
import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional, List

# 导入配置
from config.settings import config

# 导入核心组件
from src.data_processing.legal_ner import LegalNER
from src.embeddings.lawformer_embedder import LawformerEmbedder
from src.embeddings.vector_processor import VectorProcessor
from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from src.search.vector_search_engine import VectorSearchEngine
from src.search.hybrid_search_engine import HybridSearchEngine
from src.search.multi_retrieval_engine import MultiRetrievalEngine
from src.llm.llm_client import LLMClient
from src.llm.query_enhancers import Query2docEnhancer, HyDEEnhancer
from src.rag.rag_system import RAGSystem

# 配置日志
import os
os.makedirs('logs', exist_ok=True)

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    handlers=[
        logging.FileHandler('logs/legal_kg_system.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LegalKnowledgeGraphSystem:
    """法律知识图谱系统主类"""
    
    def __init__(self):
        """初始化系统"""
        self.config = config
        self.rag_system = None
        self.embedder = None
        self.initialized = False
        
        # 创建必要目录
        config.create_directories()
        
        logger.info("法律知识图谱系统初始化开始")

    async def initialize(self, rebuild_kg: bool = False, rebuild_vectors: bool = False):
        """
        初始化系统组件
        
        Args:
            rebuild_kg: 是否重建知识图谱
            rebuild_vectors: 是否重建向量
        """
        try:
            logger.info("开始初始化系统组件...")
            
            # 1. 初始化嵌入模型
            logger.info("初始化嵌入模型...")
            self.embedder = LawformerEmbedder(config.MODEL_NAME)
            
            # 2. 数据预处理和向量化
            if rebuild_vectors:
                await self._rebuild_vectors(self.embedder)
            
            # 3. 构建知识图谱
            if rebuild_kg:
                await self._rebuild_knowledge_graph()
            
            # 4. 初始化搜索引擎
            logger.info("初始化搜索引擎...")
            hybrid_engine = await self._initialize_search_engine(self.embedder)
            
            # 5. 初始化LLM客户端
            logger.info("初始化LLM客户端...")
            llm_client = LLMClient(config)
            
            # 6. 初始化查询增强器
            query2doc_enhancer = Query2docEnhancer(llm_client)
            hyde_enhancer = HyDEEnhancer(llm_client)
            
            # 7. 初始化多路召回引擎
            multi_retrieval_engine = MultiRetrievalEngine(
                hybrid_engine, query2doc_enhancer, hyde_enhancer, config
            )
            
            # 8. 初始化知识图谱构建器
            kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
                config=config
            )
            
            # 9. 初始化RAG系统
            logger.info("初始化RAG系统...")
            self.rag_system = RAGSystem(
                multi_retrieval_engine, kg_builder, llm_client, config
            )
            
            self.initialized = True
            logger.info("系统初始化完成！")
            
        except Exception as e:
            logger.error(f"系统初始化失败: {e}")
            # 提供更详细的错误信息
            import traceback
            logger.error(f"详细错误信息: {traceback.format_exc()}")
            raise

    async def _rebuild_vectors(self, embedder: LawformerEmbedder):
        """重建向量数据"""
        logger.info("重建向量数据...")
        
        # 1. 提取实体
        ner = LegalNER()
        entities_data = ner.extract_entities_from_data("data")
        
        # 2. 向量化处理
        vector_processor = VectorProcessor()
        vector_results = vector_processor.process_entities_from_ner(entities_data)
        
        logger.info(f"向量化完成: {vector_results}")

    async def _rebuild_knowledge_graph(self):
        """重建知识图谱"""
        logger.info("重建知识图谱...")
        
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
            config=config
        )
        
        build_results = kg_builder.build_from_data("data", clear_database=True)
        logger.info(f"知识图谱构建完成: {build_results}")

    async def _initialize_search_engine(self, embedder: LawformerEmbedder) -> HybridSearchEngine:
        """初始化搜索引擎"""
        # 加载向量数据
        vector_engine = VectorSearchEngine(embedder)
        
        # 尝试加载不同类型的向量数据
        vector_files = [
            "processed/vectors/criminal_articles_vectors.pkl",
            "processed/vectors/criminal_crimes_vectors.pkl",
            "processed/vectors/criminal_cases_vectors.pkl"
        ]
        
        for vector_file in vector_files:
            if Path(vector_file).exists():
                if vector_engine.load_vectors(vector_file):
                    logger.info(f"成功加载向量数据: {vector_file}")
                    break
        
        # 如果没有找到向量数据，创建示例数据
        if not vector_engine.loaded:
            logger.warning("未找到向量数据，创建示例数据...")
            await self._create_sample_vectors(embedder, vector_engine)
        
        # 初始化知识图谱构建器
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
            config=config
        )
        
        # 初始化增强版混合搜索引擎（使用分离的chunks数据）
        from src.search.enhanced_hybrid_search_engine import EnhancedHybridSearchEngine
        hybrid_engine = EnhancedHybridSearchEngine(embedder, kg_builder)
        
        # 如果增强版引擎没有加载到数据，回退到原始引擎
        if not hybrid_engine.generated_chunks:
            logger.warning("增强版引擎未加载到数据，使用原始混合搜索引擎")
            from src.search.hybrid_search_engine import HybridSearchEngine
            hybrid_engine = HybridSearchEngine(vector_engine, kg_builder)
            
            # 构建BM25索引
            if vector_engine.loaded:
                texts = vector_engine.vectors_data['texts']
                hybrid_engine.build_bm25_index(texts)
        
        return hybrid_engine

    async def _create_sample_vectors(self, embedder: LawformerEmbedder, vector_engine: VectorSearchEngine):
        """创建示例向量数据"""
        try:
            # 创建示例法律文本
            sample_texts = [
                "故意伤害罪是指故意非法损害他人身体健康的行为。",
                "盗窃罪是指以非法占有为目的，秘密窃取公私财物的行为。",
                "交通肇事罪是指违反交通运输管理法规，因而发生重大事故的行为。",
                "诈骗罪是指以非法占有为目的，用虚构事实或者隐瞒真相的方法，骗取数额较大的公私财物的行为。",
                "抢劫罪是指以非法占有为目的，当场使用暴力、胁迫或者其他方法，强行劫取公私财物的行为。"
            ]
            
            # 生成向量
            vectors = embedder.encode(sample_texts)
            
            # 保存向量数据
            import pickle
            import numpy as np
            
            vector_data = {
                'embeddings': vectors,
                'texts': sample_texts,
                'model_name': embedder.model_name,
                'embedding_dim': vectors.shape[1],
                'num_texts': len(sample_texts)
            }
            
            # 确保目录存在
            Path("processed/vectors").mkdir(parents=True, exist_ok=True)
            
            # 保存到文件
            with open("processed/vectors/criminal_articles_vectors.pkl", "wb") as f:
                pickle.dump(vector_data, f)
            
            # 加载到向量引擎
            vector_engine.load_vectors("processed/vectors/criminal_articles_vectors.pkl")
            
            logger.info("示例向量数据创建完成")
            
        except Exception as e:
            logger.error(f"创建示例向量数据失败: {e}")

    async def ask_question(self, question: str, enable_kg: bool = True) -> Dict[str, Any]:
        """
        回答问题
        
        Args:
            question: 用户问题
            enable_kg: 是否启用知识图谱增强
            
        Returns:
            回答结果
        """
        if not self.initialized:
            raise RuntimeError("系统未初始化，请先调用 initialize()")
        
        return await self.rag_system.answer_question(question, enable_kg)

    async def batch_ask_questions(self, questions: List[str]) -> List[Dict[str, Any]]:
        """
        批量回答问题
        
        Args:
            questions: 问题列表
            
        Returns:
            回答结果列表
        """
        if not self.initialized:
            raise RuntimeError("系统未初始化，请先调用 initialize()")
        
        return await self.rag_system.batch_answer_questions(questions)

    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态"""
        if not self.initialized:
            return {'status': 'not_initialized'}
        
        return {
            'status': 'initialized',
            'statistics': self.rag_system.get_system_statistics(),
            'config': {
                'model_name': config.MODEL_NAME,
                'neo4j_uri': config.NEO4J_URI,
                'llm_enabled': config.LLM_ENABLED
            }
        }

async def main():
    """主函数 - 演示系统使用"""
    print("🏛️ 法律知识图谱系统启动")
    print("=" * 50)
    
    # 创建系统实例
    system = LegalKnowledgeGraphSystem()
    
    try:
        # 初始化系统
        print("📚 正在初始化系统...")
        await system.initialize(rebuild_kg=False, rebuild_vectors=False)
        
        # 显示系统状态
        status = system.get_system_status()
        print(f"✅ 系统状态: {status['status']}")
        print(f"📊 统计信息: {json.dumps(status['statistics'], indent=2, ensure_ascii=False)}")
        
        # 演示问答
        print("\n🤖 开始演示问答...")
        print("-" * 30)
        
        # 示例问题
        demo_questions = [
            "什么是故意伤害罪？",
            "盗窃罪的量刑标准是什么？",
            "交通肇事罪的构成要件有哪些？"
        ]
        
        for i, question in enumerate(demo_questions, 1):
            print(f"\n问题 {i}: {question}")
            print("正在思考...")
            
            try:
                result = await system.ask_question(question)
                
                if result['success']:
                    print(f"✅ 回答: {result['answer']}")
                    print(f"📈 响应时间: {result['response_time']:.2f}秒")
                    print(f"📚 上下文来源: {result['context_sources']}个")
                    print(f"🔗 知识图谱关系: {result['kg_relations']}个")
                else:
                    print(f"❌ 回答失败: {result.get('error', '未知错误')}")
                    
            except Exception as e:
                print(f"❌ 处理问题时出错: {e}")
        
        print("\n🎉 演示完成！")
        
    except Exception as e:
        print(f"❌ 系统运行出错: {e}")
        logger.error(f"系统运行出错: {e}")

if __name__ == "__main__":
    asyncio.run(main())
