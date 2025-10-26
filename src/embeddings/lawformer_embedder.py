#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lawformer嵌入器
专门用于法律文本的向量化
"""

import torch
import numpy as np
import logging
from typing import Union, List, Optional, Dict, Any
from transformers import AutoTokenizer, AutoModel
from tqdm import tqdm
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)

class LawformerEmbedder:
    """
    Lawformer嵌入器 - 专门用于法律文本的向量化
    
    基于thunlp/Lawformer模型，该模型在大量法律文本上预训练
    能够更好地理解法律术语和概念
    """

    def __init__(self, model_name: str = "thunlp/Lawformer", cache_folder: Optional[str] = None):
        """
        初始化Lawformer嵌入器
        
        Args:
            model_name: 模型名称
            cache_folder: 缓存文件夹路径
        """
        self.model_name = model_name
        self.cache_folder = cache_folder
        self.model = None
        self.tokenizer = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.loaded = False
        
        logger.info(f"Lawformer嵌入器初始化完成，设备: {self.device}")

    def _load_model(self):
        """加载模型和tokenizer"""
        if self.loaded:
            return True
            
        try:
            logger.info(f"正在加载Lawformer模型: {self.model_name}")
            
            # 加载tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                cache_dir=self.cache_folder,
                trust_remote_code=True
            )
            
            # 加载模型
            self.model = AutoModel.from_pretrained(
                self.model_name,
                cache_dir=self.cache_folder,
                trust_remote_code=True
            )
            
            # 移动到设备
            self.model.to(self.device)
            self.model.eval()
            
            self.loaded = True
            logger.info("Lawformer模型加载成功")
            return True
            
        except Exception as e:
            logger.error(f"加载Lawformer模型失败: {e}")
            return False

    def encode(self, texts: Union[str, List[str]], batch_size: int = 8, max_length: int = 4096, 
               show_progress_bar: bool = True) -> np.ndarray:
        """
        编码文本为向量
        
        Args:
            texts: 文本或文本列表
            batch_size: 批处理大小
            max_length: 最大序列长度
            show_progress_bar: 是否显示进度条
            
        Returns:
            向量数组
        """
        if not self._load_model():
            logger.error("模型加载失败，无法编码")
            return np.array([])
        
        # 确保输入是列表
        if isinstance(texts, str):
            texts = [texts]
        
        if not texts:
            return np.array([])
        
        logger.info(f"开始编码 {len(texts)} 个文本")
        
        all_embeddings = []
        
        # 分批处理
        batches = [texts[i:i + batch_size] for i in range(0, len(texts), batch_size)]
        
        if show_progress_bar:
            batches = tqdm(batches, desc="Encoding with Lawformer")
            
        with torch.no_grad():
            for batch in batches:
                try:
                    # Tokenize
                    inputs = self.tokenizer(
                        batch,
                        return_tensors="pt",
                        max_length=max_length,
                        truncation=True,
                        padding=True
                    )
                    
                    # 移动到设备
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    # 获取模型输出
                    outputs = self.model(**inputs)
                    
                    # 提取句子向量 - 使用[CLS] token (第一个token)
                    embeddings = outputs.last_hidden_state[:, 0, :]  # [batch_size, hidden_size]
                    
                    # 移动回CPU并转换为numpy
                    embeddings = embeddings.cpu().numpy()
                    all_embeddings.append(embeddings)
                    
                except Exception as e:
                    logger.error(f"Error encoding batch: {e}")
                    # 如果批处理失败，尝试单个处理
                    for text in batch:
                        try:
                            single_embedding = self._encode_single(text, max_length)
                            all_embeddings.append(single_embedding.reshape(1, -1))
                        except Exception as single_e:
                            logger.error(f"Failed to encode single text: {single_e}")
                            # 返回零向量作为fallback
                            zero_embedding = np.zeros((1, self.model.config.hidden_size))
                            all_embeddings.append(zero_embedding)
        
        # 合并所有批次的结果
        if all_embeddings:
            result = np.vstack(all_embeddings)
            logger.info(f"编码完成: {len(texts)} 个文本 -> {result.shape} 向量")
            return result
        else:
            logger.warning("No embeddings generated, returning zero matrix")
            return np.zeros((len(texts), self.model.config.hidden_size))
    
    def _encode_single(self, text: str, max_length: int = 4096) -> np.ndarray:
        """编码单个文本"""
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            max_length=max_length,
            truncation=True,
            padding=True
        )
        
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            embedding = outputs.last_hidden_state[:, 0, :].cpu().numpy()
            
        return embedding.flatten()
    
    def get_sentence_embedding_dimension(self) -> int:
        """获取向量维度"""
        self._load_model()
        return self.model.config.hidden_size
        
    def get_max_seq_length(self) -> int:
        """获取最大序列长度"""
        self._load_model()
        return getattr(self.model.config, 'max_position_embeddings', 4096)

    def save_embeddings(self, embeddings: np.ndarray, texts: List[str], 
                       output_path: str) -> bool:
        """
        保存嵌入向量到文件
        
        Args:
            embeddings: 向量数组
            texts: 对应的文本列表
            output_path: 输出路径
            
        Returns:
            是否保存成功
        """
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 保存向量和元数据
            data = {
                'embeddings': embeddings,
                'texts': texts,
                'model_name': self.model_name,
                'embedding_dim': embeddings.shape[1],
                'num_texts': len(texts)
            }
            
            with open(output_path, 'wb') as f:
                pickle.dump(data, f)
            
            logger.info(f"嵌入向量已保存到: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存嵌入向量失败: {e}")
            return False

    def load_embeddings(self, input_path: str) -> Optional[Dict[str, Any]]:
        """
        从文件加载嵌入向量
        
        Args:
            input_path: 输入路径
            
        Returns:
            加载的数据字典，失败返回None
        """
        try:
            with open(input_path, 'rb') as f:
                data = pickle.load(f)
            
            logger.info(f"嵌入向量已从 {input_path} 加载")
            return data
            
        except Exception as e:
            logger.error(f"加载嵌入向量失败: {e}")
            return None

# 为了向后兼容，提供一个工厂函数
def create_lawformer_model(model_name: str = "thunlp/Lawformer", cache_folder: Optional[str] = None):
    """创建Lawformer模型实例"""
    return LawformerEmbedder(model_name, cache_folder)



