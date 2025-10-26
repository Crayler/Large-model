#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索功能示例
基于用户提供的设计思路实现的具体搜索功能
"""

import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from src.search.vector_search_engine import VectorSearchEngine
from src.search.hybrid_search_engine import HybridSearchEngine
from src.search.integrated_search_engine import IntegratedSearchEngine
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

class SearchExamples:
    """搜索功能示例类"""
    
    def __init__(self):
        self.vector_engine = None
        self.hybrid_engine = None
        self.kg_builder = None
        self.llm_client = None
        self.integrated_engine = None
        self.initialized = False
    
    async def initialize_components(self):
        """初始化所有组件"""
        print("🚀 正在初始化搜索组件...")
        
        try:
            # 1. 初始化嵌入器
            embedder = LawformerEmbedder(config.MODEL_NAME)
            
            # 2. 初始化向量搜索引擎
            self.vector_engine = VectorSearchEngine(embedder)
            
            # 加载向量数据
            vector_files = [
                "processed/vectors/criminal_articles_vectors.pkl",
                "processed/vectors/criminal_crimes_vectors.pkl",
                "processed/vectors/criminal_cases_vectors.pkl"
            ]
            
            for vector_file in vector_files:
                if Path(vector_file).exists():
                    if self.vector_engine.load_vectors(vector_file):
                        print(f"✅ 向量数据加载成功: {vector_file}")
                        break
            
            # 如果没有向量数据，创建示例数据
            if not self.vector_engine.loaded:
                await self._create_sample_data(embedder)
            
            # 3. 初始化知识图谱构建器
            self.kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
                config=config
            )
            
            # 4. 初始化混合搜索引擎
            self.hybrid_engine = HybridSearchEngine(
                self.vector_engine, self.kg_builder
            )
            
            # 构建BM25索引
            if self.vector_engine.loaded:
                texts = self.vector_engine.vectors_data['texts']
                self.hybrid_engine.build_bm25_index(texts)
            
            # 5. 初始化LLM客户端
            self.llm_client = LLMClient(config)
            
            # 6. 初始化集成搜索引擎
            self.integrated_engine = IntegratedSearchEngine(
                self.vector_engine, self.hybrid_engine, 
                self.kg_builder, self.llm_client
            )
            
            self.initialized = True
            print("✅ 所有搜索组件初始化完成！")
            return True
            
        except Exception as e:
            print(f"❌ 组件初始化失败: {e}")
            return False
    
    async def _create_sample_data(self, embedder):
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
            
            self.vector_engine.load_vectors("processed/vectors/criminal_articles_vectors.pkl")
            print("✅ 示例数据创建完成")
            
        except Exception as e:
            print(f"❌ 创建示例数据失败: {e}")
    
    async def example_1_basic_search(self):
        """示例1: 基础搜索流程"""
        print("\n📝 示例1: 基础搜索流程")
        print("=" * 50)
        
        user_query = "什么是盗窃罪？"
        print(f"用户问题: {user_query}")
        
        try:
            # ① 向量库召回相似法律文本
            print("\n① 向量库召回相似法律文本")
            vector_results = self.vector_engine.search(user_query, top_k=3)
            vector_context = self._format_vector_context(vector_results)
            print(f"向量搜索结果: {len(vector_results)} 个")
            print(f"向量上下文: {vector_context}")
            
            # ② 知识图谱中查询相关实体关系
            print("\n② 知识图谱中查询相关实体关系")
            kg_results = self.kg_builder.expand_query_with_relations(user_query)
            kg_context = self._format_kg_context(kg_results)
            print(f"知识图谱结果: {kg_results}")
            print(f"知识图谱上下文: {kg_context}")
            
            # ③ 拼接增强后的prompt
            enhanced_prompt = f"""
用户问题：{user_query}

以下是相关的法律知识与图谱信息：
{vector_context}

图谱关系：
{kg_context}

