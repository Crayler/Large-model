#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版法律知识图谱系统演示
展示知识图谱、多路召回、RAG系统的完整功能
"""

import asyncio
import logging
import json
import sys
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from main import LegalKnowledgeGraphSystem
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

class EnhancedLegalDemo:
    """增强版法律知识图谱演示"""
    
    def __init__(self):
        self.system = LegalKnowledgeGraphSystem()
        self.initialized = False
    
    async def initialize_system(self):
        """初始化系统"""
        print("🚀 正在初始化增强版法律知识图谱系统...")
        print("=" * 60)
        
        try:
            # 初始化系统（不重建，使用现有数据）
            await self.system.initialize(rebuild_kg=False, rebuild_vectors=False)
            self.initialized = True
            
            print("✅ 系统初始化完成！")
            
            # 显示系统状态
            status = self.system.get_system_status()
            print(f"\n📊 系统状态:")
            print(f"  - 状态: {status['status']}")
            print(f"  - 模型: {status['config']['model_name']}")
            print(f"  - Neo4j: {status['config']['neo4j_uri']}")
            print(f"  - LLM: {'启用' if status['config']['llm_enabled'] else '禁用'}")
            
            # 显示统计信息
            stats = status['statistics']
            print(f"\n📈 系统统计:")
            print(f"  - 总查询数: {stats['rag_stats']['total_queries']}")
            print(f"  - 成功查询: {stats['rag_stats']['successful_queries']}")
            print(f"  - 知识图谱增强: {stats['rag_stats']['kg_enhanced_queries']}")
            print(f"  - 平均响应时间: {stats['rag_stats']['avg_response_time']:.2f}s")
            print(f"  - 知识图谱可用: {stats['kg_available']}")
            
            return True
            
        except Exception as e:
            print(f"❌ 系统初始化失败: {e}")
            logger.error(f"系统初始化失败: {e}")
            return False
    
    async def demonstrate_knowledge_graph_features(self):
        """演示知识图谱功能"""
        print("\n🔗 知识图谱功能演示")
        print("=" * 40)
        
        try:
            # 测试知识图谱连接
            from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
            
            kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
                config=config
            )
            
            # 获取知识图谱统计
            stats = kg_builder.get_knowledge_graph_statistics()
            print(f"📊 知识图谱统计: {json.dumps(stats, indent=2, ensure_ascii=False)}")
            
            # 测试查询扩展
            test_queries = ["故意伤害罪", "盗窃罪", "交通肇事罪"]
            for query in test_queries:
                print(f"\n🔍 测试查询扩展: {query}")
                expansion = kg_builder.expand_query_with_relations(query)
                print(f"扩展结果: {json.dumps(expansion, indent=2, ensure_ascii=False)}")
            
            return True
            
        except Exception as e:
            print(f"❌ 知识图谱演示失败: {e}")
            logger.error(f"知识图谱演示失败: {e}")
            return False
    
    async def demonstrate_search_engines(self):
        """演示搜索引擎功能"""
        print("\n🔍 搜索引擎功能演示")
        print("=" * 40)
        
        try:
            # 测试向量搜索
            print("📊 测试向量搜索引擎...")
            vector_engine = self.system.rag_system.multi_retrieval_engine.hybrid_engine.vector_engine
            
            if vector_engine.loaded:
                print(f"✅ 向量引擎已加载: {vector_engine.get_total_documents()} 个文档")
                print(f"   向量维度: {vector_engine.get_embedding_dimension()}")
                
                # 测试搜索
                test_query = "故意伤害罪"
                results = vector_engine.search(test_query, top_k=3)
                print(f"🔍 搜索 '{test_query}' 结果:")
                for i, result in enumerate(results, 1):
                    print(f"  {i}. 分数: {result['score']:.3f}")
                    print(f"     内容: {result['text'][:100]}...")
            else:
                print("❌ 向量引擎未加载")
            
            # 测试混合搜索
            print("\n🔀 测试混合搜索引擎...")
            hybrid_engine = self.system.rag_system.multi_retrieval_engine.hybrid_engine
            
            if hasattr(hybrid_engine, 'bm25_loaded') and hybrid_engine.bm25_loaded:
                print("✅ BM25索引已构建")
            else:
                print("⚠️ BM25索引未构建，将使用纯向量搜索")
            
            # 测试混合搜索
            test_query = "盗窃罪量刑标准"
            results = hybrid_engine.hybrid_search(test_query, top_k=3)
            print(f"🔍 混合搜索 '{test_query}' 结果:")
            for i, result in enumerate(results, 1):
                print(f"  {i}. 分数: {result['score']:.3f} (来源: {result['source']})")
                print(f"     内容: {result['text'][:100]}...")
            
            return True
            
        except Exception as e:
            print(f"❌ 搜索引擎演示失败: {e}")
            logger.error(f"搜索引擎演示失败: {e}")
            return False
    
    async def demonstrate_llm_integration(self):
        """演示LLM集成功能"""
        print("\n🤖 LLM集成功能演示")
        print("=" * 40)
        
        try:
            # 测试LLM客户端
            llm_client = self.system.rag_system.llm_client
            
            print("🔧 测试LLM客户端...")
            available_services = llm_client.get_available_services()
            print(f"可用服务: {available_services}")
            
            # 测试简单生成
            print("\n💬 测试LLM生成...")
            test_prompt = "请简单解释什么是故意伤害罪？"
            
            try:
                response = await llm_client.generate_text(test_prompt, max_tokens=200)
                print(f"问题: {test_prompt}")
                print(f"回答: {response}")
            except Exception as e:
                print(f"❌ LLM生成失败: {e}")
            
            return True
            
        except Exception as e:
            print(f"❌ LLM集成演示失败: {e}")
            logger.error(f"LLM集成演示失败: {e}")
            return False
    
    async def demonstrate_rag_system(self):
        """演示RAG系统功能"""
        print("\n🧠 RAG系统功能演示")
        print("=" * 40)
        
        # 复杂法律问题
        complex_questions = [
            {
                "question": "故意伤害罪和故意杀人罪有什么区别？",
                "description": "测试知识图谱关系查询和实体对比"
            },
            {
                "question": "盗窃罪的量刑标准是什么？",
                "description": "测试法律条文检索和量刑标准查询"
            },
            {
                "question": "交通肇事罪的构成要件有哪些？",
                "description": "测试犯罪构成要件分析"
            },
            {
                "question": "诈骗罪和盗窃罪的主要区别是什么？",
                "description": "测试多罪名对比分析"
            }
        ]
        
        for i, qa in enumerate(complex_questions, 1):
            print(f"\n📝 问题 {i}: {qa['question']}")
            print(f"💡 测试目标: {qa['description']}")
            print("🤔 正在思考...")
            
            try:
                # 启用知识图谱增强
                result = await self.system.ask_question(qa['question'], enable_kg=True)
                
                if result['success']:
                    print(f"✅ 回答成功!")
                    print(f"📊 响应时间: {result['response_time']:.2f}秒")
                    print(f"📚 上下文来源: {result['context_sources']}个")
                    print(f"🔗 知识图谱关系: {result['kg_relations']}个")
                    print(f"💬 回答内容:")
                    print(f"   {result['answer']}")
                else:
                    print(f"❌ 回答失败: {result.get('error', '未知错误')}")
                    
            except Exception as e:
                print(f"❌ 处理问题时出错: {e}")
                logger.error(f"处理问题失败: {e}")
    
    async def demonstrate_batch_processing(self):
        """演示批量处理功能"""
        print("\n📦 批量处理功能演示")
        print("=" * 40)
        
        # 批量问题
        batch_questions = [
            "什么是故意伤害罪？",
            "盗窃罪的量刑标准是什么？",
            "交通肇事罪的构成要件有哪些？",
            "诈骗罪和盗窃罪的区别是什么？",
            "故意杀人罪的量刑标准是什么？"
        ]
        
        print(f"📝 批量处理 {len(batch_questions)} 个问题...")
        
        try:
            results = await self.system.batch_ask_questions(batch_questions)
            
            print(f"✅ 批量处理完成!")
            print(f"📊 处理结果统计:")
            
            success_count = sum(1 for r in results if r['success'])
            total_time = sum(r.get('response_time', 0) for r in results if r['success'])
            avg_time = total_time / success_count if success_count > 0 else 0
            
            print(f"  - 成功: {success_count}/{len(results)}")
            print(f"  - 平均响应时间: {avg_time:.2f}秒")
            print(f"  - 总处理时间: {total_time:.2f}秒")
            
            # 显示部分结果
            print(f"\n📋 部分回答结果:")
            for i, (question, result) in enumerate(zip(batch_questions, results), 1):
                if result['success']:
                    print(f"  {i}. {question}")
                    print(f"     回答: {result['answer'][:100]}...")
                    print(f"     时间: {result['response_time']:.2f}s")
                else:
                    print(f"  {i}. {question} (失败)")
            
        except Exception as e:
            print(f"❌ 批量处理失败: {e}")
            logger.error(f"批量处理失败: {e}")
    
    async def demonstrate_system_statistics(self):
        """演示系统统计功能"""
        print("\n📊 系统统计功能演示")
        print("=" * 40)
        
        try:
            # 获取系统状态
            status = self.system.get_system_status()
            
            print("📈 系统统计信息:")
            print(json.dumps(status, indent=2, ensure_ascii=False))
            
            # 获取RAG系统统计
            rag_stats = self.system.rag_system.get_system_statistics()
            print(f"\n🧠 RAG系统统计:")
            print(json.dumps(rag_stats, indent=2, ensure_ascii=False))
            
        except Exception as e:
            print(f"❌ 统计功能演示失败: {e}")
            logger.error(f"统计功能演示失败: {e}")
    
    async def run_complete_demo(self):
        """运行完整演示"""
        print("🏛️ 增强版法律知识图谱系统演示")
        print("=" * 60)
        print("本演示将展示知识图谱、多路召回、RAG系统的完整功能")
        print()
        
        # 1. 初始化系统
        if not await self.initialize_system():
            print("❌ 系统初始化失败，演示终止")
            return
        
        # 2. 演示知识图谱功能
        await self.demonstrate_knowledge_graph_features()
        
        # 3. 演示搜索引擎功能
        await self.demonstrate_search_engines()
        
        # 4. 演示LLM集成功能
        await self.demonstrate_llm_integration()
        
        # 5. 演示RAG系统功能
        await self.demonstrate_rag_system()
        
        # 6. 演示批量处理功能
        await self.demonstrate_batch_processing()
        
        # 7. 演示系统统计功能
        await self.demonstrate_system_statistics()
        
        print("\n🎉 完整演示结束！")
        print("=" * 60)
        print("感谢使用增强版法律知识图谱系统！")

async def main():
    """主函数"""
    demo = EnhancedLegalDemo()
    await demo.run_complete_demo()

if __name__ == "__main__":
    asyncio.run(main())
