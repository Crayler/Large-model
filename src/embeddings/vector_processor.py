#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量处理器
负责批量处理文本向量化，支持多种嵌入模型
"""

import numpy as np
import pickle
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from tqdm import tqdm
import json

from .lawformer_embedder import LawformerEmbedder

logger = logging.getLogger(__name__)

class VectorProcessor:
    """向量处理器 - 批量处理文本向量化"""
    
    def __init__(self, model_name: str = "thunlp/Lawformer", cache_folder: Optional[str] = None):
        """
        初始化向量处理器
        
        Args:
            model_name: 嵌入模型名称
            cache_folder: 模型缓存文件夹
        """
        self.model_name = model_name
        self.cache_folder = cache_folder
        self.embedder = LawformerEmbedder(model_name, cache_folder)
        
        logger.info(f"向量处理器初始化完成，模型: {model_name}")

    def process_legal_documents(self, documents: List[Dict[str, Any]], 
                               output_dir: str = "processed/vectors",
                               batch_size: int = 8) -> Dict[str, Any]:
        """
        处理法律文档，生成向量
        
        Args:
            documents: 文档列表，每个文档包含text, type, metadata等字段
            output_dir: 输出目录
            batch_size: 批处理大小
            
        Returns:
            处理结果统计
        """
        logger.info(f"开始处理 {len(documents)} 个法律文档")
        
        # 按类型分组文档
        documents_by_type = self._group_documents_by_type(documents)
        
        results = {
            'total_documents': len(documents),
            'processed_by_type': {},
            'output_files': {},
            'errors': []
        }
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 处理每种类型的文档
        for doc_type, docs in documents_by_type.items():
            try:
                logger.info(f"处理 {doc_type} 类型文档: {len(docs)} 个")
                
                # 提取文本
                texts = [doc['text'] for doc in docs]
                
                # 向量化
                embeddings = self.embedder.encode(texts, batch_size=batch_size)
                
                # 保存向量
                output_file = output_path / f"{doc_type}_vectors.pkl"
                self.embedder.save_embeddings(embeddings, texts, str(output_file))
                
                # 保存元数据
                metadata_file = output_path / f"{doc_type}_metadata.json"
                self._save_metadata(docs, str(metadata_file))
                
                results['processed_by_type'][doc_type] = len(docs)
                results['output_files'][doc_type] = {
                    'vectors': str(output_file),
                    'metadata': str(metadata_file)
                }
                
                logger.info(f"{doc_type} 处理完成: {len(docs)} 个文档")
                
            except Exception as e:
                error_msg = f"处理 {doc_type} 类型文档失败: {e}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        return results

    def process_entities_from_ner(self, entities_data: Dict[str, Any],
                                 output_dir: str = "processed/vectors") -> Dict[str, Any]:
        """
        处理NER提取的实体，生成向量
        
        Args:
            entities_data: NER提取的实体数据
            output_dir: 输出目录
            
        Returns:
            处理结果
        """
        logger.info("开始处理NER提取的实体")
        
        results = {
            'articles_processed': 0,
            'crimes_processed': 0,
            'cases_processed': 0,
            'chapters_processed': 0,
            'output_files': {},
            'errors': []
        }
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 处理法条
        if entities_data.get('articles'):
            try:
                articles = entities_data['articles']
                article_texts = [f"{article.title}: {article.content}" for article in articles]
                
                logger.info(f"处理 {len(articles)} 个法条")
                article_embeddings = self.embedder.encode(article_texts)
                
                # 保存法条向量
                article_file = output_path / "criminal_articles_vectors.pkl"
                self.embedder.save_embeddings(article_embeddings, article_texts, str(article_file))
                
                results['articles_processed'] = len(articles)
                results['output_files']['articles'] = str(article_file)
                
            except Exception as e:
                error_msg = f"处理法条失败: {e}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        # 处理罪名
        if entities_data.get('crimes'):
            try:
                crimes = entities_data['crimes']
                crime_texts = [f"{crime.crime_name} ({crime.crime_type})" for crime in crimes]
                
                logger.info(f"处理 {len(crimes)} 个罪名")
                crime_embeddings = self.embedder.encode(crime_texts)
                
                # 保存罪名向量
                crime_file = output_path / "criminal_crimes_vectors.pkl"
                self.embedder.save_embeddings(crime_embeddings, crime_texts, str(crime_file))
                
                results['crimes_processed'] = len(crimes)
                results['output_files']['crimes'] = str(crime_file)
                
            except Exception as e:
                error_msg = f"处理罪名失败: {e}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        # 处理案例
        if entities_data.get('cases'):
            try:
                cases = entities_data['cases']
                case_texts = [case.fact for case in cases]
                
                logger.info(f"处理 {len(cases)} 个案例")
                case_embeddings = self.embedder.encode(case_texts)
                
                # 保存案例向量
                case_file = output_path / "criminal_cases_vectors.pkl"
                self.embedder.save_embeddings(case_embeddings, case_texts, str(case_file))
                
                results['cases_processed'] = len(cases)
                results['output_files']['cases'] = str(case_file)
                
            except Exception as e:
                error_msg = f"处理案例失败: {e}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        # 处理章节
        if entities_data.get('chapters'):
            try:
                chapters = entities_data['chapters']
                chapter_texts = [f"{chapter.chapter_title}" for chapter in chapters]
                
                logger.info(f"处理 {len(chapters)} 个章节")
                chapter_embeddings = self.embedder.encode(chapter_texts)
                
                # 保存章节向量
                chapter_file = output_path / "criminal_chapters_vectors.pkl"
                self.embedder.save_embeddings(chapter_embeddings, chapter_texts, str(chapter_file))
                
                results['chapters_processed'] = len(chapters)
                results['output_files']['chapters'] = str(chapter_file)
                
            except Exception as e:
                error_msg = f"处理章节失败: {e}"
                logger.error(error_msg)
                results['errors'].append(error_msg)
        
        return results

    def _group_documents_by_type(self, documents: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """按类型分组文档"""
        grouped = {}
        
        for doc in documents:
            doc_type = doc.get('type', 'unknown')
            if doc_type not in grouped:
                grouped[doc_type] = []
            grouped[doc_type].append(doc)
        
        return grouped

    def _save_metadata(self, documents: List[Dict[str, Any]], output_path: str):
        """保存文档元数据"""
        metadata = []
        
        for i, doc in enumerate(documents):
            meta = {
                'index': i,
                'type': doc.get('type', 'unknown'),
                'source_file': doc.get('source_file', ''),
                'metadata': doc.get('metadata', {})
            }
            metadata.append(meta)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

    def load_vectors(self, vector_file: str) -> Optional[Dict[str, Any]]:
        """
        加载向量文件
        
        Args:
            vector_file: 向量文件路径
            
        Returns:
            向量数据，失败返回None
        """
        return self.embedder.load_embeddings(vector_file)

    def get_embedding_dimension(self) -> int:
        """获取向量维度"""
        return self.embedder.get_sentence_embedding_dimension()

    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            'model_name': self.model_name,
            'embedding_dimension': self.get_embedding_dimension(),
            'max_sequence_length': self.embedder.get_max_seq_length(),
            'device': str(self.embedder.device)
        }