请基于以上知识回答问题。
"""
            print(f"\n③ 增强后的prompt:")
            print(enhanced_prompt)
            
            # ④ 生成回答
            print("\n④ 生成回答")
            response = await self.llm_client.generate_text(enhanced_prompt, max_tokens=200)
            print(f"LLM回答: {response}")
            
        except Exception as e:
            print(f"❌ 基础搜索失败: {e}")
    
    async def example_2_hybrid_search(self):
        """示例2: 混合搜索流程"""
        print("\n📝 示例2: 混合搜索流程")
        print("=" * 50)
        
        user_query = "盗窃罪的量刑标准是什么？"
        print(f"用户问题: {user_query}")
        
        try:
            # ① 向量搜索
            print("\n① 向量搜索")
            vector_results = self.vector_engine.search(user_query, top_k=3)
            print(f"向量搜索结果: {len(vector_results)} 个")
            
            # ② BM25搜索
            print("\n② BM25搜索")
            bm25_results = self.hybrid_engine.bm25_search(user_query, top_k=3)
            print(f"BM25搜索结果: {len(bm25_results)} 个")
            
            # ③ 知识图谱搜索
            print("\n③ 知识图谱搜索")
            kg_results = self.hybrid_engine.kg_search(user_query, top_k=3)
            print(f"知识图谱搜索结果: {len(kg_results)} 个")
            
            # ④ 混合搜索
            print("\n④ 混合搜索")
            hybrid_results = self.hybrid_engine.hybrid_search(user_query, top_k=5)
            print(f"混合搜索结果: {len(hybrid_results)} 个")
            
            # 显示混合搜索结果
            for i, result in enumerate(hybrid_results, 1):
                print(f"  {i}. 分数: {result['score']:.3f} (来源: {result['source']})")
                print(f"     内容: {result['text'][:100]}...")
            
        except Exception as e:
            print(f"❌ 混合搜索失败: {e}")
    
    async def example_3_integrated_search(self):
        """示例3: 集成搜索流程"""
        print("\n📝 示例3: 集成搜索流程")
        print("=" * 50)
        
        user_query = """星海科技有限公司 (StarSea Tech)：一家在科创板上市的知名人工智能初创企业，核心产品为“星链”智能投顾平台。其核心技术是名为“天枢”的深度学习算法，该算法在金融预测领域具有极高准确率，被视为公司的“皇冠明珠”。星海科技由创始人兼CEO陈明远实际控制。
深蓝资本 (DeepBlue Capital)：一家大型私募股权投资基金，专注于科技领域投资。其执行合伙人赵薇一直寻求收购或控股优质AI企业。
云图数据有限公司 (CloudMap Data)：星海科技的主要竞争对手，同样开发智能投顾产品，但技术路线不同，市场表现平庸。其CTO林峰曾是星海科技“天枢”项目的核心研发人员，三年前因股权激励纠纷离职。
李哲：星海科技“天枢”项目首席科学家，掌握算法核心机密。近期因个人财务危机（赌博欠债）而焦虑。
2. 事件发展时间线：

