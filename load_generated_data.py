#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
加载和使用生成的向量和chunks数据
"""

import pickle
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any

class GeneratedDataLoader:
    """生成数据加载器"""
    
    def __init__(self, data_dir: str = "processed/vectors_chunks"):
        self.data_dir = Path(data_dir)
        self.chunks = None
        self.vectors = None
        self.metadata = None
        self.stats = None
        
    def load_all_data(self):
        """加载所有数据"""
        print("加载生成的数据...")
        
        # 加载chunks
        chunks_file = self.data_dir / "all_chunks.pkl"
        if chunks_file.exists():
            with open(chunks_file, 'rb') as f:
                self.chunks = pickle.load(f)
            print(f"加载chunks: {len(self.chunks)} 个")
        
        # 加载向量
        vectors_file = self.data_dir / "all_vectors.npy"
        if vectors_file.exists():
            self.vectors = np.load(vectors_file)
            print(f"加载向量: {self.vectors.shape}")
        
        # 加载元数据
        metadata_file = self.data_dir / "metadata.json"
        if metadata_file.exists():
            with open(metadata_file, 'r', encoding='utf-8') as f:
                self.metadata = json.load(f)
            print(f"加载元数据: {len(self.metadata)} 条")
        
        # 加载统计信息
        stats_file = self.data_dir / "generation_stats.json"
        if stats_file.exists():
            with open(stats_file, 'r', encoding='utf-8') as f:
                self.stats = json.load(f)
            print(f"统计信息: {self.stats}")
        
        return self.chunks, self.vectors, self.metadata, self.stats
    
    def search_by_keyword(self, keyword: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """基于关键词搜索"""
        if not self.chunks:
            return []
        
        results = []
        for chunk_data in self.chunks:
            if keyword.lower() in chunk_data['chunk']['text'].lower():
                results.append({
                    'chunk_id': chunk_data['chunk_id'],
                    'file_name': chunk_data['file_name'],
                    'text': chunk_data['chunk']['text'][:200] + "...",
                    'chunk_type': chunk_data['chunk']['chunk_type'],
                    'length': chunk_data['chunk']['length']
                })
        
        # 按长度排序，返回最相关的结果
        results.sort(key=lambda x: x['length'], reverse=True)
        return results[:top_k]
    
    def search_by_file_type(self, file_type: str) -> List[Dict[str, Any]]:
        """基于文件类型搜索"""
        if not self.chunks:
            return []
        
        results = []
        for chunk_data in self.chunks:
            if chunk_data['file_type'] == file_type:
                results.append({
                    'chunk_id': chunk_data['chunk_id'],
                    'file_name': chunk_data['file_name'],
                    'text': chunk_data['chunk']['text'][:200] + "...",
                    'chunk_type': chunk_data['chunk']['chunk_type']
                })
        
        return results
    
    def get_chunk_statistics(self) -> Dict[str, Any]:
        """获取chunk统计信息"""
        if not self.stats:
            return {}
        
        return {
            'total_chunks': self.stats.get('total_chunks', 0),
            'total_files': self.stats.get('total_files', 0),
            'chunk_types': self.stats.get('chunk_types', {}),
            'file_types': self.stats.get('file_types', {}),
            'data_dir': self.stats.get('data_dir', ''),
            'output_dir': self.stats.get('output_dir', '')
        }
    
    def get_chunks_by_type(self, chunk_type: str) -> List[Dict[str, Any]]:
        """获取特定类型的chunks"""
        if not self.chunks:
            return []
        
        results = []
        for chunk_data in self.chunks:
            if chunk_data['chunk']['chunk_type'] == chunk_type:
                results.append({
                    'chunk_id': chunk_data['chunk_id'],
                    'file_name': chunk_data['file_name'],
                    'text': chunk_data['chunk']['text'][:200] + "...",
                    'length': chunk_data['chunk']['length']
                })
        
        return results
    
    def export_sample_data(self, output_file: str = "sample_chunks.json", num_samples: int = 10):
        """导出示例数据"""
        if not self.chunks:
            print("没有数据可导出")
            return
        
        sample_data = []
        for i, chunk_data in enumerate(self.chunks[:num_samples]):
            sample_data.append({
                'chunk_id': chunk_data['chunk_id'],
                'file_name': chunk_data['file_name'],
                'file_type': chunk_data['file_type'],
                'chunk_type': chunk_data['chunk']['chunk_type'],
                'text': chunk_data['chunk']['text'],
                'length': chunk_data['chunk']['length']
            })
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(sample_data, f, ensure_ascii=False, indent=2)
        
        print(f"导出示例数据到: {output_file}")

def main():
    """主函数"""
    print("加载生成的数据...")
    
    # 创建加载器
    loader = GeneratedDataLoader()
    
    # 加载数据
    chunks, vectors, metadata, stats = loader.load_all_data()
    
    if chunks:
        print(f"\n数据概览:")
        print(f"总chunks: {len(chunks)}")
        print(f"向量维度: {vectors.shape if vectors is not None else 'N/A'}")
        print(f"元数据: {len(metadata)} 条")
        
        # 显示统计信息
        stats_info = loader.get_chunk_statistics()
        print(f"\n统计信息:")
        for key, value in stats_info.items():
            print(f"  {key}: {value}")
        
        # 示例搜索
        print(f"\n示例搜索:")
        
        # 关键词搜索
        keyword_results = loader.search_by_keyword("刑法", top_k=3)
        print(f"关键词'刑法'搜索结果: {len(keyword_results)} 个")
        for result in keyword_results:
            print(f"  - {result['file_name']}: {result['text'][:100]}...")
        
        # 文件类型搜索
        md_results = loader.search_by_file_type(".md")
        print(f"Markdown文件chunks: {len(md_results)} 个")
        
        # 导出示例数据
        loader.export_sample_data("sample_chunks.json", 5)
        
    else:
        print("没有找到生成的数据")

if __name__ == "__main__":
    main()
