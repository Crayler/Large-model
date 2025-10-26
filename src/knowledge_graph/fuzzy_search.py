#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识图谱模糊搜索
支持多种模糊匹配策略
"""

import re
import logging
from typing import List, Dict, Any, Tuple
from difflib import SequenceMatcher
from fuzzywuzzy import fuzz, process

logger = logging.getLogger(__name__)

class FuzzySearchEngine:
    """模糊搜索引擎"""
    
    def __init__(self, min_similarity: float = 0.6):
        """
        初始化模糊搜索引擎
        
        Args:
            min_similarity: 最小相似度阈值
        """
        self.min_similarity = min_similarity
        
    def extract_keywords(self, query: str) -> List[str]:
        """
        提取查询关键词
        
        Args:
            query: 查询文本
            
        Returns:
            关键词列表
        """
        # 移除标点符号
        query = re.sub(r'[^\w\s]', ' ', query)
        # 分割并过滤空字符串
        keywords = [word.strip() for word in query.split() if word.strip()]
        return keywords
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        计算两个文本的相似度
        
        Args:
            text1: 文本1
            text2: 文本2
            
        Returns:
            相似度分数 (0-1)
        """
        if not text1 or not text2:
            return 0.0
        
        # 使用多种相似度算法
        similarity_scores = []
        
        # 1. 编辑距离相似度
        similarity_scores.append(fuzz.ratio(text1.lower(), text2.lower()) / 100.0)
        
        # 2. 部分匹配相似度
        similarity_scores.append(fuzz.partial_ratio(text1.lower(), text2.lower()) / 100.0)
        
        # 3. 序列匹配相似度
        similarity_scores.append(SequenceMatcher(None, text1.lower(), text2.lower()).ratio())
        
        # 4. 关键词匹配相似度
        keywords1 = set(self.extract_keywords(text1))
        keywords2 = set(self.extract_keywords(text2))
        if keywords1 and keywords2:
            keyword_similarity = len(keywords1.intersection(keywords2)) / len(keywords1.union(keywords2))
            similarity_scores.append(keyword_similarity)
        
        # 返回最高相似度
        return max(similarity_scores) if similarity_scores else 0.0
    
    def fuzzy_match(self, query: str, candidates: List[Dict[str, Any]], 
                   text_fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        模糊匹配候选结果
        
        Args:
            query: 查询文本
            candidates: 候选结果列表
            text_fields: 要匹配的文本字段列表
            
        Returns:
            匹配结果列表（按相似度排序）
        """
        if not text_fields:
            text_fields = ['crime_name', 'chapter_title', 'content']
        
        matched_results = []
        
        for candidate in candidates:
            max_similarity = 0.0
            best_field = None
            
            # 计算每个字段的相似度
            for field in text_fields:
                if field in candidate and candidate[field]:
                    similarity = self.calculate_similarity(query, candidate[field])
                    if similarity > max_similarity:
                        max_similarity = similarity
                        best_field = field
            
            # 如果相似度超过阈值，添加到结果中
            if max_similarity >= self.min_similarity:
                result = candidate.copy()
                result['similarity'] = max_similarity
                result['matched_field'] = best_field
                matched_results.append(result)
        
        # 按相似度排序
        matched_results.sort(key=lambda x: x['similarity'], reverse=True)
        return matched_results
    
    def search_with_fallback(self, query: str, candidates: List[Dict[str, Any]], 
                           text_fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        带降级的模糊搜索
        
        Args:
            query: 查询文本
            candidates: 候选结果列表
            text_fields: 要匹配的文本字段列表
            
        Returns:
            匹配结果列表
        """
        # 尝试不同的相似度阈值
        thresholds = [0.8, 0.6, 0.4, 0.2]
        
        for threshold in thresholds:
            self.min_similarity = threshold
            results = self.fuzzy_match(query, candidates, text_fields)
            if results:
                logger.info(f"使用相似度阈值 {threshold} 找到 {len(results)} 个结果")
                return results
        
        # 如果所有阈值都没有结果，返回关键词匹配
        return self.keyword_match(query, candidates, text_fields)
    
    def keyword_match(self, query: str, candidates: List[Dict[str, Any]], 
                     text_fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        关键词匹配
        
        Args:
            query: 查询文本
            candidates: 候选结果列表
            text_fields: 要匹配的文本字段列表
            
        Returns:
            匹配结果列表
        """
        if not text_fields:
            text_fields = ['crime_name', 'chapter_title', 'content']
        
        query_keywords = self.extract_keywords(query)
        matched_results = []
        
        for candidate in candidates:
            keyword_matches = 0
            total_keywords = len(query_keywords)
            
            for field in text_fields:
                if field in candidate and candidate[field]:
                    field_text = candidate[field].lower()
                    for keyword in query_keywords:
                        if keyword.lower() in field_text:
                            keyword_matches += 1
                            break  # 每个关键词只匹配一次
            
            if keyword_matches > 0:
                result = candidate.copy()
                result['similarity'] = keyword_matches / total_keywords
                result['matched_field'] = 'keyword_match'
                matched_results.append(result)
        
        # 按匹配的关键词数量排序
        matched_results.sort(key=lambda x: x['similarity'], reverse=True)
        return matched_results
    
    def expand_query_variations(self, query: str) -> List[str]:
        """
        扩展查询变体
        
        Args:
            query: 原始查询
            
        Returns:
            查询变体列表
        """
        variations = [query]
        
        # 添加关键词变体
        keywords = self.extract_keywords(query)
        if len(keywords) > 1:
            # 添加部分关键词组合
            for i in range(len(keywords)):
                for j in range(i + 1, len(keywords) + 1):
                    variation = ' '.join(keywords[i:j])
                    if variation not in variations:
                        variations.append(variation)
        
        # 添加同义词变体（这里可以扩展同义词词典）
        synonyms = {
            '罪': ['犯罪', '违法行为'],
            '量刑': ['刑罚', '处罚'],
            '构成': ['要件', '条件'],
            '标准': ['规定', '要求']
        }
        
        for word, syns in synonyms.items():
            if word in query:
                for syn in syns:
                    variation = query.replace(word, syn)
                    if variation not in variations:
                        variations.append(variation)
        
        return variations


