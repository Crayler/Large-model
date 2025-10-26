#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
加载和使用分离的向量和chunks数据
"""

import pickle
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional

class SeparatedDataLoader:
    """分离数据加载器"""
    
    def __init__(self, data_dir: str = "processed/separated_vectors_chunks"):
        self.data_dir = Path(data_dir)
        self.global_stats = None
        self.files_list = None
        self.loaded_files = {}
        
    def load_global_info(self):
        """加载全局信息"""
        # 加载全局统计
        stats_file = self.data_dir / "global_stats.json"
        if stats_file.exists():
            with open(stats_file, 'r', encoding='utf-8') as f:
                self.global_stats = json.load(f)
            print(f"加载全局统计: {self.global_stats}")
        
        # 加载文件列表
        files_file = self.data_dir / "files_list.json"
        if files_file.exists():
            with open(files_file, 'r', encoding='utf-8') as f:
                self.files_list = json.load(f)
            print(f"加载文件列表: {len(self.files_list)} 个文件")
        
        return self.global_stats, self.files_list
    
    def load_file_data(self, file_name: str) -> Optional[Dict[str, Any]]:
        """加载特定文件的数据"""
        if file_name in self.loaded_files:
            return self.loaded_files[file_name]
        
        # 创建安全的文件名
        safe_file_name = "".join(c for c in file_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        file_dir = self.data_dir / safe_file_name
        
        if not file_dir.exists():
            print(f"文件目录不存在: {file_dir}")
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
            
            file_data = {
                'file_info': file_info,
                'chunks': chunks,
                'vectors': vectors,
                'chunk_types': chunk_types
            }
            
            # 缓存数据
            self.loaded_files[file_name] = file_data
            print(f"加载文件数据: {file_name} ({len(chunks)} chunks, {vectors.shape} vectors)")
            
            return file_data
            
        except Exception as e:
            print(f"加载文件 {file_name} 数据失败: {e}")
            return None
    
    def search_in_file(self, file_name: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """在特定文件中搜索"""
        file_data = self.load_file_data(file_name)
        if not file_data:
            return []
        
        # 简单的文本搜索（可以扩展为向量搜索）
        results = []
        for i, chunk in enumerate(file_data['chunks']):
            if query.lower() in chunk['text'].lower():
                results.append({
                    'chunk_id': chunk['chunk_id'],
                    'text': chunk['text'][:200] + "...",
                    'chunk_type': chunk['chunk_type'],
                    'length': chunk['length'],
                    'score': 1.0
                })
        
        return results[:top_k]
    
    def get_file_statistics(self, file_name: str) -> Optional[Dict[str, Any]]:
        """获取文件统计信息"""
        file_data = self.load_file_data(file_name)
        if not file_data:
            return None
        
        return {
            'file_name': file_data['file_info']['file_name'],
            'file_type': file_data['file_info']['file_type'],
            'file_size': file_data['file_info']['file_size'],
            'content_length': file_data['file_info']['content_length'],
            'total_chunks': file_data['file_info']['total_chunks'],
            'chunk_types': file_data['chunk_types'],
            'vector_shape': file_data['vectors'].shape
        }
    
    def list_all_files(self) -> List[Dict[str, Any]]:
        """列出所有文件"""
        if not self.files_list:
            self.load_global_info()
        
        return self.files_list or []
    
    def search_across_files(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """跨文件搜索"""
        all_results = []
        
        for file_info in self.files_list:
            file_name = file_info['file_name']
            file_results = self.search_in_file(file_name, query, top_k=3)
            
            for result in file_results:
                result['file_name'] = file_name
                result['file_type'] = file_info['file_type']
                all_results.append(result)
        
        # 按文件类型和chunk类型排序
        all_results.sort(key=lambda x: (x['file_type'], x['chunk_type']))
        return all_results[:top_k]
    
    def export_file_data(self, file_name: str, output_file: str = None):
        """导出特定文件的数据"""
        file_data = self.load_file_data(file_name)
        if not file_data:
            return None
        
        if not output_file:
            safe_name = "".join(c for c in file_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            output_file = f"exported_{safe_name}.json"
        
        export_data = {
            'file_info': file_data['file_info'],
            'chunk_types': file_data['chunk_types'],
            'chunks_sample': file_data['chunks'][:5],  # 只导出前5个chunks作为示例
            'vector_shape': file_data['vectors'].shape.tolist()
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        print(f"导出文件数据到: {output_file}")
        return output_file

def main():
    """主函数"""
    print("加载分离的向量和chunks数据...")
    
    # 创建加载器
    loader = SeparatedDataLoader()
    
    # 加载全局信息
    global_stats, files_list = loader.load_global_info()
    
    if global_stats:
        print(f"\n全局统计:")
        print(f"总文件数: {global_stats['total_files']}")
        print(f"总chunks数: {global_stats['total_chunks']}")
        print(f"总向量数: {global_stats['total_vectors']}")
        print(f"文件类型分布: {global_stats['file_types']}")
        print(f"Chunk类型分布: {global_stats['chunk_types']}")
    
    # 列出所有文件
    print(f"\n文件列表:")
    for i, file_info in enumerate(files_list[:10], 1):  # 只显示前10个
        print(f"  {i}. {file_info['file_name']} ({file_info['total_chunks']} chunks)")
    
    if len(files_list) > 10:
        print(f"  ... 还有 {len(files_list) - 10} 个文件")
    
    # 示例：加载特定文件
    if files_list:
        sample_file = files_list[0]['file_name']
        print(f"\n加载示例文件: {sample_file}")
        
        file_stats = loader.get_file_statistics(sample_file)
        if file_stats:
            print(f"文件统计: {file_stats}")
        
        # 示例搜索
        search_results = loader.search_in_file(sample_file, "刑法", top_k=3)
        print(f"在 {sample_file} 中搜索'刑法': {len(search_results)} 个结果")
        for result in search_results:
            print(f"  - {result['chunk_type']}: {result['text'][:100]}...")
        
        # 跨文件搜索
        print(f"\n跨文件搜索'刑法':")
        cross_results = loader.search_across_files("刑法", top_k=5)
        for result in cross_results:
            print(f"  - {result['file_name']}: {result['text'][:100]}...")
    
    print("\n完成！")

if __name__ == "__main__":
    main()
