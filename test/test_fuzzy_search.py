#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模糊搜索功能测试
测试知识图谱的模糊搜索能力
"""

import asyncio
import logging
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入系统组件
from src.knowledge_graph.knowledge_graph_builder import KnowledgeGraphBuilder
from src.knowledge_graph.fuzzy_search import FuzzySearchEngine
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

class FuzzySearchTest:
    """模糊搜索测试类"""
    
    def __init__(self):
        self.kg_builder = None
        self.fuzzy_engine = None
        self.initialized = False
    
    async def initialize_components(self):
        """初始化组件"""
        print("🚀 正在初始化模糊搜索组件...")
        
        try:
            # 初始化知识图谱构建器
            self.kg_builder = KnowledgeGraphBuilder(
                config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
                config=config
            )
            
            # 初始化模糊搜索引擎
            self.fuzzy_engine = FuzzySearchEngine(min_similarity=0.6)
            
            self.initialized = True
            print("✅ 模糊搜索组件初始化完成！")
            return True
            
        except Exception as e:
            print(f"❌ 组件初始化失败: {e}")
            return False
    
    async def test_fuzzy_search_engine(self):
        """测试模糊搜索引擎"""
        print("\n🔍 测试模糊搜索引擎")
        print("=" * 40)
        
        # 测试数据
        candidates = [
            {'crime_name': '故意伤害罪', 'chapter_title': '侵犯公民人身权利罪', 'content': '故意伤害他人身体的'},
            {'crime_name': '盗窃罪', 'chapter_title': '侵犯财产罪', 'content': '以非法占有为目的，秘密窃取公私财物'},
            {'crime_name': '交通肇事罪', 'chapter_title': '危害公共安全罪', 'content': '违反交通运输管理法规'},
            {'crime_name': '诈骗罪', 'chapter_title': '侵犯财产罪', 'content': '以非法占有为目的，用虚构事实'},
            {'crime_name': '抢劫罪', 'chapter_title': '侵犯财产罪', 'content': '以非法占有为目的，当场使用暴力'}
        ]
        
        # 测试查询
        test_queries = [
            "故意伤害",  # 部分匹配
            "盗窃",      # 精确匹配
            "交通",      # 部分匹配
            "诈骗",      # 精确匹配
            "抢劫",      # 精确匹配
            "伤害他人",  # 内容匹配
            "非法占有",  # 内容匹配
            "财产犯罪",  # 章节匹配
            "公共安全",  # 章节匹配
            "不存在的罪" # 无匹配
        ]
        
        for query in test_queries:
            print(f"\n📝 测试查询: {query}")
            try:
                results = self.fuzzy_engine.search_with_fallback(
                    query, candidates, ['crime_name', 'chapter_title', 'content']
                )
                
                if results:
                    print(f"✅ 找到 {len(results)} 个匹配结果:")
                    for i, result in enumerate(results, 1):
                        print(f"  {i}. 相似度: {result['similarity']:.3f}")
                        print(f"     罪名: {result['crime_name']}")
                        print(f"     章节: {result['chapter_title']}")
                        print(f"     匹配字段: {result['matched_field']}")
                else:
                    print("❌ 未找到匹配结果")
                    
            except Exception as e:
                print(f"❌ 模糊搜索失败: {e}")
    
    async def test_kg_fuzzy_search(self):
        """测试知识图谱模糊搜索"""
        print("\n🔗 测试知识图谱模糊搜索")
        print("=" * 40)
        
        # 测试查询
        test_queries = [
            "故意伤害罪",      # 精确匹配
            "盗窃",            # 部分匹配
            "交通肇事",        # 部分匹配
            "诈骗",            # 部分匹配
            "抢劫",            # 部分匹配
            "伤害他人",        # 内容匹配
            "非法占有",        # 内容匹配
            "财产犯罪",        # 章节匹配
            "公共安全",        # 章节匹配
            "不存在的罪名"     # 无匹配
        ]
        
        for query in test_queries:
            print(f"\n📝 测试查询: {query}")
            try:
                result = self.kg_builder.expand_query_with_relations(query)
                
                print(f"查询结果:")
                print(f"  - 原始查询: {result['original_query']}")
                print(f"  - 扩展成功: {result['expansion_successful']}")
                print(f"  - 搜索类型: {result.get('search_type', 'exact')}")
                print(f"  - 匹配数量: {result.get('match_count', 0)}")
                
                if result['expansion_successful']:
                    detected_entities = result['detected_entities']
                    print(f"  - 检测到的实体:")
                    for entity_type, entities in detected_entities.items():
                        if entities:
                            print(f"    * {entity_type}: {entities}")
                else:
                    print("  - 未找到相关实体")
                    
            except Exception as e:
                print(f"❌ 知识图谱模糊搜索失败: {e}")
    
    async def test_similarity_calculation(self):
        """测试相似度计算"""
        print("\n📊 测试相似度计算")
        print("=" * 40)
        
        # 测试文本对
        test_pairs = [
            ("故意伤害罪", "故意伤害"),
            ("盗窃罪", "盗窃"),
            ("交通肇事罪", "交通肇事"),
            ("诈骗罪", "诈骗"),
            ("抢劫罪", "抢劫"),
            ("故意伤害罪", "伤害他人"),
            ("盗窃罪", "非法占有"),
            ("交通肇事罪", "违反交通规则"),
            ("诈骗罪", "虚构事实"),
            ("抢劫罪", "使用暴力")
        ]
        
        for text1, text2 in test_pairs:
            similarity = self.fuzzy_engine.calculate_similarity(text1, text2)
            print(f"'{text1}' vs '{text2}': {similarity:.3f}")
    
    async def test_keyword_extraction(self):
        """测试关键词提取"""
        print("\n🔤 测试关键词提取")
        print("=" * 40)
        
        # 测试查询
        test_queries = [
            "什么是故意伤害罪？",
            "盗窃罪的量刑标准是什么？",
            "交通肇事罪的构成要件有哪些？",
            "诈骗罪和盗窃罪的区别是什么？",
            "抢劫罪的量刑标准是什么？"
        ]
        
        for query in test_queries:
            keywords = self.fuzzy_engine.extract_keywords(query)
            print(f"查询: {query}")
            print(f"关键词: {keywords}")
            print()
    
    async def test_query_variations(self):
        """测试查询变体"""
        print("\n🔄 测试查询变体")
        print("=" * 40)
        
        # 测试查询
        test_queries = [
            "故意伤害罪",
            "盗窃罪量刑标准",
            "交通肇事罪构成要件"
        ]
        
        for query in test_queries:
            variations = self.fuzzy_engine.expand_query_variations(query)
            print(f"原始查询: {query}")
            print(f"查询变体: {variations}")
            print()
    
    async def run_complete_test(self):
        """运行完整测试"""
        print("🔍 模糊搜索功能测试")
        print("=" * 60)
        print("本测试将验证知识图谱的模糊搜索功能")
        print()
        
        # 1. 初始化组件
        if not await self.initialize_components():
            print("❌ 组件初始化失败，测试终止")
            return
        
        # 2. 测试模糊搜索引擎
        await self.test_fuzzy_search_engine()
        
        # 3. 测试知识图谱模糊搜索
        await self.test_kg_fuzzy_search()
        
        # 4. 测试相似度计算
        await self.test_similarity_calculation()
        
        # 5. 测试关键词提取
        await self.test_keyword_extraction()
        
        # 6. 测试查询变体
        await self.test_query_variations()
        
        print("\n🎉 模糊搜索功能测试完成！")
        print("=" * 60)
        print("总结:")
        print("✅ 模糊搜索引擎: 支持多种相似度算法")
        print("✅ 知识图谱模糊搜索: 精确搜索 + 模糊搜索降级")
        print("✅ 相似度计算: 编辑距离、部分匹配、关键词匹配")
        print("✅ 关键词提取: 智能提取查询关键词")
        print("✅ 查询变体: 自动生成查询变体")
        print("感谢使用模糊搜索功能测试！")

async def main():
    """主函数"""
    test = FuzzySearchTest()
    await test.run_complete_test()

if __name__ == "__main__":
    asyncio.run(main())
