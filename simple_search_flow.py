#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化搜索流程示例
直接展示用户提供的设计思路
"""

import asyncio
import logging
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from src.search.vector_search_engine import VectorSearchEngine
from src.embeddings.lawformer_embedder import LawformerEmbedder
from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from src.llm.llm_client import LLMClient
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

async def simple_search_flow():
    """简化搜索流程示例"""
    print("🔍 简化搜索流程示例")
    print("=" * 50)
    
    try:
        # 初始化组件
        print("📱 初始化组件...")
        
        # 1. 初始化嵌入器
        embedder = LawformerEmbedder(config.MODEL_NAME)
        
        # 2. 初始化向量搜索引擎
        vector_search_engine = VectorSearchEngine(embedder)
        
        # 3. 初始化知识图谱构建器
        kg_client = KnowledgeGraphBuilder(
            config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
            config=config
        )
        
        # 4. 初始化LLM客户端
        llm_client = LLMClient(config)
        
        # 加载向量数据
        vector_files = [
            "processed/vectors/criminal_articles_vectors.pkl",
            "processed/vectors/criminal_crimes_vectors.pkl",
            "processed/vectors/criminal_cases_vectors.pkl"
        ]
        
        for vector_file in vector_files:
            if Path(vector_file).exists():
                if vector_search_engine.load_vectors(vector_file):
                    print(f"✅ 向量数据加载成功: {vector_file}")
                    break
        
        # 如果没有向量数据，创建示例数据
        if not vector_search_engine.loaded:
            print("⚠️ 未找到向量数据，创建示例数据...")
            await create_sample_data(embedder, vector_search_engine)
        
        print("✅ 组件初始化完成！")
        
        # 执行搜索流程
        print("\n🔍 开始搜索流程...")
        
        # 用户查询
        user_query = "什么是盗窃罪？"
        print(f"\n用户问题: {user_query}")
        
        # ① 向量库召回相似法律文本
        print("\n① 向量库召回相似法律文本")
        vector_context = vector_search_engine.search(user_query, top_k=3)
        print(f"向量搜索结果: {len(vector_context)} 个")
        for i, result in enumerate(vector_context, 1):
            print(f"  {i}. 分数: {result['score']:.3f}")
            print(f"     内容: {result['text'][:100]}...")
        
        # ② 知识图谱中查询相关实体关系
        print("\n② 知识图谱中查询相关实体关系")
        kg_context = kg_client.expand_query_with_relations(user_query)
        print(f"知识图谱结果: {kg_context}")
        
        # ③ 拼接增强后的prompt
        print("\n③ 拼接增强后的prompt")
        enhanced_prompt = f"""
用户问题：{user_query}

以下是相关的法律知识与图谱信息：
{format_vector_context(vector_context)}

图谱关系：
{format_kg_context(kg_context)}

请基于以上知识回答问题。
"""
        print("增强后的prompt:")
        print(enhanced_prompt)
        
        # ④ 生成回答
        print("\n④ 生成回答")
        response = await llm_client.generate_text(enhanced_prompt, max_tokens=200)
        print(f"LLM回答: {response}")
        
        print("\n✅ 搜索流程完成！")
        
    except Exception as e:
        print(f"❌ 搜索流程失败: {e}")
        logger.error(f"搜索流程失败: {e}")

async def create_sample_data(embedder, vector_engine):
    """创建示例数据"""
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
        
        Path("processed/vectors").mkdir(parents=True, exist_ok=True)
        with open("processed/vectors/criminal_articles_vectors.pkl", "wb") as f:
            pickle.dump(vector_data, f)
        
        vector_engine.load_vectors("processed/vectors/criminal_articles_vectors.pkl")
        print("✅ 示例数据创建完成")
        
    except Exception as e:
        print(f"❌ 创建示例数据失败: {e}")

def format_vector_context(vector_results):
    """格式化向量搜索结果"""
    if not vector_results:
        return "未找到相关的法律条文。"
    
    context_parts = ["相关法律条文："]
    for i, result in enumerate(vector_results, 1):
        context_parts.append(f"{i}. {result['text']}")
    
    return "\n".join(context_parts)

def format_kg_context(kg_results):
    """格式化知识图谱结果"""
    if not kg_results.get('expansion_successful', False):
        return "未找到相关的知识图谱信息。"
    
    context_parts = ["相关知识关系："]
    detected_entities = kg_results.get('detected_entities', {})
    
    for entity_type, entities in detected_entities.items():
        if entities:
            context_parts.append(f"- {entity_type}: {', '.join(entities)}")
    
    return "\n".join(context_parts)

async def main():
    """主函数"""
    await simple_search_flow()

if __name__ == "__main__":
    asyncio.run(main())


