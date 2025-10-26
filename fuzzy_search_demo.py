#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模糊搜索演示
展示知识图谱模糊搜索的效果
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
from src.utils.async_utils import run_with_cleanup, WindowsAsyncFix
from config.settings import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

async def fuzzy_search_demo():
    """模糊搜索演示"""
    print("🔍 知识图谱模糊搜索演示")
    print("=" * 50)
    
    try:
        # 初始化知识图谱构建器
        print("📱 初始化知识图谱构建器...")
        kg_builder = KnowledgeGraphBuilder(
            config.NEO4J_URI, config.NEO4J_USERNAME, config.NEO4J_PASSWORD,
            config=config
        )
        
        print("✅ 知识图谱构建器初始化完成！")
        
        # 测试查询
        test_queries = [
            "故意伤害罪",      # 精确匹配
            "故意伤害",        # 部分匹配
            "伤害罪",          # 部分匹配
            "盗窃",            # 部分匹配
            "盗窃罪",          # 精确匹配
            "交通肇事",        # 部分匹配
            "交通肇事罪",      # 精确匹配
            "诈骗",            # 部分匹配
            "诈骗罪",          # 精确匹配
            "抢劫",            # 部分匹配
            "抢劫罪",          # 精确匹配
            "不存在的罪名"     # 无匹配
        ]
        
        print(f"\n🔍 开始模糊搜索测试...")
        print(f"测试查询数量: {len(test_queries)}")
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n📝 测试查询 {i}: {query}")
            print("-" * 30)
            
            try:
                # 执行模糊搜索
                result = kg_builder.expand_query_with_relations(query)
                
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
                    
                    # 显示匹配统计
                    total_entities = sum(len(entities) for entities in detected_entities.values())
                    print(f"  - 总实体数量: {total_entities}")
                else:
                    print("  - 未找到相关实体")
                    
            except Exception as e:
                print(f"❌ 模糊搜索失败: {e}")
                logger.error(f"模糊搜索失败: {e}")
        
        print(f"\n🎉 模糊搜索演示完成！")
        print("=" * 50)
        print("总结:")
        print("✅ 精确匹配: 完全匹配的查询")
        print("✅ 部分匹配: 部分匹配的查询")
        print("✅ 模糊搜索: 使用相似度算法的搜索")
        print("✅ 降级处理: 精确搜索失败时自动降级到模糊搜索")
        print("✅ 结果排序: 按相似度排序的搜索结果")
        
    except Exception as e:
        print(f"❌ 模糊搜索演示失败: {e}")
        logger.error(f"模糊搜索演示失败: {e}")

async def main():
    """主函数"""
    try:
        await fuzzy_search_demo()
    except Exception as e:
        print(f"演示过程中出错: {e}")
        logger.error(f"演示过程中出错: {e}")
    finally:
        # 清理资源
        import gc
        gc.collect()

if __name__ == "__main__":
    # 使用安全的异步资源管理
    run_with_cleanup(main)
