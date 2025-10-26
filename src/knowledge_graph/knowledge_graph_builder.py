#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱构建器
整合NER提取和Neo4j导入功能
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

from ..data_processing.legal_ner import LegalNER
from .neo4j_importer import Neo4jImporter
from .fuzzy_search import FuzzySearchEngine

logger = logging.getLogger(__name__)

class KnowledgeGraphBuilder:
    """知识图谱构建器"""
    
    def __init__(self, neo4j_uri: str = "bolt://localhost:7687",
                 neo4j_username: str = "neo4j", neo4j_password: str = "12345678",
                 config=None):
        """
        初始化知识图谱构建器
        
        Args:
            neo4j_uri: Neo4j数据库URI
            neo4j_username: Neo4j用户名
            neo4j_password: Neo4j密码
            config: 配置对象
        """
        self.config = config
        self.ner = LegalNER()
        self.neo4j_importer = Neo4jImporter(neo4j_uri, neo4j_username, neo4j_password)
        self.fuzzy_engine = FuzzySearchEngine(min_similarity=0.6)
        
        logger.info("知识图谱构建器初始化完成")

    def build_from_data(self, data_dir: str = "data", 
                        clear_database: bool = True,
                        save_extracted_data: bool = True) -> Dict[str, Any]:
        """
        从数据目录构建知识图谱
        
        Args:
            data_dir: 数据目录路径
            clear_database: 是否清空现有数据库
            save_extracted_data: 是否保存提取的数据
            
        Returns:
            构建结果统计
        """
        logger.info("开始构建法律知识图谱...")
        
        results = {
            'success': False,
            'entities_extracted': {},
            'neo4j_imported': {},
            'errors': [],
            'statistics': {}
        }
        
        try:
            # 1. 提取实体
            logger.info("步骤1: 提取法律实体...")
            parsed_data = self.ner.extract_entities_from_data(data_dir)
            
            results['entities_extracted'] = {
                'chapters': len(parsed_data['chapters']),
                'articles': len(parsed_data['articles']),
                'crimes': len(parsed_data['crimes']),
                'cases': len(parsed_data['cases']),
                'relations': len(parsed_data['relations'])
            }
            
            logger.info(f"实体提取完成: {results['entities_extracted']}")
            
            # 2. 保存提取的数据
            if save_extracted_data:
                output_file = "ner_extracted_data.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(parsed_data, f, ensure_ascii=False, indent=2, default=str)
                logger.info(f"提取数据已保存到: {output_file}")
            
            # 3. 连接Neo4j并导入数据
            logger.info("步骤2: 导入到Neo4j数据库...")
            self.neo4j_importer.connect()
            
            if clear_database:
                self.neo4j_importer.clear_database()
            
            # 导入实体
            self.neo4j_importer.import_entities(parsed_data)
            
            # 导入关系
            self.neo4j_importer.import_relations(parsed_data)
            
            # 获取统计信息
            stats = self.neo4j_importer.get_statistics()
            results['neo4j_imported'] = stats
            results['statistics'] = parsed_data['statistics']
            
            results['success'] = True
            logger.info("知识图谱构建完成！")
            
            # 打印统计信息
            logger.info("Neo4j知识图谱统计:")
            for node_stat in stats['nodes']:
                logger.info(f"  {node_stat['label']}: {node_stat['count']}个")
            for rel_stat in stats['relations']:
                logger.info(f"  {rel_stat['type']}: {rel_stat['count']}个")
            
        except Exception as e:
            error_msg = f"构建知识图谱失败: {e}"
            logger.error(error_msg)
            results['errors'].append(error_msg)
            
        finally:
            # 关闭Neo4j连接
            self.neo4j_importer.close()
        
        return results

    def query_related_entities(self, entity_id: str, 
                              relation_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        查询与指定实体相关的其他实体
        
        Args:
            entity_id: 实体ID
            relation_types: 关系类型列表
            
        Returns:
            相关实体列表
        """
        try:
            self.neo4j_importer.connect()
            return self.neo4j_importer.query_related_entities(entity_id, relation_types)
        finally:
            self.neo4j_importer.close()

    def expand_query_with_relations(self, query: str) -> Dict[str, Any]:
        """
        基于知识图谱扩展查询（支持模糊搜索）
        
        Args:
            query: 原始查询
            
        Returns:
            扩展后的查询信息
        """
        try:
            self.neo4j_importer.connect()
            
            # 首先尝试精确搜索
            result = self.neo4j_importer.expand_query_with_relations(query)
            
            # 如果精确搜索没有结果，尝试模糊搜索
            if not result.get('expansion_successful', False):
                logger.info(f"精确搜索无结果，尝试模糊搜索: {query}")
                result = self._fuzzy_expand_query(query)
            
            return result
        except Exception as e:
            logger.error(f"知识图谱查询失败: {e}")
            return {
                'original_query': query,
                'detected_entities': {'crimes': [], 'articles': [], 'chapters': []},
                'expansion_successful': False,
                'error': str(e)
            }
        finally:
            try:
                self.neo4j_importer.close()
            except Exception as e:
                logger.warning(f"关闭Neo4j连接时出错: {e}")
    
    def _fuzzy_expand_query(self, query: str) -> Dict[str, Any]:
        """
        模糊扩展查询
        
        Args:
            query: 原始查询
            
        Returns:
            扩展后的查询信息
        """
        try:
            # 获取所有实体作为候选
            with self.neo4j_importer.driver.session() as session:
                all_entities = session.run("""
                    MATCH (n)
                    RETURN 
                        n.id as entity_id,
                        labels(n)[0] as entity_type,
                        n.crime_name as crime_name,
                        n.chapter_title as chapter_title,
                        n.article_number as article_number,
                        n.content as content
                """)
                
                candidates = [dict(record) for record in all_entities]
            
            # 使用模糊搜索匹配
            matched_entities = self.fuzzy_engine.search_with_fallback(
                query, candidates, ['crime_name', 'chapter_title', 'content']
            )
            
            # 构建结果
            detected_entities = {
                'crimes': [],
                'articles': [],
                'chapters': []
            }
            
            for entity in matched_entities[:10]:  # 限制结果数量
                entity_type = entity['entity_type']
                if entity_type == 'Crime' and entity.get('crime_name'):
                    detected_entities['crimes'].append(entity['crime_name'])
                elif entity_type == 'Article' and entity.get('article_number'):
                    detected_entities['articles'].append(entity['article_number'])
                elif entity_type == 'Chapter' and entity.get('chapter_title'):
                    detected_entities['chapters'].append(entity['chapter_title'])
            
            return {
                'original_query': query,
                'detected_entities': detected_entities,
                'expansion_successful': any(detected_entities.values()),
                'search_type': 'fuzzy',
                'match_count': len(matched_entities)
            }
            
        except Exception as e:
            logger.error(f"模糊搜索失败: {e}")
            return {
                'original_query': query,
                'detected_entities': {'crimes': [], 'articles': [], 'chapters': []},
                'expansion_successful': False,
                'error': str(e)
            }

    def get_knowledge_graph_statistics(self) -> Dict[str, Any]:
        """获取知识图谱统计信息"""
        try:
            self.neo4j_importer.connect()
            return self.neo4j_importer.get_statistics()
        finally:
            self.neo4j_importer.close()

    def export_knowledge_graph(self, output_file: str = "knowledge_graph_export.json") -> bool:
        """
        导出知识图谱数据
        
        Args:
            output_file: 输出文件路径
            
        Returns:
            是否导出成功
        """
        try:
            self.neo4j_importer.connect()
            
            with self.neo4j_importer.driver.session() as session:
                # 导出所有节点
                nodes_result = session.run("""
                    MATCH (n)
                    RETURN 
                        n.id as id,
                        labels(n)[0] as type,
                        properties(n) as properties
                """)
                
                nodes = [dict(record) for record in nodes_result]
                
                # 导出所有关系
                relations_result = session.run("""
                    MATCH (source)-[r:RELATION]->(target)
                    RETURN 
                        source.id as source_id,
                        target.id as target_id,
                        r.type as relation_type,
                        r.confidence as confidence,
                        r.context as context
                """)
                
                relations = [dict(record) for record in relations_result]
                
                # 保存到文件
                export_data = {
                    'nodes': nodes,
                    'relations': relations,
                    'export_time': str(Path().absolute()),
                    'total_nodes': len(nodes),
                    'total_relations': len(relations)
                }
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, ensure_ascii=False, indent=2)
                
                logger.info(f"知识图谱已导出到: {output_file}")
                return True
                
        except Exception as e:
            logger.error(f"导出知识图谱失败: {e}")
            return False
        finally:
            self.neo4j_importer.close()

