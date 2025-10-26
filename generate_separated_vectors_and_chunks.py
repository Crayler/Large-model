#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
按文件分别生成向量和chunks的代码
每个文件单独存储其chunks和向量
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

class SeparatedVectorChunkGenerator:
    """按文件分别生成向量和chunks的生成器"""
    
    def __init__(self, data_dir: str = "src/data", output_dir: str = "processed/separated_vectors_chunks"):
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
        
        # 存储所有文件的数据
        self.file_data = {}
        self.global_metadata = {}
        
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
        """创建文本chunks"""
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
    
    def process_single_file(self, file_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理单个文件"""
        file_name = file_data['file_name']
        content = file_data['content']
        
        print(f"\n处理文件: {file_name}")
        
        # 生成不同类型的chunks
        para_chunks = self.create_chunks(content, chunk_size=200, overlap=50)
        print(f"  段落chunks: {len(para_chunks)}")
        
        sentence_chunks = self.create_sentence_chunks(content, max_sentences=3)
        print(f"  句子chunks: {len(sentence_chunks)}")
        
        # 生成关键词chunks（使用一些法律关键词）
        legal_keywords = ['罪', '法', '条', '款', '刑', '罚', '判', '决', '案', '例']
        keyword_chunks = self.create_keyword_chunks(content, legal_keywords)
        print(f"  关键词chunks: {len(keyword_chunks)}")
        
        # 合并所有chunks
        all_chunks = para_chunks + sentence_chunks + keyword_chunks
        
        # 向量化
        vectors = []
        if all_chunks:
            vectors = self.vectorize_chunks(all_chunks)
            print(f"  向量化完成: {len(vectors)} 个向量")
        
        # 准备文件数据
        file_result = {
            'file_info': {
                'file_name': file_name,
                'file_path': file_data['file_path'],
                'file_type': file_data['file_type'],
                'file_size': file_data['file_size'],
                'content_length': len(content),
                'total_chunks': len(all_chunks),
                'processing_time': time.time()
            },
            'chunks': all_chunks,
            'vectors': vectors,
            'chunk_types': {
                'paragraph': len(para_chunks),
                'sentence_group': len(sentence_chunks),
                'keyword_context': len(keyword_chunks)
            }
        }
        
        return file_result
    
    def save_file_data(self, file_result: Dict[str, Any]):
        """保存单个文件的数据"""
        file_name = file_result['file_info']['file_name']
        safe_file_name = "".join(c for c in file_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        
        # 创建文件专用目录
        file_dir = self.output_dir / safe_file_name
        file_dir.mkdir(exist_ok=True)
        
        # 保存chunks
        chunks_file = file_dir / "chunks.pkl"
        with open(chunks_file, 'wb') as f:
            pickle.dump(file_result['chunks'], f)
        
        # 保存向量
        vectors_file = file_dir / "vectors.npy"
        np.save(vectors_file, np.array(file_result['vectors']))
        
        # 保存文件信息
        info_file = file_dir / "file_info.json"
        with open(info_file, 'w', encoding='utf-8') as f:
            json.dump(file_result['file_info'], f, ensure_ascii=False, indent=2)
        
        # 保存chunk类型统计
        types_file = file_dir / "chunk_types.json"
        with open(types_file, 'w', encoding='utf-8') as f:
            json.dump(file_result['chunk_types'], f, ensure_ascii=False, indent=2)
        
        print(f"  保存文件数据到: {file_dir}")
    
    def generate_all_separated_data(self):
        """生成所有文件的分离数据"""
        print("开始生成分离的向量和chunks数据...")
        
        # 1. 加载数据文件
        files_data = self.load_data_files()
        
        # 2. 处理每个文件
        for file_data in files_data:
            try:
                file_result = self.process_single_file(file_data)
                self.save_file_data(file_result)
                
                # 保存到全局数据中
                file_name = file_data['file_name']
                self.file_data[file_name] = file_result
                
            except Exception as e:
                print(f"处理文件 {file_data['file_name']} 失败: {e}")
                continue
        
        # 3. 保存全局元数据
        self.save_global_metadata()
        
        print(f"\n总共处理 {len(self.file_data)} 个文件")
        return self.file_data
    
    def save_global_metadata(self):
        """保存全局元数据"""
        global_stats = {
            'total_files': len(self.file_data),
            'total_chunks': sum(len(data['chunks']) for data in self.file_data.values()),
            'total_vectors': sum(len(data['vectors']) for data in self.file_data.values()),
            'file_types': {},
            'chunk_types': {},
            'generation_time': time.time(),
            'data_dir': str(self.data_dir),
            'output_dir': str(self.output_dir)
        }
        
        # 统计文件类型
        for file_data in self.file_data.values():
            file_type = file_data['file_info']['file_type']
            global_stats['file_types'][file_type] = global_stats['file_types'].get(file_type, 0) + 1
        
        # 统计chunk类型
        for file_data in self.file_data.values():
            for chunk_type, count in file_data['chunk_types'].items():
                global_stats['chunk_types'][chunk_type] = global_stats['chunk_types'].get(chunk_type, 0) + count
        
        # 保存全局统计
        stats_file = self.output_dir / "global_stats.json"
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(global_stats, f, ensure_ascii=False, indent=2)
        
        # 保存文件列表
        file_list = []
        for file_name, file_data in self.file_data.items():
            file_list.append({
                'file_name': file_name,
                'file_path': file_data['file_info']['file_path'],
                'file_type': file_data['file_info']['file_type'],
                'total_chunks': file_data['file_info']['total_chunks'],
                'chunk_types': file_data['chunk_types']
            })
        
        files_file = self.output_dir / "files_list.json"
        with open(files_file, 'w', encoding='utf-8') as f:
            json.dump(file_list, f, ensure_ascii=False, indent=2)
        
        print(f"保存全局统计: {stats_file}")
        print(f"保存文件列表: {files_file}")
        
        return global_stats
    
    def load_file_data(self, file_name: str) -> Dict[str, Any]:
        """加载特定文件的数据"""
        safe_file_name = "".join(c for c in file_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        file_dir = self.output_dir / safe_file_name
        
        if not file_dir.exists():
            return None
        
        try:
            # 加载chunks
            chunks_file = file_dir / "chunks.pkl"
            with open(chunks_file, 'rb') as f:
                chunks = pickle.load(f)
            
            # 加载向量
            vectors_file = file_dir / "vectors.npy"
            vectors = np.load(vectors_file)
            
            # 加载文件信息
            info_file = file_dir / "file_info.json"
            with open(info_file, 'r', encoding='utf-8') as f:
                file_info = json.load(f)
            
            # 加载chunk类型
            types_file = file_dir / "chunk_types.json"
            with open(types_file, 'r', encoding='utf-8') as f:
                chunk_types = json.load(f)
            
            return {
                'file_info': file_info,
                'chunks': chunks,
                'vectors': vectors,
                'chunk_types': chunk_types
            }
            
        except Exception as e:
            print(f"加载文件 {file_name} 数据失败: {e}")
            return None

def main():
    """主函数"""
    print("开始生成分离的向量和chunks数据...")
    
    # 创建生成器
    generator = SeparatedVectorChunkGenerator(
        data_dir="src/data",
        output_dir="processed/separated_vectors_chunks"
    )
    
    # 生成数据
    file_data = generator.generate_all_separated_data()
    
    print("\n生成统计:")
    print(f"总文件数: {len(file_data)}")
    
    total_chunks = sum(len(data['chunks']) for data in file_data.values())
    total_vectors = sum(len(data['vectors']) for data in file_data.values())
    
    print(f"总chunks数: {total_chunks}")
    print(f"总向量数: {total_vectors}")
    
    # 显示每个文件的统计
    print("\n各文件统计:")
    for file_name, data in file_data.items():
        print(f"  {file_name}: {len(data['chunks'])} chunks, {len(data['vectors'])} vectors")
    
    print("完成！")

if __name__ == "__main__":
    main()
