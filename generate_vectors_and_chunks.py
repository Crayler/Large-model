#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从data目录生成向量和chunks的代码
支持多种文本分割策略和向量化方法
"""

import os
import json
import pickle
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Tuple
import hashlib
import time

# 导入必要的组件
try:
    from src.embeddings.lawformer_embedder import LawformerEmbedder
    from config.settings import config
except ImportError:
    print("警告: 无法导入系统组件，将使用简化版本")
    config = None

class VectorChunkGenerator:
    """向量和chunks生成器"""
    
    def __init__(self, data_dir: str = "src/data", output_dir: str = "processed/vectors_chunks"):
        """
        初始化生成器
        
        Args:
            data_dir: 数据目录
            output_dir: 输出目录
        """
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化嵌入器
        if config:
            self.embedder = LawformerEmbedder(config.MODEL_NAME)
        else:
            print("使用简化嵌入器")
            self.embedder = None
        
        # 存储所有数据
        self.all_chunks = []
        self.all_vectors = []
        self.metadata = []
        
    def load_data_files(self) -> List[Dict[str, Any]]:
        """加载所有数据文件"""
        print(f"扫描数据目录: {self.data_dir}")
        
        files_data = []
        for file_path in self.data_dir.rglob("*"):
            if file_path.is_file() and not file_path.name.startswith('.'):
                try:
                    content = self._read_file(file_path)
                    if content:
                        files_data.append({
                            'file_path': str(file_path),
                            'file_name': file_path.name,
                            'file_size': file_path.stat().st_size,
                            'content': content,
                            'file_type': file_path.suffix.lower()
                        })
                        print(f"加载文件: {file_path.name} ({len(content)} 字符)")
                except Exception as e:
                    print(f"读取文件失败 {file_path}: {e}")
        
        print(f"总共加载 {len(files_data)} 个文件")
        return files_data
    
    def _read_file(self, file_path: Path) -> str:
        """读取文件内容"""
        file_ext = file_path.suffix.lower()
        
        if file_ext in ['.txt', '.md', '.csv']:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif file_ext == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return ' '.join([f"{k}: {v}" for k, v in data.items() if isinstance(v, str)])
                elif isinstance(data, list):
                    return ' '.join([str(item) for item in data if isinstance(item, str)])
                else:
                    return str(data)
        else:
            # 尝试以文本方式读取
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            except:
                return ""
    
    def create_chunks(self, content: str, chunk_size: int = 200, overlap: int = 50) -> List[Dict[str, Any]]:
        """
        创建文本chunks
        
        Args:
            content: 文本内容
            chunk_size: chunk大小
            overlap: 重叠大小
        """
        chunks = []
        
        # 按段落分割
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        
        for para_idx, paragraph in enumerate(paragraphs):
            if len(paragraph) <= chunk_size:
                # 段落小于chunk_size，直接作为一个chunk
                chunks.append({
                    'text': paragraph,
                    'chunk_id': f"para_{para_idx}",
                    'chunk_type': 'paragraph',
                    'start_pos': 0,
                    'end_pos': len(paragraph),
                    'length': len(paragraph)
                })
            else:
                # 段落大于chunk_size，需要分割
                words = paragraph.split()
                for i in range(0, len(words), chunk_size - overlap):
                    chunk_words = words[i:i + chunk_size]
                    chunk_text = ' '.join(chunk_words)
                    
                    chunks.append({
                        'text': chunk_text,
                        'chunk_id': f"para_{para_idx}_chunk_{i//(chunk_size - overlap)}",
                        'chunk_type': 'split_paragraph',
                        'start_pos': i,
                        'end_pos': min(i + chunk_size, len(words)),
                        'length': len(chunk_text)
                    })
        
        return chunks
    
    def create_sentence_chunks(self, content: str, max_sentences: int = 3) -> List[Dict[str, Any]]:
        """创建句子级别的chunks"""
        chunks = []
        
        # 简单的句子分割（按句号、问号、感叹号分割）
        sentences = []
        current_sentence = ""
        
        for char in content:
            current_sentence += char
            if char in '。！？.!?':
                sentences.append(current_sentence.strip())
                current_sentence = ""
        
        if current_sentence.strip():
            sentences.append(current_sentence.strip())
        
        # 按max_sentences分组
        for i in range(0, len(sentences), max_sentences):
            chunk_sentences = sentences[i:i + max_sentences]
            chunk_text = ''.join(chunk_sentences)
            
            chunks.append({
                'text': chunk_text,
                'chunk_id': f"sentence_chunk_{i//max_sentences}",
                'chunk_type': 'sentence_group',
                'start_pos': i,
                'end_pos': min(i + max_sentences, len(sentences)),
                'length': len(chunk_text)
            })
        
        return chunks
    
    def create_keyword_chunks(self, content: str, keywords: List[str]) -> List[Dict[str, Any]]:
        """基于关键词创建chunks"""
        chunks = []
        
        for keyword in keywords:
            if keyword.lower() in content.lower():
                # 找到关键词周围的上下文
                start_idx = content.lower().find(keyword.lower())
                if start_idx != -1:
                    # 提取关键词前后各100个字符
                    context_start = max(0, start_idx - 100)
                    context_end = min(len(content), start_idx + len(keyword) + 100)
                    context_text = content[context_start:context_end]
                    
                    chunks.append({
                        'text': context_text,
                        'chunk_id': f"keyword_{keyword}_{start_idx}",
                        'chunk_type': 'keyword_context',
                        'keyword': keyword,
                        'start_pos': context_start,
                        'end_pos': context_end,
                        'length': len(context_text)
                    })
        
        return chunks
    
    def vectorize_chunks(self, chunks: List[Dict[str, Any]]) -> List[np.ndarray]:
        """向量化chunks"""
        if not self.embedder:
            print("警告: 嵌入器不可用，生成随机向量")
            # 生成随机向量作为占位符
            vectors = []
            for chunk in chunks:
                # 生成768维的随机向量（模拟Lawformer的维度）
                vector = np.random.randn(768).astype(np.float32)
                vectors.append(vector)
            return vectors
        
        texts = [chunk['text'] for chunk in chunks]
        try:
            vectors = self.embedder.encode(texts)
            return vectors
        except Exception as e:
            print(f"向量化失败: {e}")
            # 生成随机向量作为备选
            vectors = []
            for _ in chunks:
                vector = np.random.randn(768).astype(np.float32)
                vectors.append(vector)
            return vectors
    
    def generate_all_chunks_and_vectors(self):
        """生成所有chunks和向量"""
        print("开始生成chunks和向量...")
        
        # 1. 加载数据文件
        files_data = self.load_data_files()
        
        # 2. 为每个文件生成不同类型的chunks
        for file_data in files_data:
            print(f"\n处理文件: {file_data['file_name']}")
            
            # 生成段落chunks
            para_chunks = self.create_chunks(file_data['content'], chunk_size=200, overlap=50)
            print(f"  段落chunks: {len(para_chunks)}")
            
            # 生成句子chunks
            sentence_chunks = self.create_sentence_chunks(file_data['content'], max_sentences=3)
            print(f"  句子chunks: {len(sentence_chunks)}")
            
            # 生成关键词chunks（使用一些法律关键词）
            legal_keywords = ['罪', '法', '条', '款', '刑', '罚', '判', '决', '案', '例']
            keyword_chunks = self.create_keyword_chunks(file_data['content'], legal_keywords)
            print(f"  关键词chunks: {len(keyword_chunks)}")
            
            # 合并所有chunks
            all_file_chunks = para_chunks + sentence_chunks + keyword_chunks
            
            # 向量化
            if all_file_chunks:
                vectors = self.vectorize_chunks(all_file_chunks)
                
                # 添加元数据
                for i, (chunk, vector) in enumerate(zip(all_file_chunks, vectors)):
                    chunk_data = {
                        'chunk_id': f"{file_data['file_name']}_{i}",
                        'file_path': file_data['file_path'],
                        'file_name': file_data['file_name'],
                        'file_type': file_data['file_type'],
                        'chunk': chunk,
                        'vector': vector,
                        'timestamp': time.time()
                    }
                    
                    self.all_chunks.append(chunk_data)
                    self.all_vectors.append(vector)
                    self.metadata.append({
                        'chunk_id': chunk_data['chunk_id'],
                        'file_name': file_data['file_name'],
                        'chunk_type': chunk['chunk_type'],
                        'length': chunk['length']
                    })
        
        print(f"\n总共生成 {len(self.all_chunks)} 个chunks")
        return self.all_chunks, self.all_vectors, self.metadata
    
    def save_data(self):
        """保存数据"""
        print("保存数据...")
        
        # 保存chunks数据
        chunks_file = self.output_dir / "all_chunks.pkl"
        with open(chunks_file, 'wb') as f:
            pickle.dump(self.all_chunks, f)
        print(f"保存chunks: {chunks_file}")
        
        # 保存向量数据
        vectors_file = self.output_dir / "all_vectors.npy"
        np.save(vectors_file, np.array(self.all_vectors))
        print(f"保存向量: {vectors_file}")
        
        # 保存元数据
        metadata_file = self.output_dir / "metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)
        print(f"保存元数据: {metadata_file}")
        
        # 保存统计信息
        stats = {
            'total_chunks': len(self.all_chunks),
            'total_files': len(set(item['file_name'] for item in self.metadata)),
            'chunk_types': {},
            'file_types': {},
            'generation_time': time.time(),
            'data_dir': str(self.data_dir),
            'output_dir': str(self.output_dir)
        }
        
        # 统计chunk类型
        for item in self.metadata:
            chunk_type = item['chunk_type']
            stats['chunk_types'][chunk_type] = stats['chunk_types'].get(chunk_type, 0) + 1
        
        # 统计文件类型
        for item in self.metadata:
            file_name = item['file_name']
            file_ext = Path(file_name).suffix.lower()
            stats['file_types'][file_ext] = stats['file_types'].get(file_ext, 0) + 1
        
        stats_file = self.output_dir / "generation_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        print(f"保存统计信息: {stats_file}")
        
        return stats
    
    def load_saved_data(self):
        """加载已保存的数据"""
        chunks_file = self.output_dir / "all_chunks.pkl"
        vectors_file = self.output_dir / "all_vectors.npy"
        metadata_file = self.output_dir / "metadata.json"
        
        if all(f.exists() for f in [chunks_file, vectors_file, metadata_file]):
            print("加载已保存的数据...")
            
            with open(chunks_file, 'rb') as f:
                self.all_chunks = pickle.load(f)
            
            self.all_vectors = np.load(vectors_file)
            
            with open(metadata_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            
            print(f"加载完成: {len(self.all_chunks)} 个chunks")
            return True
        else:
            print("未找到已保存的数据")
            return False

def main():
    """主函数"""
    print("开始生成向量和chunks...")
    
    # 创建生成器
    generator = VectorChunkGenerator(
        data_dir="src/data",  # 使用src/data目录
        output_dir="processed/vectors_chunks"
    )
    
    # 检查是否已有数据
    if generator.load_saved_data():
        print("已加载现有数据")
        stats_file = generator.output_dir / "generation_stats.json"
        if stats_file.exists():
            with open(stats_file, 'r', encoding='utf-8') as f:
                stats = json.load(f)
                print(f"数据统计: {stats}")
    else:
        # 生成新数据
        chunks, vectors, metadata = generator.generate_all_chunks_and_vectors()
        stats = generator.save_data()
        
        print("\n生成统计:")
        print(f"总chunks数: {stats['total_chunks']}")
        print(f"总文件数: {stats['total_files']}")
        print(f"Chunk类型分布: {stats['chunk_types']}")
        print(f"文件类型分布: {stats['file_types']}")
    
    print("完成！")

if __name__ == "__main__":
    main()
