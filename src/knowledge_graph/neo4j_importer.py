#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Neo4j数据导入器
将法律实体和关系导入到Neo4j图数据库
"""

import logging
from typing import Dict, List, Any, Optional
from neo4j import GraphDatabase
from dataclasses import dataclass

logger = logging.getLogger(__name__)

class Neo4jImporter:
    """Neo4j数据导入器"""

    def __init__(self, uri: str = "bolt://localhost:7687", 
                 username: str = "neo4j", password: str = "password"):
        """
        初始化Neo4j导入器
        
        Args:
            uri: Neo4j数据库URI
            username: 用户名
            password: 密码
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.driver = None

    def connect(self):
        """连接到Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.username, self.password))
            logger.info("成功连接到Neo4j数据库")
        except Exception as e:
            logger.error(f"连接Neo4j数据库失败: {e}")
            raise

    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
            logger.info("已关闭Neo4j数据库连接")

    def clear_database(self):
        """清空数据库"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            logger.info("已清空Neo4j数据库")

    def _create_constraints(self, session):
        """创建唯一性约束 - 防止重复节点"""
        constraints = [
            "CREATE CONSTRAINT chapter_id_unique IF NOT EXISTS FOR (c:Chapter) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT article_id_unique IF NOT EXISTS FOR (a:Article) REQUIRE a.id IS UNIQUE",
            "CREATE CONSTRAINT crime_id_unique IF NOT EXISTS FOR (cr:Crime) REQUIRE cr.id IS UNIQUE",
            "CREATE CONSTRAINT case_id_unique IF NOT EXISTS FOR (c:Case) REQUIRE c.id IS UNIQUE"
        ]

        for constraint in constraints:
            try:
                session.run(constraint)
                logger.info(f"创建约束: {constraint}")
            except Exception as e:
                logger.warning(f"创建约束失败: {e}")

    def import_entities(self, parsed_data: Dict[str, Any]):
        """导入实体到Neo4j"""
        logger.info("开始导入实体到Neo4j...")

        with self.driver.session() as session:
            # 创建唯一性约束
            self._create_constraints(session)

            # 创建章节节点
            for chapter_data in parsed_data['chapters']:
                session.run("""
                    MERGE (ch:Chapter {id: $id})
                    SET 
                        ch.chapter_number = $chapter_number,
                        ch.chapter_title = $chapter_title,
                        ch.level = $level,
                        ch.text = $text,
                        ch.source_file = $source_file
                """, {
                    'id': f"CHAPTER_{chapter_data.chapter_number}",
                    'chapter_number': chapter_data.chapter_number,
                    'chapter_title': chapter_data.chapter_title,
                    'level': chapter_data.level,
                    'text': chapter_data.text,
                    'source_file': chapter_data.source_file
                })

            # 创建法条节点
            for article_data in parsed_data['articles']:
                session.run("""
                    MERGE (a:Article {id: $id})
                    SET 
                        a.article_number = $article_number,
                        a.title = $title,
                        a.content = $content,
                        a.chapter = $chapter,
                        a.source_file = $source_file
                """, {
                    'id': f"ARTICLE_{article_data.article_number}",
                    'article_number': article_data.article_number,
                    'title': article_data.title,
                    'content': article_data.content,
                    'chapter': article_data.chapter,
                    'source_file': article_data.source_file
                })

            # 创建罪名节点
            for crime_data in parsed_data['crimes']:
                session.run("""
                     MERGE (cr:Crime {id: $id})
                    SET 
                        cr.crime_name = $crime_name,
                        cr.crime_type = $crime_type,
                        cr.severity = $severity,
                        cr.text = $text,
                        cr.source_file = $source_file
                """, {
                    'id': f"CRIME_{crime_data.crime_name}",
                    'crime_name': crime_data.crime_name,
                    'crime_type': crime_data.crime_type,
                    'severity': crime_data.severity,
                    'text': crime_data.text,
                    'source_file': crime_data.source_file
                })

            # 创建案例节点
            for case_data in parsed_data['cases']:
                session.run("""
                   MERGE (c:Case {case_id: $case_id})
                    SET 
                        c.id = $id,
                        c.fact = $fact,
                        c.accusations = $accusations,
                        c.relevant_articles = $relevant_articles,
                        c.criminals = $criminals,
                        c.death_penalty = $death_penalty,
                        c.life_imprisonment = $life_imprisonment,
                        c.imprisonment = $imprisonment,
                        c.source_file = $source_file
                """, {
                    'id': f"CASE_{case_data.case_id}",
                    'case_id': case_data.case_id,
                    'fact': case_data.fact,
                    'accusations': case_data.accusations,
                    'relevant_articles': case_data.relevant_articles,
                    'criminals': case_data.criminals,
                    'death_penalty': case_data.sentence_info.get('death_penalty', False),
                    'life_imprisonment': case_data.sentence_info.get('life_imprisonment', False),
                    'imprisonment': case_data.sentence_info.get('imprisonment', 0),
                    'source_file': case_data.source_file
                })

            logger.info(f"已导入 {len(parsed_data['chapters'])} 个章节节点")
            logger.info(f"已导入 {len(parsed_data['articles'])} 个法条节点")
            logger.info(f"已导入 {len(parsed_data['crimes'])} 个罪名节点")
            logger.info(f"已导入 {len(parsed_data['cases'])} 个案例节点")

    def import_relations(self, parsed_data: Dict[str, Any]):
        """导入关系到Neo4j"""
        logger.info("开始导入关系到Neo4j...")

        with self.driver.session() as session:
            for relation_data in parsed_data['relations']:
                session.run("""
                    MATCH (source {id: $source_id})
                    MATCH (target {id: $target_id})
                    CREATE (source)-[r:RELATION {
                        type: $relation_type,
                        confidence: $confidence,
                        context: $context,
                        source_file: $source_file
                    }]->(target)
                """, {
                    'source_id': relation_data.source,
                    'target_id': relation_data.target,
                    'relation_type': relation_data.relation_type,
                    'confidence': relation_data.confidence,
                    'context': relation_data.context,
                    'source_file': relation_data.source_file
                })

            logger.info(f"已导入 {len(parsed_data['relations'])} 个关系")

    def get_statistics(self):
        """获取图谱统计信息"""
        with self.driver.session() as session:
            # 节点统计
            node_stats = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(n) as count
                ORDER BY count DESC
            """)

            # 关系统计
            relation_stats = session.run("""
                MATCH ()-[r:RELATION]->()
                RETURN r.type as type, count(r) as count
                ORDER BY count DESC
            """)

            return {
                'nodes': [{'label': record['label'], 'count': record['count']} for record in node_stats],
                'relations': [{'type': record['type'], 'count': record['count']} for record in relation_stats]
            }

    def query_related_entities(self, entity_id: str, relation_types: List[str] = None) -> List[Dict[str, Any]]:
        """
        查询与指定实体相关的其他实体
        
        Args:
            entity_id: 实体ID
            relation_types: 关系类型列表，None表示所有类型
            
        Returns:
            相关实体列表
        """
        with self.driver.session() as session:
            if relation_types:
                relation_filter = f"r.type IN {relation_types}"
            else:
                relation_filter = "true"
            
            # 尝试多种关系类型
            result = session.run(f"""
                MATCH (source {{id: $entity_id}})-[r]->(target)
                WHERE {relation_filter}
                RETURN 
                    target.id as target_id,
                    labels(target)[0] as target_type,
                    type(r) as relation_type,
                    r.confidence as confidence,
                    r.context as context,
                    target.crime_name as target_crime_name,
                    target.chapter_title as target_chapter_title,
                    target.content as target_content
                ORDER BY r.confidence DESC
                LIMIT 10
            """, entity_id=entity_id)
            
            return [dict(record) for record in result]

    def expand_query_with_relations(self, query: str) -> Dict[str, Any]:
        """
        基于知识图谱扩展查询（支持模糊搜索）
        
        Args:
            query: 原始查询
            
        Returns:
            扩展后的查询信息
        """
        with self.driver.session() as session:
            # 模糊搜索：支持多种匹配策略
            entities = session.run("""
                MATCH (n)
                WHERE 
                    // 精确匹配
                    toLower(n.crime_name) CONTAINS toLower($query) 
                    OR toLower(n.chapter_title) CONTAINS toLower($query)
                    OR toLower(n.content) CONTAINS toLower($query)
                    // 模糊匹配 - 关键词匹配
                    OR any(keyword in split(toLower($query), ' ') WHERE toLower(n.crime_name) CONTAINS keyword)
                    OR any(keyword in split(toLower($query), ' ') WHERE toLower(n.chapter_title) CONTAINS keyword)
                    OR any(keyword in split(toLower($query), ' ') WHERE toLower(n.content) CONTAINS keyword)
                    // 部分匹配 - 支持更宽松的匹配
                    OR toLower(n.crime_name) STARTS WITH toLower($query)
                    OR toLower(n.chapter_title) STARTS WITH toLower($query)
                    OR toLower(n.content) STARTS WITH toLower($query)
                    // 拼音匹配（如果有拼音字段）
                    OR (exists(n.pinyin) AND toLower(n.pinyin) CONTAINS toLower($query))
                RETURN 
                    n.id as entity_id,
                    labels(n)[0] as entity_type,
                    n.crime_name as crime_name,
                    n.chapter_title as chapter_title,
                    n.article_number as article_number,
                    // 计算匹配分数
                    CASE 
                        WHEN toLower(n.crime_name) CONTAINS toLower($query) THEN 1.0
                        WHEN toLower(n.chapter_title) CONTAINS toLower($query) THEN 0.9
                        WHEN toLower(n.content) CONTAINS toLower($query) THEN 0.8
                        WHEN toLower(n.crime_name) STARTS WITH toLower($query) THEN 0.7
                        WHEN toLower(n.chapter_title) STARTS WITH toLower($query) THEN 0.6
                        WHEN any(keyword in split(toLower($query), ' ') WHERE toLower(n.crime_name) CONTAINS keyword) THEN 0.5
                        ELSE 0.4
                    END as match_score
                ORDER BY match_score DESC
                LIMIT 20
            """, {"query": query})
            
            detected_entities = {
                'crimes': [],
                'articles': [],
                'chapters': []
            }
            
            for record in entities:
                entity_type = record['entity_type']
                if entity_type == 'Crime':
                    detected_entities['crimes'].append(record['crime_name'])
                elif entity_type == 'Article':
                    detected_entities['articles'].append(record['article_number'])
                elif entity_type == 'Chapter':
                    detected_entities['chapters'].append(record['chapter_title'])
            
            return {
                'original_query': query,
                'detected_entities': detected_entities,
                'expansion_successful': any(detected_entities.values())
            }