阶段一：并购谈判 (T-3个月)
深蓝资本向星海科技发出非约束性收购要约，拟以溢价30%收购其全部股份，总价约80亿元。双方进入排他性谈判期。
作为尽职调查的一部分，深蓝资本要求访问“天枢”算法的部分核心代码和测试数据。星海科技在签署严格的保密协议(NDA)后，通过加密虚拟环境提供了有限访问权限。深蓝资本指派其技术顾问王涛（外部专家）参与评估。
阶段二：内部动荡与泄密 (T-1个月)
李哲因无法偿还巨额赌债，被高利贷团伙张强胁迫。张强得知李哲的身份后，要求其窃取“天枢”算法源码作为抵债。
李哲利用职务之便，将部分核心代码片段和关键参数通过隐蔽渠道（如修改调试日志输出、利用USB隔离摆渡）复制到个人设备。
同时，云图数据CTO林峰通过猎头接触李哲，提出高薪+期权+安家费，条件是“分享一些行业见解”。李哲在压力下，将部分非核心但重要的优化模块代码发给了林峰。
阶段三：市场异动与指控 (T-1周)
星海科技股价在毫无利好消息的情况下连续三天异常上涨，成交量放大。证监会注意到异常交易，发现大量买入订单来自几个新开设的、资金来源可疑的账户（后查明与张强团伙有关联）。
云图数据突然召开发布会，宣布其新一代“智算”投顾平台上线，性能宣称超越“星链”，并暗示其突破性进展源于“独特的算法架构”。市场哗然，星海科技股价当日暴跌15%。
星海科技内部审计发现代码库有未授权访问痕迹，经调查锁定李哲。同时，技术对比发现“智算”平台的部分底层逻辑与“天枢”高度相似。陈明远立即报案，并向法院申请诉前禁令，要求云图数据停止使用并下架“智算”平台。
阶段四：并购终止与全面爆发 (T=0)
深蓝资本赵薇得知泄密事件和股价暴跌后，认为标的资产价值严重受损且存在巨大法律风险，单方面宣布终止并购谈判，并拒绝支付任何分手费（依据要约中的“重大不利变化”条款）。
星海科技随即起诉深蓝资本，主张其在尽调过程中可能不当获取或复制了“天枢”核心机密（怀疑王涛违规操作），导致机密扩散，并索赔因并购失败造成的损失（包括预期收益、商誉损失等）。
证监会立案调查内幕交易、操纵市场行为。警方介入调查李哲涉嫌侵犯商业秘密罪、张强涉嫌敲诈勒索及教唆犯罪。
云图数据反诉星海科技，称其“天枢”算法本身侵犯了其早年申请的一项基础性专利（一项关于神经网络权重初始化的方法），并反诉陈明远个人曾在其公司任职期间窃取创意，构成职务发明权属纠纷。"""
        print(f"用户问题: {user_query}")
        
        try:
            # 使用集成搜索引擎
            result = await self.integrated_engine.search_and_generate(user_query, top_k=3)
            
            print(f"\n✅ 集成搜索结果:")
            print(f"用户问题: {result['user_query']}")
            print(f"回答: {result['response']}")
            print(f"响应时间: {result['response_time']:.2f}秒")
            print(f"向量结果数量: {result['vector_results_count']}")
            print(f"知识图谱实体数量: {result['kg_entities_count']}")
            print(f"混合结果数量: {result['hybrid_results_count']}")
            
        except Exception as e:
            print(f"❌ 集成搜索失败: {e}")
    
    async def example_4_batch_search(self):
        """示例4: 批量搜索"""
        print("\n📝 示例4: 批量搜索")
        print("=" * 50)
        
        queries = [
            "什么是故意伤害罪？",
            "盗窃罪的量刑标准是什么？",
            "交通肇事罪的构成要件有哪些？",
            "诈骗罪和盗窃罪的区别是什么？"
        ]
        
        print(f"批量查询: {len(queries)} 个问题")
        
        try:
            # 使用集成搜索引擎进行批量搜索
            results = await self.integrated_engine.batch_search_and_generate(queries)
            
            print(f"\n✅ 批量搜索结果:")
            for i, result in enumerate(results, 1):
                print(f"\n问题 {i}: {result['user_query']}")
                if result['success']:
                    print(f"回答: {result['response'][:100]}...")
                    print(f"响应时间: {result['response_time']:.2f}秒")
                else:
                    print(f"失败: {result.get('error', '未知错误')}")
            
        except Exception as e:
            print(f"❌ 批量搜索失败: {e}")
    
    async def example_5_advanced_search(self):
        """示例5: 高级搜索功能"""
        print("\n📝 示例5: 高级搜索功能")
        print("=" * 50)
        
        # 复杂法律问题
        complex_queries = [
            {
                "query": "故意伤害罪和故意杀人罪有什么区别？",
                "description": "测试多罪名对比分析"
            },
            {
                "query": "盗窃罪的量刑标准是什么？",
                "description": "测试量刑标准查询"
            },
            {
                "query": "交通肇事罪的构成要件有哪些？",
                "description": "测试犯罪构成要件分析"
            }
        ]
        
        for i, qa in enumerate(complex_queries, 1):
            print(f"\n高级查询 {i}: {qa['query']}")
            print(f"测试目标: {qa['description']}")
            
            try:
                # 使用集成搜索引擎
                result = await self.integrated_engine.search_and_generate(qa['query'], top_k=5)
                
                if result['success']:
                    print(f"✅ 回答成功!")
                    print(f"回答: {result['response']}")
                    print(f"响应时间: {result['response_time']:.2f}秒")
                    print(f"搜索结果统计:")
                    print(f"  - 向量结果: {result['vector_results_count']} 个")
                    print(f"  - 知识图谱实体: {result['kg_entities_count']} 个")
                    print(f"  - 混合结果: {result['hybrid_results_count']} 个")
                else:
                    print(f"❌ 搜索失败: {result.get('error', '未知错误')}")
                    
            except Exception as e:
                print(f"❌ 高级搜索失败: {e}")
    
    def _format_vector_context(self, vector_results: List[Dict]) -> str:
        """格式化向量搜索结果"""
        if not vector_results:
            return "未找到相关的法律条文。"
        
        context_parts = ["相关法律条文："]
        for i, result in enumerate(vector_results, 1):
            context_parts.append(f"{i}. {result['text']}")
        
        return "\n".join(context_parts)
    
    def _format_kg_context(self, kg_results: Dict) -> str:
        """格式化知识图谱结果"""
        if not kg_results.get('expansion_successful', False):
            return "未找到相关的知识图谱信息。"
        
        context_parts = ["相关知识关系："]
        detected_entities = kg_results.get('detected_entities', {})
        
        for entity_type, entities in detected_entities.items():
            if entities:
                context_parts.append(f"- {entity_type}: {', '.join(entities)}")
        
        return "\n".join(context_parts)
    
    async def run_all_examples(self):
        """运行所有示例"""
        print("🔍 搜索功能示例演示")
        print("=" * 60)
        print("本演示将展示基于用户设计思路的具体搜索功能")
        print()
        
        # 1. 初始化组件
        if not await self.initialize_components():
            print("❌ 组件初始化失败，演示终止")
            return
        
        # 2. 运行各种搜索示例
        await self.example_1_basic_search()
        await self.example_2_hybrid_search()
        await self.example_3_integrated_search()
        await self.example_4_batch_search()
        await self.example_5_advanced_search()
        
        print("\n🎉 搜索功能示例演示完成！")
        print("=" * 60)
        print("总结:")
        print("✅ 基础搜索: 向量搜索 + 知识图谱 + LLM生成")
        print("✅ 混合搜索: 向量 + BM25 + 知识图谱融合")
        print("✅ 集成搜索: 一站式搜索和生成")
        print("✅ 批量搜索: 高效处理多个查询")
        print("✅ 高级搜索: 复杂法律问题分析")
        print("感谢使用搜索功能示例！")

async def main():
    """主函数"""
    examples = SearchExamples()
    await examples.run_all_examples()

if __name__ == "__main__":
    asyncio.run(main())


